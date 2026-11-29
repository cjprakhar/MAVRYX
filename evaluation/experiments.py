"""Experiment harness: scenarios, single episodes, paired multi-seed runs.

All policies in :func:`run_paired` receive **byte-identical** pre-generated demand
traces for each seed (asserted), so differences come from positioning only.
Comparisons use ``unmet_including_pending`` as the headline unmet figure.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from itertools import combinations
from typing import Sequence

import numpy as np
import pandas as pd

from environment.demand_generator import (DEFAULT_BASE_RATES, DemandConfig, DemandTrace,
                                          Shock, generate_demand_trace)
from environment.policy import AllocationPolicy
from environment.simulation import SimConfig, SimulationResult, Simulator
from environment.travel_matrix import TravelMatrix
from evaluation.metrics import (compute_metrics, improvement_percent,
                                paired_bootstrap_ci, zone_table)

DEMO_SEED = 7
DEFAULT_N_SEEDS = 30
DEFAULT_COMPARISON_METRICS = (
    "unmet_including_pending", "unmet_demand", "avg_response_time", "p95_response_time",
    "units_moved", "vehicle_utilization", "worst_zone_unmet_share",
)


def default_shocks() -> tuple[Shock, ...]:
    """Demo shocks: abrupt SPIKE in zone E, gradual RAMP in zone C (see README calibration)."""
    return (
        Shock("SPIKE", zones=("E",), start=80, duration=50, multiplier=10.0),
        Shock("RAMP", zones=("C",), start=100, duration=60,
              start_multiplier=1.0, end_multiplier=5.0, after="hold"),
    )


@dataclass(frozen=True)
class Scenario:
    """Complete environment specification (everything except the policy and seed)."""
    name: str = "demo"
    demand: DemandConfig = field(default_factory=lambda: DemandConfig(
        horizon=200, base_rates=DEFAULT_BASE_RATES, shocks=default_shocks()))
    sim: SimConfig = field(default_factory=SimConfig)

    @property
    def horizon(self) -> int:
        return self.demand.horizon

    def with_fleet(self, fleet_size: int) -> "Scenario":
        return replace(self, sim=replace(self.sim, fleet_size=fleet_size))

    def without_shocks(self) -> "Scenario":
        return replace(self, demand=replace(self.demand, shocks=()))

    def with_shocks(self, shocks: Sequence[Shock]) -> "Scenario":
        return replace(self, demand=replace(self.demand, shocks=tuple(shocks)))

    def with_horizon(self, horizon: int) -> "Scenario":
        return replace(self, demand=replace(self.demand, horizon=horizon))


def default_scenario() -> Scenario:
    return Scenario()


@dataclass
class EpisodeRecord:
    policy_name: str
    seed: int
    metrics: dict
    result: SimulationResult
    trace: DemandTrace

    @property
    def zone_table(self) -> pd.DataFrame:
        return zone_table(self.result)


def make_trace(scenario: Scenario, seed: int) -> DemandTrace:
    return generate_demand_trace(scenario.demand, seed)


def run_episode(policy: AllocationPolicy, scenario: Scenario, seed: int,
                trace: DemandTrace | None = None) -> EpisodeRecord:
    """Run one episode. ``trace`` may be supplied so several policies share it."""
    trace = trace if trace is not None else make_trace(scenario, seed)
    sim = Simulator(scenario.sim, trace)
    if hasattr(policy, "bind_oracle"):          # the ONLY path that hands future demand to a policy
        policy.bind_oracle(sim.oracle_demand_trace())
    result = sim.run(policy)
    metrics = compute_metrics(result)
    if hasattr(policy, "episode_stats"):        # solver stats etc. (planner policies)
        metrics.update(policy.episode_stats())
    return EpisodeRecord(policy.name, seed, metrics, result, trace)


@dataclass
class PairedResult:
    per_seed: pd.DataFrame          # one row per (policy, seed), scalar metrics
    differences: pd.DataFrame       # tidy per-seed paired differences
    comparisons: pd.DataFrame       # mean diff + bootstrap CI per pair and metric



def run_paired(policies: Sequence[AllocationPolicy], scenario: Scenario,
               seeds: Sequence[int] | None = None,
               metrics: Sequence[str] = DEFAULT_COMPARISON_METRICS,
               n_boot: int = 5000, alpha: float = 0.05, boot_seed: int = 12345) -> PairedResult:
    """Run every policy on identical traces for every seed; paired stats vs each other.

    ``differences`` holds ``value(policy_a) - value(policy_b)`` per seed for each
    ordered pair (a before b in ``policies``); for unmet metrics a *positive*
    difference means ``policy_b`` has less unmet demand.
    """
    seeds = list(range(DEFAULT_N_SEEDS)) if seeds is None else list(seeds)
    names = [p.name for p in policies]
    if len(set(names)) != len(names):
        raise ValueError(f"policy names must be unique, got {names}.")
    if not seeds:
        raise ValueError("need at least one seed.")
    rows = []
    for seed in seeds:
        trace = make_trace(scenario, seed)
        fp = trace.fingerprint()
        for p in policies:
            rec = run_episode(p, scenario, seed, trace=trace)
            assert rec.trace.fingerprint() == fp, "trace changed between policies"
            row = {"policy": p.name, "seed": seed}
            row.update({k: v for k, v in rec.metrics.items() if not isinstance(v, dict)})
            rows.append(row)
    per_seed = pd.DataFrame(rows)

    diff_rows, comp_rows = [], []
    rng = np.random.default_rng(boot_seed)
    for a, b in combinations(names, 2):
        da = per_seed[per_seed.policy == a].set_index("seed")
        db = per_seed[per_seed.policy == b].set_index("seed")
        for m in metrics:
            d = (da[m] - db[m]).dropna()
            for s, v in d.items():
                diff_rows.append({"policy_a": a, "policy_b": b, "metric": m, "seed": s, "diff": float(v)})
            mean, lo, hi = paired_bootstrap_ci(d.values, n_boot, alpha, rng)
            comp = {"policy_a": a, "policy_b": b, "metric": m, "n_seeds": len(d),
                    "mean_a": float(da[m].mean()), "mean_b": float(db[m].mean()),
                    "mean_diff_a_minus_b": mean, "ci_lo": lo, "ci_hi": hi}
            if m.startswith("unmet"):
                comp["improvement_percent_b_vs_a"] = improvement_percent(
                    float(da[m].mean()), float(db[m].mean()))
            comp_rows.append(comp)
    return PairedResult(per_seed, pd.DataFrame(diff_rows), pd.DataFrame(comp_rows))


