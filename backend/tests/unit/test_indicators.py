import numpy as np
import pandas as pd
import pytest

from app.services import indicators as ind

# Classic worked example (Wilder / StockCharts): 14-period RSI first value ~70.46 for this series.
WILDER = [
    44.34,
    44.09,
    44.15,
    43.61,
    44.33,
    44.83,
    45.10,
    45.42,
    45.84,
    46.08,
    45.89,
    46.03,
    45.61,
    46.28,
    46.28,
]


def test_rsi_matches_textbook_value():
    s = pd.Series(WILDER)
    out = ind.rsi(s, 14)
    assert out.iloc[:14].isna().all()
    assert out.iloc[14] == pytest.approx(70.46, abs=0.1)


def test_rsi_only_up_is_100_and_flat_is_50():
    assert ind.rsi(pd.Series(np.arange(1.0, 40.0)), 14).iloc[-1] == 100
    assert ind.rsi(pd.Series([10.0] * 40), 14).iloc[-1] == 50


def test_sma_exact():
    s = pd.Series([1.0, 2, 3, 4, 5])
    assert ind.sma(s, 3).tolist()[2:] == [2.0, 3.0, 4.0]


def test_volume_vs_average_excludes_today():
    v = pd.Series([10.0] * 20 + [30.0])
    assert ind.volume_vs_average(v, 20).iloc[-1] == 3.0


def test_volatility_zero_for_constant_growth():
    s = pd.Series(100 * 1.01 ** np.arange(40))
    assert ind.volatility(s, 20).iloc[-1] == pytest.approx(0, abs=1e-9)


def test_every_indicator_has_plain_language_text():
    for info in ind.INDICATORS.values():
        assert info.meaning and info.limits and info.glossary_key
