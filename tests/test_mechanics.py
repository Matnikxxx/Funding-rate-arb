import math

import pytest

from fundarb import mechanics as M
from fundarb.models import HOUR_MS


def test_direction_positive_rate_longs_pay_shorts():
    assert M.payment(1.0, 100.0, 0.0001) == pytest.approx(-0.01)      # long pays
    assert M.payment(-1.0, 100.0, 0.0001) == pytest.approx(0.01)      # short receives


def test_direction_negative_rate_shorts_pay_longs():
    assert M.payment(1.0, 100.0, -0.0002) == pytest.approx(0.02)
    assert M.payment(-1.0, 100.0, -0.0002) == pytest.approx(-0.02)


def test_zero_position_pays_nothing():
    assert M.payment(0.0, 100.0, 0.01) == 0.0


def test_interval_normalisation_4h_vs_8h():
    a, b = M.normalise(0.0002, 4), M.normalise(0.0004, 8)
    assert a["hourly"] == pytest.approx(b["hourly"]) == pytest.approx(0.00005)
    assert M.normalise(0.0001, 8)["apr"] == pytest.approx(0.0001 * 3 * 365)
    assert M.normalise(0.00001, 1)["per_8h"] == pytest.approx(0.00008)
    with pytest.raises(ValueError):
        M.hourly(0.001, 0)


def test_linear_contract_multiplier_already_in_base_units():
    contracts, mult = 250, 0.01                          # e.g. OKX BTC-USDT-SWAP ctVal 0.01 BTC
    qty = -contracts * mult
    assert M.payment(qty, 60_000, 0.0001) == pytest.approx(2.5 * 60_000 * 0.0001)


def test_inverse_contract_pays_in_coin():
    # 100 contracts of 100 USD face, mark 50,000: notional 0.2 BTC; short receives 0.2 * 0.0001 BTC
    p = M.payment(-100, 50_000, 0.0001, kind="inverse", contract_size=100)
    assert p == pytest.approx(0.2 * 0.0001)
    assert M.payment_usd(-100, 50_000, 0.0001, kind="inverse", contract_size=100) == pytest.approx(0.2 * 0.0001 * 50_000)
    with pytest.raises(ValueError):
        M.notional(1, 1, "quanto")


def test_clamp_cap_floor():
    assert M.clamp(0.01, 0.0075, -0.0075) == 0.0075
    assert M.clamp(-0.01, 0.0075, -0.0075) == -0.0075


def test_settlement_grid_and_between():
    t = 5 * HOUR_MS + 123
    assert M.next_settlement(t, 8) == 8 * HOUR_MS
    assert M.next_settlement(8 * HOUR_MS, 8) == 16 * HOUR_MS          # strictly after
    ts = M.settlements_between(0, 24 * HOUR_MS, 8)
    assert ts == [8 * HOUR_MS, 16 * HOUR_MS, 24 * HOUR_MS]
    assert len(M.settlements_between(0, 24 * HOUR_MS, 1)) == 24
    assert M.settlements_between(0, 24 * HOUR_MS, 8, first=4 * HOUR_MS) == [4 * HOUR_MS, 12 * HOUR_MS, 20 * HOUR_MS]


def test_qualification_is_conservative_near_boundaries():
    s, buf = 8 * HOUR_MS, 60_000
    assert M.qualifies(s - 2 * buf, None, s, buf, receiving=True)
    assert not M.qualifies(s - 1, None, s, buf, receiving=True)       # opened just before: receipt NOT assumed
    assert M.qualifies(s - 1, None, s, buf, receiving=False)          # but a payment IS assumed
    assert not M.qualifies(s - 2 * buf, s + 1, s, buf, receiving=True)  # closed right after: receipt not assumed
    assert M.qualifies(s - 2 * buf, s - 1, s, buf, receiving=False)


def test_expected_leg_counts_each_venues_own_settlements():
    a = M.leg_expected_funding(-1, 100, 0.0008, 8, 0, 24)     # 3 x 8h
    b = M.leg_expected_funding(1, 100, 0.0001, 1, 0, 24)      # 24 x 1h, long pays
    assert a["settlements"] == 3 and b["settlements"] == 24
    assert a["total"] == pytest.approx(3 * 0.08)
    assert b["total"] == pytest.approx(-24 * 0.01)
    assert a["total"] + b["total"] == pytest.approx(0.0)      # equal hourly rates: no edge, despite 0.08% vs 0.01% display


def test_break_even():
    assert M.break_even_settlements(10, 3) == 4
    assert M.break_even_settlements(9, 3) == 3
    assert math.isinf(M.break_even_settlements(1, 0))
    assert M.break_even_hours(10, 2) == 5
