"""News ingestion (CLAUDE.md 7.1): fetch -> normalise -> dedupe -> match instruments -> tag.

Parsing is separate from fetching so tests run on saved fixtures with no network.
Only short excerpts and links are stored; nothing behind a paywall is scraped.
"""

import hashlib
import html
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import Settings
from ..models import Article, ArticleInstrument, IngestRun, Instrument
from ..models.core import utcnow
from . import tagging

log = logging.getLogger("marketmind.news")

EXCERPT_CHARS = 300
JACCARD_THRESHOLD = 0.8
DEDUPE_WINDOW = timedelta(hours=24)
TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "fbclid",
    "gclid",
    "ref",
    "ref_src",
    "cmpid",
    "from",
}
STOPWORDS = {
    "the",
    "a",
    "an",
    "of",
    "to",
    "in",
    "on",
    "for",
    "and",
    "as",
    "at",
    "by",
    "with",
    "is",
    "are",
    "was",
    "be",
    "its",
    "from",
    "after",
    "over",
    "amid",
}
SECTOR_KEYWORDS = {
    "banking stocks": "NIFTYBANK",
    "bank stocks": "NIFTYBANK",
    "it stocks": "NIFTYIT",
    "auto stocks": "NIFTYAUTO",
    "auto sales": "NIFTYAUTO",
    "pharma stocks": "NIFTYPHARMA",
    "fmcg stocks": "NIFTYFMCG",
    "metal stocks": "NIFTYMETAL",
}


@dataclass
class RawArticle:
    url: str
    title: str
    excerpt: str
    publisher: str
    published_at: datetime  # naive UTC
    language: str = "en"


# ---- pure helpers -------------------------------------------------------------------


def normalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in TRACKING_PARAMS]
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(query), ""))


def clean_text(raw: str) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def content_hash(title: str, excerpt: str) -> str:
    norm = re.sub(r"\s+", " ", f"{title} {excerpt}".lower()).strip()
    return hashlib.sha256(norm.encode()).hexdigest()


