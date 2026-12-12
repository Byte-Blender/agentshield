"""Assessment execution: import an agent module, run the engine, persist results.

Jobs run in-process for the MVP. Execution is serialized with a lock because the
engine's agent registry is process-global; swap this for Redis/Celery when
deploying multiple workers.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import threading
from pathlib import Path
from types import ModuleType

from agentshield import (
    Shield,
    clear_registry,
    filter_cases,
    list_registered,
    load_library,
)

from ..db import Database
from ..models import Assessment, utcnow
from ..settings import Settings

_JOB_LOCK = threading.Lock()


def resolve_agent_module(settings: Settings, module_path: str) -> Path:
    """Resolve a module path, refusing anything outside the agents directory."""
    root = settings.agents_dir.resolve()
    candidate = (root / module_path).resolve()
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise ValueError("module_path escapes the agents directory") from exc
    if candidate.suffix != ".py":
        raise ValueError("module_path must point to a .py file")
    if not candidate.is_file():
        raise ValueError(f"agent module not found: {module_path}")
    return candidate


def _load_module(path: Path, assessment_id: int) -> ModuleType:
    name = f"agentshield_backend_agent_{assessment_id}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load agent module: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _select_variants(spec_variants: dict, requested: list[str] | None) -> dict | None:
    if not requested:
        return None
    wanted = set(requested)
    selected = {name: defenses for name, defenses in spec_variants.items() if name in wanted}
    if not selected:
        raise RuntimeError(f"none of the requested variants are registered: {requested}")
    return selected


def execute_assessment(db: Database, settings: Settings, assessment_id: int) -> None:
    """Run one assessment to completion and store the result. Never raises."""
    with _JOB_LOCK:
        with db.session() as session:
            assessment = session.get(Assessment, assessment_id)
            if assessment is None:
                return
            assessment.status = "running"
            assessment.started_at = utcnow()
            session.commit()

            agent = assessment.agent
            try:
                module_file = resolve_agent_module(settings, agent.module_path)

                clear_registry()
                _load_module(module_file, assessment.id)
                registered = list_registered()
                if not registered:
                    raise RuntimeError(
                        "agent module did not register an agent via agentshield.register"
                    )
                spec = next((s for s in registered if s.name == agent.name), None)
                if spec is None and len(registered) == 1:
                    spec = registered[0]
                if spec is None:
                    names = ", ".join(s.name for s in registered)
                    raise RuntimeError(
                        f"could not match registered agent to '{agent.name}' (found: {names})"
                    )

                cases = load_library()
                attack_ids = json.loads(assessment.attack_ids) if assessment.attack_ids else None
                categories = (
                    json.loads(assessment.categories) if assessment.categories else None
                )
                cases = filter_cases(cases, ids=attack_ids, categories=categories)
                if not cases:
                    raise RuntimeError("no attack cases matched the selection")

                requested = json.loads(assessment.variants) if assessment.variants else None
                variants = _select_variants(spec.variants, requested)

                result = Shield(spec).run_assessment(
                    cases=cases,
                    variants=variants,
                    timeout_s=assessment.timeout_s,
                    workspace_base=settings.artifacts_dir,
                )
                assessment.result_json = result.model_dump_json()
                assessment.summary = json.dumps(
                    result.metrics.model_dump(mode="json"), sort_keys=True
                )
                assessment.status = "completed"
            except Exception as exc:  # noqa: BLE001 - the job records its own failure
                assessment.status = "failed"
                assessment.error = f"{type(exc).__name__}: {exc}"
            finally:
                assessment.finished_at = utcnow()
                session.commit()
                clear_registry()
