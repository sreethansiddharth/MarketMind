from pydantic import BaseModel, Field


class PositionSizeRequest(BaseModel):
    capital: float
    max_loss_pct: float
    entry_price: float
    stop_loss_price: float | None = None


class CreateAccountRequest(BaseModel):
    name: str = Field(default="My paper account", max_length=80)
    starting_cash: float | None = None
    max_loss_pct: float | None = None


class TradeRequest(BaseModel):
    symbol: str
    side: str
    qty: int
    reason_note: str
    stop_loss_price: float | None = None
