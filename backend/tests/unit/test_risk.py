import pytest

from app.services.risk import RiskInputError, position_size


def test_formulas_from_spec():
    r = position_size(capital=500_000, max_loss_pct=1, entry_price=100, stop_loss_price=95)
    assert r.risk_amount == 5000
    assert r.per_share_risk == 5
    assert r.max_shares == 1000
    assert r.position_value == 100_000
    assert r.position_pct_of_capital == 20


def test_max_shares_is_floored():
    r = position_size(capital=100_000, max_loss_pct=1, entry_price=250, stop_loss_price=240)
    assert r.max_shares == 100  # 1000 / 10


def test_floor_not_round():
    r = position_size(capital=100_000, max_loss_pct=1, entry_price=100, stop_loss_price=93)
    assert r.max_shares == 142  # 1000/7 = 142.86


def test_large_position_warning():
    r = position_size(capital=100_000, max_loss_pct=2, entry_price=100, stop_loss_price=90)
    assert r.position_pct_of_capital == 20
    assert not r.warnings
    big = position_size(capital=100_000, max_loss_pct=5, entry_price=100, stop_loss_price=90)
    assert big.position_pct_of_capital == 50
    assert any("large relative" in w for w in big.warnings)


def test_exactly_25_pct_is_not_flagged():
    r = position_size(capital=100_000, max_loss_pct=2.5, entry_price=100, stop_loss_price=90)
    assert r.position_pct_of_capital == 25
    assert not any("large relative" in w for w in r.warnings)


def test_tight_stop_warning():
    r = position_size(capital=1_000_000, max_loss_pct=1, entry_price=1000, stop_loss_price=996)
    assert any("very close" in w for w in r.warnings)


def test_stop_exactly_half_percent_not_flagged():
    r = position_size(capital=1_000_000, max_loss_pct=1, entry_price=1000, stop_loss_price=995)
    assert not any("very close" in w for w in r.warnings)


def test_missing_stop_warns_and_gives_no_size():
    r = position_size(capital=100_000, max_loss_pct=1, entry_price=100, stop_loss_price=None)
    assert r.max_shares is None and r.position_value is None
    assert r.risk_amount == 1000
    assert any("Without a stop-loss" in w for w in r.warnings)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(capital=0, max_loss_pct=1, entry_price=100, stop_loss_price=95),
        dict(capital=-5, max_loss_pct=1, entry_price=100, stop_loss_price=95),
        dict(capital=1000, max_loss_pct=0, entry_price=100, stop_loss_price=95),
        dict(capital=1000, max_loss_pct=101, entry_price=100, stop_loss_price=95),
        dict(capital=1000, max_loss_pct=1, entry_price=0, stop_loss_price=95),
        dict(capital=1000, max_loss_pct=1, entry_price=100, stop_loss_price=100),  # zero distance
        dict(capital=1000, max_loss_pct=1, entry_price=100, stop_loss_price=105),  # stop above
        dict(capital=1000, max_loss_pct=1, entry_price=100, stop_loss_price=-1),
    ],
)
def test_invalid_inputs(kwargs):
    with pytest.raises(RiskInputError):
        position_size(**kwargs)


def test_risk_too_small_for_one_share():
    r = position_size(capital=1000, max_loss_pct=1, entry_price=100, stop_loss_price=50)
    assert r.max_shares == 0
    assert any("not enough" in w.lower() for w in r.warnings)


def test_position_costing_more_than_capital_gets_a_stronger_warning():
    r = position_size(capital=500_000, max_loss_pct=1, entry_price=100, stop_loss_price=99.8)
    assert r.max_shares == 25_000
    assert r.position_pct_of_capital == 500
    assert any("more than your total capital" in w for w in r.warnings)
    ok = position_size(capital=500_000, max_loss_pct=1, entry_price=100, stop_loss_price=95)
    assert not any("more than your total capital" in w for w in ok.warnings)
