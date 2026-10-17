"""Impact map (CLAUDE.md 7.4): curated event -> market/sector links, each with a reason."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ImpactRule
from .historical import load_yaml, target_symbol_map

ARROWS = {"up": "▲ up", "down": "▼ down", "mixed": "↔ mixed"}
PRICED_IN_CAVEAT = (
    "If the news was widely expected, the market may have already moved (it may be 'priced in'), "
    "so the move after the headline can be smaller or even the opposite."
)


@dataclass(frozen=True)
class ImpactEdge:
    target: str
    label: str
    direction: str
    direction_label: str
    rationale: str
    source_url: str


def seed_impact_rules(session: Session) -> int:
    """Insert or update curated rules from data/impact_rules.yaml. Idempotent."""
    rules: list[dict[str, Any]] = load_yaml("impact_rules.yaml")
    targets = target_symbol_map()
    n = 0
    for r in rules:
        if r["target"] not in targets:
            raise ValueError(f"impact rule refers to unknown target {r['target']!r}")
        row = session.scalar(
            select(ImpactRule).where(
                ImpactRule.event_type == r["event_type"],
                ImpactRule.instrument_or_sector == r["target"],
            )
        )
        if row is None:
            row = ImpactRule(event_type=r["event_type"], instrument_or_sector=r["target"])
            session.add(row)
        row.direction, row.rationale, row.source_url = (
            r["direction"],
            r["rationale"],
            r["source_url"],
        )
        n += 1
    session.commit()
    return n


def impact_for(session: Session, event_type: str) -> list[ImpactEdge]:
    targets = target_symbol_map()
    rows = session.scalars(
        select(ImpactRule).where(ImpactRule.event_type == event_type).order_by(ImpactRule.id)
    ).all()
    return [
        ImpactEdge(
            target=r.instrument_or_sector,
            label=targets.get(r.instrument_or_sector, {}).get("label", r.instrument_or_sector),
            direction=r.direction,
            direction_label=ARROWS.get(r.direction, r.direction),
            rationale=r.rationale,
            source_url=r.source_url,
        )
        for r in rows
    ]
