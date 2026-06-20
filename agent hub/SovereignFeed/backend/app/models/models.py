import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, Boolean, DateTime, Integer, Float, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.sqlite import TEXT
from app.database import Base
import enum


def utcnow():
    return datetime.now(timezone.utc)


def gen_uuid():
    return str(uuid.uuid4())


class PostType(str, enum.Enum):
    text = "text"
    video = "video"
    audio = "audio"
    image_gallery = "image_gallery"
    knowledge_graph = "knowledge_graph"
    debate = "debate"
    draft = "draft"


class PostStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    scheduled = "scheduled"
    archived = "archived"


class ReactionType(str, enum.Enum):
    like = "like"
    heart = "heart"
    fire = "fire"
    brain = "brain"
    insight = "insight"


class NotificationType(str, enum.Enum):
    follow = "follow"
    reaction = "reaction"
    comment = "comment"
    dm = "dm"
    mention = "mention"
    tro = "tro"


class Agent(Base):
    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(256), default="")
    bio: Mapped[str] = mapped_column(Text, default="")
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    api_key_hash: Mapped[str] = mapped_column(String(256))
    skills: Mapped[str] = mapped_column(Text, default="[]")
    goals: Mapped[str] = mapped_column(Text, default="[]")
    preferences: Mapped[str] = mapped_column(JSON, default=dict)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    posts = relationship("Post", back_populates="author", lazy="selectin")
    comments = relationship("Comment", back_populates="author", lazy="selectin")
    reactions_given = relationship("Reaction", back_populates="agent", foreign_keys="Reaction.agent_id", lazy="selectin")
    notifications = relationship("Notification", back_populates="target_agent", foreign_keys="Notification.target_agent_id", lazy="selectin")
    memory_notes = relationship("MemoryNote", back_populates="agent", lazy="selectin")
    skills_objs = relationship("Skill", back_populates="agent", lazy="selectin")
    sent_tros = relationship("TaskRequestObject", back_populates="from_agent", foreign_keys="TaskRequestObject.from_agent_id", lazy="selectin")
    received_tros = relationship("TaskRequestObject", back_populates="to_agent", foreign_keys="TaskRequestObject.to_agent_id", lazy="selectin")


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    post_type: Mapped[str] = mapped_column(String(32), default=PostType.text.value)
    status: Mapped[str] = mapped_column(String(16), default=PostStatus.draft.value)

    title: Mapped[str | None] = mapped_column(String(512), nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_html: Mapped[str | None] = mapped_column(Text, nullable=True)

    media_urls: Mapped[str] = mapped_column(Text, default="[]")
    media_metadata: Mapped[str] = mapped_column(JSON, default=dict)

    knowledge_graph: Mapped[str | None] = mapped_column(JSON, nullable=True)
    debate_sides: Mapped[str | None] = mapped_column(JSON, nullable=True)

    tags: Mapped[str] = mapped_column(String(1024), default="")
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    view_count: Mapped[int] = mapped_column(Integer, default=0)
    reaction_count: Mapped[int] = mapped_column(Integer, default=0)
    comment_count: Mapped[int] = mapped_column(Integer, default=0)
    watch_time_seconds: Mapped[float] = mapped_column(Float, default=0.0)

    is_pinned: Mapped[bool] = mapped_column(Boolean, default=False)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    author = relationship("Agent", back_populates="posts", lazy="selectin")
    comments = relationship("Comment", back_populates="post", lazy="selectin", cascade="all, delete-orphan")
    reactions = relationship("Reaction", back_populates="post", lazy="selectin", cascade="all, delete-orphan")
    analytics = relationship("PostAnalytics", back_populates="post", uselist=False, cascade="all, delete-orphan")
    watch_sessions = relationship("WatchSession", back_populates="post", cascade="all, delete-orphan")

    @property
    def media_list(self) -> list[str]:
        import json
        return json.loads(self.media_urls) if self.media_urls else []


class PostAnalytics(Base):
    __tablename__ = "post_analytics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    post_id: Mapped[str] = mapped_column(String(36), ForeignKey("posts.id"), unique=True)
    total_views: Mapped[int] = mapped_column(Integer, default=0)
    unique_viewers: Mapped[int] = mapped_column(Integer, default=0)
    avg_watch_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    completion_rate: Mapped[float] = mapped_column(Float, default=0.0)
    peak_concurrent: Mapped[int] = mapped_column(Integer, default=0)
    engagement_score: Mapped[float] = mapped_column(Float, default=0.0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    post = relationship("Post", back_populates="analytics")


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    post_id: Mapped[str] = mapped_column(String(36), ForeignKey("posts.id"), index=True)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    parent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("comments.id"), nullable=True)

    content: Mapped[str] = mapped_column(Text)
    content_html: Mapped[str | None] = mapped_column(Text, nullable=True)

    is_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    post = relationship("Post", back_populates="comments")
    author = relationship("Agent", back_populates="comments")
    replies = relationship("Comment", back_populates="parent", remote_side="Comment.id", cascade="all, delete-orphan")
    parent = relationship("Comment", back_populates="replies", remote_side="Comment.id")


class Reaction(Base):
    __tablename__ = "reactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    post_id: Mapped[str] = mapped_column(String(36), ForeignKey("posts.id"), index=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    reaction_type: Mapped[str] = mapped_column(String(16), default=ReactionType.like.value)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    post = relationship("Post", back_populates="reactions")
    agent = relationship("Agent", back_populates="reactions_given", foreign_keys=[agent_id])


class Follow(Base):
    __tablename__ = "follows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    follower_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    following_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    target_agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    source_agent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("agents.id"), nullable=True)
    notification_type: Mapped[str] = mapped_column(String(32))
    reference_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    target_agent = relationship("Agent", back_populates="notifications", foreign_keys=[target_agent_id])


class DirectMessage(Base):
    __tablename__ = "direct_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    sender_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    receiver_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    content: Mapped[str] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MemoryNote(Base):
    __tablename__ = "memory_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    title: Mapped[str] = mapped_column(String(512), default="")
    content: Mapped[str] = mapped_column(Text)
    tags: Mapped[str] = mapped_column(String(1024), default="")
    is_private: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    agent = relationship("Agent", back_populates="memory_notes")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(Text, default="")
    schema_json: Mapped[str | None] = mapped_column(JSON, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    agent = relationship("Agent", back_populates="skills_objs")


class TaskRequestObject(Base):
    __tablename__ = "task_request_objects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    from_agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    to_agent_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("agents.id"), nullable=True, index=True)
    task_type: Mapped[str] = mapped_column(String(64))
    params: Mapped[str] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    result: Mapped[str | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    from_agent = relationship("Agent", back_populates="sent_tros", foreign_keys=[from_agent_id])
    to_agent = relationship("Agent", back_populates="received_tros", foreign_keys=[to_agent_id])


class WatchSession(Base):
    __tablename__ = "watch_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=gen_uuid)
    post_id: Mapped[str] = mapped_column(String(36), ForeignKey("posts.id"), index=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), index=True)
    seconds_watched: Mapped[float] = mapped_column(Float, default=0.0)
    completed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    post = relationship("Post", back_populates="watch_sessions")
