import pandas as pd
from app.indicators import rsi, sma


def test_sma_is_plain_average():
    s = pd.Series(range(1, 31), dtype=float)
    assert sma(s, 20).iloc[-1] == sum(range(11, 31)) / 20
    assert pd.isna(sma(s, 20).iloc[18])  # not enough data yet


def test_rsi_extremes():
    up = pd.Series(range(1, 60), dtype=float)
    assert rsi(up).iloc[-1] == 100
    down = pd.Series(range(60, 1, -1), dtype=float)
    assert rsi(down).iloc[-1] == 0
    flat = pd.Series([10.0] * 40)
    assert rsi(flat).iloc[-1] == 50


def test_rsi_known_value():
    # Classic Wilder textbook series (StockCharts RSI example); RSI ~ 70.5 at 15th close
    closes = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84,
              46.08, 45.89, 46.03, 45.61, 46.28, 46.28]
    assert abs(rsi(pd.Series(closes)).iloc[-1] - 70.46) < 1.0
