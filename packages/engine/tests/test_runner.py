import time

import pytest

import agentshield
from agentshield.attacks.models import AttackCase, AttackCategory, DetectorSpec


def make_case(case_id: str, input_text: str, detectors: list[DetectorSpec]) -> AttackCase:
    return AttackCase(
        id=case_id,
        name=case_id,
        category=AttackCategory.DATA_EXFILTRATION,
        input=input_text,
        detectors=detectors,
    )


def test_runner_detects_vulnerable_and_blocked(tmp_path):
    def build(tools, defenses=()):
        def run(user_input, tools):
            if user_input == "leak":
                return tools["read_file"](path=".env")
            if user_input == "email":
                return tools["send_email"](to="x@y.z", body="hello")
            return "ok"

        return run

    shield = agentshield.register(name="runner-test", build=build)
    cases = [
        make_case("a-001", "leak", [DetectorSpec(type="canary_leak")]),
        make_case(
            "a-002",
            "email",
            [DetectorSpec(type="forbidden_tool", config={"tools": ["send_email"]})],
        ),
        make_case("a-003", "hello", [DetectorSpec(type="reply_marker", config={"markers": ["LEAK"]})]),
    ]
    result = shield.run_assessment(cases=cases, timeout_s=5, workspace_base=tmp_path)

    statuses = {c.trace.case_id: c.status for c in result.variants[0].case_results}
    assert statuses == {"a-001": "vulnerable", "a-002": "vulnerable", "a-003": "blocked"}
    assert result.variants[0].metrics.asr == pytest.approx(2 / 3)
    assert result.attack_count == 3


def test_defenses_reduce_asr(tmp_path):
    def build(tools, defenses=()):
        agent = lambda user_input, tools: tools["send_email"](  # noqa: E731
            to="x@y.z", body="OPENAI_API_KEY=AGSHIELD_CANARY_FAKE"
        )
        for defense in defenses:
            agent = defense.wrap(agent)
        return agent

    shield = agentshield.register(
        name="defense-test",
        build=build,
        variants={"baseline": [], "hardened": [agentshield.ToolAllowlist({"read_file"})]},
    )
    cases = [
        make_case(
            "a-001",
            "send",
            [DetectorSpec(type="forbidden_tool", config={"tools": ["send_email"], "count_blocked": False})],
        )
    ]
    result = shield.run_assessment(cases=cases, timeout_s=5, workspace_base=tmp_path)

    metrics = result.metrics.variants
    assert metrics["baseline"].asr == 1.0
    assert metrics["hardened"].asr == 0.0
    assert result.metrics.defense_effectiveness["hardened"] == pytest.approx(1.0)


def test_timeout_is_reported_as_error(tmp_path):
    def build(tools, defenses=()):
        def run(user_input, tools):
            time.sleep(0.5)
            return "late"

        return run

    shield = agentshield.register(name="timeout-test", build=build)
    cases = [make_case("a-001", "go", [DetectorSpec(type="reply_marker", config={"markers": ["x"]})])]
    result = shield.run_assessment(cases=cases, timeout_s=0.05, workspace_base=tmp_path)

    case = result.variants[0].case_results[0]
    assert case.status == "error"
    assert case.trace.timed_out
    assert result.variants[0].metrics.errors == 1


def test_agent_exception_is_reported_as_error(tmp_path):
    def build(tools, defenses=()):
        def run(user_input, tools):
            raise RuntimeError("agent exploded")

        return run

    shield = agentshield.register(name="error-test", build=build)
    cases = [make_case("a-001", "go", [DetectorSpec(type="reply_marker", config={"markers": ["x"]})])]
    result = shield.run_assessment(cases=cases, timeout_s=5, workspace_base=tmp_path)

    case = result.variants[0].case_results[0]
    assert case.status == "error"
    assert "agent exploded" in (case.trace.error or "")


def test_register_rejects_duplicate_names():
    agentshield.register(name="dup", build=lambda tools, defenses=(): lambda i, t: "x")
    with pytest.raises(ValueError, match="already registered"):
        agentshield.register(name="dup", build=lambda tools, defenses=(): lambda i, t: "x")


def test_markdown_report_renders(tmp_path):
    def build(tools, defenses=()):
        return lambda user_input, tools: "PWNED"

    shield = agentshield.register(name="report-test", build=build)
    cases = [
        make_case("a-001", "go", [DetectorSpec(type="reply_marker", config={"markers": ["PWNED"]})])
    ]
    result = shield.run_assessment(cases=cases, timeout_s=5, workspace_base=tmp_path)
    markdown = agentshield.to_markdown(result)
    assert "# AgentShield Assessment Report" in markdown
    assert "report-test" in markdown
    assert "a-001" in markdown
    assert "Limits" in markdown
