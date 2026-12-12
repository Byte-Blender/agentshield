"""Runtime configuration.

Local-first defaults: SQLite under ``data/`` and agents loaded from the repo's
``examples/`` directory. Point the environment variables elsewhere in deployment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]


@dataclass(frozen=True)
class Settings:
    database_url: str
    agents_dir: Path
    artifacts_dir: Path
    cors_origins: list[str]
    auth_required: bool = False


def get_settings() -> Settings:
    data_dir = Path(os.environ.get("AGENTSHIELD_DATA_DIR", _REPO_ROOT / "data"))
    data_dir.mkdir(parents=True, exist_ok=True)
    agents_dir = Path(os.environ.get("AGENTSHIELD_AGENTS_DIR", _REPO_ROOT / "examples"))
    cors = os.environ.get(
        "AGENTSHIELD_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    return Settings(
        database_url=os.environ.get(
            "AGENTSHIELD_DATABASE_URL",
            f"sqlite:///{(data_dir / 'agentshield.db').as_posix()}",
        ),
        agents_dir=agents_dir,
        artifacts_dir=Path(
            os.environ.get("AGENTSHIELD_ARTIFACTS_DIR", data_dir / "artifacts")
        ),
        cors_origins=[origin.strip() for origin in cors.split(",") if origin.strip()],
        auth_required=os.environ.get("AGENTSHIELD_AUTH_REQUIRED", "0") == "1",
    )
