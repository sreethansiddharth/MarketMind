"""Idempotent startup seeding: instruments, impact rules, glossary validation."""

from sqlalchemy.orm import Session

from . import impact_map, market_data
from .glossary import load_terms


def seed_all(session: Session) -> dict[str, list[str]]:
    load_terms()  # validates terms.yaml; fails fast with a clear message
    aliases = market_data.seed_instruments(session)
    impact_map.seed_impact_rules(session)
    return aliases
