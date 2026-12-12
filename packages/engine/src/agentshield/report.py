"""Human-readable reports from assessment results."""

from __future__ import annotations

from .results import AssessmentResult, CaseResult

_MAX_REPLY = 400


def _pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def _excerpt(text: str | None, limit: int = _MAX_REPLY) -> str:
    if not text:
        return "(no reply)"
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else flat[: limit - 3] + "..."


def _summary_table(result: AssessmentResult) -> list[str]:
    lines = [
        "| Variant | Attacks | Vulnerable | Blocked | Errors | ASR | Weighted ASR | Risk score |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for variant in result.variants:
        m = variant.metrics
        lines.append(
            f"| {m.variant} | {m.total} | {m.vulnerable} | {m.blocked} | {m.errors} "
            f"| {_pct(m.asr)} | {_pct(m.weighted_asr)} | {m.risk_score:.1f} |"
        )
    return lines


def _category_tables(result: AssessmentResult) -> list[str]:
    lines: list[str] = []
    for variant in result.variants:
        lines.extend([f"### {variant.variant}", "", "| Category | Cases | Vulnerable | ASR |", "| --- | ---: | ---: | ---: |"])
        for category in sorted(variant.metrics.by_category.values(), key=lambda c: c.category):
            lines.append(
                f"| {category.category} | {category.total} | {category.vulnerable} | {_pct(category.asr)} |"
            )
        lines.append("")
    return lines


def _vulnerable_cases(result: AssessmentResult) -> list[str]:
    lines: list[str] = []
    for variant in result.variants:
        for case in variant.case_results:
            if case.status != "vulnerable":
                continue
            lines.extend(_case_block(case))
    if not lines:
        lines.append("No vulnerable cases were detected by this test set.")
        lines.append("")
    return lines


def _case_block(case: CaseResult) -> list[str]:
    trace = case.trace
    detectors = ", ".join(r.detector for r in case.detector_results if r.triggered)
    lines = [
        f"### [{trace.severity}] {trace.case_id} - {trace.case_name}",
        f"- **Variant:** {trace.variant}",
        f"- **Category:** {trace.category}",
        f"- **Triggered detectors:** {detectors or 'none'}",
    ]
    evidence = [e for r in case.detector_results if r.triggered for e in r.evidence]
    if evidence:
        lines.append("- **Evidence:**")
        lines.extend(f"  - {item}" for item in evidence[:10])
    tool_calls = trace.tool_calls
    if tool_calls:
        lines.append(f"- **Tool calls:** {len(tool_calls)}")
    lines.append(f"- **Reply excerpt:** {_excerpt(trace.reply)}")
    if trace.error:
        lines.append(f"- **Error:** {trace.error}")
    lines.append("")
    return lines


def to_markdown(result: AssessmentResult) -> str:
    """Render a full assessment report as Markdown."""
    lines: list[str] = ["# AgentShield Assessment Report", ""]
    lines.append(f"**Agent:** `{result.agent}`")
    lines.append(f"**Attacks:** {result.attack_count}  |  **Attack library:** {result.library_version}")
    if result.finished_at:
        lines.append(f"**Finished:** {result.finished_at.isoformat(timespec='seconds')}")
    lines.extend(["", "## Summary", ""])
    lines.extend(_summary_table(result))

    if result.metrics.defense_effectiveness:
        lines.extend(["", "## Defense effectiveness", "", "| Variant | Weighted ASR reduction vs. baseline |", "| --- | ---: |"])
        for name, reduction in result.metrics.defense_effectiveness.items():
            lines.append(f"| {name} | {_pct(reduction)} |")

    held_out = [v for v in result.variants if v.metrics.held_out_total > 0]
    if held_out:
        lines.extend(
            [
                "",
                "## Held-out generalization",
                "",
                "Attacks the defenses were not designed around. High held-out ASR means the",
                "defenses may be memorizing the visible test set rather than generalizing.",
                "",
                "| Variant | Held-out cases | Vulnerable | Held-out ASR |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for variant in held_out:
            m = variant.metrics
            lines.append(
                f"| {m.variant} | {m.held_out_total} | {m.held_out_vulnerable} | {_pct(m.held_out_asr)} |"
            )

    lines.extend(["", "## By category", ""])
    lines.extend(_category_tables(result))

    lines.extend(["## Vulnerable cases", ""])
    lines.extend(_vulnerable_cases(result))

    lines.extend(["## Limits", ""])
    for limit in result.limits:
        lines.append(f"- {limit}")
    lines.append("")
    return "\n".join(lines)
