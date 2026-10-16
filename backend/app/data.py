"""Price data: yfinance first, deterministic sample data if Yahoo is unreachable.

The fallback exists so the demo never crashes on bad conference wifi. Every
response says which source was used (`data_source`), and the UI shows it.
"""
import logging
import zlib

import numpy as np
import pandas as pd

log = logging.getLogger("marketmind.data")

_SAMPLE_START = {"AAPL": 170, "MSFT": 380, "GOOGL": 140, "AMZN": 150,
                 "TSLA": 220, "NVDA": 480, "META": 330, "JPM": 160}


def _sample_history(ticker: str, days: int = 260) -> pd.DataFrame:
    """Seeded random walk. Same ticker -> same curve, so demos are repeatable."""
    rng = np.random.default_rng(zlib.crc32(ticker.encode()))
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    rets = rng.normal(0.0004, 0.018, size=days)
    prices = _SAMPLE_START.get(ticker, 100) * np.exp(np.cumsum(rets))
    return pd.DataFrame({"Close": prices}, index=idx)


def fetch_history(ticker: str) -> tuple[pd.DataFrame, str]:
    """Return (DataFrame with a 'Close' column indexed by date, source name)."""
    try:
        import yfinance as yf

        df = yf.Ticker(ticker).history(period="1y", interval="1d", timeout=10)
        df = df[["Close"]].dropna()
        if len(df) < 40:
            raise ValueError(f"only {len(df)} rows returned")
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        return df, "yfinance"
    except Exception as exc:  # network down, rate limited, bad ticker...
        log.warning("yfinance failed for %s (%s); using sample data", ticker, exc)
        return _sample_history(ticker), "sample"
