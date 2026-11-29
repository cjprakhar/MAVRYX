"""Tests 1-8: zones, allocation, travel matrix, demand generation."""
import numpy as np
import pytest

from environment.demand_generator import (DemandConfig, Shock, expected_rate_matrix,
                                          generate_demand_trace)
from environment.policy import largest_remainder
from environment.travel_matrix import N_ZONES, ZONE_NAMES, TravelMatrix, TravelMatrixError
from evaluation.baseline import A0Policy
from evaluation.experiments import default_scenario


# 1
def test_exactly_eight_zones():
    assert N_ZONES == 8 and len(ZONE_NAMES) == 8
    sc = default_scenario()
    assert sc.demand.n_zones == 8 and TravelMatrix().n_zones == 8


# 2
@pytest.mark.parametrize("fleet", [1, 7, 20, 33, 101])
@pytest.mark.parametrize("shares", [
    [1, 1, 1, 1, 1, 1, 1, 1], [0.37, 0.11, 0.03, 0.29, 0.05, 0.07, 0.04, 0.04],
    [1e-9, 1, 1, 1, 1, 1, 1, 1e-9], [5, 0, 0, 0, 0, 0, 0, 0]])
def test_allocation_sums_to_fleet(fleet, shares):
    a = A0Policy(shares).initial_allocation(fleet, 8)
    assert sum(a) == fleet and min(a) >= 0 and len(a) == 8


# 3
def test_allocation_matches_shares_and_zero_share_zones():
    a = A0Policy([0.5, 0.25, 0.25, 0, 0, 0, 0, 0]).initial_allocation(20, 8)
    assert a == [10, 5, 5, 0, 0, 0, 0, 0]
    # awkward: 20 * (1/3, 1/3, 1/3) -> 7,7,6 with ties to lower index
    assert A0Policy([1, 1, 1, 0, 0, 0, 0, 0]).initial_allocation(20, 8)[:3] == [7, 7, 6]
    # each zone within 1 unit of its exact quota
    shares = np.array([0.37, 0.11, 0.03, 0.29, 0.05, 0.07, 0.04, 0.04])
    a = np.array(A0Policy(shares).initial_allocation(20, 8))
    assert np.all(np.abs(a - 20 * shares) < 1)


def test_allocation_rejects_bad_shares():
    for bad in ([0] * 8, [-1, 1, 1, 1, 1, 1, 1, 1], [np.nan] + [1] * 7):
        with pytest.raises(ValueError):
            A0Policy(bad)
    with pytest.raises(ValueError):
        largest_remainder([0, 0], 5)
    with pytest.raises(ValueError):
        A0Policy(rebalance_mode="teleport")


# 4
def test_default_travel_matrix_valid():
    m = TravelMatrix()
    arr = m.array
    assert arr.shape == (8, 8) and np.all(np.diag(arr) == 0)
    assert np.all(arr[~np.eye(8, dtype=bool)] >= 1) and np.issubdtype(arr.dtype, np.integer)
    assert m.travel_time(0, 5) == m.travel_time(5, 0) == int(arr[0, 5])


@pytest.mark.parametrize("mutate", [
    lambda a: a[:7, :7] if False else a[:, :7],                      # not square
    lambda a: a.__setitem__((2, 2), 1) or a,                         # diagonal != 0
    lambda a: a.__setitem__((0, 1), 0) or a.__setitem__((1, 0), 0) or a,  # zero off-diag
    lambda a: a.__setitem__((0, 1), -3) or a.__setitem__((1, 0), -3) or a,  # negative
    lambda a: a.__setitem__((0, 1), 9) or a,                         # asymmetric
    lambda a: (a * 1.5),                                             # non-integer
])
def test_travel_matrix_rejects_bad(mutate):
    a = np.array(TravelMatrix().array)
    with pytest.raises(TravelMatrixError):
        TravelMatrix(mutate(a))


