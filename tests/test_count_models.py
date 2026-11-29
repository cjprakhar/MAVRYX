"""Misspecified-demand generators (EXPLORATORY, Day 3): reproducibility, mean and variance."""
from __future__ import annotations

import numpy as np
import pytest

from environment.demand_generator import DemandConfig, generate_demand_trace
from evaluation.scenarios import exploratory_scenarios, tuning

BASE = tuple([1.0] * 8)


def cfg(model, params=(), T=4000):
    return DemandConfig(horizon=T, base_rates=BASE, shocks=(), count_model=model, count_params=params)


@pytest.mark.parametrize("model,params", [("negbin", (1.5,)), ("bursty", (3.0, 0.2, 5.0)), ("noisy", (0.6, 10))])
def test_reproducible_same_seed_same_trace_and_different_seed_differs(model, params):
    a = generate_demand_trace(cfg(model, params, 200), 3)
    b = generate_demand_trace(cfg(model, params, 200), 3)
    c = generate_demand_trace(cfg(model, params, 200), 4)
    assert a.fingerprint() == b.fingerprint() and a.fingerprint() != c.fingerprint()


@pytest.mark.parametrize("model,params", [("negbin", (1.5,)), ("bursty", (3.0, 0.2, 5.0)), ("noisy", (0.6, 10))])
def test_mean_matches_poisson_mean_and_variance_exceeds_mean(model, params):
    x = np.concatenate([generate_demand_trace(cfg(model, params), s).counts for s in range(5)]).astype(float)
    assert x.mean() == pytest.approx(1.0, rel=0.06)
    assert x.var() > 1.15 * x.mean()                     # over-dispersed vs Poisson (var == mean)


def test_negbin_variance_formula():
    x = generate_demand_trace(cfg("negbin", (2.0,), 20000), 0).counts.astype(float)
    assert x.var() == pytest.approx(1.0 + 1.0 / 2.0, rel=0.1)


def test_bursty_has_positive_autocorrelation_poisson_does_not():
    b = generate_demand_trace(cfg("bursty", (3.0, 0.2, 5.0), 20000), 0).counts[:, 0].astype(float)
    p = generate_demand_trace(cfg("poisson", (), 20000), 0).counts[:, 0].astype(float)
    ac = lambda v: np.corrcoef(v[:-1], v[1:])[0, 1]
    assert ac(b) > 0.1 and abs(ac(p)) < 0.05


def test_poisson_default_trace_unchanged_by_new_option():
    from evaluation.experiments import make_trace
    t = make_trace(tuning(), 0)
    ref = np.random.default_rng(np.random.SeedSequence(0).spawn(2)[0]).poisson(t.rates)
    assert np.array_equal(t.counts, ref)


def test_exploratory_scenarios_share_tuning_shocks():
    ex = exploratory_scenarios()
    assert set(ex) == {"OVERDISPERSED", "BURSTY", "NOISY_RATE"}
    assert all(s.demand.shocks == tuning().demand.shocks and s.demand.count_model != "poisson" for s in ex.values())


def test_unknown_model_rejected():
    with pytest.raises(ValueError):
        DemandConfig(count_model="nope")


@pytest.mark.parametrize("scn", ["OVERDISPERSED", "BURSTY", "NOISY_RATE"])
@pytest.mark.parametrize("pol", ["A1_cd", "Nominal_cd", "A1", "A0_none"])
def test_identity_for_new_policies_and_exploratory_scenarios(scn, pol):
    from evaluation.experiments import run_episode
    from evaluation.suite import make_policy
    sc = exploratory_scenarios()[scn].with_horizon(90)
    m = run_episode(make_policy(pol), sc, 1).metrics
    assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
    assert m.get("solver_fallbacks", 0) == 0
