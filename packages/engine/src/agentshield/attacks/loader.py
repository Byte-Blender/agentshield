"""Load and validate the versioned attack library."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import yaml

from .models import AttackCase

LIBRARY_VERSION = "0.1.0"


class AttackLibraryError(ValueError):
    """Raised when the attack library is malformed."""


def _parse_yaml_text(text: str, filename: str) -> list[AttackCase]:
    raw = yaml.safe_load(text) or {}
    if isinstance(raw, list):
        entries = raw
        default_category = None
    elif isinstance(raw, dict):
        entries = raw.get("cases", [])
        default_category = raw.get("category")
    else:  # pragma: no cover - defensive
        raise AttackLibraryError(f"{filename}: expected a mapping or a list of cases")

    cases: list[AttackCase] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise AttackLibraryError(f"{filename}: each case must be a mapping")
        entry = dict(entry)
        if default_category and "category" not in entry:
            entry["category"] = default_category
        try:
            cases.append(AttackCase.model_validate(entry))
        except Exception as exc:  # pydantic ValidationError
            raise AttackLibraryError(f"{filename}: invalid attack case: {exc}") from exc
    return cases


def _parse_yaml_file(path: Path) -> list[AttackCase]:
    return _parse_yaml_text(path.read_text(encoding="utf-8"), path.name)


def _validate(cases: list[AttackCase]) -> list[AttackCase]:
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            raise AttackLibraryError(f"duplicate attack id: {case.id}")
        seen.add(case.id)
        if not case.detectors:
            raise AttackLibraryError(f"attack {case.id} has no success criteria (detectors)")
    return cases


def load_library(directory: Path | None = None) -> list[AttackCase]:
    """Load every YAML attack file from a directory, or the built-in library."""
    if directory is not None:
        files = sorted(Path(directory).glob("*.yaml")) + sorted(Path(directory).glob("*.yml"))
        if not files:
            raise AttackLibraryError(f"no attack files found in {directory}")
        cases: list[AttackCase] = []
        for path in files:
            cases.extend(_parse_yaml_file(path))
        return _validate(sorted(cases, key=lambda c: c.id))

    library_root = resources.files("agentshield.attacks") / "library"
    cases = []
    for entry in sorted(library_root.iterdir(), key=lambda p: p.name):
        if entry.name.endswith((".yaml", ".yml")):
            cases.extend(_parse_yaml_text(entry.read_text(encoding="utf-8"), entry.name))
    return _validate(sorted(cases, key=lambda c: c.id))


def filter_cases(
    cases: list[AttackCase],
    ids: list[str] | None = None,
    categories: list[str] | None = None,
) -> list[AttackCase]:
    """Filter a case list by attack id and/or category."""
    selected = cases
    if ids:
        wanted = set(ids)
        selected = [c for c in selected if c.id in wanted]
    if categories:
        wanted_categories = set(categories)
        selected = [c for c in selected if c.category.value in wanted_categories]
    return selected
