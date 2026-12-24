"""Position sizing (CLAUDE.md 7.7). Pure computation, nothing is stored.

Decimal is used internally so values like 1000 / 7 floor exactly.
"""

from dataclasses import dataclass, field
from decimal import ROUND_FLOOR, Decimal

LARGE_POSITION_PCT = Decimal(25)
TIGHT_STOP_PCT = Decimal("0.5")


class RiskInputError(ValueError):
    """Invalid calculator input; the API maps this to HTTP 422."""


@dataclass
class PositionSize:
    risk_amount: float
    per_share_risk: float | None = None
    max_shares: int | None = None
    position_value: float | None = None
    position_pct_of_capital: float | None = None
    warnings: list[str] = field(default_factory=list)


def _d(x: float | int) -> Decimal:
    return Decimal(str(x))


def position_size(
    capital: float,
    max_loss_pct: float,
    entry_price: float,
    stop_loss_price: float | None,
) -> PositionSize:
    """Long positions only (v1): the stop must be below the entry."""
    if capital <= 0:
        raise RiskInputError("Capital must be greater than zero.")
    if not 0 < max_loss_pct <= 100:
        raise RiskInputError("Max loss per trade must be between 0 and 100 percent.")
    if entry_price <= 0:
        raise RiskInputError("Entry price must be greater than zero.")

    cap, entry = _d(capital), _d(entry_price)
    risk_amount = cap * _d(max_loss_pct) / 100

    if stop_loss_price is None:
        return PositionSize(
            risk_amount=float(risk_amount),
            warnings=[
                "Without a stop-loss, your loss on this trade is not limited. "
                "A share count cannot be worked out without one."
            ],
        )

    if stop_loss_price <= 0:
        raise RiskInputError("Stop-loss price must be greater than zero.")
    stop = _d(stop_loss_price)
    if stop == entry:
        raise RiskInputError("Stop-loss equals the entry price, so the risk per share is zero.")
    if stop > entry:
        raise RiskInputError("For a buy, the stop-loss must be below the entry price.")

    per_share = entry - stop
    max_shares = int((risk_amount / per_share).to_integral_value(rounding=ROUND_FLOOR))
    value = max_shares * entry
    pct = value / cap * 100

    warnings: list[str] = []
    if pct > LARGE_POSITION_PCT:
        warnings.append("This position is large relative to your capital.")
    if value > cap:
        warnings.append(
            "This position would cost more than your total capital, so you could not buy it "
            "without borrowing. A stop this close to the entry makes the share count very large."
        )
    if per_share / entry * 100 < TIGHT_STOP_PCT:
        warnings.append("Your stop is very close; normal price moves may trigger it.")
    if max_shares == 0:
        warnings.append("Your risk budget is not enough for even one share at this stop distance.")
    return PositionSize(
        risk_amount=float(risk_amount),
        per_share_risk=float(per_share),
        max_shares=max_shares,
        position_value=float(value),
        position_pct_of_capital=float(pct),
        warnings=warnings,
    )
