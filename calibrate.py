"""Scenario calibration for A0 (run: ``python calibrate.py``).

Checks, over a set of seeds (default 20, seeds 0..19):
  1. No-shock run: pre-shock utilization ~50-60 %, A0 unmet ~ 0.
  2. Demo shocks (SPIKE + RAMP): A0 unmet rises noticeably after the shock.
  3. Sanity: huge fleet -> unmet ~ 0; fleet of 1 -> unmet high.
  4. rebalance_mode "return_home" vs "none" (harness check, NOT a proposal result).
Writes ``results/calibration.json`` and prints a summary.  Involves A0 only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from evaluation.baseline import A0Policy
from evaluation.experiments import default_scenario, run_episode, run_paired
from evaluation.metrics import to_jsonable


def _avg(vals) -> float:
    return float(np.mean(vals))


def calibrate(n_seeds: int = 20) -> dict:
    sc = default_scenario()
    seeds = list(range(n_seeds))
    shock_start = min(s.start for s in sc.demand.shocks)
    a0 = A0Policy()
    out: dict = {"n_seeds": n_seeds, "shock_start": shock_start,
                 "fleet_size": sc.sim.fleet_size, "max_wait": sc.sim.max_wait,
                 "service_duration": sc.sim.service_duration,
                 "base_rates": list(sc.demand.base_rates), "shocks": [s.to_dict() for s in sc.demand.shocks]}

    def collect(scenario, policy=a0):
        recs = [run_episode(policy, scenario, s) for s in seeds]
        pre_u, pre_unmet, post_unmet, post_req, tot_unmet, tot_req = [], [], [], [], [], []
        for r in recs:
            h = r.result.history
            pre_u.append(float((h.travelling + h.serving)[:shock_start].mean() / scenario.sim.fleet_size))
            pre_unmet.append(float(h.unmet_new[:shock_start].sum()))
            post_unmet.append(float(h.unmet_new[shock_start:].sum()))
            post_req.append(float(h.arrivals[shock_start:].sum()))
            tot_unmet.append(r.metrics["unmet_including_pending"])
            tot_req.append(r.metrics["total_requests"])
        return {"pre_shock_utilization": _avg(pre_u), "pre_shock_unmet": _avg(pre_unmet),
                "post_shock_unmet": _avg(post_unmet), "post_shock_requests": _avg(post_req),
                "unmet_including_pending": _avg(tot_unmet), "total_requests": _avg(tot_req),
                "unmet_rate": _avg(tot_unmet) / _avg(tot_req)}

    out["no_shock"] = collect(sc.without_shocks())
    out["demo_shocks"] = collect(sc)
    out["huge_fleet_100"] = collect(sc.with_fleet(100), A0Policy())
    out["fleet_1"] = collect(sc.with_fleet(1), A0Policy())

    paired = run_paired([A0Policy(rebalance_mode="return_home"), A0Policy(rebalance_mode="none")],
                        sc, seeds)
    ps = paired.per_seed.groupby("policy")[["unmet_including_pending", "avg_response_time",
                                            "units_moved", "vehicle_utilization"]].mean()
    out["rebalance_modes_mean"] = ps.to_dict(orient="index")
    out["rebalance_return_home_minus_none"] = paired.comparisons[
        paired.comparisons.metric.isin(["unmet_including_pending", "units_moved"])
    ].to_dict(orient="records")
    return to_jsonable(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--out", type=Path, default=Path(__file__).parent / "results" / "calibration.json")
    args = ap.parse_args()
    res = calibrate(args.seeds)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(res, indent=2))
    print(json.dumps(res, indent=2))
    print(f"\nwritten to {args.out}")


if __name__ == "__main__":
    main()
