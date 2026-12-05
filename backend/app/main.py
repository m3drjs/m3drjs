"""NEXUS AI — FastAPI application entrypoint."""
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.ai.base import ProviderError
from app.ai.registry import describe as describe_ai
from app.config import settings
from app.core.logging import configure_logging, get_logger
from app.db.session import init_db
from app.routers import auth, conversations, dashboard, documents, knowledge, learning, productivity, system

configure_logging(settings.LOG_LEVEL)
logger = get_logger("nexus")


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Dev/test convenience: create tables automatically. In production the
    # schema is managed by Alembic migrations (``alembic upgrade head``).
    init_db()
    ai = describe_ai()
    logger.info(
        "NEXUS AI started (env=%s, llm=%s/%s, embeddings=%s)",
        settings.ENVIRONMENT, ai["llm"]["provider"], ai["llm"]["model"], ai["embeddings"]["identity"],
    )
    for part in ("llm", "embeddings"):
        if not ai[part]["ok"]:
            logger.warning("AI %s misconfigured: %s", part, ai[part]["error"])
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=__version__,
    description="NEXUS AI — your AI-powered personal workspace API.",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    """Attach a request id, log timing, and add security headers."""
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    logger.info(
        "%s %s -> %s (%.1fms) rid=%s",
        request.method, request.url.path, response.status_code, elapsed, request_id,
    )
    return response


@app.exception_handler(ProviderError)
async def provider_error(request: Request, exc: ProviderError):
    """AI provider failures (bad key, quota, network) -> 502 with a safe message."""
    logger.warning("AI provider error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=502, content={"detail": f"AI provider error: {exc}"})


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):  # pragma: no cover
    logger.exception("Unhandled error on %s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


for r in (auth, conversations, documents, knowledge, productivity, learning, dashboard, system):
    app.include_router(r.router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["system"])
@app.get(f"{settings.API_V1_PREFIX}/health", tags=["system"], include_in_schema=False)
def health():
    return {
        "status": "ok",
        "version": __version__,
        "environment": settings.ENVIRONMENT,
        "ai_provider": settings.AI_PROVIDER,
    }
