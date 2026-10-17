"""Price ingestion, caching in the DB, and read helpers (CLAUDE.md 7, Phase 1).

Source: yfinance, an unofficial Yahoo Finance wrapper. It is delayed and sometimes wrong;
every response says so. When a symbol returns nothing we keep the last stored bars and
surface the failure. We never fill gaps with invented numbers.
"""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from ..models import Fundamentals, IngestRun, Instrument, PriceBar
from ..models.core import utcnow
from .historical import load_yaml

log = logging.getLogger("marketmind.market")

SOURCE = "yfinance"
DELAY_MINUTES = 15
DELAY_NOTE = (
    "Unofficial data source: values may be delayed by at least 15 minutes, can be "
    "revised, and are not real-time exchange quotes. Daily closes only."
)
OVERVIEW_SYMBOLS = ["NIFTY", "SENSEX", "INDIAVIX", "BRENT", "GOLD", "USDINR"]

# fetcher(yf_ticker, period) -> DataFrame with columns open/high/low/close/volume indexed by date
Fetcher = Callable[[str, str], pd.DataFrame | None]


def seed_instruments(session: Session) -> dict[str, list[str]]:
    """Insert missing instruments from data/instruments.yaml. Returns symbol -> aliases."""
    aliases: dict[str, list[str]] = {}
    existing = {i.symbol: i for i in session.scalars(select(Instrument))}
    for row in load_yaml("instruments.yaml"):
        aliases[row["symbol"]] = row.get("aliases", [])
        if row["symbol"] not in existing:
            session.add(
                Instrument(
                    symbol=row["symbol"],
                    name=row["name"],
                    exchange=row["exchange"],
                    type=row["type"],
                    sector=row.get("sector"),
                    yf_ticker=row.get("yf_ticker"),
                    is_active=True,
                )
            )
    session.commit()
    return aliases


def yf_fetch(ticker: str, period: str) -> pd.DataFrame | None:
    import yfinance as yf

    df = yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=False, timeout=15)
    if df is None or df.empty:
        return None
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna(
        subset=["close"]
    )
    df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
    return df


def _fetch_with_backoff(
    fetch: Fetcher, ticker: str, period: str, tries: int = 3
) -> pd.DataFrame | None:
    for attempt in range(tries):
        try:
            return fetch(ticker, period)
        except Exception as exc:
            log.warning("fetch %s failed (%s), attempt %d", ticker, exc, attempt + 1)
            if attempt < tries - 1:
                time.sleep(2**attempt)
    return None


def _num(x: Any) -> float | None:
    return None if x is None or pd.isna(x) else float(x)


def upsert_bars(session: Session, inst: Instrument, df: pd.DataFrame) -> int:
    """Insert new bars in bulk; update the few existing ones (recent bars can be revised)."""
    have = {
        d
        for (d,) in session.execute(select(PriceBar.date).where(PriceBar.instrument_id == inst.id))
    }
    now = utcnow()
    new_rows: list[dict[str, Any]] = []
    n = 0
    cols: dict[str, list[Any]] = {
        c: df[c].tolist() if c in df else [None] * len(df)
        for c in ("open", "high", "low", "close", "volume")
    }
    for i, ts in enumerate(df.index):
        d = pd.Timestamp(ts).date()
        values: dict[str, Any] = {
            "open": _num(cols["open"][i]),
            "high": _num(cols["high"][i]),
            "low": _num(cols["low"][i]),
            "close": float(cols["close"][i] or 0.0),
            "volume": _num(cols["volume"][i]),
            "source": SOURCE,
            "fetched_at": now,
        }
        if d in have:
            bar = session.get(PriceBar, (inst.id, d))
            if bar is not None:
                for k, v in values.items():
                    setattr(bar, k, v)
        else:
            new_rows.append({"instrument_id": inst.id, "date": d, **values})
        n += 1
    if new_rows:
        session.execute(insert(PriceBar), new_rows)
    return n


def refresh_prices(session: Session, fetch: Fetcher = yf_fetch) -> IngestRun:
    """Refresh bars for all active instruments. Failures are recorded, never raised."""
    run = IngestRun(kind="prices", started_at=utcnow())
    session.add(run)
    session.commit()
    failures: list[str] = []
    rows = 0
    for inst in session.scalars(select(Instrument).where(Instrument.is_active.is_(True))):
        if not inst.yf_ticker:
            continue
        last = session.scalar(
            select(PriceBar.date)
            .where(PriceBar.instrument_id == inst.id)
            .order_by(PriceBar.date.desc())
            .limit(1)
        )
        period = "max" if last is None or last < date.today() - timedelta(days=20) else "1mo"
        df = _fetch_with_backoff(fetch, inst.yf_ticker, period)
        if df is None or df.empty:
            failures.append(inst.symbol)
            continue
        rows += upsert_bars(session, inst, df)
        session.commit()
    run.ok = rows > 0 and len(failures) == 0
    run.message = f"{rows} bars written" + (
        f"; no data for: {', '.join(failures)}" if failures else ""
    )
    run.finished_at = utcnow()
    session.commit()
    return run


