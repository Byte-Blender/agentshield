"""Agent registration endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select

from ..auth import AuthUser, optional_user
from ..models import Agent
from ..schemas import AgentCreate, AgentOut
from ..services.assessments import resolve_agent_module
from ..services.usage import enforce_agent_quota

router = APIRouter(prefix="/agents", tags=["agents"])


@router.post("", response_model=AgentOut, status_code=201)
def create_agent(
    payload: AgentCreate,
    request: Request,
    user: AuthUser | None = Depends(optional_user),
) -> AgentOut:
    settings = request.app.state.settings
    db = request.app.state.db
    try:
        resolve_agent_module(settings, payload.module_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    enforce_agent_quota(db, user)

    with db.session() as session:
        existing = session.scalar(select(Agent).where(Agent.name == payload.name))
        if existing is not None:
            raise HTTPException(
                status_code=409, detail=f"agent '{payload.name}' already exists"
            )
        agent = Agent(
            name=payload.name,
            description=payload.description,
            module_path=payload.module_path,
            user_id=user.id if user else None,
        )
        session.add(agent)
        session.commit()
        session.refresh(agent)
        return AgentOut.model_validate(agent)


@router.get("", response_model=list[AgentOut])
def list_agents(
    request: Request, user: AuthUser | None = Depends(optional_user)
) -> list[AgentOut]:
    db = request.app.state.db
    with db.session() as session:
        query = select(Agent).order_by(Agent.id)
        if user is not None:
            query = query.where(Agent.user_id == user.id)
        agents = session.scalars(query).all()
        return [AgentOut.model_validate(agent) for agent in agents]


@router.get("/available", response_model=list[str])
def list_available_modules(request: Request) -> list[str]:
    """Python files inside the agents directory that can be connected."""
    settings = request.app.state.settings
    root = settings.agents_dir.resolve()
    if not root.is_dir():
        return []
    return sorted(
        path.relative_to(root).as_posix()
        for path in root.rglob("*.py")
        if not path.name.startswith("_") and "__pycache__" not in path.parts
    )


@router.get("/{agent_id}", response_model=AgentOut)
def get_agent(
    agent_id: int,
    request: Request,
    user: AuthUser | None = Depends(optional_user),
) -> AgentOut:
    db = request.app.state.db
    with db.session() as session:
        agent = session.get(Agent, agent_id)
        if agent is None or (user is not None and agent.user_id != user.id):
            raise HTTPException(status_code=404, detail="agent not found")
        return AgentOut.model_validate(agent)
