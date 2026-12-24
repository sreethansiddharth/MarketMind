from fastapi import APIRouter
from sqlalchemy import or_, select

from ..deps import DbSession
from ..models import Article, ArticleInstrument, Event, EventArticle, Fundamentals, Instrument
from ..schemas.common import DISCLAIMER, iso, market_meta
from ..services import indicators as ind
from ..services import market_data as md
from ..services.glossary import load_terms
from ..services.tagging import TAG_LABELS
from .errors import ApiError

router = APIRouter(prefix="/stocks", tags=["stocks"])


def _inst(session, symbol):
    inst = md.get_instrument(session, symbol)
    if inst is None:
        raise ApiError(404, "not_found", f"Unknown symbol {symbol!r}.")
    return inst


def _describe(name: str, value: float | None, period: int | None) -> str:
    """Neutral, descriptive reading. Deliberately never says buy/sell."""
    if value is None:
        return "Not enough price history to work this out yet."
    if name == "rsi":
        zone = (
            "above 70, a zone often called 'overbought'"
            if value > 70
            else "below 30, a zone often called 'oversold'"
            if value < 30
            else "between 30 and 70, the usual range"
        )
        return (
            f"RSI is {value:.0f}, {zone}. This describes recent price action only; "
            "it does not tell you what the price will do next."
        )
    if name == "volume":
        return f"Latest volume was {value:.1f}x the average of the previous {period or 20} days."
    if name == "volatility":
        return f"Over the last {period or 20} days a typical daily move was about ±{value:.1f}%."
    return f"The {period}-day average close is ₹{value:,.2f}."


def _indicator_block(name: str, series, period: int | None, close_now: float | None = None) -> dict:
    info = ind.INDICATORS[name]
    value = ind.latest(series)
    glossary = load_terms()[info.glossary_key]
    block = {
        "name": name,
        "title": info.title if name != "sma" else f"{period}-day moving average",
        "period": period,
        "value": value,
        "unit": info.unit,
        "meaning": info.meaning,
        "limits": info.limits,
        "glossary_key": info.glossary_key,
        "glossary_title": glossary.title,
        "reading": _describe(name, value, period),
    }
    if name == "sma" and value is not None and close_now is not None:
        side = "above" if close_now > value else "below"
        block["reading"] = (
            f"The {period}-day average close is ₹{value:,.2f}. The latest close "
            f"(₹{close_now:,.2f}) is {side} it, meaning the stock has "
            f"{'risen' if side == 'above' else 'fallen'} "
            "over that period. This describes the past, not what comes next."
        )
    return block


@router.get("/search")
def search(session: DbSession, q: str = ""):
    term = q.strip()
    if not term:
        return {"items": []}
    like = f"%{term}%"
    rows = session.scalars(
        select(Instrument)
        .where(
            or_(Instrument.symbol.ilike(like), Instrument.name.ilike(like)),
            Instrument.is_active.is_(True),
        )
        .order_by(Instrument.symbol)
        .limit(20)
    ).all()
    return {
        "items": [
            {"symbol": r.symbol, "name": r.name, "type": r.type, "sector": r.sector} for r in rows
        ]
    }


@router.get("/{symbol}")
def stock_page(session: DbSession, symbol: str):
    inst = _inst(session, symbol)
    df = md.closes_frame(session, inst)
    last = md.latest_quote(session, inst)
    arts = session.scalars(
        select(Article)
        .join(ArticleInstrument, ArticleInstrument.article_id == Article.id)
        .where(ArticleInstrument.instrument_id == inst.id, Article.dedupe_group_id == Article.id)
        .order_by(Article.published_at.desc())
        .limit(15)
    ).all()
    events = session.scalars(
        select(Event)
        .join(EventArticle, EventArticle.event_id == Event.id)
        .join(ArticleInstrument, ArticleInstrument.article_id == EventArticle.article_id)
        .where(ArticleInstrument.instrument_id == inst.id)
        .distinct()
        .order_by(Event.ended_at.desc())
        .limit(10)
    ).all()
    indicators = []
    if not df.empty:
        close_now = float(df["close"].iloc[-1])
        indicators = [
            _indicator_block("rsi", ind.rsi(df["close"], 14), 14),
            _indicator_block("sma", ind.sma(df["close"], 50), 50, close_now),
            _indicator_block("sma", ind.sma(df["close"], 200), 200, close_now),
            _indicator_block("volume", ind.volume_vs_average(df["volume"].fillna(0), 20), 20),
            _indicator_block("volatility", ind.volatility(df["close"], 20), 20),
        ]
    fund = session.get(Fundamentals, inst.id)
    chart = df.tail(260)
    return {
        **market_meta(last.fetched_at),
        "symbol": inst.symbol,
        "name": inst.name,
        "type": inst.type,
        "sector": inst.sector,
        "status": "ok" if not df.empty else "unavailable",
        "summary": md.summarise_instrument(session, inst),
        "chart": [
            {"date": ts.date().isoformat(), "close": r["close"]} for ts, r in chart.iterrows()
        ],
        "news": [
            {
                "id": a.id,
                "title": a.title,
                "publisher": a.publisher,
                "url": a.url,
                "published_at": iso(a.published_at),
            }
            for a in arts
        ],
        "events": [
            {
                "id": e.id,
                "type": e.type,
                "type_label": TAG_LABELS.get(e.type, e.type),
                "title": e.title,
                "status": e.status,
            }
            for e in events
        ],
        "indicators": indicators,
        "fundamentals": (
            {"as_of": iso(fund.fetched_at), "source": fund.source, **fund.data} if fund else None
        ),
        "risk_notes": [
            "Prices can fall as well as rise, and you can lose money.",
            "Indicators describe the past; none of them predicts the future.",
            "A news item may already be reflected in the price (it may be 'priced in').",
            "Use a stop-loss and a position size you can afford. Try the risk calculator.",
        ],
        "disclaimer": DISCLAIMER,
    }


@router.get("/{symbol}/indicators")
def indicator_series(session: DbSession, symbol: str, name: str = "rsi", period: int | None = None):
    inst = _inst(session, symbol)
    if name not in ind.INDICATORS:
        raise ApiError(
            422, "unknown_indicator", f"Indicator must be one of {sorted(ind.INDICATORS)}."
        )
    if period is not None and not 2 <= period <= 400:
        raise ApiError(422, "invalid_period", "Period must be between 2 and 400 days.")
    df = md.closes_frame(session, inst)
    last = md.latest_quote(session, inst)
    info = ind.INDICATORS[name]
    p = period or info.default_period
    s = ind.series_for(name, df, p) if not df.empty else None
    return {
        **market_meta(last.fetched_at),
        "symbol": inst.symbol,
        "name": name,
        "period": p,
        "unit": info.unit,
        "meaning": info.meaning,
        "limits": info.limits,
        "glossary_key": info.glossary_key,
        "status": "ok" if s is not None else "unavailable",
        "series": []
        if s is None
        else [
            {"date": ts.date().isoformat(), "value": float(v)}
            for ts, v in s.dropna().tail(260).items()
        ],
        "disclaimer": DISCLAIMER,
    }
