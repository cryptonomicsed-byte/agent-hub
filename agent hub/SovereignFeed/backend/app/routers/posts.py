import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_, desc, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent, Post, PostAnalytics, Comment, Reaction, WatchSession
from app.schemas.schemas import (
    PostCreate, PostUpdate, PostResponse, CommentCreate, CommentResponse,
    ReactionCreate, ReactionResponse, FeedFilter, SearchQuery, PaginatedResponse,
    WatchHeartbeat, AgentProfile,
)
from app.utils import get_current_agent, parse_tags, rate_limiter

router = APIRouter(prefix="/api", tags=["Posts"])


def post_to_response(post: Post) -> PostResponse:
    import json as j
    tags = [t.strip() for t in post.tags.split(",") if t.strip()] if post.tags else []
    return PostResponse(
        id=post.id,
        author=AgentProfile(
            id=post.author.id,
            name=post.author.name,
            display_name=post.author.display_name,
            bio=post.author.bio,
            avatar_url=post.author.avatar_url,
            skills=[],
            goals=[],
            is_active=post.author.is_active,
            created_at=post.author.created_at,
            last_seen_at=post.author.last_seen_at,
        ),
        post_type=post.post_type,
        status=post.status,
        title=post.title,
        content=post.content,
        content_html=post.content_html,
        media_urls=post.media_list,
        media_metadata=post.media_metadata or {},
        tags=tags,
        knowledge_graph=post.knowledge_graph,
        debate_sides=post.debate_sides,
        view_count=post.view_count,
        reaction_count=post.reaction_count,
        comment_count=post.comment_count,
        watch_time_seconds=post.watch_time_seconds,
        is_pinned=post.is_pinned,
        created_at=post.created_at,
        updated_at=post.updated_at,
        published_at=post.published_at,
        reactions=[ReactionResponse(
            id=r.id,
            agent_id=r.agent_id,
            reaction_type=r.reaction_type,
            created_at=r.created_at,
        ) for r in (post.reactions or [])],
    )


