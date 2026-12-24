from fastapi import APIRouter
from sqlalchemy import select

from ..config import get_settings
from ..deps import DbSession
from ..models import PaperTrade
from ..schemas.common import DISCLAIMER, iso
from ..schemas.requests import CreateAccountRequest, TradeRequest
from ..services import market_data as md
from ..services import paper
from .errors import ApiError

router = APIRouter(prefix="/paper", tags=["paper trading"])
SIM_NOTE = (
    "Simulated trading with pretend money. Fills use the last stored daily close "
    "(not a live price) plus any configured slippage."
)


def _guard(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except paper.PaperError as exc:
        raise ApiError(exc.status, exc.code, exc.message) from exc


def _trade_dict(t: PaperTrade) -> dict:
    return {
        "id": t.id,
        "symbol": t.instrument.symbol,
        "name": t.instrument.name,
        "side": t.side,
        "qty": t.qty,
        "price": t.price,
        "value": t.price * t.qty,
        "executed_at": iso(t.executed_at),
        "price_as_of": t.price_as_of.isoformat() if t.price_as_of else None,
        "reason_note": t.reason_note,
        "stop_loss_price": t.stop_loss_price,
        "risk_amount": t.risk_amount,
    }


def _account_dict(session, account_id: int) -> dict:
    v = _guard(paper.account_view, session, account_id)
    a = v.account
    return {
        "as_of": v.as_of.isoformat() if v.as_of else None,
        "id": a.id,
        "name": a.name,
        "starting_cash": a.starting_cash,
        "cash": a.cash,
        "max_loss_pct": a.max_loss_pct,
        "total_value": v.total_value,
        "pnl": v.pnl,
        "pnl_pct": v.pnl_pct,
        "positions": [
            p.__dict__ | {"as_of": p.as_of.isoformat() if p.as_of else None} for p in v.positions
        ],
        "unpriced_symbols": v.unpriced,
        "note": SIM_NOTE,
        "disclaimer": DISCLAIMER,
    }


@router.post("/accounts", status_code=201)
def create_account(session: DbSession, body: CreateAccountRequest):
    s = get_settings()
    acct = _guard(
        paper.create_account,
        session,
        body.name,
        body.starting_cash if body.starting_cash is not None else s.default_paper_cash,
        body.max_loss_pct if body.max_loss_pct is not None else s.max_loss_per_trade_pct,
    )
    return _account_dict(session, acct.id)


@router.get("/accounts/{account_id}")
def get_account(session: DbSession, account_id: int):
    return _account_dict(session, account_id)


@router.post("/accounts/{account_id}/trades", status_code=201)
def place_trade(session: DbSession, account_id: int, body: TradeRequest):
    inst = md.get_instrument(session, body.symbol)
    if inst is None:
        raise ApiError(404, "not_found", f"Unknown symbol {body.symbol!r}.")
    trade = _guard(
        paper.place_trade,
        session,
        account_id,
        inst,
        body.side.lower(),
        body.qty,
        body.reason_note,
        body.stop_loss_price,
        get_settings().paper_slippage_pct,
    )
    return {
        "trade": _trade_dict(trade),
        "account": _account_dict(session, account_id),
        "note": SIM_NOTE,
    }


@router.get("/accounts/{account_id}/trades")
def list_trades(session: DbSession, account_id: int):
    _guard(paper.account_view, session, account_id)
    rows = session.scalars(
        select(PaperTrade).where(PaperTrade.account_id == account_id).order_by(PaperTrade.id.desc())
    ).all()
    return {
        "as_of": iso(rows[0].executed_at) if rows else None,
        "items": [_trade_dict(t) for t in rows],
        "note": SIM_NOTE,
    }
