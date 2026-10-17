"""Shared response helpers. Every data response carries `as_of`; market data also carries
`data_source` and `delay_minutes` (CLAUDE.md section 6)."""

from datetime import datetime
from typing import Any

from ..services.market_data import DELAY_MINUTES, DELAY_NOTE, SOURCE

DISCLAIMER = (
    "Educational information only. Not investment advice. "
    "Consult a SEBI-registered adviser before investing."
)


def iso(dt: datetime | None) -> str | None:
    """Stored datetimes are naive UTC; mark them as such on the way out."""
    return None if dt is None else dt.isoformat() + "Z"


def market_meta(as_of: datetime | None) -> dict[str, Any]:
    return {
        "as_of": iso(as_of),
        "data_source": SOURCE,
        "delay_minutes": DELAY_MINUTES,
        "delay_note": DELAY_NOTE,
    }


def confidence_band(conf: float) -> str:
    """Tag confidence is a rough rule-match strength; show a band, never a precise percent."""
    return "high" if conf >= 0.8 else "medium" if conf >= 0.6 else "low"
