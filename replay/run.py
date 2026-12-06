"""Build the replay trace and render it.

    MAVRYX_BACKEND=networkx python -m replay.run

Defaults: scenario TUNING, tuning seed 1000 (first tuning seed - not picked for its outcome), policies
A0_none, NominalPlanner, A1_cd, Oracle; card = A1_cd at the step given by
``replay.trace.choose_card_step``.  Writes results/<prefix>_trace.json, _frames.png, _overview.png and
.html.  ``--from-trace`` re-renders a saved trace without re-running anything.
"""
from __future__ import annotations

import argparse
import importlib
from pathlib import Path

from replay.render import render_frames, render_html, render_overview
from replay.trace import build_trace, choose_card_step, load_trace, save_trace

RESULTS = Path(__file__).resolve().parent.parent / "results"
POLICIES = ["A0_none", "NominalPlanner", "A1_cd", "Oracle"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scenario", default="TUNING")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--policies", nargs="+", default=POLICIES)
    ap.add_argument("--card-policy", default="A1_cd")
    ap.add_argument("--card-step", type=int, default=None)
    ap.add_argument("--frames", type=int, nargs="+", default=None)
    ap.add_argument("--prefix", default="day4b_replay")
    ap.add_argument("--import", dest="imports", action="append", default=[],
                    help="module to import first (e.g. one that registers A2)")
    ap.add_argument("--from-trace", default=None)
    a = ap.parse_args(argv)
    for module in a.imports:
        importlib.import_module(module)
    base = RESULTS / a.prefix
    if a.from_trace:
        trace = load_trace(a.from_trace)
    else:
        trace = build_trace(a.policies, a.scenario, a.seed)
        save_trace(trace, f"{base}_trace.json")
    card_policy = a.card_policy if a.card_policy in trace["policies"] else list(trace["policies"])[0]
    step = choose_card_step(trace, card_policy) if a.card_step is None else a.card_step
    render_frames(trace, f"{base}_frames.png", step, a.frames)
    render_overview(trace, f"{base}_overview.png", step, card_policy)
    render_html(trace, f"{base}.html", step, card_policy)
    meta = trace["meta"]
    print(f"scenario {meta['scenario']}, seed {meta['seed']}, card {card_policy} step {step}, "
          f"commit {meta['git_commit']}")
    for p, d in trace["policies"].items():
        during = sum(len(s["moves"]) for s in d["steps"]
                     if any(k["kind"].upper().endswith("SPIKE") and k["start"] <= s["step"] <= k["end"]
                            for k in meta["shocks"]))
        print(f"  {p}: unmet incl. pending {d['unmet_including_pending']}, units moved {d['units_moved']}, "
              f"move groups during spike {during}, solver {d['solver']}")


if __name__ == "__main__":
    main()
