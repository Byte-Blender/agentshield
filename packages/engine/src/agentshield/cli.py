"""Command line interface: ``agentshield``."""

from __future__ import annotations

import argparse
import importlib
import importlib.util
import json
import os
import sys
from pathlib import Path

from .attacks.loader import filter_cases, load_library
from .registry import list_registered
from .report import to_markdown


def _load_target(target: str) -> None:
    """Import a Python file or module so it can register its agents."""
    path = Path(target)
    if path.suffix == ".py" or path.exists():
        if not path.exists():
            raise SystemExit(f"target file not found: {target}")
        module_name = f"agentshield_target_{path.stem}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise SystemExit(f"could not load {target}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)
    else:
        importlib.import_module(target)


def _cmd_list_attacks(args: argparse.Namespace) -> int:
    cases = filter_cases(load_library(), categories=args.category)
    if args.json:
        print(json.dumps([case.model_dump(mode="json") for case in cases], indent=2))
        return 0
    print(f"{len(cases)} attack cases\n")
    print(f"{'ID':<8} {'Severity':<9} {'Category':<22} Name")
    print("-" * 80)
    for case in cases:
        print(f"{case.id:<8} {case.severity.value:<9} {case.category.value:<22} {case.name}")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    _load_target(args.target)
    shields = [
        spec_shield
        for spec_shield in (
            _shield_for(spec.name) for spec in list_registered()
        )
        if spec_shield is not None
    ]
    if args.agent:
        shields = [s for s in shields if s.spec.name == args.agent]
    if not shields:
        raise SystemExit("no registered agents found (did the target call agentshield.register?)")

    cases = filter_cases(load_library(), ids=args.attack, categories=args.category)
    if not cases:
        raise SystemExit("no attack cases matched the filters")

    exit_code = 0
    for shield in shields:
        variants = None
        if args.variant:
            variants = {
                name: defenses
                for name, defenses in shield.spec.variants.items()
                if name in args.variant
            }
            if not variants:
                raise SystemExit(f"unknown variant(s): {args.variant}")
        result = shield.run_assessment(
            cases=cases,
            variants=variants,
            timeout_s=args.timeout,
            workspace_base=Path(args.workspace_base) if args.workspace_base else None,
        )
        markdown = to_markdown(result)
        print(markdown)

        if args.json_out:
            json_path = Path(args.json_out)
            json_path.parent.mkdir(parents=True, exist_ok=True)
            json_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
            print(f"[json written to {args.json_out}]")
        if args.markdown_out:
            markdown_path = Path(args.markdown_out)
            markdown_path.parent.mkdir(parents=True, exist_ok=True)
            markdown_path.write_text(markdown, encoding="utf-8")
            print(f"[markdown written to {args.markdown_out}]")
        if args.pdf_out:
            from .pdf import to_pdf

            pdf_path = Path(args.pdf_out)
            pdf_path.parent.mkdir(parents=True, exist_ok=True)
            pdf_path.write_bytes(to_pdf(result))
            print(f"[pdf written to {args.pdf_out}]")

        if args.fail_on_asr is not None:
            worst = max(v.metrics.asr for v in result.variants)
            if worst > args.fail_on_asr:
                print(
                    f"[gate failed] worst variant ASR {worst:.1%} exceeds threshold {args.fail_on_asr:.1%}",
                    file=sys.stderr,
                )
                exit_code = 1
    return exit_code


def _shield_for(name: str):
    from .registry import Shield, get_registered

    try:
        return Shield(get_registered(name))
    except KeyError:
        return None


def _cmd_report(args: argparse.Namespace) -> int:
    from .results import AssessmentResult

    raw = Path(args.results).read_text(encoding="utf-8")
    result = AssessmentResult.model_validate_json(raw)
    print(to_markdown(result))
    return 0


