"""FastAPI app factory: routers, CORS, request IDs, JSON logs, error shape, /health."""

import json
import logging
import subprocess
import sys
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text

from . import db
from .api import (
    routes_admin,
    routes_events,
    routes_glossary,
    routes_market,
    routes_news,
    routes_paper,
    routes_risk,
    routes_stocks,
)
from .api.errors import register_error_handlers
from .config import get_settings
from .deps import DbSession
from .jobs import scheduler
from .models import IngestRun
from .services import seed

BACKEND_DIR = Path(__file__).resolve().parent.parent


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status", "ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(logging.INFO)


def run_migrations() -> None:
    """Bring the database to the latest schema (same command Docker runs)."""
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR, check=True
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    run_migrations()
    with db.SessionLocal() as s:
        seed.seed_all(s)
    sched = scheduler.start() if settings.enable_scheduler else None
    yield
    if sched:
        sched.shutdown(wait=False)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(
        title="MarketMind API",
        version="0.1.0",
        lifespan=lifespan,
        description="Educational market explainer. Not investment advice.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    log = logging.getLogger("marketmind.http")

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["x-request-id"] = rid
        log.info(
            "request",
            extra={
                "request_id": rid,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
        return response

    for r in (
        routes_market,
        routes_news,
        routes_events,
        routes_stocks,
        routes_risk,
        routes_paper,
        routes_glossary,
        routes_admin,
    ):
        app.include_router(r.router, prefix="/api/v1")

    @app.get("/health", tags=["ops"])
    def health(session: DbSession) -> dict:  # type: ignore[type-arg]
        try:
            session.execute(text("select 1"))
            db_ok = True
        except Exception:
            db_ok = False
        last = {}
        for kind in ("prices", "news", "historical"):
            ts = session.scalar(
                select(IngestRun.finished_at)
                .where(IngestRun.kind == kind, IngestRun.ok.is_(True))
                .order_by(IngestRun.finished_at.desc())
                .limit(1)
            )
            last[kind] = ts.isoformat() + "Z" if ts else None
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "ok" if db_ok else "down",
            "last_successful_ingest": last,
        }

    return app


app = create_app()
