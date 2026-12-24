"""Glossary loader. Terms live in app/glossary/terms.yaml and are validated at startup."""

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel

TERMS_PATH = Path(__file__).resolve().parent.parent / "glossary" / "terms.yaml"

REQUIRED_KEYS = {
    "stock",
    "index",
    "nifty",
    "sensex",
    "vix",
    "stop_loss",
    "position_size",
    "diversification",
    "volatility",
    "rsi",
    "moving_average",
    "volume",
    "dividend",
    "pe_ratio",
    "sector",
    "commodity",
    "forex",
    "fii_dii",
    "repo_rate",
    "inflation",
    "earnings",
    "paper_trading",
    "backtest",
    "sample_size",
    "lookahead_bias",
    "priced_in",
}


class GlossaryTerm(BaseModel):
    key: str
    title: str
    plain_explanation: str
    example: str
    related_terms: list[str] = []


@lru_cache
def load_terms() -> dict[str, GlossaryTerm]:
    with TERMS_PATH.open(encoding="utf-8") as fh:
        raw = yaml.safe_load(fh)
    terms = {t.key: t for t in (GlossaryTerm.model_validate(r) for r in raw)}
    missing = REQUIRED_KEYS - terms.keys()
    if missing:
        raise ValueError(f"glossary is missing required terms: {sorted(missing)}")
    for t in terms.values():
        unknown = [r for r in t.related_terms if r not in terms]
        if unknown:
            raise ValueError(f"glossary term {t.key!r} relates to unknown terms {unknown}")
    return terms
