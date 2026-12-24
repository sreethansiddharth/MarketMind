"""Rule-based event tagging and clustering (CLAUDE.md 7.2).

Rules are plain keyword lists so every tag can be traced to the words that triggered it.
Confidence is a transparent heuristic (title hits count double), not a trained probability.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Article, ArticleTag, Event, EventArticle
from ..models.core import utcnow

MIN_CONFIDENCE = 0.5
CLUSTER_WINDOW = timedelta(hours=48)

# Keywords written in capitals (RBI, GDP...) match case-sensitively to avoid noise.
RULES: dict[str, list[str]] = {
    "war": [
        "war",
        "airstrike",
        "air strike",
        "missile",
        "invasion",
        "invade",
        "troops",
        "ceasefire",
        "shelling",
        "military strike",
        "armed conflict",
        "drone attack",
    ],
    "sanction": ["sanction", "sanctions", "embargo", "price cap", "blacklist"],
    "rate_decision": [
        "RBI",
        "repo rate",
        "monetary policy",
        "MPC",
        "Fed",
        "Federal Reserve",
        "FOMC",
        "rate cut",
        "rate hike",
        "interest rate",
    ],
    "budget": [
        "union budget",
        "budget speech",
        "finance minister",
        "fiscal deficit",
        "capex outlay",
        "interim budget",
    ],
    "election": [
        "election",
        "elections",
        "exit poll",
        "lok sabha",
        "assembly polls",
        "vote counting",
        "poll results",
        "ballot",
    ],
    "disaster": [
        "cyclone",
        "flood",
        "floods",
        "earthquake",
        "drought",
        "heatwave",
        "landslide",
        "tsunami",
    ],
    "policy": [
        "GST",
        "tariff",
        "tariffs",
        "customs duty",
        "SEBI",
        "regulation",
        "export ban",
        "import duty",
    ],
    "company": [
        "quarterly results",
        "Q1 results",
        "Q2 results",
        "Q3 results",
        "Q4 results",
        "acquisition",
        "merger",
        "buyback",
        "IPO",
        "stake sale",
    ],
    "macro": [
        "inflation",
        "CPI",
        "GDP",
        "unemployment",
        "PMI",
        "trade deficit",
        "current account",
        "recession",
    ],
}
OIL_TERMS = ["Brent", "crude", "OPEC", "oil prices", "oil price"]
GOLD_TERMS = ["gold"]
UP_TERMS = [
    "surge",
    "surges",
    "spike",
    "spikes",
    "jump",
    "jumps",
    "soar",
    "soars",
    "rally",
    "rallies",
    "climb",
    "climbs",
    "rise",
    "rises",
    "lift",
    "lifts",
    "hits record",
    "record high",
]
GOLD_MOVE_TERMS = UP_TERMS + ["slump", "slumps", "plunge", "plunges", "falls", "drops"]

TAG_LABELS = {
    "war": "War / conflict",
    "sanction": "Sanctions",
    "rate_decision": "Interest rates",
    "budget": "Budget",
    "election": "Elections",
    "disaster": "Natural disaster",
    "policy": "Policy / regulation",
    "company": "Company news",
    "macro": "Economy",
    "oil_spike": "Oil move",
    "gold_move": "Gold move",
}


@dataclass(frozen=True)
class Tag:
    type: str
    confidence: float
    matched: tuple[str, ...]


def _find(keywords: list[str], text: str) -> set[str]:
    hits: set[str] = set()
    for kw in keywords:
        flags = 0 if (kw.isupper() or kw == "Fed" or kw.startswith(("Q", "Brent"))) else re.I
        if re.search(rf"(?<![A-Za-z0-9]){re.escape(kw)}(?![A-Za-z0-9])", text, flags):
            hits.add(kw)
    return hits


def _conf(title_hits: int, body_hits: int) -> float:
    return round(min(0.9, 0.35 + 0.15 * (2 * title_hits + body_hits)), 2)


def tag_text(title: str, body: str = "") -> list[Tag]:
    """Return all tags with confidence >= MIN_CONFIDENCE, strongest first."""
    tags: list[Tag] = []
    for tag_type, kws in RULES.items():
        th, bh = _find(kws, title), _find(kws, body) - _find(kws, title)
        if th or bh:
            tags.append(Tag(tag_type, _conf(len(th), len(bh)), tuple(sorted(th | bh))))
    # Compound rules: an oil term AND a rise term (otherwise "crude" alone is not a spike).
    for tag_type, subject, mover in (
        ("oil_spike", OIL_TERMS, UP_TERMS),
        ("gold_move", GOLD_TERMS, GOLD_MOVE_TERMS),
    ):
        s_t, m_t = _find(subject, title), _find(mover, title)
        s_b, m_b = _find(subject, f"{title} {body}"), _find(mover, f"{title} {body}")
        if s_b and m_b:
            title_hits = len(s_t) + len(m_t)
            body_hits = len(s_b | m_b) - title_hits
            tags.append(
                Tag(tag_type, _conf(title_hits, max(body_hits, 0)), tuple(sorted(s_b | m_b)))
            )
    out = [t for t in tags if t.confidence >= MIN_CONFIDENCE]
    return sorted(out, key=lambda t: -t.confidence)


def tag_article(session: Session, article: Article) -> list[Tag]:
    tags = tag_text(article.title, article.body_excerpt)
    session.query(ArticleTag).filter_by(article_id=article.id).delete()
    for t in tags:
        session.add(
            ArticleTag(
                article_id=article.id,
                tag=t.type,
                confidence=t.confidence,
                matched=", ".join(t.matched)[:300],
            )
        )
    return tags


def cluster_events(session: Session, now: datetime | None = None) -> int:
    """Attach tagged articles to Events (same tag, within 48h of the event's latest article).

    Duplicate stories (non-primary members of a dedupe group) are skipped so one story
    reported ten times does not look like ten independent signals. Returns events touched.
    """
    now = now or utcnow()
    rows = session.execute(
        select(Article, ArticleTag)
        .join(ArticleTag, ArticleTag.article_id == Article.id)
        .order_by(Article.published_at)
    ).all()
    touched: set[int] = set()
    for article, tag in rows:
        if not _is_new_for_type(session, article.id, tag.tag):
            continue
        if article.dedupe_group_id not in (None, article.id):
            continue
        event = _find_event(session, tag.tag, article.published_at)
        if event is None:
            event = Event(
                type=tag.tag,
                title=article.title,
                started_at=article.published_at,
                ended_at=article.published_at,
                status="ongoing",
                summary="",
            )
            session.add(event)
            session.flush()
        if session.get(EventArticle, (event.id, article.id)) is None:
            session.add(
                EventArticle(event_id=event.id, article_id=article.id, relevance=tag.confidence)
            )
            session.flush()
        event.started_at = min(event.started_at, article.published_at)
        event.ended_at = max(event.ended_at or article.published_at, article.published_at)
        touched.add(event.id)
    for event in session.scalars(select(Event)):
        _refresh(session, event, now)
    session.commit()
    return len(touched)


def _is_new_for_type(session: Session, article_id: int, tag_type: str) -> bool:
    linked = session.scalars(
        select(Event.type)
        .join(EventArticle, EventArticle.event_id == Event.id)
        .where(EventArticle.article_id == article_id)
    ).all()
    return tag_type not in linked


def _find_event(session: Session, tag_type: str, when: datetime) -> Event | None:
    return session.scalars(
        select(Event)
        .where(
            Event.type == tag_type,
            Event.ended_at >= when - CLUSTER_WINDOW,
            Event.started_at <= when + CLUSTER_WINDOW,
        )
        .order_by(Event.ended_at.desc())
    ).first()


def _refresh(session: Session, event: Event, now: datetime) -> None:
    arts = session.scalars(
        select(Article)
        .join(EventArticle, EventArticle.article_id == Article.id)
        .where(EventArticle.event_id == event.id)
        .order_by(Article.published_at)
    ).all()
    if not arts:
        return
    publishers = sorted({a.publisher for a in arts})
    event.title = arts[0].title
    event.summary = (
        f"{len(arts)} article(s) from {len(publishers)} publisher(s) "
        f"({', '.join(publishers[:4])}{'…' if len(publishers) > 4 else ''}) tagged "
        f"'{TAG_LABELS.get(event.type, event.type)}'. Headline of the first report shown above; "
        f"see the linked articles for details."
    )
    last = arts[-1].published_at
    event.ended_at = last
    event.status = "ongoing" if now - last <= CLUSTER_WINDOW else "resolved"