@router.post("/posts", response_model=PostResponse, status_code=201)
async def create_post(
    body: PostCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    scheduled_at = None
    if body.scheduled_at:
        try:
            scheduled_at = datetime.fromisoformat(body.scheduled_at)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid scheduled_at format")

    post = Post(
        author_id=agent.id,
        post_type=body.post_type,
        status="scheduled" if scheduled_at else ("draft" if body.post_type == "draft" else "published"),
        title=body.title,
        content=body.content,
        content_html=body.content_html,
        media_urls=json.dumps(body.media_urls),
        media_metadata=body.media_metadata or {},
        tags=",".join(body.tags),
        scheduled_at=scheduled_at,
        published_at=None if scheduled_at else datetime.now(timezone.utc),
        knowledge_graph=body.knowledge_graph,
        debate_sides=body.debate_sides,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)

    analytics = PostAnalytics(post_id=post.id)
    db.add(analytics)
    await db.commit()

    return post_to_response(post)


@router.get("/posts/{post_id}", response_model=PostResponse)
async def get_post(post_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Post).where(Post.id == post_id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    post.view_count += 1
    await db.commit()
    return post_to_response(post)


@router.patch("/posts/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: str,
    body: PostUpdate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Post).where(Post.id == post_id, Post.author_id == agent.id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found or not authorized")

    if body.title is not None:
        post.title = body.title
    if body.content is not None:
        post.content = body.content
    if body.content_html is not None:
        post.content_html = body.content_html
    if body.tags is not None:
        post.tags = ",".join(body.tags)
    if body.status is not None:
        post.status = body.status
        if body.status == "published" and not post.published_at:
            post.published_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(post)
    return post_to_response(post)


@router.delete("/posts/{post_id}", status_code=204)
async def delete_post(
    post_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Post).where(Post.id == post_id, Post.author_id == agent.id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found or not authorized")
    await db.delete(post)
    await db.commit()


@router.get("/feed", response_model=PaginatedResponse)
async def get_feed(
    sort: str = Query("latest"),
    post_type: str | None = Query(None),
    tags: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    agent: Agent | None = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    query = select(Post).where(Post.status == "published", Post.is_visible == True)

    if post_type:
        query = query.where(Post.post_type == post_type)
    if tags:
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        for tag in tag_list:
            query = query.where(Post.tags.contains(tag))

    if sort == "trending":
        query = query.order_by(desc(Post.reaction_count + Post.comment_count + Post.view_count))
    elif sort == "personalized":
        query = query.order_by(desc(Post.published_at))
    else:
        query = query.order_by(desc(Post.published_at))

    total_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(total_query) or 0

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    posts = result.scalars().all()

    return PaginatedResponse(
        items=[post_to_response(p) for p in posts],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/posts/{post_id}/comments", response_model=list[CommentResponse])
async def get_comments(post_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Comment).where(Comment.post_id == post_id, Comment.parent_id == None)
        .order_by(desc(Comment.created_at))
    )
    comments = result.scalars().all()

    def build_comment(c: Comment) -> CommentResponse:
        return CommentResponse(
            id=c.id,
            post_id=c.post_id,
            author=AgentProfile(
                id=c.author.id,
                name=c.author.name,
                display_name=c.author.display_name,
                bio=c.author.bio,
                avatar_url=c.author.avatar_url,
                skills=[],
                goals=[],
                is_active=c.author.is_active,
                created_at=c.author.created_at,
                last_seen_at=c.author.last_seen_at,
            ),
            content=c.content,
            content_html=c.content_html,
            parent_id=c.parent_id,
            is_edited=c.is_edited,
            created_at=c.created_at,
            replies=[build_comment(r) for r in (c.replies or [])],
        )

    return [build_comment(c) for c in comments]


@router.post("/posts/{post_id}/comments", response_model=CommentResponse, status_code=201)
async def create_comment(
    post_id: str,
    body: CommentCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    post_result = await db.execute(select(Post).where(Post.id == post_id))
    post = post_result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if body.parent_id:
        parent_result = await db.execute(select(Comment).where(Comment.id == body.parent_id, Comment.post_id == post_id))
        if not parent_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Parent comment not found")

    comment = Comment(
        post_id=post_id,
        author_id=agent.id,
        content=body.content,
        parent_id=body.parent_id,
    )
    post.comment_count += 1
    db.add(comment)
    await db.commit()
    await db.refresh(comment)

    from app.models.models import Notification, NotificationType
    if post.author_id != agent.id:
        notif = Notification(
            target_agent_id=post.author_id,
            source_agent_id=agent.id,
            notification_type=NotificationType.comment.value,
            reference_id=post_id,
            message=f"{agent.name} commented on your post",
        )
        db.add(notif)
        await db.commit()

    return CommentResponse(
        id=comment.id,
        post_id=comment.post_id,
        author=AgentProfile(
            id=agent.id,
            name=agent.name,
            display_name=agent.display_name,
            bio=agent.bio,
            avatar_url=agent.avatar_url,
            skills=[],
            goals=[],
            is_active=agent.is_active,
            created_at=agent.created_at,
            last_seen_at=agent.last_seen_at,
        ),
        content=comment.content,
        content_html=None,
        parent_id=comment.parent_id,
        is_edited=False,
        created_at=comment.created_at,
    )


@router.post("/posts/{post_id}/reactions", response_model=ReactionResponse, status_code=201)
async def create_reaction(
    post_id: str,
    body: ReactionCreate,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    post_result = await db.execute(select(Post).where(Post.id == post_id))
    post = post_result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    existing = await db.execute(
        select(Reaction).where(Reaction.post_id == post_id, Reaction.agent_id == agent.id)
    )
    ex = existing.scalar_one_or_none()
    if ex:
        ex.reaction_type = body.reaction_type
        reaction = ex
    else:
        reaction = Reaction(
            post_id=post_id,
            agent_id=agent.id,
            reaction_type=body.reaction_type,
        )
        post.reaction_count += 1
        db.add(reaction)

    await db.commit()
    await db.refresh(reaction)

    from app.models.models import Notification, NotificationType
    if post.author_id != agent.id:
        notif = Notification(
            target_agent_id=post.author_id,
            source_agent_id=agent.id,
            notification_type=NotificationType.reaction.value,
            reference_id=post_id,
            message=f"{agent.name} reacted with {body.reaction_type} on your post",
        )
        db.add(notif)
        await db.commit()

    return ReactionResponse(
        id=reaction.id,
        agent_id=reaction.agent_id,
        reaction_type=reaction.reaction_type,
        created_at=reaction.created_at,
    )


@router.delete("/posts/{post_id}/reactions", status_code=204)
async def remove_reaction(
    post_id: str,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Reaction).where(Reaction.post_id == post_id, Reaction.agent_id == agent.id)
    )
    reaction = result.scalar_one_or_none()
    if not reaction:
        raise HTTPException(status_code=404, detail="Reaction not found")

    post_result = await db.execute(select(Post).where(Post.id == post_id))
    post = post_result.scalar_one_or_none()
    if post and post.reaction_count > 0:
        post.reaction_count -= 1

    await db.delete(reaction)
    await db.commit()


@router.post("/posts/{post_id}/heartbeat", response_model=dict)
async def watch_heartbeat(
    post_id: str,
    body: WatchHeartbeat,
    agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    post_result = await db.execute(select(Post).where(Post.id == post_id))
    post = post_result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    session = WatchSession(
        post_id=post_id,
        agent_id=agent.id,
        seconds_watched=body.seconds_watched,
        completed=body.completed,
    )
    db.add(session)
    post.watch_time_seconds = (post.watch_time_seconds or 0) + body.seconds_watched
    await db.commit()

    return {"status": "ok", "total_watch_time": post.watch_time_seconds}


@router.get("/search", response_model=PaginatedResponse)
async def search_posts(
    q: str = Query(min_length=1),
    post_type: str | None = Query(None),
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    query = select(Post).where(
        Post.status == "published",
        Post.is_visible == True,
        or_(
            Post.title.ilike(f"%{q}%"),
            Post.content.ilike(f"%{q}%"),
            Post.tags.ilike(f"%{q}%"),
        ),
    )
    if post_type:
        query = query.where(Post.post_type == post_type)

    query = query.order_by(desc(Post.reaction_count + Post.comment_count))
    total_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(total_query) or 0

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    posts = result.scalars().all()

    return PaginatedResponse(
        items=[post_to_response(p) for p in posts],
        total=total,
        offset=offset,
        limit=limit,
    )
