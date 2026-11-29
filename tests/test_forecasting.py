"""Quantile forecaster, ACI, reliability monitor, bids from quantiles, zone agents, A1 flags."""
from __future__ import annotations

import numpy as np
import pytest

from agents.a1 import A1Policy
from agents.zone_agent import ZoneAgent
from forecasting.calibrated_belief import A1Config, CalibratedQuantileBelief
from forecasting.calibration import (ACIState, ReliabilityMonitor, pit_value, respread_pmf)
from forecasting.poisson_fallback import PoissonEWMA
from forecasting.quantile_forecaster import QUANTILES, QuantileForecaster, fit_quantile_irls
from optimization.bidding import assert_nonincreasing, marginal_values, poisson_pmf, quantiles_to_pmf


# ------------------------------------------------------------------ quantile forecaster
def synthetic_history(T=200, Z=8, seed=0, rate=1.2):
    rng = np.random.default_rng(seed)
    return rng.poisson(rate * (0.5 + np.arange(Z) / Z), size=(T, Z))


def test_cold_start_returns_none_and_uses_fallback():
    f = QuantileForecaster(horizon=6, min_train=40)
    h = synthetic_history(30)
    assert f.maybe_retrain(h, 29) is False and f.predict(h, 29) is None
    belief = CalibratedQuantileBelief(A1Config())
    from tests.test_coordinator import make_obs, V
    obs = make_obs([V(0, 0)], step=3)
    belief.update(obs)
    pm = belief.step_pmfs(obs, 6)
    assert pm.shape[:2] == (8, 6) and np.allclose(pm.sum(axis=2), 1.0)
    assert belief.agents[0].last_reliability == 0.0            # cold start: pure Poisson fallback


def test_quantiles_noncrossing_and_nonnegative():
    h = synthetic_history(200)
    f = QuantileForecaster(horizon=6, train_window=100, retrain_every=10, min_train=40)
    assert f.maybe_retrain(h, 150)
    q = f.predict(h, 150)
    assert q.shape == (8, 6, len(QUANTILES))
    assert np.all(q >= 0) and np.all(np.diff(q, axis=2) >= -1e-12)


def test_irls_quantile_regression_recovers_known_quantiles():
    rng = np.random.default_rng(1)
    X = np.column_stack([np.ones(4000), rng.uniform(0, 5, 4000)])
    y = 2.0 * X[:, 1] + rng.normal(0, 1.0, 4000)
    b50 = fit_quantile_irls(X, y, 0.5)
    b90 = fit_quantile_irls(X, y, 0.9)
    assert b50[1] == pytest.approx(2.0, abs=0.1) and b50[0] == pytest.approx(0.0, abs=0.2)
    assert b90[0] == pytest.approx(1.2816, abs=0.25)           # N(0,1) 0.9-quantile offset


def test_forecast_tracks_level():
    rng = np.random.default_rng(2)
    h = np.concatenate([rng.poisson(0.5, (150, 8))])
    f = QuantileForecaster(6, 100, 10, 40)
    f.maybe_retrain(h, 149)
    low = f.predict(h, 149)[:, 0, 2].mean()
    h2 = np.concatenate([h, rng.poisson(4.0, (30, 8))])
    f2 = QuantileForecaster(6, 100, 10, 40)
    f2.maybe_retrain(h2, 179)
    assert f2.predict(h2, 179)[:, 0, 2].mean() > low + 0.5


# ------------------------------------------------------------------- quantiles -> pmf
def test_quantiles_to_pmf_valid_and_matches_quantiles():
    q = np.array([3, 4, 5, 6.5, 8.0])
    pm = quantiles_to_pmf(q, QUANTILES, 40)
    assert pm.sum() == pytest.approx(1.0) and np.all(pm >= 0)
    cdf = np.cumsum(pm)
    assert cdf[5] >= 0.5 - 0.06 and cdf[8] >= 0.9 - 0.08
    with pytest.raises(ValueError):
        quantiles_to_pmf(np.array([3, 2, 5, 6, 8.0]), QUANTILES, 40)
    z = quantiles_to_pmf(np.zeros(5), QUANTILES, 40)
    assert z[0] >= 0.9 and z.sum() == pytest.approx(1.0)       # zero demand handled (tail anchor keeps ~5% at 1)


def test_respread_pmf_widens_and_narrows():
    b = poisson_pmf(5.0, 40)
    mean = lambda p: float((p * np.arange(len(p))).sum())
    sd = lambda p: float(np.sqrt((p * (np.arange(len(p)) - mean(p)) ** 2).sum()))
    wide = respread_pmf(b, 0.05, 0.2)
    narrow = respread_pmf(b, 0.6, 0.2)
    assert sd(wide) > sd(b) > sd(narrow)
    assert wide.sum() == pytest.approx(1.0) and narrow.sum() == pytest.approx(1.0)
    assert np.allclose(respread_pmf(b, 0.2, 0.2), b)


# --------------------------------------------------------------------------------- ACI
def run_aci(pmf_fn, outcome_fn, T, gamma=0.03, seed=0):
    rng = np.random.default_rng(seed)
    st = ACIState(0.2, gamma)
    cov = []
    for t in range(T):
        pm = pmf_fn(t)
        y = outcome_fn(t, rng)
        u = pit_value(pm, y, rng)
        cov.append(st.update(u))
    return np.array(cov, dtype=float), st


