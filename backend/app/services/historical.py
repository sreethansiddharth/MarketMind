"""Historical reaction lookup (CLAUDE.md 7.5).

Lookahead rule: an event is anchored to the first trading day STRICTLY AFTER the event's
date. The return is measured from that day's close to the close `horizon` trading days
later. Nothing at or before the event date is used as the starting point, and nothing
after the end of the window can affect the result.
"""

import statistics
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..models import HistoricalStudy, Instrument, PriceBar
from ..models.core import utcnow

METHOD_VERSION = "v1"
MIN_EPISODES = 5
HORIZONS = (1, 5, 20)
LIMITS_SENTENCE = "Past reactions do not predict future moves."
DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Reaction:
    event_date: date
    anchor: date
    end: date
    ret: float


@dataclass
class Summary:
    n_episodes: int
    median_return: float | None
    pct_positive: float | None
    min_return: float | None
    max_return: float | None
    too_few: bool
    note: str
    episodes: list[dict[str, Any]] = field(default_factory=list)


def anchor_trading_day(index: pd.DatetimeIndex, event_ts: datetime) -> pd.Timestamp | None:
    """First trading day strictly after the event's calendar date, or None if not in data."""
    event_day = pd.Timestamp(event_ts.date())
    if len(index) == 0 or event_day < index[0]:
        return None
    pos = index.searchsorted(event_day, side="right")
    if pos >= len(index):
        return None
    return index[pos]


def reaction_return(closes: pd.Series, event_ts: datetime, horizon: int) -> Reaction | None:
    """Return after `horizon` trading days, or None when the data cannot cover the window."""
    closes = closes.dropna().sort_index()
    anchor = anchor_trading_day(pd.DatetimeIndex(closes.index), event_ts)
    if anchor is None:
        return None
    i = closes.index.get_loc(anchor)
    if not isinstance(i, int) or i + horizon >= len(closes):
        return None
    start, end = float(closes.iloc[i]), float(closes.iloc[i + horizon])
    if start <= 0:
        return None
    return Reaction(
        event_date=event_ts.date(),
        anchor=anchor.date(),
        end=closes.index[i + horizon].date(),
        ret=end / start - 1,
    )


def summarise(reactions: list[Reaction | None]) -> Summary:
    rs = [r for r in reactions if r is not None]
    n = len(rs)
    episodes = [
        {
            "event_date": r.event_date.isoformat(),
            "start": r.anchor.isoformat(),
            "end": r.end.isoformat(),
            "return": r.ret,
        }
        for r in rs
    ]
    if n < MIN_EPISODES:
        return Summary(
            n_episodes=n,
            median_return=None,
            pct_positive=None,
            min_return=None,
            max_return=None,
            too_few=True,
            episodes=episodes,
            note=f"Too few past episodes to say anything useful (n={n}, need at least "
            f"{MIN_EPISODES}). {LIMITS_SENTENCE}",
        )
    rets = [r.ret for r in rs]
    return Summary(
        n_episodes=n,
        median_return=statistics.median(rets),
        pct_positive=100.0 * sum(1 for x in rets if x > 0) / n,
        min_return=min(rets),
        max_return=max(rets),
        too_few=False,
        episodes=episodes,
        note=f"Based on {n} past episodes. {LIMITS_SENTENCE}",
    )


# ---- DB-backed rebuild -------------------------------------------------------------


def load_yaml(name: str) -> Any:
    with (DATA_DIR / name).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def target_symbol_map() -> dict[str, dict[str, str]]:
    targets: dict[str, dict[str, str]] = load_yaml("targets.yaml")
    return targets


def _closes(session: Session, symbol: str) -> pd.Series | None:
    inst = session.scalar(select(Instrument).where(Instrument.symbol == symbol))
    if inst is None:
        return None
    rows = session.execute(
        select(PriceBar.date, PriceBar.close)
        .where(PriceBar.instrument_id == inst.id)
        .order_by(PriceBar.date)
    ).all()
    if not rows:
        return None
    return pd.Series([r[1] for r in rows], index=pd.DatetimeIndex([r[0] for r in rows]))


def rebuild_studies(session: Session) -> int:
    """Recompute every HistoricalStudy row from stored prices. Returns rows written."""
    episodes = load_yaml("episodes.yaml")
    targets = target_symbol_map()
    session.execute(delete(HistoricalStudy))
    written = 0
    now = utcnow()
    for event_type, spec in episodes.items():
        dates = [datetime.fromisoformat(str(e["date"])) for e in spec["episodes"]]
        for key, target in targets.items():
            closes = _closes(session, target["symbol"])
            if closes is None:
                continue  # no price data: skip visibly rather than invent numbers
            for h in HORIZONS:
                s = summarise([reaction_return(closes, d, h) for d in dates])
                session.add(
                    HistoricalStudy(
                        event_type=event_type,
                        instrument_or_sector=key,
                        horizon_days=h,
                        n_episodes=s.n_episodes,
                        median_return=s.median_return,
                        pct_positive=s.pct_positive,
                        min_return=s.min_return,
                        max_return=s.max_return,
                        episodes=s.episodes,
                        computed_at=now,
                        method_version=METHOD_VERSION,
                    )
                )
                written += 1
    session.commit()
    return written
