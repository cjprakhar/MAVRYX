"""Day 4, Stage 1: synthetic warning signals."""
from __future__ import annotations

import dataclasses
import hashlib

import numpy as np
import pandas as pd
import pytest

from earlywarn.config import PRESETS, WarningConfig, preset
from earlywarn.signals import CHANNELS, WarningObservation, generate_warnings, generate_with_truth
from environment.demand_generator import DemandConfig, Shock
from evaluation.experiments import make_trace
from evaluation.scenarios import all_scenarios, no_shock, tuning

# sha256 of the TUNING demand traces for seeds 0-29 with the Day-3 generator (commit dc6ca3d)
DAY3_TUNING_HASH = "6e6ecfd8c04469db95a285e85d3d0d03c2aecf5ab73dfd7fdcae38db5204087a"

QUIET = dict(miss_rate=0.0, false_alarm_rate=0.0, noise_sd=0.0, spatial_leak=0.0)
ONE_SPIKE = DemandConfig(horizon=100, shocks=(Shock("SPIKE", zones=("F",), start=50, duration=20, multiplier=6),))


def test_same_seed_identical_different_seed_differs():
    cfg = preset("moderate", 5)
    a, b, c = (generate_warnings(tuning().demand, s, cfg) for s in (3, 3, 4))
    assert a.fingerprint() == b.fingerprint()
    assert a.fingerprint() != c.fingerprint()


@pytest.mark.parametrize("lead", [2, 5, 10])
def test_lead_time_is_respected(lead):
    sig, truth = generate_with_truth(ONE_SPIKE, 0, WarningConfig(lead_time=lead, **QUIET))
    f = 5
    assert np.all(sig.rain[: 50 - lead, f] == pytest.approx(0.2))
    assert sig.rain[50 - lead, f] == pytest.approx(0.8)          # 0.2 + 0.6
    assert sig.rain[50, f] == pytest.approx(1.2)
    assert truth.real == ((5, 50, True),)
    assert np.all(np.delete(truth.intensity, f, axis=1) == 0)    # no leak, no false alarms


def test_spatial_leak_reaches_only_neighbours():
    cfg = WarningConfig(lead_time=5, **{**QUIET, "spatial_leak": 0.5})
    _, truth = generate_with_truth(ONE_SPIKE, 0, cfg)
    from environment.travel_matrix import TravelMatrix
    tm = TravelMatrix().array
    got = {z for z in range(8) if truth.intensity[:, z].max() > 0}
    assert got == {z for z in range(8) if tm[z, 5] <= cfg.neighbour_travel}


@pytest.mark.parametrize("name", list(PRESETS))
def test_miss_and_false_alarm_rates_match_configuration(name):
    cfg = preset(name, 5)
    shocks = tuple(Shock("SPIKE", zones=(z,), start=60, duration=10, multiplier=4) for z in range(8))
    demand = DemandConfig(horizon=200, shocks=shocks)
    warned, false_n, n = [], 0, 150
    for seed in range(5000, 5000 + n):
        _, truth = generate_with_truth(demand, seed, cfg)
        warned += [w for _, _, w in truth.real]
        false_n += len(truth.false_starts)
    assert 1 - np.mean(warned) == pytest.approx(cfg.miss_rate, abs=0.03)
    assert 100 * false_n / (n * 200 * 8) == pytest.approx(cfg.false_alarm_rate, rel=0.12)


def test_lead_zero_signals_are_independent_of_the_shock_schedule():
    cfg = preset("poor", 0)
    other = DemandConfig(horizon=200, shocks=(Shock("SPIKE", zones=("A", "H"), start=20, duration=100,
                                                    multiplier=9),))
    for seed in (0, 7, 1000):
        base = generate_warnings(no_shock().demand, seed, cfg).fingerprint()
        assert generate_warnings(other, seed, cfg).fingerprint() == base
        assert generate_warnings(tuning().demand, seed, cfg).fingerprint() == base


def test_demand_traces_unchanged_versus_day3():
    h = hashlib.sha256()
    for seed in range(30):
        generate_warnings(tuning().demand, seed, preset("poor", 10))    # must not disturb demand
        h.update(make_trace(tuning(), seed).fingerprint())
    assert h.hexdigest() == DAY3_TUNING_HASH
    d = pd.read_csv("results/day2_metrics.csv")
    for name, sc in all_scenarios().items():
        sub = d[(d.scenario == name) & (d.policy == "A0")].set_index("seed")
        for seed in (0, 11, 29):
            assert int(make_trace(sc, seed).counts.sum()) == int(sub.total_requests[seed])


def test_observation_holds_only_past_signal_values():
    sig = generate_warnings(tuning().demand, 1, preset("clean", 5))
    obs = sig.observation(40)
    assert {f.name for f in dataclasses.fields(WarningObservation)} == {"step", *CHANNELS}
    for c in CHANNELS:
        v = getattr(obs, c)
        assert v.shape == (41, 8) and v.base is None and not v.flags.writeable
        assert np.array_equal(v, getattr(sig, c)[:41])
    # the full episode object carries no schedule either
    assert {f.name for f in dataclasses.fields(type(sig))} == set(CHANNELS)


def test_no_shock_scenario_is_additive():
    assert no_shock().demand.shocks == () and "NO_SHOCK" not in all_scenarios()
    assert list(all_scenarios()) == ["TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE",
                                     "GRADUAL_DRIFT", "SHOCK_PLUS_DRIFT", "LONG_HORIZON_REPEATED"]