def test_asymmetric_allowed_when_requested_and_triangle_warning():
    a = np.array(TravelMatrix().array)
    a[0, 1] = 4
    assert TravelMatrix(a, require_symmetric=False).travel_time(0, 1) == 4
    b = np.array([[0, 1, 9], [1, 0, 1], [9, 1, 0]])
    with pytest.warns(UserWarning, match="triangle"):
        TravelMatrix(b)


# 5
def test_same_seed_same_trace_different_seed_differs():
    cfg = default_scenario().demand
    a, b, c = (generate_demand_trace(cfg, s) for s in (3, 3, 4))
    assert a.counts.tobytes() == b.counts.tobytes()
    assert a.counts.shape == (cfg.horizon, 8)
    assert not np.array_equal(a.counts, c.counts)


# 6-8
BASE = (1.0,) * 8


def test_spike_raises_demand():
    cfg = DemandConfig(400, BASE, (Shock("SPIKE", ("C",), 100, 200, multiplier=3.0),))
    tr = generate_demand_trace(cfg, 11)
    inside, outside = tr.counts[100:300, 2].mean(), tr.counts[:100, 2].mean()
    assert 2.6 < inside < 3.4 and 0.8 < outside < 1.2
    assert np.allclose(tr.counts[100:300, 5].mean(), 1.0, atol=0.25)   # other zones untouched
    assert np.all(tr.rates[100:300, 2] == 3.0) and np.all(tr.rates[300:, 2] == 1.0)


def test_collapse_lowers_demand_including_zero():
    cfg = DemandConfig(400, BASE, (Shock("COLLAPSE", ("B", "D"), 100, 200, multiplier=0.25),
                                   Shock("COLLAPSE", ("H",), 100, 200, multiplier=0.0)))
    tr = generate_demand_trace(cfg, 5)
    assert 0.1 < tr.counts[100:300, 1].mean() < 0.4
    assert tr.counts[100:300, 7].sum() == 0
    assert tr.counts[:100, 7].sum() > 0


def test_ramp_changes_gradually_and_after_option():
    hold = DemandConfig(100, BASE, (Shock("RAMP", ("A",), 20, 40, start_multiplier=1.0,
                                          end_multiplier=3.0, after="hold"),))
    r = expected_rate_matrix(hold)[:, 0]
    seg = r[20:60]
    assert np.all(np.diff(seg) > 0) and seg[0] == 1.0 and seg[-1] == 3.0
    assert np.max(np.diff(seg)) - np.min(np.diff(seg)) < 1e-9          # linear / gradual
    assert np.all(r[:20] == 1.0) and np.all(r[60:] == 3.0)
    rev = DemandConfig(100, BASE, (Shock("RAMP", ("A",), 20, 40, start_multiplier=1.0,
                                         end_multiplier=3.0, after="revert"),))
    assert np.all(expected_rate_matrix(rev)[60:, 0] == 1.0)
    down = DemandConfig(100, BASE, (Shock("RAMP", ("A",), 20, 40, start_multiplier=2.0,
                                          end_multiplier=0.5),))
    assert np.all(np.diff(expected_rate_matrix(down)[20:60, 0]) < 0)


def test_overlapping_shocks_multiply_and_validation():
    cfg = DemandConfig(50, BASE, (Shock("SPIKE", ("A",), 10, 20, multiplier=2.0),
                                  Shock("SPIKE", ("A",), 20, 20, multiplier=1.5)))
    r = expected_rate_matrix(cfg)[:, 0]
    assert r[15] == 2.0 and r[25] == 3.0 and r[35] == 1.5
    with pytest.raises(ValueError):
        Shock("SPIKE", ("A",), 0, 10, multiplier=0.5)
    with pytest.raises(ValueError):
        Shock("COLLAPSE", ("A",), 0, 10, multiplier=1.5)
    with pytest.raises(ValueError):
        Shock("RAMP", ("A",), 0, 10, start_multiplier=1.0)
    with pytest.raises(ValueError):
        DemandConfig(10, (-1.0,) * 8)
    with pytest.raises(ValueError):
        DemandConfig(10, BASE, (Shock("SPIKE", (9,), 0, 5, multiplier=2.0),))