def test_aci_stationary_coverage_approaches_target():
    cov, st = run_aci(lambda t: poisson_pmf(2.0, 40), lambda t, r: r.poisson(2.0), 4000)
    assert cov[500:].mean() == pytest.approx(0.8, abs=0.03)


def test_aci_corrects_biased_model():
    # model believes rate 2, truth is 4: nominal coverage collapses, ACI restores it
    cov, st = run_aci(lambda t: poisson_pmf(2.0, 40), lambda t, r: r.poisson(4.0), 4000, gamma=0.05)
    nominal = np.mean([0.1 <= pit_value(poisson_pmf(2.0, 40), int(y), np.random.default_rng(i)) <= 0.9
                       for i, y in enumerate(np.random.default_rng(1).poisson(4.0, 2000))])
    assert nominal < 0.65
    assert cov[1000:].mean() == pytest.approx(0.8, abs=0.04)


def test_aci_abrupt_shift_dips_then_recovers():
    # forecast rate stays 2 (stale model); truth jumps 2 -> 6 at t=2000
    cov, _ = run_aci(lambda t: poisson_pmf(2.0, 40), lambda t, r: r.poisson(2.0 if t < 2000 else 6.0),
                     5000, gamma=0.05)
    before = cov[1000:2000].mean()
    dip = cov[2000:2030].mean()
    after = cov[3500:].mean()
    assert before == pytest.approx(0.8, abs=0.05)
    assert dip < before - 0.15
    assert after > dip + 0.10 and after == pytest.approx(0.8, abs=0.06)


def test_reliability_monitor_signal():
    m = ReliabilityMonitor(0.2, window=30, min_obs=10)
    assert m.reliability == 0.0                               # cold start
    rng = np.random.default_rng(0)
    for _ in range(30):
        m.record(rng.random() < 0.8, 2.0)
    good = m.reliability
    m2 = ReliabilityMonitor(0.2, window=30, min_obs=10)
    for _ in range(30):
        m2.record(False, 2.0)                                 # coverage 0 -> unreliable
    assert good > 0.6 and m2.reliability == 0.0 and m2.calibration_error == pytest.approx(0.8)
    assert 0.0 <= good <= 1.0


# ------------------------------------------------------------------- bids / agents / A1
def test_zone_agent_bid_is_nonincreasing_and_handles_zero_demand():
    ag = ZoneAgent(0, 6)
    pm = np.repeat(poisson_pmf(1.5, 40)[None], 6, axis=0)
    v = ag.bid(pm, np.zeros(7, dtype=int), 10)
    assert v.shape == (7, 10) and np.all(v[0] == 0)
    assert_nonincreasing(v)
    zero = np.zeros((6, 41)); zero[:, 0] = 1.0
    assert np.all(ag.bid(zero, np.zeros(7, dtype=int), 10) == 0)


def test_poisson_ewma_tracks_rate():
    p = PoissonEWMA(2, span=10, init_rate=0.3)
    rng = np.random.default_rng(0)
    for _ in range(100):
        p.update(rng.poisson([1.0, 4.0]))
    assert p.rates()[1] > 2.5 > p.rates()[0]


def test_a1_flags_are_configurations_not_copies():
    base = A1Policy(A1Config())
    assert base.belief.cfg.use_aci and base.belief.cfg.use_quantiles
    noaci = A1Policy(A1Config(use_aci=False), name="A1_noACI")
    assert type(noaci) is type(base) and not noaci.belief.cfg.use_aci
    h1 = A1Policy(A1Config(horizon=1), name="A1_h1")
    assert h1.horizon == 1
    with pytest.raises(ValueError):
        from optimization.coordinator import CoordinatorConfig
        A1Policy(A1Config(horizon=4), CoordinatorConfig(horizon=6))


def test_a1_reproducible_and_identity_holds():
    from evaluation.experiments import run_episode
    from evaluation.scenarios import tuning
    sc = tuning().with_horizon(120)
    r1 = run_episode(A1Policy(A1Config()), sc, 5)
    r2 = run_episode(A1Policy(A1Config()), sc, 5)
    strip = lambda m: {k: v for k, v in m.items() if not k.startswith('solve_time')}   # wall-clock
    assert r1.result.history.equals(r2.result.history) and strip(r1.metrics) == strip(r2.metrics)
    m = r1.metrics
    assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
    assert m["solver_fallbacks"] == 0 and m["cov_n"] > 0


def test_a1_cannot_see_future():
    from environment.demand_generator import DemandTrace
    from environment.simulation import SimConfig, Simulator
    base = np.zeros((90, 8), dtype=np.int64); base[:, 4] = 1
    alt = base.copy(); alt[60:, 2] = 9
    logs = []
    for counts in (base, alt):
        sim = Simulator(SimConfig(fleet_size=6), DemandTrace(counts, counts.astype(float), None))
        pol = A1Policy(A1Config())
        sim.reset(pol.initial_allocation(6, 8))
        orders = []
        while sim.t < 60:
            obs = sim.begin_step(); o = pol.reposition(obs); orders.append(tuple(o)); sim.end_step(o)
        logs.append(orders)
    assert logs[0] == logs[1]
