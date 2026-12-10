"""Extended parity check: the live engine against the stored evaluation, cell by cell.

For each of the 7 scenarios in ``results/day3_combined_7scen.csv`` one seed is run to the end with all five
policies and the Oracle reference (6 cells per scenario, 42 in all).  Each cell's live end value of unmet demand
including waiting is compared with the stored value.  The stored values are OR-Tools runs, so equality is
expected on OR-Tools; with ``--backend networkx`` the tool measures how far the NetworkX fallback drifts.

    python -m prototype.parity                       # OR-Tools (default)
    python -m prototype.parity --backend networkx

Writes ``prototype/logs/parity_<backend>_<time>.md`` and ``.json``; exit code 0 when every cell is equal.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORED = "results/day3_combined_7scen.csv"
POLICIES = ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]
# one seed per scenario, spread over the 30 evaluation seeds; fixed so the list is the same on every run
SEEDS = {"TUNING": 0, "LARGER_SPIKE": 3, "COLLAPSE": 7, "GRADUAL_DRIFT": 11, "SHOCK_PLUS_DRIFT": 18,
         "MULTI_ZONE_SIMULTANEOUS": 22, "LONG_HORIZON_REPEATED": 27}


def stored_cells() -> dict:
    out = {}
    with open(ROOT / STORED, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out[(r["scenario"], r["policy"], int(r["seed"]))] = float(r["unmet_including_pending"])
    return out


def run(backend: str = "ortools") -> dict:
    from prototype import engine
    from prototype.registry import select_backend
    info = select_backend(backend)
    stored = stored_cells()
    scenarios = sorted({k[0] for k in stored})
    missing = sorted(set(scenarios) - set(SEEDS))
    if missing:
        raise SystemExit(f"no seed chosen for scenario(s) {missing}")
    cells, t0 = [], time.time()
    for scn in scenarios:
        seed = SEEDS[scn]
        s = engine.Session(scn, seed, POLICIES, info, reference=True)
        while not s.done:
            s.advance(25)
        st = s.state()
        got = {p["id"]: p["metrics"]["unmet_incl_pending"] for p in st["policies"]}
        got["Oracle"] = st["reference"]["cum_unmet"] + st["reference"]["pending"]
        for pid in POLICIES + ["Oracle"]:
            want = stored.get((scn, pid, seed))
            cells.append({"scenario": scn, "seed": seed, "policy": pid, "live": got[pid], "stored": want,
                          "equal": want is not None and got[pid] == want})
    return {"backend": {"requested": info.requested, "active": info.active, "fallback": info.fallback},
            "stored_file": STORED, "seconds": round(time.time() - t0, 1), "cells": cells,
            "n_equal": sum(c["equal"] for c in cells), "n": len(cells),
            "scenarios": scenarios, "taken": time.strftime("%Y-%m-%d %H:%M:%S")}


def markdown(res: dict) -> str:
    b = res["backend"]
    lines = [f"# Parity: live engine vs `{res['stored_file']}`", "",
             f"Backend: {b['active']} (requested {b['requested']}, fallback {b['fallback']}). Taken {res['taken']}, "
             f"{res['seconds']} s. Value: unmet demand including waiting at the end of the run.", "",
             f"**{res['n_equal']} of {res['n']} cells equal** across {len(res['scenarios'])} scenarios.", "",
             "| scenario | seed | policy | live | stored | equal |", "|---|---|---|---|---|---|"]
    for c in res["cells"]:
        lines.append(f"| {c['scenario']} | {c['seed']} | {c['policy']} | {c['live']:g} | "
                     f"{'–' if c['stored'] is None else format(c['stored'], 'g')} | {'yes' if c['equal'] else 'NO'} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--backend", default="ortools", choices=["ortools", "networkx", "auto"])
    ap.add_argument("--out", help="output stem (default prototype/logs/parity_<backend>_<time>)")
    a = ap.parse_args(argv)
    res = run(a.backend)
    stem = Path(a.out) if a.out else ROOT / "prototype" / "logs" / f"parity_{res['backend']['active']}_{time.strftime('%Y%m%d_%H%M%S')}"
    stem.parent.mkdir(parents=True, exist_ok=True)
    md = markdown(res)
    stem.with_suffix(".md").write_text(md, encoding="utf-8")
    stem.with_suffix(".json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(md)
    print(f"written: {stem.with_suffix('.md')}")
    return 0 if res["n_equal"] == res["n"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
