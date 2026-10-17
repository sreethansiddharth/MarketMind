from fastapi import APIRouter

from ..schemas.common import DISCLAIMER
from ..schemas.requests import PositionSizeRequest
from ..services.risk import RiskInputError, position_size
from .errors import ApiError

router = APIRouter(prefix="/risk", tags=["risk"])


@router.post("/position-size")
def calc_position_size(body: PositionSizeRequest):
    """Pure computation: nothing is stored. A planning aid, not a recommendation."""
    try:
        r = position_size(body.capital, body.max_loss_pct, body.entry_price, body.stop_loss_price)
    except RiskInputError as exc:
        raise ApiError(422, "invalid_input", str(exc)) from exc
    return {
        **r.__dict__,
        "formulas": {
            "risk_amount": "capital × max_loss_pct / 100",
            "per_share_risk": "|entry_price − stop_loss_price|",
            "max_shares": "floor(risk_amount / per_share_risk)",
            "position_value": "max_shares × entry_price",
            "position_pct_of_capital": "position_value / capital × 100",
        },
        "disclaimer": DISCLAIMER,
    }