def refresh_fundamentals(
    session: Session, info_fetch: Callable[[str], dict[str, Any]] | None = None
) -> int:
    def default(ticker: str) -> dict[str, Any]:
        import yfinance as yf

        return dict(yf.Ticker(ticker).info or {})

    fetch = info_fetch or default
    n = 0
    for inst in session.scalars(
        select(Instrument).where(Instrument.type == "stock", Instrument.is_active.is_(True))
    ):
        if not inst.yf_ticker:
            continue
        try:
            info = fetch(inst.yf_ticker)
        except Exception as exc:
            log.warning("fundamentals %s failed: %s", inst.symbol, exc)
            continue
        snap = {
            "pe_ratio": _num(info.get("trailingPE")),
            "market_cap": _num(info.get("marketCap")),
            "dividend_yield_pct": _num(info.get("dividendYield")),
            "week52_high": _num(info.get("fiftyTwoWeekHigh")),
            "week52_low": _num(info.get("fiftyTwoWeekLow")),
        }
        if all(v is None for v in snap.values()):
            continue
        row = session.get(Fundamentals, inst.id) or Fundamentals(
            instrument_id=inst.id, data={}, source=SOURCE
        )
        row.data, row.fetched_at = snap, utcnow()
        session.add(row)
        n += 1
    session.commit()
    return n


# ---- read helpers -------------------------------------------------------------------


@dataclass
class Quote:
    symbol: str
    name: str
    type: str
    available: bool
    value: float | None = None
    prev_value: float | None = None
    change_pct: float | None = None
    value_date: date | None = None
    fetched_at: datetime | None = None


def get_instrument(session: Session, symbol: str) -> Instrument | None:
    return session.scalar(select(Instrument).where(Instrument.symbol == symbol.upper()))


def closes_frame(
    session: Session, inst: Instrument, start: date | None = None, end: date | None = None
) -> pd.DataFrame:
    q = select(PriceBar).where(PriceBar.instrument_id == inst.id).order_by(PriceBar.date)
    if start:
        q = q.where(PriceBar.date >= start)
    if end:
        q = q.where(PriceBar.date <= end)
    bars = session.scalars(q).all()
    return pd.DataFrame(
        {
            "open": [b.open for b in bars],
            "high": [b.high for b in bars],
            "low": [b.low for b in bars],
            "close": [b.close for b in bars],
            "volume": [b.volume for b in bars],
        },
        index=pd.DatetimeIndex([b.date for b in bars]),
    )


def latest_quote(session: Session, inst: Instrument) -> Quote:
    bars = session.scalars(
        select(PriceBar)
        .where(PriceBar.instrument_id == inst.id)
        .order_by(PriceBar.date.desc())
        .limit(2)
    ).all()
    if not bars:
        return Quote(inst.symbol, inst.name, inst.type, available=False)
    last = bars[0]
    prev = bars[1].close if len(bars) > 1 else None
    return Quote(
        inst.symbol,
        inst.name,
        inst.type,
        True,
        last.close,
        prev,
        (last.close / prev - 1) * 100 if prev else None,
        last.date,
        last.fetched_at,
    )


def overview(session: Session) -> list[Quote]:
    out: list[Quote] = []
    for sym in OVERVIEW_SYMBOLS:
        inst = get_instrument(session, sym)
        if inst:
            out.append(latest_quote(session, inst))
    return out


def window_change_pct(close: pd.Series, days: int) -> float | None:
    if len(close) <= days:
        return None
    return float((close.iloc[-1] / close.iloc[-1 - days] - 1) * 100)


def summarise_instrument(session: Session, inst: Instrument) -> dict[str, Any]:
    df = closes_frame(session, inst)
    if df.empty:
        return {"available": False}
    close = df["close"]
    daily = close.pct_change().dropna().tail(20) * 100
    return {
        "available": True,
        "last_close": float(close.iloc[-1]),
        "as_of": df.index[-1].date().isoformat(),
        "change_1d_pct": window_change_pct(close, 1),
        "change_5d_pct": window_change_pct(close, 5),
        "change_20d_pct": window_change_pct(close, 20),
        "typical_daily_move_pct": float(daily.std()) if len(daily) >= 5 else None,
        "bars_available": int(len(close)),
    }
