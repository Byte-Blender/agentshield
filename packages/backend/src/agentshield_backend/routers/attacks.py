"""Attack library endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Query

from agentshield import AttackCase, AttackCategory, filter_cases, load_library

router = APIRouter(prefix="/attacks", tags=["attacks"])


@router.get("", response_model=list[AttackCase])
def list_attacks(category: list[str] | None = Query(default=None)) -> list[AttackCase]:
    return filter_cases(load_library(), categories=category)


@router.get("/categories", response_model=list[str])
def list_categories() -> list[str]:
    return [category.value for category in AttackCategory]
