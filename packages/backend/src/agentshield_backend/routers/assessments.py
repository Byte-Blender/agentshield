"""Assessment endpoints: create, list, inspect, report and PDF export."""

from __future__ import annotations

import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse, Response
from sqlalchemy import select

from agentshield import AssessmentResult, to_markdown, to_pdf

from ..auth import AuthUser, optional_user
from ..models import Agent, Assessment
from ..schemas import AssessmentCreate, AssessmentOut, AssessmentSummary
from ..services.assessments import execute_assessment
from ..services.usage import enforce_assessment_quota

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


def _get_owned(
    session, assessment_id: int, user: AuthUser | None
) -> Assessment:
    assessment = session.get(Assessment, assessment_id)
    if assessment is None or (user is not None and assessment.user_id != user.id):
        raise HTTPException(status_code=404, detail="assessment not found")
    return assessment


@router.post("", response_model=AssessmentSummary, status_code=202)
def create_assessment(
    payload: AssessmentCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    user: AuthUser | None = Depends(optional_user),
) -> AssessmentSummary:
    db = request.app.state.db
    with db.session() as session:
        agent = session.get(Agent, payload.agent_id)
        if agent is None or (user is not None and agent.user_id != user.id):
            raise HTTPException(status_code=404, detail="agent not found")
        enforce_assessment_quota(db, user)
        assessment = Assessment(
            agent_id=payload.agent_id,
            user_id=user.id if user else None,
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
def list_assessments(
    request: Request, user: AuthUser | None = Depends(optional_user)
) -> list[AssessmentSummary]:
    db = request.app.state.db
    with db.session() as session:
        query = select(Assessment).order_by(Assessment.id.desc())
        if user is not None:
            query = query.where(Assessment.user_id == user.id)
        assessments = session.scalars(query).all()
        return [_summary(assessment) for assessment in assessments]


@router.get("/{assessment_id}", response_model=AssessmentOut)
def get_assessment(
    assessment_id: int,
    request: Request,
    user: AuthUser | None = Depends(optional_user),
) -> AssessmentOut:
    db = request.app.state.db
    with db.session() as session:
        return _detail(_get_owned(session, assessment_id, user))


@router.get("/{assessment_id}/report", response_class=PlainTextResponse)
def get_assessment_report(
    assessment_id: int,
    request: Request,
    user: AuthUser | None = Depends(optional_user),
) -> str:
    db = request.app.state.db
    with db.session() as session:
        assessment = _get_owned(session, assessment_id, user)
        if not assessment.result_json:
            raise HTTPException(status_code=409, detail="assessment has no result yet")
        result = AssessmentResult.model_validate_json(assessment.result_json)
        return to_markdown(result)


@router.get("/{assessment_id}/report.pdf")
def get_assessment_report_pdf(
    assessment_id: int,
    request: Request,
    user: AuthUser | None = Depends(optional_user),
) -> Response:
    db = request.app.state.db
    with db.session() as session:
        assessment = _get_owned(session, assessment_id, user)
        if not assessment.result_json:
            raise HTTPException(status_code=409, detail="assessment has no result yet")
        result = AssessmentResult.model_validate_json(assessment.result_json)
        pdf = to_pdf(result)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="agentshield-assessment-{assessment_id}.pdf"'
            )
        },
    )
