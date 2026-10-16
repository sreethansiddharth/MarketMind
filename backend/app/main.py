"""MarketMind Lite API."""
import math
import time

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from .config import CACHE_TTL_SECONDS, HISTORY_DAYS_RETURNED, STOCKS
from .data import fetch_history
from .llm import explain
from .news import fetch_news
from .indicators import add_indicators
from .signal import compute_signal

app = FastAPI(title="MarketMind Lite")
_cache: dict[str, tuple[float, dict]] = {}
_full_cache: dict[str, tuple[float, dict]] = {}


def _num(x, nd=2):
    """float -> rounded float, NaN -> None (NaN is not valid JSON)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return None
    return round(float(x), nd)


def build_stock_data(ticker: str) -> dict:
    df, source = fetch_history(ticker)
    df = add_indicators(df)
    last = df.iloc[-1]
    close = df["Close"]
    pct = lambda n: _num((close.iloc[-1] / close.iloc[-1 - n] - 1) * 100) if len(close) > n else None
    return {
        "ticker": ticker,
        "name": STOCKS[ticker],
        "data_source": source,  # "yfinance" (live) or "sample" (offline fallback)
        "as_of": df.index[-1].strftime("%Y-%m-%d"),
        "price": {"latest": _num(last["Close"]), "change_1d_pct": pct(1), "change_30d_pct": pct(30)},
        "indicators": {"sma20": _num(last["sma20"]), "rsi14": _num(last["rsi14"])},
        "signal": compute_signal(float(last["Close"]), _num(last["sma20"]), _num(last["rsi14"])),
        "history": [
            {"date": d.strftime("%Y-%m-%d"), "close": _num(r.Close), "sma20": _num(r.sma20)}
            for d, r in df.tail(HISTORY_DAYS_RETURNED).iterrows()
        ],
    }


def get_stock_data(ticker: str) -> dict:
    hit = _cache.get(ticker)
    if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
        return hit[1]
    data = build_stock_data(ticker)
    _cache[ticker] = (time.time(), data)
    return data


def get_full(ticker: str) -> dict:
    """Stock data + news + explanation. Cached together so repeat clicks are instant."""
    hit = _full_cache.get(ticker)
    if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
        return hit[1]
    data = dict(get_stock_data(ticker))
    data["news"] = fetch_news(ticker)
    data["explanation"] = explain(data, data["news"])
    _full_cache[ticker] = (time.time(), data)
    return data


def _validate(ticker: str) -> str:
    t = ticker.upper()
    if t not in STOCKS:
        raise HTTPException(404, f"Unsupported ticker '{ticker}'. Try: {', '.join(STOCKS)}")
    return t


@app.get("/stocks")
def list_stocks():
    return [{"ticker": t, "name": n} for t, n in STOCKS.items()]


@app.get("/stock/{ticker}")
def stock(ticker: str, explain: bool = True):
    """explain=false skips news + LLM (fast path: prices, indicators, signal only)."""
    t = _validate(ticker)
    return get_full(t) if explain else get_stock_data(t)


@app.get("/watchlist")
def watchlist():
    """One-line summary per stock (no news/LLM, so it is fast and free)."""
    rows = []
    for t, name in STOCKS.items():
        d = get_stock_data(t)
        rows.append({"ticker": t, "name": name, "price": d["price"]["latest"],
                     "change_1d_pct": d["price"]["change_1d_pct"], "rsi14": d["indicators"]["rsi14"],
                     "label": d["signal"]["label"], "data_source": d["data_source"]})
    return rows


FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(FRONTEND)
