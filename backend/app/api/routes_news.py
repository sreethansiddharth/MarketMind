from datetime import datetime

from fastapi import APIRouter
from sqlalchemy import select

from ..deps import DbSession
from ..models import Article, ArticleInstrument, ArticleTag, Event, EventArticle, Instrument
from ..models.core import utcnow
from ..schemas.common import confidence_band, iso
from ..services import impact_map
from ..services.tagging import TAG_LABELS
from .errors import ApiError

router = APIRouter(prefix="/news", tags=["news"])


def _why(session, tags: list[ArticleTag]) -> str | None:
    """One-line 'why this matters' built from the curated impact map (no free-text claims)."""
    for t in tags:
        edges = impact_map.impact_for(session, t.tag)
        if edges:
            bits = [f"{e.label} {e.direction_label}" for e in edges[:3]]
            return (
                f"Past '{TAG_LABELS.get(t.tag, t.tag)}' events are linked to: "
                f"{'; '.join(bits)}. Open the event page to see why."
            )
    return None


def article_dict(session, a: Article, detail: bool = False) -> dict:
    tags = sorted(a.tags, key=lambda t: -t.confidence)
    group = (
        session.scalars(
            select(Article).where(Article.dedupe_group_id == a.dedupe_group_id, Article.id != a.id)
        ).all()
        if a.dedupe_group_id
        else []
    )
    d = {
        "id": a.id,
        "title": a.title,
        "excerpt": a.body_excerpt,
        "publisher": a.publisher,
        "url": a.url,
        "published_at": iso(a.published_at),
        "fetched_at": iso(a.fetched_at),
        "tags": [
            {
                "type": t.tag,
                "label": TAG_LABELS.get(t.tag, t.tag),
                "confidence": confidence_band(t.confidence),
                "matched": t.matched,
            }
            for t in tags
        ],
        "sentiment": (
            {
                "label": a.sentiment.label,
                "score_band": confidence_band(a.sentiment.score),
                "model": a.sentiment.model,
            }
            if a.sentiment
            else None
        ),
        "instruments": [
            {
                "symbol": ai.instrument.symbol,
                "name": ai.instrument.name,
                "match_type": ai.match_type,
            }
            for ai in a.instruments
        ],
        "also_reported_by": sorted({g.publisher for g in group}),
        "duplicates": [
            {"publisher": g.publisher, "url": g.url, "published_at": iso(g.published_at)}
            for g in group
        ],
        "why_it_matters": _why(session, tags),
    }
    if detail:
        d["sources"] = [
            {"publisher": x.publisher, "url": x.url, "published_at": iso(x.published_at)}
            for x in [a, *group]
        ]
        evs = session.scalars(
            select(Event)
            .join(EventArticle, EventArticle.event_id == Event.id)
            .where(EventArticle.article_id == a.id)
        ).all()
        d["events"] = [
            {"id": e.id, "type": e.type, "title": e.title, "status": e.status} for e in evs
        ]
    return d


@router.get("")
def list_news(
    session: DbSession,
    limit: int = 30,
    since: datetime | None = None,
    tag: str | None = None,
    instrument: str | None = None,
):
    limit = max(1, min(limit, 100))
    q = select(Article).where(Article.dedupe_group_id == Article.id)  # one row per story
    if since:
        q = q.where(Article.published_at >= since.replace(tzinfo=None))
    if tag:
        q = q.join(ArticleTag, ArticleTag.article_id == Article.id).where(ArticleTag.tag == tag)
    if instrument:
        q = (
            q.join(ArticleInstrument, ArticleInstrument.article_id == Article.id)
            .join(Instrument, Instrument.id == ArticleInstrument.instrument_id)
            .where(Instrument.symbol == instrument.upper())
        )
    arts = session.scalars(q.order_by(Article.published_at.desc()).limit(limit)).all()
    newest = session.scalar(select(Article.fetched_at).order_by(Article.fetched_at.desc()).limit(1))
    return {
        "as_of": iso(newest or utcnow()),
        "data_source": "NewsAPI / GDELT / RSS feeds",
        "count": len(arts),
        "items": [article_dict(session, a) for a in arts],
    }


@router.get("/{article_id}")
def get_article(session: DbSession, article_id: int):
    a = session.get(Article, article_id)
    if a is None:
        raise ApiError(404, "not_found", "Article not found.")
    return {"as_of": iso(a.fetched_at), **article_dict(session, a, detail=True)}
