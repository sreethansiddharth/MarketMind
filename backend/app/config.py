"""Fixed stock universe and tunable constants (kept in one place on purpose)."""
import os

STOCKS = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "GOOGL": "Alphabet (Google)",
    "AMZN": "Amazon",
    "TSLA": "Tesla",
    "NVDA": "NVIDIA",
    "META": "Meta Platforms",
    "JPM": "JPMorgan Chase",
}

SMA_WINDOW = 20
RSI_WINDOW = 14
RSI_OVERBOUGHT = 70
RSI_OVERSOLD = 30

HISTORY_DAYS_RETURNED = 120   # how many days of chart data the API returns
CACHE_TTL_SECONDS = 15 * 60   # recompute at most every 15 minutes per ticker

LLM_MODEL = os.environ.get("MARKETMIND_MODEL", "claude-haiku-5-5")
