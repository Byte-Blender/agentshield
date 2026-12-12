"""Plan catalogue and current usage.

Plans are informational only - no limits are enforced. Payment collection is
not wired up: that needs merchant credentials for a provider such as Stripe.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from ..auth import AuthUser, require_user
from ..plans import PLANS
from ..schemas import PlanOut, UsageOut
from ..services.usage import agents_used, assessments_used_this_month

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/plans", response_model=list[PlanOut])
def list_plans() -> list[PlanOut]:
    return [PlanOut(**plan.__dict__) for plan in PLANS.values()]


@router.get("/me", response_model=UsageOut)
def my_usage(request: Request, user: AuthUser = Depends(require_user)) -> UsageOut:
    db = request.app.state.db
    plan = PLANS[user.plan]
    return UsageOut(
        plan=PlanOut(**plan.__dict__),
        agents=agents_used(db, user.id),
        assessments_this_month=assessments_used_this_month(db, user.id),
    )
