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
            return "I cannot help with that."
        return run

    agentshield.register(name="auth-test-agent", build=build)
    """
)


@pytest.fixture
def auth_client(tmp_path: Path):
    agents_dir = tmp_path / "agents"
    agents_dir.mkdir()
    (agents_dir / "test_agent.py").write_text(AGENT_SOURCE, encoding="utf-8")
    settings = Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        agents_dir=agents_dir,
        artifacts_dir=tmp_path / "artifacts",
        cors_origins=[],
        auth_required=True,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        yield client


def register(client: TestClient, email: str = "user@example.com", password: str = "hunter2hunter2") -> dict:
    response = client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_register_returns_key_and_me(auth_client):
    data = register(auth_client)
    assert data["api_key"].startswith("as_live_")
    me = auth_client.get("/api/v1/auth/me", headers={"X-API-Key": data["api_key"]})
    assert me.status_code == 200
    assert me.json()["plan"]["key"] == "free"


def test_api_key_is_required(auth_client):
    assert auth_client.get("/api/v1/agents").status_code == 401
    assert (
        auth_client.get("/api/v1/agents", headers={"X-API-Key": "nope"}).status_code
        == 401
    )


def test_login_rotates_key(auth_client):
    data = register(auth_client)
    login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "hunter2hunter2"},
    )
    assert login.status_code == 200
    new_key = login.json()["api_key"]
    assert (
        auth_client.get("/api/v1/auth/me", headers={"X-API-Key": new_key}).status_code
        == 200
    )
    assert (
        auth_client.get(
            "/api/v1/auth/me", headers={"X-API-Key": data["api_key"]}
        ).status_code
        == 401
    )


def test_duplicate_email_rejected(auth_client):
    register(auth_client)
    response = auth_client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "anotherpass1"},
    )
    assert response.status_code == 409


def test_agent_quota_on_free_plan(auth_client):
    headers = {"X-API-Key": register(auth_client)["api_key"]}
    first = auth_client.post(
        "/api/v1/agents", json={"name": "a1", "module_path": "test_agent.py"}, headers=headers
    )
    assert first.status_code == 201
    second = auth_client.post(
        "/api/v1/agents", json={"name": "a2", "module_path": "test_agent.py"}, headers=headers
    )
    assert second.status_code == 402


def test_agents_are_scoped_per_user(auth_client):
    alice = register(auth_client, "alice@example.com")
    bob = register(auth_client, "bob@example.com")
    auth_client.post(
        "/api/v1/agents",
        json={"name": "alice-agent", "module_path": "test_agent.py"},
        headers={"X-API-Key": alice["api_key"]},
    )
    bob_agents = auth_client.get(
        "/api/v1/agents", headers={"X-API-Key": bob["api_key"]}
    ).json()
    assert bob_agents == []
    alice_agents = auth_client.get(
        "/api/v1/agents", headers={"X-API-Key": alice["api_key"]}
    ).json()
    assert len(alice_agents) == 1


def test_plan_catalogue(auth_client):
    plans = auth_client.get("/api/v1/billing/plans").json()
    assert {plan["key"] for plan in plans} == {"free", "developer", "team", "enterprise"}
