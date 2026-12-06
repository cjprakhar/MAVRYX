"""Record a JSON-able trace of one seeded episode per policy (all policies share the demand trace).

Per step: vehicles per zone by status after the step's repositioning orders were issued (busy units
counted at their destination), pending requests, cumulative UNMET (expired) requests, the moves
ordered, the card's templated summary and any warnings the policy's adapter reported.
"""
from __future__ import annotations

import json
from pathlib import Path

from environment.policy import VehicleStatus
from environment.simulation import Simulator
from environment.travel_matrix import ZONE_NAMES
from evaluation.experiments import make_trace
from evaluation.metrics import compute_metrics
from evaluation.scenarios import all_scenarios
from evaluation.suite import make_policy
from review.adapters import build_card, group_orders, make_adapter
from review.experiment import git_state
from review.reviewer import commit_view
from review.summary import summarise_card

CONFIGS = {
    "A0_none": "no parameters (A0, rebalance_mode='none')",
    "A0": "no parameters (A0, return home)",
    "NominalPlanner": "evaluation/policies_registry.py (window=20, horizon=6, move_cost=0.25)",
    "A1": "results/a1_frozen_config.json (v1)",
    "A1_cd": "results/a1_frozen_config.json (v1) + change detector from results/a1_frozen_config_v3.json",
    "Oracle": "evaluation/policies_registry.py (horizon=6, move_cost=0.1); CLAIRVOYANT, not deployable",
}


def record_policy(policy_name: str, scenario, seed: int, trace=None) -> dict:
    trace = trace if trace is not None else make_trace(scenario, seed)
    policy = make_policy(policy_name)
    sim = Simulator(scenario.sim, trace)
    if hasattr(policy, "bind_oracle"):
        policy.bind_oracle(sim.oracle_demand_trace())
    sim.reset(policy.initial_allocation(scenario.sim.fleet_size, sim.n_zones))
    adapter = make_adapter(policy)
    steps, warnings, cum = [], [], 0
    while not sim.done:
        obs = sim.begin_step()
        cum += int(sim.expired_last_step().sum())
        orders = adapter.propose(obs)
        card = build_card(adapter, obs, orders, scenario.name)
        view = commit_view(obs, orders)
        counts = {s: [0] * obs.n_zones for s in VehicleStatus}
        for v in view.vehicles:
            counts[v.status][v.zone] += 1
        for z in card.zones:
            warnings += [{"step": obs.step, "zone": z.zone, "text": w} for w in z.warnings]
        steps.append({
            "step": obs.step,
            "available": counts[VehicleStatus.AVAILABLE],
            "travelling": counts[VehicleStatus.TRAVELLING],
            "serving": counts[VehicleStatus.SERVING],
            "pending": [int(x) for x in obs.pending_by_zone],
            "cum_unmet": cum,
            "moves": [{"from": ZONE_NAMES[a], "to": ZONE_NAMES[b], "units": len(ids)}
                      for (a, b), ids in group_orders(obs, orders).items()],
            "summary": summarise_card(card),
        })
        sim.end_step(orders)
    m = compute_metrics(sim.result())
    stats = policy.episode_stats() if hasattr(policy, "episode_stats") else {}
    return {"config": CONFIGS.get(policy_name, "see the module that registers this policy"),
            "solver": stats.get("solver_version"),
            "unmet_including_pending": m["unmet_including_pending"],
            "total_requests": m["total_requests"], "units_moved": m["units_moved"],
            "steps": steps, "warnings": warnings}


def build_trace(policy_names, scenario_name: str = "TUNING", seed: int = 1000) -> dict:
    scenario = all_scenarios()[scenario_name]
    demand = make_trace(scenario, seed)
    policies = {p: record_policy(p, scenario, seed, demand) for p in policy_names}
    shocks = [{"kind": s.kind.value, "zones": [ZONE_NAMES[z] if isinstance(z, int) else str(z) for z in s.zones], "start": s.start,
               "end": min(s.start + s.duration, scenario.horizon) - 1} for s in scenario.demand.shocks]
    return {"meta": {"scenario": scenario_name, "seed": seed, "horizon": scenario.horizon,
                     "fleet_size": scenario.sim.fleet_size, "zones": list(ZONE_NAMES[:demand.counts.shape[1]]),
                     "shocks": shocks, "git_commit": git_state(),
                     "demand_fingerprint": str(demand.fingerprint())},
            "policies": policies}


def onset_of_abrupt_shock(meta: dict) -> int:
    spikes = [s["start"] for s in meta["shocks"] if s["kind"].upper().endswith("SPIKE")]
    return min(spikes or [s["start"] for s in meta["shocks"]])


def choose_card_step(trace: dict, policy: str) -> int:
    """Rule: first step at or after the abrupt shock's onset at which ``policy`` proposes a move;
    the onset itself if it never does."""
    onset = onset_of_abrupt_shock(trace["meta"])
    for s in trace["policies"][policy]["steps"]:
        if s["step"] >= onset and s["moves"]:
            return s["step"]
    return onset


def save_trace(trace: dict, path) -> None:
    Path(path).write_text(json.dumps(trace, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def load_trace(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
