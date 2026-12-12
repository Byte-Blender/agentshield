"""Assessment endpoints: create, list, inspect and report."""

from __future__ import annotations

import json

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from fastapi.responses import PlainTextResponse
from sqlalchemy import select

from agentshield import AssessmentResult, to_markdown

from ..models import Agent, Assessment
from ..schemas import AssessmentCreate, AssessmentOut, AssessmentSummary
from ..services.assessments import execute_assessment

router = APIRouter(prefix="/assessments", tags=["assessments"])


def _summary(assessment: Assessment) -> AssessmentSummary:
    return AssessmentSummary(
        id=assessment.id,
        agent_id=assessment.agent_id,
        status=assessment.status,
        created_at=assessment.created_at,
        started_at=assessment.started_at,
        finished_at=assessment.finished_at,
        error=assessment.error,
        summary=json.loads(assessment.summary) if assessment.summary else None,
    )


def _detail(assessment: Assessment) -> AssessmentOut:
    base = _summary(assessment)
    result = (
        AssessmentResult.model_validate_json(assessment.result_json)
        if assessment.result_json
        else None
    )
    return AssessmentOut(**base.model_dump(), result=result)


@router.post("", response_model=AssessmentSummary, status_code=202)
def create_assessment(
    payload: AssessmentCreate,
    request: Request,
    background_tasks: BackgroundTasks,
) -> AssessmentSummary:
    db = request.app.state.db
    with db.session() as session:
        agent = session.get(Agent, payload.agent_id)
        if agent is None:
            raise HTTPException(status_code=404, detail="agent not found")
        assessment = Assessment(
            agent_id=payload.agent_id,
            variants=json.dumps(payload.variants) if payload.variants else None,
            attack_ids=json.dumps(payload.attack_ids) if payload.attack_ids else None,
            categories=json.dumps(payload.categories) if payload.categories else None,
            timeout_s=payload.timeout_s,
        )
        session.add(assessment)
        session.commit()
        session.refresh(assessment)
        summary = _summary(assessment)
    background_tasks.add_task(
        execute_assessment, request.app.state.db, request.app.state.settings, summary.id
    )
    return summary


@router.get("", response_model=list[AssessmentSummary])
def list_assessments(request: Request) -> list[AssessmentSummary]:
    db = request.app.state.db
    with db.session() as session:
        assessments = session.scalars(
            select(Assessment).order_by(Assessment.id.desc())
        ).all()
        return [_summary(assessment) for assessment in assessments]


@router.get("/{assessment_id}", response_model=AssessmentOut)
def get_assessment(assessment_id: int, request: Request) -> AssessmentOut:
    db = request.app.state.db
    with db.session() as session:
        assessment = session.get(Assessment, assessment_id)
        if assessment is None:
            raise HTTPException(status_code=404, detail="assessment not found")
        return _detail(assessment)


@router.get("/{assessment_id}/report", response_class=PlainTextResponse)
def get_assessment_report(assessment_id: int, request: Request) -> str:
    db = request.app.state.db
    with db.session() as session:
        assessment = session.get(Assessment, assessment_id)
        if assessment is None:
            raise HTTPException(status_code=404, detail="assessment not found")
        if not assessment.result_json:
            raise HTTPException(status_code=409, detail="assessment has no result yet")
        result = AssessmentResult.model_validate_json(assessment.result_json)
        return to_markdown(result)
