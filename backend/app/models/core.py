"""ORM models. Mirrors CLAUDE.md section 5; extra tables are noted inline.

All datetimes are stored as naive UTC and shown in Asia/Kolkata by the frontend.
"""

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class Instrument(Base):
    __tablename__ = "instrument"
    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    exchange: Mapped[str] = mapped_column(String(10))  # NSE | BSE | GLOBAL
    type: Mapped[str] = mapped_column(String(10))  # stock | index | commodity | fx | rate
    sector: Mapped[str | None] = mapped_column(String(60))
    yf_ticker: Mapped[str | None] = mapped_column(String(32))
    is_active: Mapped[bool] = mapped_column(default=True)


class PriceBar(Base):
    """Daily OHLCV."""

    __tablename__ = "price_bar"
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), primary_key=True)
    date: Mapped[date] = mapped_column(Date, primary_key=True)
    open: Mapped[float | None] = mapped_column(Float)
    high: Mapped[float | None] = mapped_column(Float)
    low: Mapped[float | None] = mapped_column(Float)
    close: Mapped[float] = mapped_column(Float)
    volume: Mapped[float | None] = mapped_column(Float)
    source: Mapped[str] = mapped_column(String(30))
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Fundamentals(Base):
    """Extra table: latest fundamentals snapshot (P/E, market cap...) as fetched, with its age."""

    __tablename__ = "fundamentals"
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), primary_key=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    source: Mapped[str] = mapped_column(String(30))
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Article(Base):
    __tablename__ = "article"
    id: Mapped[int] = mapped_column(primary_key=True)
    url: Mapped[str] = mapped_column(String(1000), unique=True)
    title: Mapped[str] = mapped_column(String(500))
    body_excerpt: Mapped[str] = mapped_column(Text, default="")
    publisher: Mapped[str] = mapped_column(String(120))
    published_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    language: Mapped[str] = mapped_column(String(8), default="en")
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    dedupe_group_id: Mapped[int | None] = mapped_column(Integer, index=True)

    instruments: Mapped[list["ArticleInstrument"]] = relationship(cascade="all, delete-orphan")
    tags: Mapped[list["ArticleTag"]] = relationship(cascade="all, delete-orphan")
    sentiment: Mapped["Sentiment | None"] = relationship(cascade="all, delete-orphan")


class ArticleTag(Base):
    """Extra table: rule-based event tags on an article, with matched keywords for debugging."""

    __tablename__ = "article_tag"
    article_id: Mapped[int] = mapped_column(ForeignKey("article.id"), primary_key=True)
    tag: Mapped[str] = mapped_column(String(30), primary_key=True)
    confidence: Mapped[float] = mapped_column(Float)
    matched: Mapped[str] = mapped_column(String(300), default="")


class ArticleInstrument(Base):
    __tablename__ = "article_instrument"
    article_id: Mapped[int] = mapped_column(ForeignKey("article.id"), primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), primary_key=True)
    match_type: Mapped[str] = mapped_column(String(10))  # alias | ner | manual
    confidence: Mapped[float] = mapped_column(Float)
    instrument: Mapped[Instrument] = relationship()


class Sentiment(Base):
    __tablename__ = "sentiment"
    article_id: Mapped[int] = mapped_column(ForeignKey("article.id"), primary_key=True)
    model: Mapped[str] = mapped_column(String(80))
    label: Mapped[str] = mapped_column(String(3))  # pos | neg | neu
    score: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Event(Base):
    __tablename__ = "event"
    id: Mapped[int] = mapped_column(primary_key=True)
    # spec types: war|sanction|rate_decision|budget|election|disaster|policy|company|macro|other
    # plus oil_spike and gold_move (the spec's own examples of tagged events).
    type: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(500))
    summary: Mapped[str] = mapped_column(Text, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(10), default="ongoing")  # ongoing | resolved
    articles: Mapped[list["EventArticle"]] = relationship(cascade="all, delete-orphan")


class EventArticle(Base):
    __tablename__ = "event_article"
    event_id: Mapped[int] = mapped_column(ForeignKey("event.id"), primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("article.id"), primary_key=True)
    relevance: Mapped[float] = mapped_column(Float)
    article: Mapped[Article] = relationship()


class ImpactRule(Base):
    """Curated, human-editable mapping. Never learned."""

    __tablename__ = "impact_rule"
    __table_args__ = (UniqueConstraint("event_type", "instrument_or_sector"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(20), index=True)
    instrument_or_sector: Mapped[str] = mapped_column(String(60))
    direction: Mapped[str] = mapped_column(String(5))  # up | down | mixed
    rationale: Mapped[str] = mapped_column(Text)
    source_url: Mapped[str] = mapped_column(String(500))


class HistoricalStudy(Base):
    """Precomputed reaction stats. Always shown together with n_episodes."""

    __tablename__ = "historical_study"
    __table_args__ = (UniqueConstraint("event_type", "instrument_or_sector", "horizon_days"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(20), index=True)
    instrument_or_sector: Mapped[str] = mapped_column(String(60))
    horizon_days: Mapped[int] = mapped_column(Integer)  # 1 | 5 | 20
    n_episodes: Mapped[int] = mapped_column(Integer)
    median_return: Mapped[float | None] = mapped_column(Float)
    pct_positive: Mapped[float | None] = mapped_column(Float)
    min_return: Mapped[float | None] = mapped_column(Float)  # extra: range of outcomes
    max_return: Mapped[float | None] = mapped_column(Float)
    episodes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default=list
    )  # extra: dates + returns used
    computed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    method_version: Mapped[str] = mapped_column(String(20))


class PaperAccount(Base):
    __tablename__ = "paper_account"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    starting_cash: Mapped[float] = mapped_column(Float)
    cash: Mapped[float] = mapped_column(Float)
    max_loss_pct: Mapped[float] = mapped_column(Float, default=1.0)  # extra: per-trade risk cap
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    positions: Mapped[list["PaperPosition"]] = relationship(cascade="all, delete-orphan")
    trades: Mapped[list["PaperTrade"]] = relationship(cascade="all, delete-orphan")


class PaperTrade(Base):
    __tablename__ = "paper_trade"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_account.id"), index=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"))
    side: Mapped[str] = mapped_column(String(4))  # buy | sell
    qty: Mapped[int] = mapped_column(Integer)
    price: Mapped[float] = mapped_column(Float)
    executed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    reason_note: Mapped[str] = mapped_column(Text)
    risk_amount: Mapped[float | None] = mapped_column(Float)
    stop_loss_price: Mapped[float | None] = mapped_column(Float)
    price_as_of: Mapped[date | None] = mapped_column(Date)  # date of the close used as fill
    instrument: Mapped[Instrument] = relationship()


class PaperPosition(Base):
    __tablename__ = "paper_position"
    account_id: Mapped[int] = mapped_column(ForeignKey("paper_account.id"), primary_key=True)
    instrument_id: Mapped[int] = mapped_column(ForeignKey("instrument.id"), primary_key=True)
    qty: Mapped[int] = mapped_column(Integer)
    avg_price: Mapped[float] = mapped_column(Float)
    instrument: Mapped[Instrument] = relationship()


class IngestRun(Base):
    """Extra table: powers /health 'last successful ingest' and visible failures."""

    __tablename__ = "ingest_run"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20), index=True)  # news | prices | historical
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    ok: Mapped[bool] = mapped_column(default=False)
    message: Mapped[str] = mapped_column(Text, default="")