def title_tokens(title: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", title.lower())
    return {w for w in words if len(w) > 2 and w not in STOPWORDS}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _to_utc_naive(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        dt = dt.astimezone(UTC).replace(tzinfo=None)
    return dt


# ---- parsers (no network) -----------------------------------------------------------


def parse_rss(text: str, publisher: str) -> list[RawArticle]:
    feed: Any = feedparser.parse(text)
    out: list[RawArticle] = []
    for e in feed.entries:
        link, title = e.get("link"), clean_text(e.get("title", ""))
        stamp = e.get("published_parsed") or e.get("updated_parsed")
        if not link or not title or not stamp:
            continue  # cannot show a source link/time: skip rather than guess
        out.append(
            RawArticle(
                url=link,
                title=title,
                excerpt=clean_text(e.get("summary", ""))[:EXCERPT_CHARS],
                publisher=publisher,
                published_at=datetime(*stamp[:6]),
            )
        )
    return out


def parse_newsapi(payload: dict[str, Any]) -> list[RawArticle]:
    out: list[RawArticle] = []
    for a in payload.get("articles", []):
        if not a.get("url") or not a.get("title") or not a.get("publishedAt"):
            continue
        when = datetime.fromisoformat(a["publishedAt"].replace("Z", "+00:00"))
        out.append(
            RawArticle(
                url=a["url"],
                title=clean_text(a["title"]),
                excerpt=clean_text(a.get("description") or "")[:EXCERPT_CHARS],
                publisher=(a.get("source") or {}).get("name") or "NewsAPI",
                published_at=_to_utc_naive(when),
            )
        )
    return out


def parse_gdelt(payload: dict[str, Any]) -> list[RawArticle]:
    out: list[RawArticle] = []
    for a in payload.get("articles", []):
        stamp = a.get("seendate")  # e.g. 20240131T093000Z
        if not a.get("url") or not a.get("title") or not stamp:
            continue
        out.append(
            RawArticle(
                url=a["url"],
                title=clean_text(a["title"]),
                excerpt="",
                publisher=a.get("domain") or "GDELT",
                published_at=datetime.strptime(stamp, "%Y%m%dT%H%M%SZ"),
                language=(a.get("language") or "en")[:2].lower(),
            )
        )
    return out


# ---- fetching (network; retried with exponential backoff) ---------------------------


def _get(client: httpx.Client, url: str, **kw: Any) -> httpx.Response:
    last: Exception | None = None
    for attempt in range(3):
        try:
            resp = client.get(url, timeout=15, follow_redirects=True, **kw)
            resp.raise_for_status()
            return resp
        except httpx.HTTPError as exc:
            last = exc
            time.sleep(2**attempt)
    assert last is not None
    raise last


def fetch_all(settings: Settings) -> tuple[list[RawArticle], list[str]]:
    """Fetch every configured source. A failing source is reported, never fatal."""
    raws: list[RawArticle] = []
    errors: list[str] = []
    with httpx.Client(headers={"User-Agent": "MarketMind/0.1 (educational)"}) as client:
        for feed_url in settings.news_rss_feeds:
            publisher = urlsplit(feed_url).netloc.removeprefix("www.")
            try:
                raws += parse_rss(_get(client, feed_url).text, publisher)
            except Exception as exc:
                errors.append(f"rss {publisher}: {exc}")
        if settings.newsapi_key:
            try:
                resp = _get(
                    client,
                    "https://newsapi.org/v2/everything",
                    params={
                        "q": "India stock market OR RBI OR Sensex OR Nifty OR crude oil",
                        "language": "en",
                        "sortBy": "publishedAt",
                        "pageSize": 50,
                        "apiKey": settings.newsapi_key,
                    },
                )
                raws += parse_newsapi(resp.json())
            except Exception as exc:
                errors.append(f"newsapi: {type(exc).__name__}")  # never log the key/URL
        try:
            resp = _get(
                client,
                "https://api.gdeltproject.org/api/v2/doc/doc",
                params={
                    "query": "(India economy OR Sensex OR Nifty OR RBI) sourcelang:english",
                    "mode": "artlist",
                    "format": "json",
                    "maxrecords": 50,
                    "timespan": "1d",
                },
            )
            raws += parse_gdelt(resp.json())
        except Exception as exc:
            errors.append(f"gdelt: {exc}")
    return raws, errors


# ---- instrument matching ------------------------------------------------------------


def build_alias_table(aliases: dict[str, list[str]]) -> list[tuple[str, re.Pattern[str], str]]:
    """aliases: symbol -> list of alias strings. Short aliases (<=4 chars) match upper-case only."""
    table: list[tuple[str, re.Pattern[str], str]] = []
    for symbol, names in aliases.items():
        for name in names:
            flags = 0 if len(name) <= 4 else re.I
            pattern = name.upper() if len(name) <= 4 else name
            table.append(
                (
                    symbol,
                    re.compile(rf"(?<![A-Za-z0-9]){re.escape(pattern)}(?![A-Za-z0-9])", flags),
                    name,
                )
            )
    return table


def match_instruments(
    title: str, body: str, table: list[tuple[str, re.Pattern[str], str]]
) -> dict[str, float]:
    """symbol -> confidence. Title match 0.9, body-only 0.6, sector phrase 0.5."""
    found: dict[str, float] = {}
    for symbol, pat, _ in table:
        if pat.search(title):
            found[symbol] = max(found.get(symbol, 0), 0.9)
        elif pat.search(body):
            found[symbol] = max(found.get(symbol, 0), 0.6)
    low = f"{title} {body}".lower()
    for phrase, symbol in SECTOR_KEYWORDS.items():
        if phrase in low:
            found[symbol] = max(found.get(symbol, 0), 0.5)
    return found


# ---- storage ------------------------------------------------------------------------


def store_articles(session: Session, raws: list[RawArticle], aliases: dict[str, list[str]]) -> int:
    """Insert new articles (dedupe by URL, then near-duplicate title). Returns count added."""
    table = build_alias_table(aliases)
    instruments = {i.symbol: i.id for i in session.scalars(select(Instrument))}
    seen = {a for (a,) in session.execute(select(Article.url))}
    added = 0
    for raw in sorted(raws, key=lambda r: r.published_at):
        url = normalize_url(raw.url)
        if url in seen:
            continue
        seen.add(url)
        art = Article(
            url=url,
            title=raw.title[:500],
            body_excerpt=raw.excerpt,
            publisher=raw.publisher[:120],
            published_at=raw.published_at,
            language=raw.language,
            content_hash=content_hash(raw.title, raw.excerpt),
        )
        art.dedupe_group_id = _find_group(session, art)
        session.add(art)
        session.flush()
        if art.dedupe_group_id is None:
            art.dedupe_group_id = art.id
        for symbol, conf in match_instruments(raw.title, raw.excerpt, table).items():
            if symbol in instruments:
                session.add(
                    ArticleInstrument(
                        article_id=art.id,
                        instrument_id=instruments[symbol],
                        match_type="alias",
                        confidence=conf,
                    )
                )
        tagging.tag_article(session, art)
        added += 1
    session.commit()
    return added


def _find_group(session: Session, art: Article) -> int | None:
    """Same group as a recent article with the same hash or a near-identical title."""
    lo, hi = art.published_at - DEDUPE_WINDOW, art.published_at + DEDUPE_WINDOW
    mine = title_tokens(art.title)
    recent = session.scalars(
        select(Article).where(Article.published_at >= lo, Article.published_at <= hi)
    ).all()
    for other in recent:
        if (
            other.content_hash == art.content_hash
            or jaccard(mine, title_tokens(other.title)) > JACCARD_THRESHOLD
        ):
            return other.dedupe_group_id or other.id
    return None


def run_news_ingest(
    session: Session,
    settings: Settings,
    aliases: dict[str, list[str]],
    fetcher: Callable[[Settings], tuple[list[RawArticle], list[str]]] = fetch_all,
) -> IngestRun:
    run = IngestRun(kind="news", started_at=utcnow())
    session.add(run)
    session.commit()
    try:
        raws, errors = fetcher(settings)
        added = store_articles(session, raws, aliases)
        tagging.cluster_events(session)
        run.ok = bool(raws) or not errors
        run.message = f"fetched {len(raws)}, added {added}" + (
            f"; errors: {'; '.join(errors)}" if errors else ""
        )
    except Exception as exc:
        log.exception("news ingest failed")
        session.rollback()
        run.ok, run.message = False, f"failed: {exc}"
    run.finished_at = utcnow()
    session.add(run)
    session.commit()
    return run
