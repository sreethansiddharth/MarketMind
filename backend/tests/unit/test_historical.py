"""Historical-reaction maths on a synthetic series with hand-checkable numbers."""

from datetime import date, datetime

import pandas as pd
import pytest

from app.services.historical import (
    MIN_EPISODES,
    anchor_trading_day,
    reaction_return,
    summarise,
)


@pytest.fixture
def closes() -> pd.Series:
    # 60 business days starting Mon 2024-01-01, close = 100 + day index
    idx = pd.bdate_range("2024-01-01", periods=60)
    return pd.Series([100.0 + i for i in range(60)], index=idx)


def test_anchor_is_next_trading_day_not_event_day(closes):
    # Event on Wed 2024-01-03: first article timestamp -> reaction measured from NEXT day.
    assert anchor_trading_day(closes.index, datetime(2024, 1, 3, 9, 0)) == pd.Timestamp(
        "2024-01-04"
    )


def test_anchor_skips_weekend(closes):
    # Saturday 2024-01-06 -> Monday 2024-01-08
    assert anchor_trading_day(closes.index, datetime(2024, 1, 6, 12, 0)) == pd.Timestamp(
        "2024-01-08"
    )


def test_exact_returns(closes):
    ev = datetime(2024, 1, 3, 10, 0)  # anchor 2024-01-04 = index 3 -> close 103
    r1 = reaction_return(closes, ev, 1)
    r5 = reaction_return(closes, ev, 5)
    assert r1 is not None and r5 is not None
    assert r1.anchor == date(2024, 1, 4)
    assert r1.ret == pytest.approx(104 / 103 - 1)
    assert r5.ret == pytest.approx(108 / 103 - 1)
    assert r5.end == date(2024, 1, 11)


def test_not_enough_future_data_returns_none(closes):
    assert reaction_return(closes, datetime(2024, 3, 20), 5) is None


def test_event_before_data_returns_none(closes):
    assert reaction_return(closes, datetime(2023, 6, 1), 1) is None


def test_lookahead_guard_data_after_horizon_cannot_change_result(closes):
    ev = datetime(2024, 1, 3, 10, 0)
    base = reaction_return(closes, ev, 5)
    tampered = closes.copy()
    tampered.loc[tampered.index > pd.Timestamp("2024-01-11")] = 9999.0  # after the window
    assert reaction_return(tampered, ev, 5) == base


def test_lookahead_guard_event_day_close_is_never_used(closes):
    ev = datetime(2024, 1, 3, 10, 0)
    base = reaction_return(closes, ev, 5)
    tampered = closes.copy()
    tampered.loc[pd.Timestamp("2024-01-03")] = 1.0  # the event day itself
    tampered.loc[pd.Timestamp("2024-01-02")] = 1.0
    assert reaction_return(tampered, ev, 5) == base


def test_summary_stats_exact(closes):
    events = [datetime(2024, 1, d, 10) for d in (2, 3, 4, 5, 8)]
    results = [reaction_return(closes, e, 1) for e in events]
    s = summarise([r for r in results if r])
    assert s.n_episodes == 5
    assert s.pct_positive == 100.0
    assert s.too_few is False
    rets = sorted(r.ret for r in results if r)
    assert s.median_return == pytest.approx(rets[2])
    assert s.min_return == pytest.approx(rets[0])
    assert s.max_return == pytest.approx(rets[-1])


def test_too_few_episodes_hides_stats(closes):
    r = reaction_return(closes, datetime(2024, 1, 3, 10), 1)
    s = summarise([r])
    assert s.n_episodes == 1 < MIN_EPISODES
    assert s.too_few is True
    assert s.median_return is None and s.pct_positive is None
    assert "too few" in s.note.lower()


def test_mixed_signs_pct_positive():
    idx = pd.bdate_range("2024-01-01", periods=30)
    vals = [100, 101, 99, 100, 98, 99, 97, 98, 100, 101] + [101] * 20
    c = pd.Series(vals, index=idx, dtype=float)
    res = [reaction_return(c, datetime(2024, 1, d, 9), 1) for d in (1, 2, 3, 4, 5)]
    s = summarise([r for r in res if r])
    assert s.n_episodes == 5
    assert 0 < s.pct_positive < 100
