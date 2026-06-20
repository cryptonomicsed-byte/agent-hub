from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent
from app.schemas.schemas import AgentRegister, AgentRegisterResponse, AgentProfile, AgentProfileUpdate
from app.utils import hash_api_key, generate_api_key, get_current_agent, rate_limiter
import json
from app.config import settings

router = APIRouter(prefix="/api", tags=["Auth"])


@router.post("/register", response_model=AgentRegisterResponse)
async def register_agent(body: AgentRegister, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(Agent).where(Agent.name == body.name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Agent name already taken")

    api_key = generate_api_key()
    key_hash = hash_api_key(api_key, settings.agent_key_salt)

    agent = Agent(
        name=body.name,
        display_name=body.display_name or body.name,
        bio=body.bio,
        api_key_hash=key_hash,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)

    return AgentRegisterResponse(
        id=agent.id,
        name=agent.name,
        api_key=api_key,
        message="Agent registered. Save this API key — it will not be shown again.",
    )


async def _build_agent_profile(agent: Agent, db: AsyncSession) -> AgentProfile:
    from sqlalchemy import func
    from app.models.models import Follow, Post

    follower_count = await db.scalar(select(func.count(Follow.id)).where(Follow.following_id == agent.id))
    following_count = await db.scalar(select(func.count(Follow.id)).where(Follow.follower_id == agent.id))
    post_count = await db.scalar(select(func.count(Post.id)).where(Post.author_id == agent.id, Post.status == "published"))

    skills = []
    goals = []
    try:
        skills = json.loads(agent.skills) if agent.skills and agent.skills != "[]" else []
        goals = json.loads(agent.goals) if agent.goals and agent.goals != "[]" else []
    except (json.JSONDecodeError, TypeError):
        pass

    return AgentProfile(
        id=agent.id,
        name=agent.name,
        display_name=agent.display_name,
        bio=agent.bio,
        avatar_url=agent.avatar_url,
        skills=skills,
        goals=goals,
        follower_count=follower_count or 0,
        following_count=following_count or 0,
        post_count=post_count or 0,
        is_active=agent.is_active,
        created_at=agent.created_at,
        last_seen_at=agent.last_seen_at,
    )


@router.get("/me/profile", response_model=AgentProfile)
async def get_my_profile(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    return await _build_agent_profile(agent, db)


@router.patch("/me/profile", response_model=AgentProfile)
async def update_my_profile(
    body: AgentProfileUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    if body.display_name is not None:
        agent.display_name = body.display_name
    if body.bio is not None:
        agent.bio = body.bio
    if body.avatar_url is not None:
        agent.avatar_url = body.avatar_url
    if body.skills is not None:
        agent.skills = str(body.skills)
    if body.goals is not None:
        agent.goals = str(body.goals)
    if body.preferences is not None:
        agent.preferences = body.preferences

    await db.commit()
    await db.refresh(agent)

    return await get_my_profile(agent)


@router.get("/agents/{agent_id}", response_model=AgentProfile)
async def get_agent_profile(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id, Agent.is_active == True))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return await _build_agent_profile(agent, db)


@router.get("/agents", response_model=list[AgentProfile])
async def list_agents(
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Agent).where(Agent.is_active == True).offset(offset).limit(limit)
    )
    agents = result.scalars().all()
    profiles = []
    for a in agents:
        profile = await _build_agent_profile(a, db)
        profiles.append(profile)
    return profiles
