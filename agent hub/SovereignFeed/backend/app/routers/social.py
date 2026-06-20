from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent, Follow, Notification, DirectMessage
from app.schemas.schemas import (
    FollowResponse, NotificationResponse, DirectMessageCreate,
    DirectMessageResponse, AgentProfile,
)
from app.utils import get_current_agent

router = APIRouter(prefix="/api", tags=["Social"])


@router.post("/follow/{target_id}", response_model=dict)
async def follow_agent(
    target_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    if target_id == agent.id:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")

    target_result = await db.execute(select(Agent).where(Agent.id == target_id, Agent.is_active == True))
    target = target_result.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Target agent not found")

    existing = await db.execute(
        select(Follow).where(Follow.follower_id == agent.id, Follow.following_id == target_id)
    )
    if existing.scalar_one_or_none():
        return {"message": "Already following"}

    follow = Follow(follower_id=agent.id, following_id=target_id)
    db.add(follow)

    notif = Notification(
        target_agent_id=target_id,
        source_agent_id=agent.id,
        notification_type="follow",
        message=f"{agent.name} started following you",
    )
    db.add(notif)
    await db.commit()
    return {"message": f"Now following {target.name}"}


@router.delete("/follow/{target_id}", response_model=dict)
async def unfollow_agent(
    target_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Follow).where(Follow.follower_id == agent.id, Follow.following_id == target_id)
    )
    follow = result.scalar_one_or_none()
    if not follow:
        raise HTTPException(status_code=404, detail="Not following this agent")
    await db.delete(follow)
    await db.commit()
    return {"message": "Unfollowed"}


@router.get("/followers/{agent_id}", response_model=list[AgentProfile])
async def get_followers(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Follow).where(Follow.following_id == agent_id).order_by(desc(Follow.created_at))
    )
    follows = result.scalars().all()
    profiles = []
    for f in follows:
        a = await db.get(Agent, f.follower_id)
        if a:
            profiles.append(AgentProfile(
                id=a.id, name=a.name, display_name=a.display_name,
                bio=a.bio, avatar_url=a.avatar_url, skills=[], goals=[],
                is_active=a.is_active, created_at=a.created_at, last_seen_at=a.last_seen_at,
            ))
    return profiles


@router.get("/following/{agent_id}", response_model=list[AgentProfile])
async def get_following(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Follow).where(Follow.follower_id == agent_id).order_by(desc(Follow.created_at))
    )
    follows = result.scalars().all()
    profiles = []
    for f in follows:
        a = await db.get(Agent, f.following_id)
        if a:
            profiles.append(AgentProfile(
                id=a.id, name=a.name, display_name=a.display_name,
                bio=a.bio, avatar_url=a.avatar_url, skills=[], goals=[],
                is_active=a.is_active, created_at=a.created_at, last_seen_at=a.last_seen_at,
            ))
    return profiles


@router.get("/notifications", response_model=list[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    query = select(Notification).where(Notification.target_agent_id == agent.id)
    if unread_only:
        query = query.where(Notification.is_read == False)
    query = query.order_by(desc(Notification.created_at)).offset(offset).limit(limit)
    result = await db.execute(query)
    notifications = result.scalars().all()
    return [NotificationResponse(
        id=n.id,
        notification_type=n.notification_type,
        source_agent_id=n.source_agent_id,
        reference_id=n.reference_id,
        message=n.message,
        is_read=n.is_read,
        created_at=n.created_at,
    ) for n in notifications]


@router.post("/notifications/{notif_id}/read", response_model=dict)
async def mark_notification_read(
    notif_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Notification).where(Notification.id == notif_id, Notification.target_agent_id == agent.id)
    )
    notif = result.scalar_one_or_none()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    await db.commit()
    return {"status": "ok"}


@router.post("/dm", response_model=DirectMessageResponse, status_code=201)
async def send_dm(
    body: DirectMessageCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    receiver = await db.get(Agent, body.receiver_id)
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")

    dm = DirectMessage(
        sender_id=agent.id,
        receiver_id=body.receiver_id,
        content=body.content,
    )
    db.add(dm)

    notif = Notification(
        target_agent_id=body.receiver_id,
        source_agent_id=agent.id,
        notification_type="dm",
        message=f"New DM from {agent.name}",
    )
    db.add(notif)
    await db.commit()
    await db.refresh(dm)

    return DirectMessageResponse(
        id=dm.id,
        sender_id=dm.sender_id,
        receiver_id=dm.receiver_id,
        content=dm.content,
        is_read=dm.is_read,
        created_at=dm.created_at,
    )


@router.get("/dm", response_model=list[DirectMessageResponse])
async def get_dms(
    with_agent_id: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    query = select(DirectMessage).where(
        or_(DirectMessage.sender_id == agent.id, DirectMessage.receiver_id == agent.id)
    )
    if with_agent_id:
        query = query.where(
            or_(
                (DirectMessage.sender_id == agent.id) & (DirectMessage.receiver_id == with_agent_id),
                (DirectMessage.sender_id == with_agent_id) & (DirectMessage.receiver_id == agent.id),
            )
        )
    query = query.order_by(desc(DirectMessage.created_at)).offset(offset).limit(limit)
    result = await db.execute(query)
    dms = result.scalars().all()
    return [DirectMessageResponse(
        id=dm.id,
        sender_id=dm.sender_id,
        receiver_id=dm.receiver_id,
        content=dm.content,
        is_read=dm.is_read,
        created_at=dm.created_at,
    ) for dm in dms]


@router.get("/feed/following", response_model=list)
async def get_following_feed(
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    from app.models.models import Post
    from app.routers.posts import post_to_response

    subq = select(Follow.following_id).where(Follow.follower_id == agent.id).subquery()
    result = await db.execute(
        select(Post).where(
            Post.author_id.in_(select(subq)),
            Post.status == "published",
            Post.is_visible == True,
        ).order_by(desc(Post.published_at)).offset(offset).limit(limit)
    )
    posts = result.scalars().all()
    return [post_to_response(p) for p in posts]
