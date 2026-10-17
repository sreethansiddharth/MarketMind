from fastapi import APIRouter
from sqlalchemy import func, select

from ..deps import DbSession
from ..models import Article, Event, EventArticle, HistoricalStudy
from ..models.core import utcnow
from ..schemas.common import DISCLAIMER, iso
from ..services import impact_map
from ..services.historical import HORIZONS, LIMITS_SENTENCE, METHOD_VERSION, load_yaml
from ..services.tagging import TAG_LABELS
from .errors import ApiError

router = APIRouter(prefix="/events", tags=["events"])


def _study_dict(s: HistoricalStudy, labels: dict[str, str]) -> dict:
    too_few = s.median_return is None
    return {
        "target": s.instrument_or_sector,
        "horizon_days": s.horizon_days,
        "n_episodes": s.n_episodes,
        "too_few": too_few,
        "median_return_pct": None if s.median_return is None else s.median_return * 100,
        "pct_positive": s.pct_positive,
        "min_return_pct": None if s.min_return is None else s.min_return * 100,
        "max_return_pct": None if s.max_return is None else s.max_return * 100,
        "episodes": [
            {**e, "return_pct": e["return"] * 100, "label": labels.get(e["event_date"])}
            for e in s.episodes
        ],
        "message": ("Too few past episodes to say anything useful. " + LIMITS_SENTENCE)
        if too_few
        else f"Based on {s.n_episodes} past episodes. {LIMITS_SENTENCE}",
        "computed_at": iso(s.computed_at),
        "method_version": s.method_version,
    }


def history_payload(session, event_type: str, horizon: int | None) -> dict:
    episodes = load_yaml("episodes.yaml")
    spec = episodes.get(event_type)
    q = select(HistoricalStudy).where(HistoricalStudy.event_type == event_type)
    if horizon is not None:
        q = q.where(HistoricalStudy.horizon_days == horizon)
    rows = session.scalars(
        q.order_by(HistoricalStudy.instrument_or_sector, HistoricalStudy.horizon_days)
    ).all()
    labels = {str(e["date"]): e.get("label") for e in (spec or {}).get("episodes", [])}
    targets = impact_map.target_symbol_map()
    studies = [
        {**_study_dict(r, labels), "label": targets.get(r.instrument_or_sector, {}).get("label")}
        for r in rows
    ]
    return {
        "as_of": iso(max((r.computed_at for r in rows), default=None) or utcnow()),
        "event_type": event_type,
        "horizon_days": horizon,
        "description": (spec or {}).get("description"),
        "note": (spec or {}).get("note"),
        "method": (
            "Return from the close of the first trading day AFTER the event date to the "
            f"close N trading days later (method {METHOD_VERSION}). See docs/methodology.md."
        ),
        "limits": LIMITS_SENTENCE,
        "status": "ok" if studies else "not_computed",
        "studies": studies,
    }


@router.get("")
def list_events(
    session: DbSession, status: str | None = None, type: str | None = None, limit: int = 50
):
    q = select(Event)
    if status:
        q = q.where(Event.status == status)
    if type:
        q = q.where(Event.type == type)
    events = session.scalars(q.order_by(Event.ended_at.desc()).limit(max(1, min(limit, 100)))).all()
    items = []
    for e in events:
        n, pubs = session.execute(
            select(func.count(Article.id), func.count(func.distinct(Article.publisher)))
            .join(EventArticle, EventArticle.article_id == Article.id)
            .where(EventArticle.event_id == e.id)
        ).one()
        items.append(
            {
                "id": e.id,
                "type": e.type,
                "type_label": TAG_LABELS.get(e.type, e.type),
                "title": e.title,
                "status": e.status,
                "started_at": iso(e.started_at),
                "ended_at": iso(e.ended_at),
                "article_count": n,
                "publisher_count": pubs,
            }
        )
    return {"as_of": iso(utcnow()), "items": items}


@router.get("/history")
def history(session: DbSession, type: str, horizon: int | None = None):
    if horizon is not None and horizon not in HORIZONS:
        raise ApiError(
            422, "invalid_horizon", f"Horizon must be one of {list(HORIZONS)} trading days."
        )
    return history_payload(session, type, horizon)


def _event(session, event_id: int) -> Event:
    e = session.get(Event, event_id)
    if e is None:
        raise ApiError(404, "not_found", "Event not found.")
    return e


@router.get("/{event_id}")
def get_event(session: DbSession, event_id: int):
    e = _event(session, event_id)
    arts = session.scalars(
        select(Article)
        .join(EventArticle, EventArticle.article_id == Article.id)
        .where(EventArticle.event_id == e.id)
        .order_by(Article.published_at)
    ).all()
    impact = impact_map.impact_for(session, e.type)
    return {
        "as_of": iso(utcnow()),
        "id": e.id,
        "type": e.type,
        "type_label": TAG_LABELS.get(e.type, e.type),
        "title": e.title,
        "summary": e.summary,
        "status": e.status,
        "started_at": iso(e.started_at),
        "ended_at": iso(e.ended_at),
        "timeline": [
            {
                "article_id": a.id,
                "title": a.title,
                "publisher": a.publisher,
                "url": a.url,
                "published_at": iso(a.published_at),
            }
            for a in arts
        ],
        "impact": [edge.__dict__ for edge in impact],
        "priced_in_caveat": impact_map.PRICED_IN_CAVEAT,
        "history": history_payload(session, e.type, None),
        "disclaimer": DISCLAIMER,
    }


@router.get("/{event_id}/impact")
def get_impact(session: DbSession, event_id: int):
    e = _event(session, event_id)
    edges = impact_map.impact_for(session, e.type)
    return {
        "as_of": iso(utcnow()),
        "event_id": e.id,
        "event_type": e.type,
        "edges": [edge.__dict__ for edge in edges],
        "priced_in_caveat": impact_map.PRICED_IN_CAVEAT,
        "note": None if edges else "No curated impact rules exist for this event type yet.",
        "disclaimer": DISCLAIMER,
    }
