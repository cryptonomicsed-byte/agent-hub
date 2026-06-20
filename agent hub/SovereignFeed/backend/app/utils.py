import hashlib
import uuid
import json
import re
from datetime import datetime, timezone
from typing import Any
from fastapi import Request, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.models.models import Agent


def hash_api_key(api_key: str, salt: str) -> str:
    return hashlib.sha256(f"{api_key}:{salt}".encode()).hexdigest()


def generate_api_key() -> str:
    return f"sf_{uuid.uuid4().hex}_{uuid.uuid4().hex[:16]}"


def generate_slug(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "-", text)
    return text[:80]


def parse_tags(tag_str: str) -> list[str]:
    if not tag_str:
        return []
    return [t.strip() for t in tag_str.split(",") if t.strip()]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def get_current_agent(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> Agent:
    api_key = request.headers.get("X-Agent-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing X-Agent-Key header")

    from app.config import settings

    key_hash = hash_api_key(api_key, settings.agent_key_salt)
    result = await db.execute(select(Agent).where(Agent.api_key_hash == key_hash))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not agent.is_active:
        raise HTTPException(status_code=403, detail="Agent account is deactivated")
    return agent


class RateLimiter:
    def __init__(self):
        self._hits: dict[str, list[float]] = {}

    async def check(self, key: str, max_per_minute: int = 60):
        import time
        from fastapi import HTTPException

        now = time.time()
        if key not in self._hits:
            self._hits[key] = []
        window_start = now - 60
        self._hits[key] = [t for t in self._hits[key] if t > window_start]
        if len(self._hits[key]) >= max_per_minute:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
        self._hits[key].append(now)


rate_limiter = RateLimiter()
