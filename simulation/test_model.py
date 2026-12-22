"""Sanity checks against the datasheet and closed-form results. Run: pytest"""
from dataclasses import replace
import math
import pytest
import thermal_model as tm

TEC = tm.Peltier()


def test_peltier_matches_datasheet():
    # zero heat pumped at the rated maximum temperature difference
    assert TEC.pumped(TEC.i_max, 50 - TEC.dt_max, 50) == pytest.approx(0, abs=0.1)
    # datasheet Qmax is 57 W; the simple model is known to read somewhat high
    assert 57 <= TEC.pumped(TEC.i_max, 50, 50) <= 57 * 1.15


def test_chill_state_balances_energy():
    d = tm.Dock()
    plate, sink, i = tm.chill_state(d, 20.0)
    q = d.modules * TEC.pumped(i, plate, sink)
    assert q == pytest.approx(d.ua_port * (20 - plate), rel=1e-6)
    assert q + d.modules * TEC.power(i, plate, sink) == pytest.approx((sink - d.ambient) / d.r_sink, rel=1e-6)


def test_undocked_matches_exponential():
    d = tm.Dock()
    exact = tm.C_DRINK / d.ua_loss * math.log(30 / 20)
    assert tm.undocked(d)[0][-1] == pytest.approx(exact, rel=0.01)


def test_time_step_is_small_enough():
    assert tm.chill(dt=1.0)[0][-1] == pytest.approx(tm.chill(dt=0.25)[0][-1], rel=0.01)


def test_better_port_chills_faster():
    d = tm.Dock()
    assert tm.chill(replace(d, ua_port=6.0))[0][-1] < tm.chill(d)[0][-1]
