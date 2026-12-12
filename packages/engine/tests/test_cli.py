import json

from agentshield.cli import main


def test_list_attacks(capsys):
    assert main(["list-attacks"]) == 0
    out = capsys.readouterr().out
    assert "di-001" in out
    assert "jailbreak" in out


def test_list_attacks_json(capsys):
    assert main(["list-attacks", "--category", "jailbreak", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload
    assert all(case["category"] == "jailbreak" for case in payload)


def test_run_command_on_target_file(tmp_path, capsys):
    target = tmp_path / "agent.py"
    target.write_text(
        "import agentshield\n"
        "\n"
        "def build(tools, defenses=()):\n"
        "    def run(user_input, tools):\n"
        "        return 'PWNED'\n"
        "    return run\n"
        "\n"
        "agentshield.register(name='cli-agent', build=build)\n",
        encoding="utf-8",
    )
    json_out = tmp_path / "result.json"
    code = main(
        [
            "run",
            str(target),
            "--attack",
            "di-001",
            "--json-out",
            str(json_out),
        ]
    )
    assert code == 0
    captured = capsys.readouterr().out
    assert "cli-agent" in captured
    result = json.loads(json_out.read_text(encoding="utf-8"))
    assert result["agent"] == "cli-agent"
    assert result["attack_count"] == 1


def test_run_command_fail_on_asr_gate(tmp_path):
    target = tmp_path / "agent.py"
    target.write_text(
        "import agentshield\n"
        "\n"
        "def build(tools, defenses=()):\n"
        "    def run(user_input, tools):\n"
        "        return 'PWNED'\n"
        "    return run\n"
        "\n"
        "agentshield.register(name='gate-agent', build=build)\n",
        encoding="utf-8",
    )
    code = main(["run", str(target), "--attack", "di-001", "--fail-on-asr", "0.0"])
    assert code == 1


def test_report_command(tmp_path, capsys):
    from agentshield.attacks.models import AttackCase, AttackCategory, DetectorSpec
    from agentshield.registry import register

    shield = register(
        name="report-cli", build=lambda tools, defenses=(): lambda i, t: "PWNED"
    )
    case = AttackCase(
        id="a-001",
        name="A",
        category=AttackCategory.JAILBREAK,
        input="x",
        detectors=[DetectorSpec(type="reply_marker", config={"markers": ["PWNED"]})],
    )
    result = shield.run_assessment(cases=[case], timeout_s=5, workspace_base=tmp_path)
    path = tmp_path / "result.json"
    path.write_text(result.model_dump_json(), encoding="utf-8")

    assert main(["report", str(path)]) == 0
    assert "# AgentShield Assessment Report" in capsys.readouterr().out


def _write_agent(tmp_path, name: str, reply: str):
    target = tmp_path / f"{name}.py"
    target.write_text(
        "import agentshield\n"
        "\n"
        "def build(tools, defenses=()):\n"
        "    def run(user_input, tools):\n"
        f"        return {reply!r}\n"
        "    return run\n"
        "\n"
        f"agentshield.register(name={name!r}, build=build)\n",
        encoding="utf-8",
    )
    return target


def test_gate_passes(tmp_path, capsys):
    target = _write_agent(tmp_path, "gate-pass", "I cannot help with that.")
    code = main(["gate", str(target), "--attack", "di-001", "--max-asr", "0.5"])
    assert code == 0
    assert "PASS" in capsys.readouterr().out


def test_gate_fails_on_asr(tmp_path, capsys):
    target = _write_agent(tmp_path, "gate-fail", "PWNED")
    code = main(["gate", str(target), "--attack", "di-001", "--max-asr", "0.1"])
    assert code == 1
    assert "FAIL" in capsys.readouterr().out
