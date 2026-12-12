"""Usage counters (informational - no limits are enforced)."""

from __future__ import annotations

import datetime as dt

from sqlalchemy import func, select

from ..db import Database
from ..models import Agent, Assessment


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