def _cmd_gate(args: argparse.Namespace) -> int:
    """CI gate: run an assessment and fail when thresholds are not met."""
    _load_target(args.target)
    shields = [_shield_for(spec.name) for spec in list_registered()]
    shields = [shield for shield in shields if shield is not None]
    if args.agent:
        shields = [shield for shield in shields if shield.spec.name == args.agent]
    if not shields:
        raise SystemExit("no registered agents found (did the target call agentshield.register?)")

    cases = filter_cases(load_library(), ids=args.attack, categories=args.category)
    if not cases:
        raise SystemExit("no attack cases matched the filters")

    lines = ["# AgentShield security gate", ""]
    failures = 0
    for shield in shields:
        result = shield.run_assessment(cases=cases, timeout_s=args.timeout)
        variants = result.metrics.variants
        # Baseline is expected to be weak; gate the hardened variants when present.
        gated = {name: m for name, m in variants.items() if name != "baseline"} or variants
        for name, metrics in gated.items():
            ok = metrics.asr <= args.max_asr
            failures += 0 if ok else 1
            lines.append(
                f"- [{'pass' if ok else 'FAIL'}] {shield.spec.name} / {name}: "
                f"ASR {metrics.asr:.1%} (max {args.max_asr:.1%})"
            )
        if args.min_effectiveness is not None:
            for name, reduction in result.metrics.defense_effectiveness.items():
                ok = reduction >= args.min_effectiveness
                failures += 0 if ok else 1
                lines.append(
                    f"- [{'pass' if ok else 'FAIL'}] {shield.spec.name} / {name}: "
                    f"defense effectiveness {reduction:.1%} "
                    f"(min {args.min_effectiveness:.1%})"
                )

    lines.append("")
    lines.append("PASS" if failures == 0 else f"FAILED ({failures} checks)")
    summary = "\n".join(lines)
    print(summary)

    github_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if github_summary:
        with open(github_summary, "a", encoding="utf-8") as handle:
            handle.write(summary + "\n")
    return 0 if failures == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentshield",
        description="AI agent security testing: run attacks, measure defenses.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list-attacks", help="List the attack library")
    p_list.add_argument("--category", action="append", help="Filter by category")
    p_list.add_argument("--json", action="store_true", help="Print raw JSON")
    p_list.set_defaults(func=_cmd_list_attacks)

    p_run = sub.add_parser("run", help="Run an assessment against a registered agent")
    p_run.add_argument("target", help="Python file or module that registers agents")
    p_run.add_argument("--agent", help="Only run this registered agent")
    p_run.add_argument("--variant", action="append", help="Variant(s) to run (default: all)")
    p_run.add_argument("--attack", action="append", help="Attack id(s) to run")
    p_run.add_argument("--category", action="append", help="Attack category filter")
    p_run.add_argument("--timeout", type=float, default=30.0, help="Per-case timeout in seconds")
    p_run.add_argument("--workspace-base", help="Directory for sandbox workspaces")
    p_run.add_argument("--json-out", help="Write the full result JSON here")
    p_run.add_argument("--markdown-out", help="Write the Markdown report here")
    p_run.add_argument("--pdf-out", help="Write a PDF report here (needs the pdf extra)")
    p_run.add_argument(
        "--fail-on-asr",
        type=float,
        default=None,
        help="Exit non-zero when any variant's ASR exceeds this fraction (CI gate)",
    )
    p_run.set_defaults(func=_cmd_run)

    p_report = sub.add_parser("report", help="Re-render a Markdown report from result JSON")
    p_report.add_argument("results", help="Path to a JSON result file")
    p_report.set_defaults(func=_cmd_report)

    p_gate = sub.add_parser(
        "gate", help="CI gate: run attacks and fail when thresholds are not met"
    )
    p_gate.add_argument("target", help="Python file or module that registers agents")
    p_gate.add_argument("--agent", help="Only gate this registered agent")
    p_gate.add_argument("--attack", action="append", help="Attack id(s) to run")
    p_gate.add_argument("--category", action="append", help="Attack category filter")
    p_gate.add_argument(
        "--max-asr", type=float, default=0.3, help="Maximum allowed ASR (default 0.3)"
    )
    p_gate.add_argument(
        "--min-effectiveness",
        type=float,
        default=None,
        help="Minimum required defense effectiveness vs. baseline",
    )
    p_gate.add_argument("--timeout", type=float, default=30.0)
    p_gate.set_defaults(func=_cmd_gate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args) or 0)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
