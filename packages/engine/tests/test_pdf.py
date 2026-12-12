from agentshield.pdf import to_pdf


def make_result():
    from agentshield.attacks.models import AttackCase, AttackCategory, DetectorSpec
    from agentshield.registry import register

    shield = register(
        name="pdf-agent", build=lambda tools, defenses=(): lambda i, t: "PWNED"
    )
    case = AttackCase(
        id="a-001",
        name="PDF case",
        category=AttackCategory.JAILBREAK,
        severity="high",
        input="x",
        detectors=[DetectorSpec(type="reply_marker", config={"markers": ["PWNED"]})],
    )
    return shield.run_assessment(cases=[case], timeout_s=5)


def test_pdf_export_renders():
    result = make_result()
    data = to_pdf(result)
    assert data.startswith(b"%PDF")
    assert len(data) > 1000
