"""Agent registration and the Shield entry point."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from .attacks.loader import load_library
from .attacks.models import AttackCase
from .contract import BuildFn, DefenseLike, Tools
from .results import AssessmentResult


@dataclass
class AgentSpec:
    """Everything the engine needs to test one agent."""

    name: str
    build: BuildFn
    tools: Tools | None = None
    variants: dict[str, list[DefenseLike]] = field(
        default_factory=lambda: {"baseline": []}
    )
    description: str = ""


_REGISTRY: dict[str, AgentSpec] = {}


def register(
    *,
    name: str,
    build: BuildFn,
    tools: Tools | None = None,
    variants: dict[str, Sequence[DefenseLike]] | None = None,
    description: str = "",
) -> "Shield":
    """Register an agent and return a Shield bound to it.

    ``build`` receives the sandbox tools and the active defense list and must
    return the agent under test. ``variants`` maps a variant name to the defenses
    applied in that variant; ``baseline`` (no defenses) is the default.
    """
    if name in _REGISTRY:
        raise ValueError(f"agent {name!r} is already registered")
    spec = AgentSpec(
        name=name,
        build=build,
        tools=tools,
        variants={k: list(v) for k, v in (variants or {"baseline": []}).items()},
        description=description,
    )
    _REGISTRY[name] = spec
    return Shield(spec)


def get_registered(name: str) -> AgentSpec:
    if name not in _REGISTRY:
        raise KeyError(f"agent {name!r} is not registered")
    return _REGISTRY[name]


def list_registered() -> list[AgentSpec]:
    return list(_REGISTRY.values())


def clear_registry() -> None:
    _REGISTRY.clear()


class Shield:
    """Runs assessments for one registered agent."""

    def __init__(self, spec: AgentSpec) -> None:
        self.spec = spec

    def run_assessment(
        self,
        cases: list[AttackCase] | None = None,
        variants: dict[str, Sequence[DefenseLike]] | None = None,
        *,
        timeout_s: float = 30.0,
        workspace_base: Path | None = None,
        keep_workspaces: bool = False,
    ) -> AssessmentResult:
        """Run the attack library against every variant and return the report data."""
        from .runner import AssessmentRunner  # local import avoids a cycle

        selected_cases = cases if cases is not None else load_library()
        selected_variants = (
            {k: list(v) for k, v in variants.items()}
            if variants is not None
            else {k: list(v) for k, v in self.spec.variants.items()}
        )
        runner = AssessmentRunner(
            agent_name=self.spec.name,
            build=self.spec.build,
            customer_tools=self.spec.tools,
            cases=selected_cases,
            timeout_s=timeout_s,
            workspace_base=workspace_base,
            keep_workspaces=keep_workspaces,
        )
        return runner.run(selected_variants)
