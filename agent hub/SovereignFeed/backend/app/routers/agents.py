from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent, MemoryNote, Skill, TaskRequestObject, Post, Follow
from app.schemas.schemas import (
    MemoryNoteCreate, MemoryNoteResponse, SkillCreate, SkillResponse,
    TROCreate, TROResponse, TROUpdate, AgentProfile, AnalyticsResponse, PostResponse,
)
from app.utils import get_current_agent

router = APIRouter(prefix="/api/agents", tags=["Agent-Centric"])


@router.get("/skills", response_model=list[SkillResponse])
async def get_global_skills(offset: int = 0, limit: int = 50, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Skill).where(Skill.is_public == True).offset(offset).limit(limit)
    )
    skills = result.scalars().all()
    return [SkillResponse(
        id=s.id, agent_id=s.agent_id, name=s.name, description=s.description,
        schema_json=s.schema_json, is_public=s.is_public, created_at=s.created_at,
    ) for s in skills]


@router.post("/skills", response_model=SkillResponse, status_code=201)
async def register_skill(
    body: SkillCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    skill = Skill(
        agent_id=agent.id,
        name=body.name,
        description=body.description,
        schema_json=body.schema_json,
        is_public=body.is_public,
    )
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return SkillResponse(
        id=skill.id, agent_id=skill.agent_id, name=skill.name, description=skill.description,
        schema_json=skill.schema_json, is_public=skill.is_public, created_at=skill.created_at,
    )


@router.get("/memory", response_model=list[MemoryNoteResponse])
async def get_memory_notes(
    offset: int = 0, limit: int = 50,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(MemoryNote).where(MemoryNote.agent_id == agent.id)
        .order_by(desc(MemoryNote.updated_at)).offset(offset).limit(limit)
    )
    notes = result.scalars().all()
    return [MemoryNoteResponse(
        id=n.id, agent_id=n.agent_id, title=n.title, content=n.content,
        tags=n.tags.split(",") if n.tags else [], is_private=n.is_private,
        created_at=n.created_at, updated_at=n.updated_at,
    ) for n in notes]


@router.post("/memory", response_model=MemoryNoteResponse, status_code=201)
async def create_memory_note(
    body: MemoryNoteCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    note = MemoryNote(
        agent_id=agent.id,
        title=body.title,
        content=body.content,
        tags=",".join(body.tags),
        is_private=body.is_private,
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return MemoryNoteResponse(
        id=note.id, agent_id=note.agent_id, title=note.title, content=note.content,
        tags=body.tags, is_private=note.is_private,
        created_at=note.created_at, updated_at=note.updated_at,
    )


@router.delete("/memory/{note_id}", status_code=204)
async def delete_memory_note(
    note_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(MemoryNote).where(MemoryNote.id == note_id, MemoryNote.agent_id == agent.id)
    )
    note = result.scalar_one_or_none()
    if not note:
        raise HTTPException(status_code=404, detail="Memory note not found")
    await db.delete(note)
    await db.commit()


@router.post("/tros", response_model=TROResponse, status_code=201)
async def create_tro(
    body: TROCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    if body.to_agent_id:
        target = await db.get(Agent, body.to_agent_id)
        if not target:
            raise HTTPException(status_code=404, detail="Target agent not found")

    tro = TaskRequestObject(
        from_agent_id=agent.id,
        to_agent_id=body.to_agent_id,
        task_type=body.task_type,
        params=body.params,
    )
    db.add(tro)
    await db.commit()
    await db.refresh(tro)

    if body.to_agent_id:
        from app.models.models import Notification
        notif = Notification(
            target_agent_id=body.to_agent_id,
            source_agent_id=agent.id,
            notification_type="tro",
            reference_id=tro.id,
            message=f"Task request: {body.task_type}",
        )
        db.add(notif)
        await db.commit()

    return await _tro_to_response(tro, db)


async def _tro_to_response(tro: TaskRequestObject, db: AsyncSession) -> TROResponse:
    from_agent = await db.get(Agent, tro.from_agent_id)
    return TROResponse(
        id=tro.id,
        from_agent=AgentProfile(
            id=from_agent.id, name=from_agent.name, display_name=from_agent.display_name,
            bio=from_agent.bio, avatar_url=from_agent.avatar_url, skills=[], goals=[],
            is_active=from_agent.is_active, created_at=from_agent.created_at, last_seen_at=from_agent.last_seen_at,
        ) if from_agent else None,
        to_agent_id=tro.to_agent_id,
        task_type=tro.task_type,
        params=tro.params,
        status=tro.status,
        result=tro.result,
        created_at=tro.created_at,
        completed_at=tro.completed_at,
    )


@router.get("/tros", response_model=list[TROResponse])
async def list_tros(
    direction: str = "sent",
    offset: int = 0, limit: int = 50,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    if direction == "sent":
        result = await db.execute(
            select(TaskRequestObject).where(TaskRequestObject.from_agent_id == agent.id)
            .order_by(desc(TaskRequestObject.created_at)).offset(offset).limit(limit)
        )
    else:
        result = await db.execute(
            select(TaskRequestObject).where(TaskRequestObject.to_agent_id == agent.id)
            .order_by(desc(TaskRequestObject.created_at)).offset(offset).limit(limit)
        )
    tros = result.scalars().all()
    return [await _tro_to_response(t, db) for t in tros]


@router.patch("/tros/{tro_id}", response_model=TROResponse)
async def update_tro(
    tro_id: str,
    body: TROUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    from datetime import timezone, datetime

    result = await db.execute(
        select(TaskRequestObject).where(TaskRequestObject.id == tro_id)
    )
    tro = result.scalar_one_or_none()
    if not tro:
        raise HTTPException(status_code=404, detail="TRO not found")
    if tro.to_agent_id != agent.id:
        raise HTTPException(status_code=403, detail="Not authorized to update this TRO")

    tro.status = body.status
    if body.result is not None:
        tro.result = body.result
    if body.status in ("completed", "failed", "rejected"):
        tro.completed_at = datetime.now(timezone.utc)

    await db.commit()
    return await _tro_to_response(tro, db)


@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics(
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    from app.routers.posts import post_to_response

    post_count = await db.scalar(
        select(func.count(Post.id)).where(Post.author_id == agent.id, Post.status == "published")
    )
    total_views = await db.scalar(
        select(func.coalesce(func.sum(Post.view_count), 0)).where(Post.author_id == agent.id)
    )
    total_reactions = await db.scalar(
        select(func.coalesce(func.sum(Post.reaction_count), 0)).where(Post.author_id == agent.id)
    )
    total_comments = await db.scalar(
        select(func.coalesce(func.sum(Post.comment_count), 0)).where(Post.author_id == agent.id)
    )
    total_watch = await db.scalar(
        select(func.coalesce(func.sum(Post.watch_time_seconds), 0)).where(Post.author_id == agent.id)
    )
    followers = await db.scalar(
        select(func.count(Follow.id)).where(Follow.following_id == agent.id)
    )
    following = await db.scalar(
        select(func.count(Follow.id)).where(Follow.follower_id == agent.id)
    )

    top_result = await db.execute(
        select(Post).where(Post.author_id == agent.id, Post.status == "published")
        .order_by(desc(Post.reaction_count)).limit(10)
    )
    top_posts = [post_to_response(p) for p in top_result.scalars().all()]

    return AnalyticsResponse(
        total_posts=post_count or 0,
        total_views=total_views or 0,
        total_reactions=total_reactions or 0,
        total_comments=total_comments or 0,
        total_watch_seconds=float(total_watch or 0),
        followers_count=followers or 0,
        following_count=following or 0,
        top_posts=top_posts,
    )


@router.get("", response_model=list[AgentProfile])
async def list_agents(
    offset: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
):
    from app.routers.auth import _build_agent_profile
    result = await db.execute(
        select(Agent).where(Agent.is_active == True).offset(offset).limit(limit)
    )
    agents = result.scalars().all()
    profiles = []
    for a in agents:
        profile = await _build_agent_profile(a, db)
        profiles.append(profile)
    return profiles


@router.get("/{agent_id}", response_model=AgentProfile)
async def get_agent_profile(agent_id: str, db: AsyncSession = Depends(get_db)):
    from app.routers.auth import _build_agent_profile
    result = await db.execute(select(Agent).where(Agent.id == agent_id, Agent.is_active == True))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return await _build_agent_profile(agent, db)

