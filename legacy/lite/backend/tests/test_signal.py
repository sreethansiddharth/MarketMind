import pytest
from app.signal import compute_signal


@pytest.mark.parametrize("price,sma,rsi,score,label", [
    (110, 100, 50, 1, "positive"),   # above average, RSI normal
    (90, 100, 50, -1, "negative"),   # below average, RSI normal
    (100, 100, 50, 0, "neutral"),
    (110, 100, 75, 0, "neutral"),    # uptrend but overbought -> cancel
    (90, 100, 25, 0, "neutral"),     # downtrend but oversold -> cancel
    (90, 100, 75, -2, "negative"),
    (110, 100, 25, 2, "positive"),
    (110, 100, 70, 1, "positive"),   # 70 exactly is NOT overbought
    (90, 100, 30, -1, "negative"),   # 30 exactly is NOT oversold
    (100, None, None, 0, "neutral"), # missing data degrades gracefully
])
def test_signal(price, sma, rsi, score, label):
    s = compute_signal(price, sma, rsi)
    assert (s["score"], s["label"]) == (score, label)
