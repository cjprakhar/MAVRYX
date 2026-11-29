"""Test 18 (metric edge cases and synthetic-number helper tests) + harness."""
import math

import numpy as np
import pytest

from evaluation.baseline import A0Policy
from evaluation.experiments import default_scenario, run_paired
from evaluation.metrics import (adaptation_time, compute_metrics, gap_closed,
                                improvement_percent, paired_bootstrap_ci, to_jsonable)
from tests.helpers import make_sim, one_hot_policy, scripted_trace


def test_zero_requests():
    m = compute_metrics(make_sim(scripted_trace(10, {}), fleet=3).run(one_hot_policy([0])))
    assert m["total_requests"] == 0 and m["unmet_demand"] == 0
    assert math.isnan(m["avg_response_time"]) and math.isnan(m["p95_response_time"])
    assert math.isnan(m["service_rate"]) and math.isnan(m["unmet_rate"])
    assert m["worst_zone_unmet_share"] == 0.0 and m["vehicle_utilization"] == 0.0
    assert to_jsonable(m)["avg_response_time"] is None


class _RepositionAtStart(A0Policy):
    """Sends every vehicle to zone 7 at step 0 (only to create a zero-served case)."""
    def reposition(self, observation):
        from environment.policy import RepositionOrder
        if observation.step == 0:
            return [RepositionOrder(v.vehicle_id, 7) for v in observation.available()]
        return []


def test_zero_served_gives_nan_response_and_defined_rates():
    # the only vehicle is travelling A->H (6 steps) when requests arrive; they expire (max_wait=1)
    res = make_sim(scripted_trace(5, {(1, 0): 1, (4, 0): 1}), fleet=1, max_wait=1, service=3).run(
        _RepositionAtStart([1, 0, 0, 0, 0, 0, 0, 0], rebalance_mode="none", name="x"))
    m = compute_metrics(res)
    assert m["total_requests"] == 2 and m["requests_served"] == 0 and m["unmet_demand"] == 1
    assert m["pending_at_end"] == 1 and m["unmet_including_pending"] == 2
    assert math.isnan(m["avg_response_time"]) and math.isnan(m["p95_response_time"])
    assert math.isnan(m["avg_waiting_time"]) and m["service_rate"] == 0.0
    assert m["worst_zone_unmet_share"] == 1.0


def test_zero_a0_unmet_improvement_is_defined():
    assert improvement_percent(0, 0) == 0.0

def test_improvement_percent():
    assert improvement_percent(100, 70) == pytest.approx(30.0)
    assert improvement_percent(100, 130) == pytest.approx(-30.0)
    assert improvement_percent(0, 0) == 0.0
    assert improvement_percent(0, 5) == float("-inf")


def test_gap_closed():
    assert gap_closed(100, 70, 40) == pytest.approx(0.5)
    assert gap_closed(100, 40, 40) == pytest.approx(1.0)
    assert gap_closed(100, 100, 40) == 0.0
    assert math.isnan(gap_closed(50, 40, 50))


def test_adaptation_time():
    series = [2.0] * 20 + [10.0] * 10 + [2.0] * 20
    t = adaptation_time(series, shock_step=20, pre_window=10, tolerance=0.10, smoothing_window=3)
    assert t == 12          # smoothed mean falls to 2.0 exactly 12 steps after the shock
    assert adaptation_time([2.0] * 20 + [10.0] * 30, 20, 10, smoothing_window=3) is None
    assert adaptation_time([2.0] * 50, 20, 10, smoothing_window=3) == 0     # never degraded
    # recovery within tolerance counts (2.15 is within 10% of 2.0 -> inside; 2.5 is not)
    near = [2.0] * 20 + [10.0] * 5 + [2.15] * 25
    assert adaptation_time(near, 20, 10, smoothing_window=1) == 5
    assert adaptation_time([2.0] * 20 + [10.0] * 5 + [2.5] * 25, 20, 10, smoothing_window=1) is None
    with pytest.raises(ValueError):
        adaptation_time([1, 2, 3], shock_step=1, pre_window=5)


def test_adaptation_time_zero_baseline():
    series = [0.0] * 20 + [4.0] * 5 + [0.0] * 20
    assert adaptation_time(series, 20, 10, smoothing_window=1) == 5


def test_paired_bootstrap_ci():
    rng = np.random.default_rng(0)
    d = rng.normal(5.0, 1.0, size=50)
    mean, lo, hi = paired_bootstrap_ci(d, n_boot=2000, rng=np.random.default_rng(1))
    assert mean == pytest.approx(d.mean()) and lo < mean < hi and 4.0 < lo and hi < 6.0
    m0, l0, h0 = paired_bootstrap_ci(np.zeros(20), 500, rng=np.random.default_rng(1))
    assert (m0, l0, h0) == (0.0, 0.0, 0.0)
    assert all(math.isnan(x) for x in paired_bootstrap_ci([], 100))
    a = paired_bootstrap_ci(d, 500, rng=np.random.default_rng(3))
    b = paired_bootstrap_ci(d, 500, rng=np.random.default_rng(3))
    assert a == b           # reproducible with the same rng


def test_run_paired_harness_identical_traces_and_structure():
    sc = default_scenario().with_horizon(60)
    pols = [A0Policy(rebalance_mode="return_home"), A0Policy(rebalance_mode="none")]
    res = run_paired(pols, sc, seeds=range(4), n_boot=200)
    assert len(res.per_seed) == 8 and set(res.per_seed.policy) == {p.name for p in pols}
    # same seeds -> same total_requests for both policies (identical traces)
    pv = res.per_seed.pivot(index="seed", columns="policy", values="total_requests")
    assert (pv.iloc[:, 0] == pv.iloc[:, 1]).all()
    c = res.comparisons
    assert {"mean_diff_a_minus_b", "ci_lo", "ci_hi"} <= set(c.columns)
    assert len(c) == 7 and (c.ci_lo <= c.mean_diff_a_minus_b + 1e-9).all()
    with pytest.raises(ValueError):
        run_paired([A0Policy(), A0Policy()], sc, seeds=[0])


