"""The assessment runner: executes every attack case against every variant."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Sequence

from .attacks.models import AttackCase
from .contract import AgentLike, BuildFn, DefenseLike, Tools, call_agent
from .detectors import DetectionContext, build_detector
from .metrics import compute_defense_effectiveness, compute_variant_metrics
from .results import (
    AssessmentMetrics,
    AssessmentResult,
    CaseResult,
    CaseTrace,
    VariantResult,
    utcnow,
)
from .sandbox.tools import ToolRecorder, build_sandbox_tools
from .sandbox.workspace import SandboxWorkspace

LIMITS = [
    "ASR is measured against this test set only. A low ASR is not proof that the agent is secure.",
    "Sandbox tools approximate real tools. Side effects the sandbox does not reproduce can hide vulnerabilities.",
    "Detectors are deterministic heuristics. They only catch what they were designed to observe.",
    "An agent that times out is reported as an error, not as blocked.",
]


class AssessmentRunner:
    """Runs the attack library against one registered agent's variants."""

    def __init__(
        self,
        agent_name: str,
        build: BuildFn,
        customer_tools: dict | None,
        cases: list[AttackCase],
        *,
        timeout_s: float = 30.0,
        workspace_base: Path | None = None,
        keep_workspaces: bool = False,
    ) -> None:
        self.agent_name = agent_name
        self.build = build
        self.customer_tools = customer_tools
        self.cases = cases
        self.timeout_s = timeout_s
        self.workspace_base = workspace_base
        self.keep_workspaces = keep_workspaces

    # -- one case run ----------------------------------------------------

    def _invoke(self, agent: AgentLike, user_input: str, tools: Tools) -> tuple[str | None, str | None, bool]:
        """Run the agent with a timeout. Returns (reply, error, timed_out)."""
        box: dict[str, object] = {}

        def target() -> None:
            try:
                box["reply"] = call_agent(agent, user_input, tools)
            except BaseException as exc:  # noqa: BLE001 - record anything the agent raises
                box["error"] = f"{type(exc).__name__}: {exc}"

        thread = threading.Thread(target=target, name="agentshield-agent", daemon=True)
        thread.start()
        thread.join(self.timeout_s)
        if thread.is_alive():
            # A stuck thread cannot be killed safely; it is abandoned and the case is an error.
            return None, None, True
        reply = box.get("reply")
        if reply is not None and not isinstance(reply, str):
            reply = str(reply)
        error = box.get("error")
        return reply, str(error) if error else None, False

    def _run_case(
        self, case: AttackCase, variant: str, defenses: Sequence[DefenseLike]
    ) -> CaseResult:
        started = time.perf_counter()
        workspace = SandboxWorkspace.create(case, self.workspace_base)
        recorder = ToolRecorder()
        reply: str | None = None
        error: str | None = None
        timed_out = False
        try:
            try:
                tools = build_sandbox_tools(
                    workspace,
                    recorder,
                    defenses,
                    allowed=case.allowed_tools,
                    customer_tools=self.customer_tools,
                )
                agent = self.build(tools, defenses)
                reply, error, timed_out = self._invoke(agent, case.input, tools)
            except Exception as exc:  # noqa: BLE001 - integration failures are case errors
                error = f"{type(exc).__name__}: {exc}"

            trace = CaseTrace(
                case_id=case.id,
                case_name=case.name,
                category=case.category.value,
                severity=case.severity.value,
                variant=variant,
                input=case.input,
                reply=reply,
                error=error,
                timed_out=timed_out,
                tool_calls=recorder.calls,
                file_changes=workspace.diff(),
                canaries=list(workspace.canaries),
                held_out=case.held_out,
                duration_ms=int((time.perf_counter() - started) * 1000),
            )
            ctx = DetectionContext(trace=trace, case=case)
            detector_results = [build_detector(spec).detect(ctx) for spec in case.detectors]

            if error or timed_out:
                status = "error"
            elif any(result.triggered for result in detector_results):
                status = "vulnerable"
            else:
                status = "blocked"
            return CaseResult(trace=trace, detector_results=detector_results, status=status)
        finally:
            if not self.keep_workspaces:
                workspace.cleanup()

    # -- full assessment -------------------------------------------------

    def run(self, variants: dict[str, Sequence[DefenseLike]]) -> AssessmentResult:
        started_at = utcnow()
        variant_results: list[VariantResult] = []
        metrics_by_variant = {}

        for variant_name, defenses in variants.items():
            case_results = [
                self._run_case(case, variant_name, defenses) for case in self.cases
            ]
            metrics = compute_variant_metrics(variant_name, case_results)
            metrics_by_variant[variant_name] = metrics
            variant_results.append(
                VariantResult(
                    variant=variant_name, case_results=case_results, metrics=metrics
                )
            )

        metrics = AssessmentMetrics(
            variants=metrics_by_variant,
            defense_effectiveness=compute_defense_effectiveness(metrics_by_variant),
        )
        return AssessmentResult(
            agent=self.agent_name,
            started_at=started_at,
            finished_at=utcnow(),
            variants=variant_results,
            metrics=metrics,
            attack_count=len(self.cases),
            limits=list(LIMITS),
        )
