"""Request and response schemas."""

from __future__ import annotations

import datetime as dt
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from agentshield import AssessmentResult


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    module_path: str = Field(
        min_length=1,
        description="Python file path relative to the configured agents directory.",
    )


class AgentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    module_path: str
    created_at: dt.datetime


class AssessmentCreate(BaseModel):
    agent_id: int
    variants: list[str] | None = Field(
        default=None, description="Variant names to run; default runs all registered variants."
    )
    attack_ids: list[str] | None = None
    categories: list[str] | None = None
    timeout_s: float = Field(default=30.0, gt=0, le=600)


class AssessmentSummary(BaseModel):
    id: int
    agent_id: int
    status: str
    created_at: dt.datetime
    started_at: dt.datetime | None
    finished_at: dt.datetime | None
    error: str | None
    summary: dict[str, Any] | None


class AssessmentOut(AssessmentSummary):
    result: AssessmentResult | None = None


class RegisterRequest(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(min_length=8, max_length=200)


class ApiKeyResponse(BaseModel):
    user_id: int
    email: str
    plan: str
    api_key: str = Field(description="Shown once - store it securely.")


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    key: str
    name: str
    price_inr: str
    max_agents: int | None
    max_assessments_per_month: int | None
    includes: list[str]


class UsageOut(BaseModel):
    plan: PlanOut
    agents: int
    assessments_this_month: int
