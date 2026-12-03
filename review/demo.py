"""Command-line demonstration of the review step (not an evaluation).

    python -m review.demo --policy NominalPlanner --scenario TUNING --seed 1000 --first 130 --last 140

Moves proposed between ``--first`` and ``--last`` are shown and wait for a/r; others are auto-approved.
Set MAVRYX_BACKEND=networkx if OR-Tools cannot be imported.
"""
from __future__ import annotations

import argparse

from evaluation.experiments import run_episode
from evaluation.scenarios import all_scenarios
from evaluation.suite import make_policy
from review.reviewer import CommandLineReviewer, ReviewedPolicy


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--policy", default="NominalPlanner")
    ap.add_argument("--scenario", default="TUNING", choices=sorted(all_scenarios()))
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--first", type=int, default=130)
    ap.add_argument("--last", type=int, default=140)
    ap.add_argument("--log", default=None, help="JSON-lines decision log to append to")
    a = ap.parse_args(argv)
    scenario = all_scenarios()[a.scenario]
    policy = ReviewedPolicy(make_policy(a.policy), CommandLineReviewer(window=(a.first, a.last)),
                            scenario_name=scenario.name, run_id=f"demo-seed{a.seed}", log_path=a.log)
    rec = run_episode(policy, scenario, a.seed)
    s = policy.stats
    print(f"\nFinished: {scenario.name} seed {a.seed}, {a.policy}. Moves proposed {s['moves_proposed']}, "
          f"rejected {s['moves_rejected']}. Unmet incl. pending {rec.metrics['unmet_including_pending']}, "
          f"solver {rec.metrics.get('solver_version')}.")


if __name__ == "__main__":
    main()
