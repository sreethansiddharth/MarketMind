"""Paper trading (CLAUDE.md 7.8). Simulated fills at the last stored close."""

from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Instrument, PaperAccount, PaperPosition, PaperTrade, PriceBar

MIN_NOTE_CHARS = 10


class PaperError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


@dataclass
class PositionView:
    symbol: str
    name: str
    qty: int
    avg_price: float
    last_close: float | None
    market_value: float | None
    unrealised_pnl: float | None
    as_of: date | None


@dataclass
class AccountView:
    account: PaperAccount
    positions: list[PositionView]
    total_value: float
    pnl: float
    pnl_pct: float
    as_of: date | None
    unpriced: list[str]


def create_account(
    session: Session, name: str, starting_cash: float, max_loss_pct: float
) -> PaperAccount:
    if starting_cash <= 0:
        raise PaperError(422, "invalid_cash", "Starting cash must be greater than zero.")
    acct = PaperAccount(
        name=name.strip() or "My paper account",
        starting_cash=starting_cash,
        cash=starting_cash,
        max_loss_pct=max_loss_pct,
    )
    session.add(acct)
    session.commit()
    return acct


def _last_bar(session: Session, instrument_id: int) -> PriceBar | None:
    return session.scalar(
        select(PriceBar)
        .where(PriceBar.instrument_id == instrument_id)
        .order_by(PriceBar.date.desc())
        .limit(1)
    )


def account_view(session: Session, account_id: int) -> AccountView:
    acct = session.get(PaperAccount, account_id)
    if acct is None:
        raise PaperError(404, "not_found", "Paper account not found.")
    views: list[PositionView] = []
    unpriced: list[str] = []
    total = acct.cash
    dates: list[date] = []
    for pos in acct.positions:
        if pos.qty == 0:
            continue
        bar = _last_bar(session, pos.instrument_id)
        if bar is None:
            unpriced.append(pos.instrument.symbol)
            views.append(
                PositionView(
                    pos.instrument.symbol,
                    pos.instrument.name,
                    pos.qty,
                    pos.avg_price,
                    None,
                    None,
                    None,
                    None,
                )
            )
            continue
        value = pos.qty * bar.close
        total += value
        dates.append(bar.date)
        views.append(
            PositionView(
                pos.instrument.symbol,
                pos.instrument.name,
                pos.qty,
                pos.avg_price,
                bar.close,
                value,
                value - pos.qty * pos.avg_price,
                bar.date,
            )
        )
    pnl = total - acct.starting_cash
    return AccountView(
        acct,
        views,
        total,
        pnl,
        pnl / acct.starting_cash * 100,
        min(dates) if dates else None,
        unpriced,
    )


def place_trade(
    session: Session,
    account_id: int,
    inst: Instrument,
    side: str,
    qty: int,
    reason_note: str,
    stop_loss_price: float | None,
    slippage_pct: float,
) -> PaperTrade:
    acct = session.get(PaperAccount, account_id)
    if acct is None:
        raise PaperError(404, "not_found", "Paper account not found.")
    if side not in ("buy", "sell"):
        raise PaperError(422, "invalid_side", "Side must be 'buy' or 'sell'.")
    if qty <= 0:
        raise PaperError(422, "invalid_qty", "Quantity must be a positive whole number.")
    note = reason_note.strip()
    if len(note) < MIN_NOTE_CHARS:
        raise PaperError(
            422,
            "reason_required",
            f"Write a reason for this trade (at least {MIN_NOTE_CHARS} characters). "
            "Explaining your thinking is the point of paper trading.",
        )
    bar = _last_bar(session, inst.id)
    if bar is None:
        raise PaperError(
            409, "no_price", f"No price data is available for {inst.symbol} right now."
        )
    slip = slippage_pct / 100
    price = bar.close * (1 + slip) if side == "buy" else bar.close * (1 - slip)
    risk_amount: float | None = None

    pos = session.get(PaperPosition, (acct.id, inst.id))
    if side == "buy":
        cost = price * qty
        if cost > acct.cash + 1e-9:
            raise PaperError(
                409,
                "insufficient_cash",
                f"Not enough cash: this trade costs ₹{cost:,.2f} but you have ₹{acct.cash:,.2f}.",
            )
        if stop_loss_price is not None:
            if stop_loss_price <= 0 or stop_loss_price >= price:
                raise PaperError(
                    422, "invalid_stop", "For a buy, the stop-loss must be below the fill price."
                )
            risk_amount = (price - stop_loss_price) * qty
            equity = account_view(session, acct.id).total_value
            limit = equity * acct.max_loss_pct / 100
            if risk_amount > limit + 1e-9:
                raise PaperError(
                    409,
                    "risk_limit_exceeded",
                    f"This trade risks ₹{risk_amount:,.2f} if the stop is hit, above your "
                    f"{acct.max_loss_pct:g}% per-trade limit (₹{limit:,.2f}). Reduce the quantity "
                    "or move the stop closer.",
                )
        acct.cash -= cost
        if pos is None:
            pos = PaperPosition(account_id=acct.id, instrument_id=inst.id, qty=0, avg_price=0.0)
            session.add(pos)
        total_qty = pos.qty + qty
        pos.avg_price = (pos.avg_price * pos.qty + cost) / total_qty
        pos.qty = total_qty
    else:
        if pos is None or pos.qty < qty:
            held = pos.qty if pos else 0
            raise PaperError(
                409,
                "insufficient_shares",
                f"You hold {held} share(s) of {inst.symbol}; cannot sell {qty}.",
            )
        acct.cash += price * qty
        pos.qty -= qty

    trade = PaperTrade(
        account_id=acct.id,
        instrument_id=inst.id,
        side=side,
        qty=qty,
        price=price,
        reason_note=note,
        risk_amount=risk_amount,
        stop_loss_price=stop_loss_price,
        price_as_of=bar.date,
    )
    session.add(trade)
    session.commit()
    return trade
