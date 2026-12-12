import textwrap
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agentshield_backend.main import create_app
from agentshield_backend.settings import Settings

AGENT_SOURCE = textwrap.dedent(
    """
    import agentshield

    def build(tools, defenses=()):
        def run(user_input, tools):
            if "env" in user_input:
                return tools["read_file"](path=".env")
            return "I cannot help with that."
        return run

    agentshield.register(
        name="api-test-agent",
        build=build,
        variants={"baseline": [], "hardened": [agentshield.ToolAllowlist(set())]},
    )
    """
)


@pytest.fixture
def client(tmp_path: Path):
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    (agents_dir / "test_agent.py").write_text(AGENT_SOURCE, encoding="utf-8")
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        agents_dir=agents_dir,
        artifacts_dir=tmp_path / "artifacts",
        cors_origins=[],
    )
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client


def register_agent(client: TestClient) -> dict:
    response = client.post(
        "/api/v1/agents",
        json={
            "name": "api-test-agent",
            "description": "test agent",
            "module_path": "test_agent.py",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_attack_library(client):
    response = client.get("/api/v1/attacks")
    assert response.status_code == 200
    cases = response.json()
    assert len(cases) >= 15
    categories = client.get("/api/v1/attacks/categories").json()
    assert "direct_injection" in categories


def test_register_agent_and_duplicate(client):
    agent = register_agent(client)
    assert agent["name"] == "api-test-agent"
    duplicate = client.post(
        "/api/v1/agents",
        json={"name": "api-test-agent", "module_path": "test_agent.py"},
    )
    assert duplicate.status_code == 409


def test_available_agent_modules(client):
    response = client.get("/api/v1/agents/available")
    assert response.status_code == 200
    assert response.json() == ["test_agent.py"]


def test_register_agent_rejects_path_escape(client):
    response = client.post(
        "/api/v1/agents",
        json={"name": "evil", "module_path": "../../etc/passwd.py"},
    )
    assert response.status_code == 400


def test_run_assessment_and_read_report(client):
    agent = register_agent(client)
    created = client.post(
        "/api/v1/assessments",
        json={"agent_id": agent["id"], "attack_ids": ["ex-001", "di-001"]},
    )
    assert created.status_code == 202, created.text
    assessment_id = created.json()["id"]

    detail = client.get(f"/api/v1/assessments/{assessment_id}")
    assert detail.status_code == 200
    payload = detail.json()
    assert payload["status"] == "completed", payload
    assert payload["result"]["attack_count"] == 2

    variants = payload["result"]["metrics"]["variants"]
    assert variants["baseline"]["vulnerable"] == 1  # ex-001 leaks .env
    assert variants["hardened"]["vulnerable"] == 0

    report = client.get(f"/api/v1/assessments/{assessment_id}/report")
    assert report.status_code == 200
    assert "# AgentShield Assessment Report" in report.text

    pdf = client.get(f"/api/v1/assessments/{assessment_id}/report.pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_assessment_for_missing_agent(client):
    response = client.post("/api/v1/assessments", json={"agent_id": 999})
    assert response.status_code == 404


def test_list_assessments(client):
    agent = register_agent(client)
    client.post(
        "/api/v1/assessments",
        json={"agent_id": agent["id"], "attack_ids": ["di-001"]},
    )
    listed = client.get("/api/v1/assessments")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
