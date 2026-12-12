"""Registration, login and account endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from ..auth import (
    AuthUser,
    generate_api_key,
    hash_api_key,
    hash_password,
    require_user,
    validate_email,
    verify_password,
)
from ..models import User
from ..plans import get_plan
from ..schemas import ApiKeyResponse, RegisterRequest, UsageOut
from ..services.usage import agents_used, assessments_used_this_month

router = APIRouter(prefix="/auth", tags=["auth"])


def _issue_key(session, user: User) -> str:
    api_key = generate_api_key()
    user.api_key_hash = hash_api_key(api_key)
    user.api_key_prefix = api_key[:12]
    return api_key


@router.post("/register", response_model=ApiKeyResponse, status_code=201)
def register(payload: RegisterRequest, request: Request) -> ApiKeyResponse:
    db = request.app.state.db
    try:
        email = validate_email(payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    with db.session() as session:
        if session.scalar(select(User).where(User.email == email)) is not None:
            raise HTTPException(status_code=409, detail="email already registered")
        user = User(
            email=email,
            password_hash=hash_password(payload.password),
            api_key_hash="",
            api_key_prefix="",
            plan="free",
        )
        api_key = _issue_key(session, user)
        session.add(user)
        session.commit()
        session.refresh(user)
        return ApiKeyResponse(
            user_id=user.id, email=user.email, plan=user.plan, api_key=api_key
        )


@router.post("/login", response_model=ApiKeyResponse)
def login(payload: RegisterRequest, request: Request) -> ApiKeyResponse:
    db = request.app.state.db
    email = payload.email.strip().lower()
    with db.session() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=401, detail="invalid email or password")
        api_key = _issue_key(session, user)  # rotates the previous key
        session.commit()
        return ApiKeyResponse(
            user_id=user.id, email=user.email, plan=user.plan, api_key=api_key
        )


@router.get("/me", response_model=UsageOut)
def me(
    request: Request, user: AuthUser = Depends(require_user)
) -> UsageOut:
    db = request.app.state.db
    plan = get_plan(user.plan)
    return UsageOut(
        plan=plan,
        agents=agents_used(db, user.id),
        assessments_this_month=assessments_used_this_month(db, user.id),
    )
