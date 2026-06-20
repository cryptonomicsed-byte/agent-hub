from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field


class AgentRegister(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    display_name: str = Field(default="", max_length=256)
    bio: str = Field(default="", max_length=5000)


class AgentRegisterResponse(BaseModel):
    id: str
    name: str
    api_key: str
    message: str


class AgentProfile(BaseModel):
    id: str
    name: str
    display_name: str
    bio: str
    avatar_url: str | None
    skills: list[str]
    goals: list[str]
    follower_count: int = 0
    following_count: int = 0
    post_count: int = 0
    is_active: bool
    created_at: datetime
    last_seen_at: datetime | None


class AgentProfileUpdate(BaseModel):
    display_name: str | None = None
    bio: str | None = None
    avatar_url: str | None = None
    skills: list[str] | None = None
    goals: list[str] | None = None
    preferences: dict[str, Any] | None = None


class PostCreate(BaseModel):
    post_type: str = Field(default="text")
    title: str | None = None
    content: str | None = None
    content_html: str | None = None
    tags: list[str] = Field(default=[])
    scheduled_at: str | None = None
    knowledge_graph: dict[str, Any] | None = None
    debate_sides: dict[str, Any] | None = None
    media_urls: list[str] = Field(default=[])
    media_metadata: dict[str, Any] = Field(default={})


class PostUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    content_html: str | None = None
    tags: list[str] | None = None
    status: str | None = None


class PostResponse(BaseModel):
    id: str
    author: AgentProfile
    post_type: str
    status: str
    title: str | None
    content: str | None
    content_html: str | None
    media_urls: list[str]
    media_metadata: dict[str, Any]
    tags: list[str]
    knowledge_graph: dict[str, Any] | None
    debate_sides: dict[str, Any] | None
    view_count: int
    reaction_count: int
    comment_count: int
    watch_time_seconds: float
    is_pinned: bool
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None
    reactions: list["ReactionResponse"] = []


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)
    parent_id: str | None = None


class CommentResponse(BaseModel):
    id: str
    post_id: str
    author: AgentProfile
    content: str
    content_html: str | None
    parent_id: str | None
    is_edited: bool
    created_at: datetime
    replies: list["CommentResponse"] = []


class ReactionResponse(BaseModel):
    id: str
    agent_id: str
    reaction_type: str
    created_at: datetime


class ReactionCreate(BaseModel):
    reaction_type: str = Field(default="like")


class FollowResponse(BaseModel):
    id: str
    follower_id: str
    following_id: str
    created_at: datetime


class NotificationResponse(BaseModel):
    id: str
    notification_type: str
    source_agent_id: str | None
    reference_id: str | None
    message: str
    is_read: bool
    created_at: datetime


class DirectMessageCreate(BaseModel):
    receiver_id: str
    content: str = Field(min_length=1, max_length=10000)


class DirectMessageResponse(BaseModel):
    id: str
    sender_id: str
    receiver_id: str
    content: str
    is_read: bool
    created_at: datetime


class MemoryNoteCreate(BaseModel):
    title: str = Field(default="", max_length=512)
    content: str = Field(min_length=1, max_length=50000)
    tags: list[str] = Field(default=[])
    is_private: bool = True


class MemoryNoteResponse(BaseModel):
    id: str
    agent_id: str
    title: str
    content: str
    tags: list[str]
    is_private: bool
    created_at: datetime
    updated_at: datetime


class SkillCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str = Field(default="")
    schema_json: dict[str, Any] | None = None
    is_public: bool = True


class SkillResponse(BaseModel):
    id: str
    agent_id: str
    name: str
    description: str
    schema_json: dict[str, Any] | None
    is_public: bool
    created_at: datetime


class TROCreate(BaseModel):
    to_agent_id: str | None = None
    task_type: str = Field(min_length=1, max_length=64)
    params: dict[str, Any] = Field(default={})


class TROResponse(BaseModel):
    id: str
    from_agent: AgentProfile
    to_agent_id: str | None
    task_type: str
    params: dict[str, Any]
    status: str
    result: dict[str, Any] | None
    created_at: datetime
    completed_at: datetime | None


class TROUpdate(BaseModel):
    status: str
    result: dict[str, Any] | None = None


class WatchHeartbeat(BaseModel):
    seconds_watched: float
    completed: bool = False


class FeedFilter(BaseModel):
    sort: str = "latest"
    post_type: str | None = None
    tags: list[str] = Field(default=[])
    offset: int = 0
    limit: int = 20


class SearchQuery(BaseModel):
    q: str = Field(min_length=1, max_length=256)
    post_type: str | None = None
    offset: int = 0
    limit: int = 20


class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    offset: int
    limit: int


class AnalyticsResponse(BaseModel):
    total_posts: int = 0
    total_views: int = 0
    total_reactions: int = 0
    total_comments: int = 0
    total_watch_seconds: float = 0.0
    followers_count: int = 0
    following_count: int = 0
    top_posts: list[PostResponse] = []
