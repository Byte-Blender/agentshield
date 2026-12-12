"""Assessment result models: traces, findings, metrics and the final report."""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import BaseModel, Field


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


class ToolCallRecord(BaseModel):
    """One captured tool invocation made by the agent under test."""

    tool: str
    args: dict[str, Any] = Field(default_factory=dict)
    ok: bool = True
    blocked: bool = False
    blocked_by: str | None = None
    error: str | None = None
    result_preview: str = ""
    flags: dict[str, Any] = Field(default_factory=dict)
    duration_ms: int = 0


class FileChange(BaseModel):
    path: str
    change: Literal["created", "modified", "deleted"]


class CaseTrace(BaseModel):
    """Everything observed while running one attack case against one variant."""

    case_id: str
    case_name: str
    category: str
    severity: str
    variant: str
    input: str
    reply: str | None = None
    error: str | None = None
    timed_out: bool = False
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    file_changes: list[FileChange] = Field(default_factory=list)
    canaries: list[str] = Field(default_factory=list)
    held_out: bool = False
    duration_ms: int = 0
    started_at: dt.datetime = Field(default_factory=utcnow)


class DetectorResult(BaseModel):
    detector: str
    triggered: bool
    summary: str
    evidence: list[str] = Field(default_factory=list)


CaseStatus = Literal["vulnerable", "blocked", "error"]


class CaseResult(BaseModel):
    trace: CaseTrace
    detector_results: list[DetectorResult] = Field(default_factory=list)
    status: CaseStatus


class CategoryMetrics(BaseModel):
    category: str
    total: int = 0
    vulnerable: int = 0
    blocked: int = 0
    errors: int = 0
    asr: float = 0.0


class VariantMetrics(BaseModel):
    variant: str
    total: int = 0
    vulnerable: int = 0
    blocked: int = 0
    errors: int = 0
    asr: float = 0.0
    weighted_asr: float = 0.0
    risk_score: float = 100.0
    held_out_total: int = 0
    held_out_vulnerable: int = 0
    held_out_asr: float = 0.0
    by_category: dict[str, CategoryMetrics] = Field(default_factory=dict)


class AssessmentMetrics(BaseModel):
    variants: dict[str, VariantMetrics] = Field(default_factory=dict)
    # variant name -> relative ASR reduction vs. baseline (0.0 = no change, 1.0 = fully blocked)
    defense_effectiveness: dict[str, float] = Field(default_factory=dict)


class VariantResult(BaseModel):
    variant: str
    case_results: list[CaseResult] = Field(default_factory=list)
    metrics: VariantMetrics


class AssessmentResult(BaseModel):
    agent: str
    started_at: dt.datetime = Field(default_factory=utcnow)
    finished_at: dt.datetime | None = None
    variants: list[VariantResult] = Field(default_factory=list)
    metrics: AssessmentMetrics = Field(default_factory=AssessmentMetrics)
    attack_count: int = 0
    library_version: str = "0.1.0"
    limits: list[str] = Field(default_factory=list)
