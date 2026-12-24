"""Technical indicators (CLAUDE.md 7.6). Hand-written pandas, no external TA library.

Each indicator carries a plain-language `meaning` and `limits` so the UI never shows a
bare number. None of these is a buy/sell signal.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd


def sma(close: pd.Series, window: int) -> pd.Series:
    """Simple moving average: plain average of the last `window` closes."""
    return close.rolling(window).mean()


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Relative Strength Index with Wilder smoothing, seeded by the simple average of the
    first `window` changes (textbook method, matches charting sites)."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    def wilder(x: pd.Series) -> pd.Series:
        out = pd.Series(np.nan, index=x.index, dtype=float)
        if len(x) <= window:
            return out
        out.iloc[window] = x.iloc[1 : window + 1].mean()
        for i in range(window + 1, len(x)):
            out.iloc[i] = (out.iloc[i - 1] * (window - 1) + x.iloc[i]) / window
        return out

    avg_gain, avg_loss = wilder(gain), wilder(loss)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = avg_gain / avg_loss
        values = 100 - 100 / (1 + rs)
    values = values.where(avg_loss != 0, 100.0)  # only up-days -> 100
    flat = (avg_gain == 0) & (avg_loss == 0)
    values = values.where(~flat, 50.0)  # flat price -> neutral
    return values.where(avg_gain.notna())


def volume_vs_average(volume: pd.Series, window: int = 20) -> pd.Series:
    """Today's volume divided by the average of the previous `window` days (excluding today)."""
    prev_avg = volume.shift(1).rolling(window).mean()
    return volume / prev_avg


def volatility(close: pd.Series, window: int = 20) -> pd.Series:
    """Standard deviation of daily percentage returns over `window` days, in percent."""
    return close.pct_change().rolling(window).std() * 100


@dataclass(frozen=True)
class IndicatorInfo:
    name: str
    title: str
    unit: str
    meaning: str
    limits: str
    glossary_key: str
    default_period: int | None


INDICATORS: dict[str, IndicatorInfo] = {
    "rsi": IndicatorInfo(
        "rsi",
        "RSI",
        "0-100",
        "Compares recent up-days with recent down-days. Above 70 is called 'overbought' "
        "(rose a lot recently), below 30 'oversold' (fell a lot recently).",
        "In a strong trend RSI can stay above 70 or below 30 for weeks. It describes the past "
        "and is not a signal to buy or sell.",
        "rsi",
        14,
    ),
    "sma": IndicatorInfo(
        "sma",
        "Moving average",
        "₹",
        "The average closing price over the last N days. Price above it means the stock has "
        "risen lately; below means it has fallen lately.",
        "It lags: it only turns after the price has already moved. In choppy markets, price "
        "crosses it back and forth without a real trend.",
        "moving_average",
        50,
    ),
    "volume": IndicatorInfo(
        "volume",
        "Volume vs 20-day average",
        "x average",
        "Today's trading volume compared with the usual level. "
        "1.0 is normal; 2.0 is twice as busy.",
        "High volume shows many people traded, not whether they were right. Results days and "
        "index rebalancing days spike volume for ordinary reasons.",
        "volume_vs_average",
        20,
    ),
    "volatility": IndicatorInfo(
        "volatility",
        "20-day volatility",
        "% per day",
        "The typical size of a daily move over the last 20 days. 2% means days of roughly "
        "±2% have been common recently.",
        "Measures bumpiness, not direction. Calm periods can end suddenly.",
        "volatility",
        20,
    ),
}


def series_for(name: str, df: pd.DataFrame, period: int | None) -> pd.Series:
    """Compute one indicator series from a frame with close (and volume) columns."""
    info = INDICATORS[name]
    p = period or info.default_period or 14
    if name == "rsi":
        return rsi(df["close"], p)
    if name == "sma":
        return sma(df["close"], p)
    if name == "volume":
        return volume_vs_average(df["volume"], p)
    return volatility(df["close"], p)


def latest(s: pd.Series) -> float | None:
    s = s.dropna()
    return float(s.iloc[-1]) if len(s) else None
