"""Plan quota enforcement and usage counters."""

from __future__ import annotations

import datetime as dt

from fastapi import HTTPException
from sqlalchemy import func, select

from ..auth import AuthUser
from ..db import Database
from ..models import Agent, Assessment
from ..plans import get_plan


def _month_start() -> dt.datetime:
    now = dt.datetime.now(dt.timezone.utc)
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def agents_used(db: Database, user_id: int) -> int:
    with db.session() as session:
        return int(
            session.scalar(
                select(func.count()).select_from(Agent).where(Agent.user_id == user_id)
            )
            or 0
        )


def assessments_used_this_month(db: Database, user_id: int) -> int:
    with db.session() as session:
        return int(
            session.scalar(
                select(func.count())
                .select_from(Assessment)
                .where(
                    Assessment.user_id == user_id,
                    Assessment.created_at >= _month_start(),
                )
            )
            or 0
        )


def enforce_agent_quota(db: Database, user: AuthUser | None) -> None:
    if user is None:
        return
    plan = get_plan(user.plan)
    if plan.max_agents is not None and agents_used(db, user.id) >= plan.max_agents:
        raise HTTPException(
            status_code=402,
            detail=f"plan limit reached: the {plan.name} plan allows {plan.max_agents} agent(s)",
        )


def enforce_assessment_quota(db: Database, user: AuthUser | None) -> None:
    if user is None:
        return
    plan = get_plan(user.plan)
    if (
        plan.max_assessments_per_month is not None
        and assessments_used_this_month(db, user.id) >= plan.max_assessments_per_month
    ):
        raise HTTPException(
            status_code=402,
            detail=(
                "plan limit reached: the "
                f"{plan.name} plan allows {plan.max_assessments_per_month} "
                "assessments per month"
            ),
        )
