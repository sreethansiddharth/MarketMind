from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from ..config import get_settings
from ..deps import DbSession
from ..schemas.common import iso, market_meta
from ..services import market_data as md
from .errors import ApiError

router = APIRouter(prefix="/market", tags=["market"])


def _instrument(session, symbol):
    inst = md.get_instrument(session, symbol)
    if inst is None:
        raise ApiError(404, "not_found", f"Unknown symbol {symbol!r}.")
    return inst


@router.get("/overview")
def overview(session: DbSession):
    quotes = md.overview(session)
    fetched = [q.fetched_at for q in quotes if q.fetched_at]
    s = get_settings()
    rate = {
        "label": "RBI repo rate",
        "glossary_key": "repo_rate",
        "source_url": "https://www.rbi.org.in/",
        "status": "ok" if s.repo_rate_pct is not None else "unavailable",
        "value_pct": s.repo_rate_pct,
        "as_of": s.repo_rate_as_of or None,
        "note": "Set by the app operator from RBI announcements."
        if s.repo_rate_pct is not None
        else "Not configured. Check rbi.org.in for the current rate.",
    }
    return {
        **market_meta(max(fetched) if fetched else None),
        "items": [
            {
                "symbol": q.symbol,
                "name": q.name,
                "type": q.type,
                "status": "ok" if q.available else "unavailable",
                "value": q.value,
                "prev_value": q.prev_value,
                "change_pct": q.change_pct,
                "value_date": q.value_date.isoformat() if q.value_date else None,
                "fetched_at": iso(q.fetched_at),
            }
            for q in quotes
        ],
        "rate_context": rate,
    }


@router.get("/instruments/{symbol}/prices")
def prices(
    session: DbSession,
    symbol: str,
    from_: Annotated[date | None, Query(alias="from")] = None,
    to: date | None = None,
    interval: str = "1d",
):
    if interval != "1d":
        raise ApiError(422, "unsupported_interval", "Only daily bars (interval=1d) are available.")
    inst = _instrument(session, symbol)
    df = md.closes_frame(session, inst, from_, to)
    last = md.latest_quote(session, inst)
    return {
        **market_meta(last.fetched_at),
        "symbol": inst.symbol,
        "interval": interval,
        "status": "ok" if len(df) else "unavailable",
        "bars": [
            {"date": ts.date().isoformat(), **{k: (None if v != v else v) for k, v in row.items()}}
            for ts, row in df.iterrows()
        ],
    }


@router.get("/instruments/{symbol}/summary")
def summary(session: DbSession, symbol: str):
    inst = _instrument(session, symbol)
    last = md.latest_quote(session, inst)
    return {
        **market_meta(last.fetched_at),
        "symbol": inst.symbol,
        "name": inst.name,
        "sector": inst.sector,
        **md.summarise_instrument(session, inst),
    }
