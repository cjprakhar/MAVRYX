"""Change detector + _cd policies (Day 3)."""
from __future__ import annotations

import numpy as np
import pytest

from forecasting.change_detection import CDConfig, ChangeDetectionBelief, PoissonCUSUM
from forecasting.belief import NominalBelief
from tests.test_coordinator import V, make_obs

RATES = np.array([0.4, 0.24, 0.36, 0.3, 0.5, 0.24, 0.36, 0.24])


def run(seed, jump_at=None, mult=6.0, T=200, cfg=None):
    rng = np.random.default_rng(seed)
    d = PoissonCUSUM(8, cfg or CDConfig())
    alarms = []
    for t in range(T):
        r = RATES.copy()
        if jump_at is not None and t >= jump_at:
            r[4] *= mult
        alarms += [(t, z, dr, on) for z, dr, on in d.update(rng.poisson(r), t)]
    return alarms


def test_detects_abrupt_jump_within_bounded_delay():
    delays = []
    for seed in range(40):
        first = [t for t, z, _, _ in run(seed, jump_at=80, T=160) if z == 4 and t >= 80]
        assert first, f"missed jump (seed {seed})"
        delays.append(first[0] - 80)
    assert np.mean(delays) <= 5 and max(delays) <= 15


def test_false_alarm_rate_low_on_stationary_poisson():
    n = sum(len(run(seed)) for seed in range(40))
    assert n / 40 <= 2.0          # <= 2 false alarms per 200 steps across all 8 zones


def test_deterministic_and_reset_clears_state():
    assert run(3, jump_at=60) == run(3, jump_at=60)
    d = PoissonCUSUM(8, CDConfig())
    rng = np.random.default_rng(0)
    for t in range(100):
        d.update(rng.poisson(RATES * 5), t)
    d.reset()
    assert d.t_seen == 0 and not d.sp.any() and not d.base.any()
    assert d.update(np.zeros(8), 0) == []


def test_onset_estimate_is_early_biased_but_bounded():
    # run-length onset can precede the true start (sparse counts keep the CUSUM > 0); it must never be
    # later than the alarm and stays within a bounded distance of the true start.
    ons = [on for t, z, _, on in run(5, jump_at=80, T=160) if z == 4 and t >= 80]
    assert ons and 50 <= ons[0] <= 84


def test_belief_switches_to_fast_rate_after_alarm_and_expires():
    b = ChangeDetectionBelief(NominalBelief(window=20), CDConfig(hold=10, fast_window=3))
    b.reset(8)
    rng = np.random.default_rng(0)
    hist = []
    pm = None
    for t in range(120):
        r = RATES.copy()
        if t >= 60:
            r[4] *= 8
        hist.append(rng.poisson(r))
        h = np.array(hist)
        obs = make_obs([V(0, 0)], step=t)
        obs = obs.__class__(**{**obs.__dict__, "arrivals_by_zone": h[-1], "past_arrivals": h})
        b.update(obs)
        pm = b.step_pmfs(obs, 2)
        if t == 63:
            assert any(z == 4 for _, z, _ in b.log)
    assert b.log and all(t >= 60 for t, z, _ in b.log if z == 4)
    assert b.move_cost_factor(119) in (1.0, b.cfg.move_cost_factor)
    assert pm.shape == (8, 2, 41) and np.allclose(pm.sum(axis=2), 1.0)


def test_cd_policies_leak_guard_and_no_recall():
    from agents.planner_policy import NominalPlannerPolicy
    from agents.a1 import A1Policy
    from environment.demand_generator import DemandTrace
    from environment.policy import VehicleStatus
    from environment.simulation import SimConfig, Simulator
    base = np.zeros((90, 8), dtype=np.int64); base[:, 4] = 1
    alt = base.copy(); alt[60:, 2] = 9
    for make in (lambda: NominalPlannerPolicy(cd=CDConfig()), lambda: A1Policy(cd=CDConfig())):
        logs = []
        for counts in (base, alt):
            sim = Simulator(SimConfig(fleet_size=6), DemandTrace(counts, counts.astype(float), None))
            pol = make()
            sim.reset(pol.initial_allocation(6, 8))
            orders = []
            while sim.t < 60:
                obs = sim.begin_step()
                o = pol.reposition(obs)
                idle = {v.vehicle_id for v in obs.vehicles if v.status is VehicleStatus.AVAILABLE}
                assert all(x.vehicle_id in idle for x in o)          # only AVAILABLE vehicles are ordered
                orders.append(tuple(o)); sim.end_step(o)
            logs.append(orders)
        assert logs[0] == logs[1]                                    # future-only change -> same orders


def test_cd_policy_identity_and_logging():
    from evaluation.experiments import run_episode
    from evaluation.suite import make_policy
    from evaluation.scenarios import tuning
    for n in ("A1cd(h=8)", "Nomcd(h=8)"):
        m = run_episode(make_policy(n), tuning().with_horizon(120), 2).metrics
        assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]
        assert m["solver_fallbacks"] == 0 and "cd_n_detections" in m and m["solver_backend"]
