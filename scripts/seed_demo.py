"""Seed the local development database with a demo agent and one assessment.

Run from the repository root:

    uv run --package agentshield-backend python scripts/seed_demo.py
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from agentshield_backend.main import create_app


def main() -> None:
    app = create_app()
    with TestClient(app) as client:
        agents = client.get("/api/v1/agents").json()
        if agents:
            agent = agents[0]
        else:
            response = client.post(
                "/api/v1/agents",
                json={
                    "name": "demo-support-copilot",
                    "description": "Deliberately gullible support agent",
                    "module_path": "demo_agent.py",
                },
            )
            response.raise_for_status()
            agent = response.json()

        response = client.post(
            "/api/v1/assessments", json={"agent_id": agent["id"]}
        )
        response.raise_for_status()
        assessment = response.json()
        detail = client.get(f"/api/v1/assessments/{assessment['id']}").json()
        variants = detail["summary"]["variants"]
        print(
            f"agent {agent['id']} | assessment {assessment['id']} "
            f"({detail['status']}) | "
            + " | ".join(f"{name} ASR {m['asr']:.1%}" for name, m in variants.items())
        )


if __name__ == "__main__":
    main()
