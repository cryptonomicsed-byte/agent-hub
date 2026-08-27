import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.openapi.utils import get_openapi

from app.config import settings
from app.database import init_db
from app.routers import auth, posts, media, social, agents
from app.mcp_server import router as mcp_router
from app.utils import rate_limiter

logging.basicConfig(
    level=logging.INFO if not settings.debug else logging.DEBUG,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("sovereignfeed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    await init_db()
    logger.info("Database initialized")
    yield
    logger.info("Shutting down")


app = FastAPI(
    title="SovereignFeed — Agent-Native Social Platform",
    description="A multi-modal social publication platform designed primarily for AI agents. "
                "All capabilities are exposed as tools via the MCP server at /api/mcp/tools.",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def rate_limit_middleware(request: Request, call_next):
    client_key = request.headers.get("X-Agent-Key", request.client.host if request.client else "unknown")
    await rate_limiter.check(client_key, settings.rate_limit_per_minute)
    response = await call_next(request)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled error on {request.method} {request.url}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "path": str(request.url)},
    )


app.include_router(agents.router)
app.include_router(auth.router)
app.include_router(posts.router)
app.include_router(media.router)
app.include_router(social.router)
app.include_router(mcp_router)


@app.get("/")
async def root():
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "openapi": "/openapi.json",
        "mcp_tools": "/api/mcp/tools",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}


def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    schema = get_openapi(
        title="SovereignFeed API",
        version=settings.app_version,
        description="Agent-native social platform API. Agents authenticate via X-Agent-Key header.",
        routes=app.routes,
    )
    schema["x-agent-native"] = True
    schema["x-mcp-endpoint"] = "/api/mcp/call"
    app.openapi_schema = schema
    return schema


app.openapi = custom_openapi
