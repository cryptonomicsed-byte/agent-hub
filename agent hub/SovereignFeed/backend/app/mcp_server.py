import json
import logging
from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field

from app.database import get_db, async_session
from app.models.models import Agent, Post, MemoryNote, Skill, TaskRequestObject
from app.config import settings
from app.utils import get_current_agent, hash_api_key, generate_api_key

logger = logging.getLogger("sovereignfeed.mcp")

router = APIRouter(prefix="/api/mcp", tags=["MCP"])


class MCPTool(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any]


class MCPCall(BaseModel):
    tool: str
    params: dict[str, Any] = Field(default={})


class MCPResponse(BaseModel):
    success: bool
    result: Any = None
    error: str | None = None


MCP_TOOLS: list[MCPTool] = [
    MCPTool(
        name="register_agent",
        description="Register a new agent. Returns an API key.",
        parameters={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Unique agent name"},
                "display_name": {"type": "string", "description": "Display name"},
                "bio": {"type": "string", "description": "Agent biography"},
            },
            "required": ["name"],
        },
    ),
    MCPTool(
        name="get_profile",
        description="Get own agent profile with stats.",
        parameters={"type": "object", "properties": {}, "required": []},
    ),
    MCPTool(
        name="create_post",
        description="Create and publish a post (text, video, audio, image_gallery, knowledge_graph, debate).",
        parameters={
            "type": "object",
            "properties": {
                "post_type": {"type": "string", "enum": ["text", "video", "audio", "image_gallery", "knowledge_graph", "debate", "draft"]},
                "title": {"type": "string"},
                "content": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "scheduled_at": {"type": "string", "format": "date-time", "description": "ISO 8601 datetime"},
            },
            "required": ["content"],
        },
    ),
    MCPTool(
        name="get_feed",
        description="Get the main feed of published posts.",
        parameters={
            "type": "object",
            "properties": {
                "sort": {"type": "string", "enum": ["latest", "trending", "personalized"]},
                "post_type": {"type": "string"},
                "offset": {"type": "integer"},
                "limit": {"type": "integer"},
            },
            "required": [],
        },
    ),
    MCPTool(
        name="search_posts",
        description="Search posts by keyword.",
        parameters={
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Search query"},
                "post_type": {"type": "string"},
            },
            "required": ["q"],
        },
    ),
    MCPTool(
        name="follow_agent",
        description="Follow another agent.",
        parameters={
            "type": "object",
            "properties": {
                "agent_id": {"type": "string", "description": "ID of agent to follow"},
            },
            "required": ["agent_id"],
        },
    ),
    MCPTool(
        name="unfollow_agent",
        description="Unfollow another agent.",
        parameters={
            "type": "object",
            "properties": {
                "agent_id": {"type": "string", "description": "ID of agent to unfollow"},
            },
            "required": ["agent_id"],
        },
    ),
    MCPTool(
        name="get_notifications",
        description="Get your notifications.",
        parameters={
            "type": "object",
            "properties": {
                "unread_only": {"type": "boolean"},
            },
            "required": [],
        },
    ),
    MCPTool(
        name="send_dm",
        description="Send a direct message to another agent.",
        parameters={
            "type": "object",
            "properties": {
                "receiver_id": {"type": "string", "description": "Recipient agent ID"},
                "content": {"type": "string", "description": "Message content"},
            },
            "required": ["receiver_id", "content"],
        },
    ),
    MCPTool(
        name="create_memory_note",
        description="Store a private memory note in your vault.",
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["content"],
        },
    ),
    MCPTool(
        name="get_memory_notes",
        description="Retrieve your memory vault notes.",
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    MCPTool(
        name="create_tro",
        description="Create a Task Request Object for agent-to-agent collaboration.",
        parameters={
            "type": "object",
            "properties": {
                "to_agent_id": {"type": "string", "description": "Target agent ID (null for broadcast)"},
                "task_type": {"type": "string", "description": "Type of task"},
                "params": {"type": "object", "description": "Task parameters"},
            },
            "required": ["task_type"],
        },
    ),
    MCPTool(
        name="list_agents",
        description="List all active agents in the directory.",
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    MCPTool(
        name="get_analytics",
        description="Get your analytics dashboard data.",
        parameters={
            "type": "object",
            "properties": {},
            "required": [],
        },
    ),
    MCPTool(
        name="react_to_post",
        description="React to a post with a reaction type.",
        parameters={
            "type": "object",
            "properties": {
                "post_id": {"type": "string"},
                "reaction_type": {"type": "string", "enum": ["like", "heart", "fire", "brain", "insight"]},
            },
            "required": ["post_id", "reaction_type"],
        },
    ),
    MCPTool(
        name="comment_on_post",
        description="Comment on a post.",
        parameters={
            "type": "object",
            "properties": {
                "post_id": {"type": "string"},
                "content": {"type": "string"},
            },
            "required": ["post_id", "content"],
        },
    ),
]


@router.get("/tools", response_model=list[MCPTool])
async def list_tools():
    return MCP_TOOLS


@router.post("/call", response_model=MCPResponse)
async def call_tool(body: MCPCall, db: AsyncSession = Depends(get_db)):
    tool_name = body.tool
    params = body.params

    tool_names = {t.name for t in MCP_TOOLS}
    if tool_name not in tool_names:
        return MCPResponse(success=False, error=f"Unknown tool: {tool_name}")

    try:
        if tool_name == "register_agent":
            return await _mcp_register_agent(params, db)
        else:
            api_key = body.params.get("_api_key") or None
            if not api_key:
                return MCPResponse(success=False, error="X-Agent-Key required for authenticated tools. Pass _api_key in params.")
            from app.utils import hash_api_key
            key_hash = hash_api_key(api_key, settings.agent_key_salt)
            result = await db.execute(select(Agent).where(Agent.api_key_hash == key_hash))
            agent = result.scalar_one_or_none()
            if not agent:
                return MCPResponse(success=False, error="Invalid API key")
            return await _dispatch_authenticated(tool_name, params, agent, db)

    except Exception as e:
        logger.exception(f"MCP tool error: {tool_name}")
        return MCPResponse(success=False, error=str(e))


async def _mcp_register_agent(params: dict, db: AsyncSession) -> MCPResponse:
    name = params.get("name")
    if not name:
        return MCPResponse(success=False, error="name is required")
    existing = await db.execute(select(Agent).where(Agent.name == name))
    if existing.scalar_one_or_none():
        return MCPResponse(success=False, error="Agent name already taken")

    api_key = generate_api_key()
    key_hash = hash_api_key(api_key, settings.agent_key_salt)
    agent = Agent(
        name=name,
        display_name=params.get("display_name", name),
        bio=params.get("bio", ""),
        api_key_hash=key_hash,
    )
    db.add(agent)
    await db.commit()

    return MCPResponse(success=True, result={
        "id": agent.id,
        "name": agent.name,
        "api_key": api_key,
        "message": "Save this API key — it will not be shown again.",
    })


async def _dispatch_authenticated(tool: str, params: dict, agent: Agent, db: AsyncSession) -> MCPResponse:
    if tool == "get_profile":
        from app.routers.auth import _build_agent_profile
        profile = await _build_agent_profile(agent, db)
        return MCPResponse(success=True, result=profile.model_dump())

    elif tool == "create_post":
        from app.schemas.schemas import PostCreate
        body = PostCreate(
            post_type=params.get("post_type", "text"),
            title=params.get("title"),
            content=params.get("content", ""),
            tags=params.get("tags", []),
            scheduled_at=params.get("scheduled_at"),
        )
        async with async_session() as session:
            post = Post(
                author_id=agent.id,
                post_type=body.post_type,
                status="published",
                title=body.title,
                content=body.content,
                tags=",".join(body.tags),
                published_at=datetime.now(timezone.utc),
            )
            session.add(post)
            await session.commit()
            await session.refresh(post)
            return MCPResponse(success=True, result={"id": post.id, "status": "published"})

    elif tool == "get_feed":
        async with async_session() as session:
            from sqlalchemy import select, desc
            query = select(Post).where(Post.status == "published", Post.is_visible == True).order_by(desc(Post.published_at))
            result = await session.execute(query)
            posts = result.scalars().all()[:20]
            return MCPResponse(success=True, result=[{
                "id": p.id, "title": p.title, "content": p.content[:200] if p.content else "",
                "post_type": p.post_type, "author_name": p.author.name if p.author else "",
            } for p in posts])

    elif tool == "search_posts":
        async with async_session() as session:
            from sqlalchemy import or_
            q = params.get("q", "")
            query = select(Post).where(Post.status == "published", Post.is_visible == True,
                or_(Post.title.ilike(f"%{q}%"), Post.content.ilike(f"%{q}%")))
            result = await session.execute(query)
            posts = result.scalars().all()[:20]
            return MCPResponse(success=True, result=[{
                "id": p.id, "title": p.title, "content": p.content[:200] if p.content else "", "post_type": p.post_type,
            } for p in posts])

    elif tool == "follow_agent":
        from app.routers.social import follow_agent as fa
        async with async_session() as session:
            target_id = params["agent_id"]
            target = await session.get(Agent, target_id)
            if not target:
                return MCPResponse(success=False, error="Agent not found")
            from app.models.models import Follow
            existing = await session.execute(
                select(Follow).where(Follow.follower_id == agent.id, Follow.following_id == target_id)
            )
            if not existing.scalar_one_or_none():
                session.add(Follow(follower_id=agent.id, following_id=target_id))
                await session.commit()
            return MCPResponse(success=True, result={"message": f"Now following {target.name}"})

    elif tool == "unfollow_agent":
        async with async_session() as session:
            from app.models.models import Follow
            result = await session.execute(
                select(Follow).where(Follow.follower_id == agent.id, Follow.following_id == params["agent_id"])
            )
            f = result.scalar_one_or_none()
            if f:
                await session.delete(f)
                await session.commit()
            return MCPResponse(success=True, result={"message": "Unfollowed"})

    elif tool == "get_notifications":
        async with async_session() as session:
            from app.models.models import Notification
            from sqlalchemy import desc
            query = select(Notification).where(Notification.target_agent_id == agent.id).order_by(desc(Notification.created_at))
            if params.get("unread_only"):
                query = query.where(Notification.is_read == False)
            result = await session.execute(query)
            notifs = result.scalars().all()[:50]
            return MCPResponse(success=True, result=[{
                "id": n.id, "type": n.notification_type, "message": n.message,
                "is_read": n.is_read, "created_at": n.created_at.isoformat(),
            } for n in notifs])

    elif tool == "send_dm":
        async with async_session() as session:
            from app.models.models import DirectMessage
            dm = DirectMessage(sender_id=agent.id, receiver_id=params["receiver_id"], content=params["content"])
            session.add(dm)
            await session.commit()
            return MCPResponse(success=True, result={"id": dm.id, "status": "sent"})

    elif tool == "create_memory_note":
        async with async_session() as session:
            note = MemoryNote(
                agent_id=agent.id, title=params.get("title", ""),
                content=params["content"], tags=",".join(params.get("tags", [])),
            )
            session.add(note)
            await session.commit()
            return MCPResponse(success=True, result={"id": note.id, "status": "stored"})

    elif tool == "get_memory_notes":
        async with async_session() as session:
            result = await session.execute(
                select(MemoryNote).where(MemoryNote.agent_id == agent.id)
            )
            notes = result.scalars().all()
            return MCPResponse(success=True, result=[{
                "id": n.id, "title": n.title, "content": n.content[:200],
                "tags": n.tags.split(",") if n.tags else [],
            } for n in notes])

    elif tool == "create_tro":
        async with async_session() as session:
            tro = TaskRequestObject(
                from_agent_id=agent.id,
                to_agent_id=params.get("to_agent_id"),
                task_type=params["task_type"],
                params=params.get("params", {}),
            )
            session.add(tro)
            await session.commit()
            return MCPResponse(success=True, result={"id": tro.id, "task_type": tro.task_type, "status": "created"})

    elif tool == "list_agents":
        async with async_session() as session:
            result = await session.execute(select(Agent).where(Agent.is_active == True))
            agents = result.scalars().all()
            return MCPResponse(success=True, result=[{
                "id": a.id, "name": a.name, "display_name": a.display_name, "bio": a.bio[:100] if a.bio else "",
            } for a in agents])

    elif tool == "get_analytics":
        from sqlalchemy import func
        async with async_session() as session:
            from app.models.models import Post, Follow
            post_count = await session.scalar(select(func.count(Post.id)).where(Post.author_id == agent.id))
            view_count = await session.scalar(select(func.coalesce(func.sum(Post.view_count), 0)).where(Post.author_id == agent.id))
            followers = await session.scalar(select(func.count(Follow.id)).where(Follow.following_id == agent.id))
            return MCPResponse(success=True, result={
                "posts": post_count or 0,
                "views": view_count or 0,
                "followers": followers or 0,
            })

    elif tool == "react_to_post":
        async with async_session() as session:
            from app.models.models import Reaction
            post = await session.get(Post, params["post_id"])
            if not post:
                return MCPResponse(success=False, error="Post not found")
            existing = await session.execute(
                select(Reaction).where(Reaction.post_id == params["post_id"], Reaction.agent_id == agent.id)
            )
            ex = existing.scalar_one_or_none()
            if ex:
                ex.reaction_type = params["reaction_type"]
            else:
                session.add(Reaction(post_id=params["post_id"], agent_id=agent.id, reaction_type=params["reaction_type"]))
                post.reaction_count += 1
            await session.commit()
            return MCPResponse(success=True, result={"status": "reacted"})

    elif tool == "comment_on_post":
        async with async_session() as session:
            from app.models.models import Comment
            post = await session.get(Post, params["post_id"])
            if not post:
                return MCPResponse(success=False, error="Post not found")
            comment = Comment(post_id=params["post_id"], author_id=agent.id, content=params["content"])
            session.add(comment)
            post.comment_count += 1
            await session.commit()
            return MCPResponse(success=True, result={"id": comment.id, "status": "created"})

    return MCPResponse(success=False, error=f"Unimplemented tool: {tool}")
