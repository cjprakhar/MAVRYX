"""MAVRYX runner: simulate one episode with A0 and write results/.

Examples
--------
    python main.py
    python main.py --horizon 200 --seed 7 --fleet-size 20 --policy a0
    python main.py --policy a0_none --shocks my_shocks.json
    python main.py --no-shocks

Shock JSON: a list of objects, e.g.
    [{"kind": "SPIKE", "zones": ["E"], "start": 80, "duration": 50, "multiplier": 10},
     {"kind": "RAMP", "zones": ["C"], "start": 100, "duration": 60,
      "start_multiplier": 1, "end_multiplier": 5, "after": "hold"}]
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from environment.demand_generator import Shock
from evaluation.baseline import A0Policy
from evaluation.experiments import DEMO_SEED, default_scenario, run_episode
from evaluation.metrics import to_jsonable
from visualization.dashboard import plot_demand_and_unmet

ROOT = Path(__file__).resolve().parent
POLICIES = {
    "a0": lambda: A0Policy(rebalance_mode="return_home"),
    "a0_none": lambda: A0Policy(rebalance_mode="none"),
}


def _fmt(x, digits: int = 3) -> str:
    return "n/a" if x is None or x != x else (f"{x:.{digits}f}" if isinstance(x, float) else str(x))


def main(argv: list[str] | None = None) -> dict:
    ap = argparse.ArgumentParser(description="MAVRYX simulation runner (A0 baseline).")
    ap.add_argument("--horizon", type=int, default=200)
    ap.add_argument("--seed", type=int, default=DEMO_SEED)
    ap.add_argument("--fleet-size", type=int, default=20)
    ap.add_argument("--policy", choices=sorted(POLICIES), default="a0")
    ap.add_argument("--shocks", type=Path, default=None, help="JSON file with a list of shocks")
    ap.add_argument("--no-shocks", action="store_true", help="run without any demand shock")
    ap.add_argument("--output-dir", type=Path, default=ROOT / "results")
    args = ap.parse_args(argv)

    sc = default_scenario().with_horizon(args.horizon).with_fleet(args.fleet_size)
    if args.no_shocks:
        sc = sc.without_shocks()
    elif args.shocks is not None:
        sc = sc.with_shocks([Shock.from_dict(d) for d in json.loads(args.shocks.read_text())])

    rec = run_episode(POLICIES[args.policy](), sc, args.seed)
    m = rec.metrics
    zt = rec.zone_table

    print("MAVRYX SIMULATION RESULTS")
    print("-------------------------")
    print(f"Policy: {rec.policy_name}   Seed: {args.seed}")
    print(f"Simulation steps: {m['simulation_steps']}")
    print(f"Total zones: {m['total_zones']}")
    print(f"Total ambulances: {m['total_ambulances']}")
    print(f"Total requests: {m['total_requests']}")
    print(f"Requests served: {m['requests_served']}")
    print(f"Unmet demand: {m['unmet_demand']}")
    print(f"Pending at end: {m['pending_at_end']}")
    print(f"Average response time: {_fmt(m['avg_response_time'])}")
    print(f"95th-percentile response time: {_fmt(m['p95_response_time'])}")
    print(f"Total units moved: {m['units_moved']} "
          f"(dispatch {m['dispatch_trips']} + repositioning {m['reposition_trips']})")
    print(f"Vehicle utilization: {_fmt(m['vehicle_utilization'])}")
    print()
    print(zt.to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    rec.result.history.to_csv(out / "simulation_history.csv", index=False)
    zt.to_csv(out / "zone_metrics.csv", index=False)
    summary = {"policy": rec.policy_name, "seed": args.seed,
               "shocks": [s.to_dict() for s in sc.demand.shocks], **m}
    (out / "summary_metrics.json").write_text(json.dumps(to_jsonable(summary), indent=2))
    chart = plot_demand_and_unmet(rec.result.history, sc.demand.shocks, out / "demand_unmet.png",
                                  title=f"MAVRYX {rec.policy_name} (seed {args.seed})")
    print(f"\nSaved: {out / 'simulation_history.csv'}, {out / 'zone_metrics.csv'}, "
          f"{out / 'summary_metrics.json'}, {chart}")
    return summary


if __name__ == "__main__":
    main()
