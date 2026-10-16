"""Technical indicators: SMA and RSI. Pure pandas, no external TA library."""
import pandas as pd

from .config import RSI_WINDOW, SMA_WINDOW


def sma(close: pd.Series, window: int = SMA_WINDOW) -> pd.Series:
    """Simple moving average: the plain average of the last `window` closes."""
    return close.rolling(window).mean()


def _wilder_average(x: pd.Series, window: int) -> pd.Series:
    """Wilder smoothing, seeded with the simple average of the first `window` changes
    (the textbook method, so values match charting sites)."""
    seeded = x.copy()
    if len(seeded) <= window:
        return seeded * float("nan")
    seeded.iloc[:window] = float("nan")
    seeded.iloc[window] = x.iloc[1 : window + 1].mean()
    return seeded.ewm(alpha=1 / window, adjust=False).mean()


def rsi(close: pd.Series, window: int = RSI_WINDOW) -> pd.Series:
    """Relative Strength Index (Wilder's smoothing), 0-100."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = _wilder_average(gain, window)
    avg_loss = _wilder_average(loss, window)
    rs = avg_gain / avg_loss
    out = 100 - 100 / (1 + rs)
    # avg_loss == 0 -> only up days -> RSI 100 (division gives inf -> already 100).
    # both zero (flat price) -> NaN -> call it neutral.
    out = out.where(~((avg_gain == 0) & (avg_loss == 0)), 50.0)
    return out


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["sma20"] = sma(df["Close"])
    df["rsi14"] = rsi(df["Close"])
    return df
