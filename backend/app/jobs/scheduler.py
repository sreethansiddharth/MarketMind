"""Periodic jobs (APScheduler, in-process). Each job opens its own DB session and never
raises: failures are recorded in IngestRun and logged."""

import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select

from .. import db
from ..config import get_settings
from ..models import IngestRun
from ..models.core import utcnow
from ..services import historical, market_data, news_ingest, seed, sentiment

log = logging.getLogger("marketmind.jobs")


def job_prices() -> None:
    with db.SessionLocal() as s:
        try:
            market_data.refresh_prices(s)
            market_data.refresh_fundamentals(s)
        except Exception:
            log.exception("price job failed")


def job_news() -> None:
    settings = get_settings()
    with db.SessionLocal() as s:
        try:
            aliases = seed.seed_all(s)
            news_ingest.run_news_ingest(s, settings, aliases)
            sentiment.score_pending(s, settings.finbert_model)
        except Exception:
            log.exception("news job failed")


def job_historical() -> None:
    with db.SessionLocal() as s:
        run = IngestRun(kind="historical", started_at=utcnow())
        s.add(run)
        s.commit()
        try:
            n = historical.rebuild_studies(s)
            run.ok, run.message = n > 0, f"{n} study rows written" if n else "no price data yet"
        except Exception as exc:
            log.exception("historical rebuild failed")
            s.rollback()
            run.ok, run.message = False, f"failed: {exc}"
        run.finished_at = utcnow()
        s.add(run)
        s.commit()


def start() -> BackgroundScheduler:
    settings = get_settings()
    sched = BackgroundScheduler(timezone="UTC")
    soon = datetime.now() + timedelta(seconds=5)
    sched.add_job(
        job_prices,
        "interval",
        minutes=settings.price_poll_minutes,
        next_run_time=soon,
        id="prices",
        max_instances=1,
        coalesce=True,
    )
    sched.add_job(
        job_news,
        "interval",
        minutes=settings.news_poll_minutes,
        next_run_time=soon + timedelta(seconds=30),
        id="news",
        max_instances=1,
        coalesce=True,
    )
    # Studies depend on stored prices; recompute daily and shortly after the first price load.
    sched.add_job(
        job_historical,
        "interval",
        hours=24,
        next_run_time=soon + timedelta(minutes=5),
        id="historical",
        max_instances=1,
        coalesce=True,
    )
    sched.start()
    return sched


def last_ok(kind: str) -> datetime | None:
    with db.SessionLocal() as s:
        return s.scalar(
            select(IngestRun.finished_at)
            .where(IngestRun.kind == kind, IngestRun.ok.is_(True))
            .order_by(IngestRun.finished_at.desc())
            .limit(1)
        )
