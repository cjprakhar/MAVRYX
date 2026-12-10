"""The stored-results ("honesty") panel: tables read from the stored result files at runtime.

Nothing here is typed in by hand: every number is read from, or computed directly from, a file under
``results/`` (read only).  Each table carries its source file, backend and seeds.
``tests/test_prototype_phase4.py`` recomputes the tables from the per-seed data (including the bootstrap
intervals, with the project's own ``paired_table``) and checks they equal what this module returns.
"""
from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TABLE = "results/day3_7scen_table.csv"               # means and paired 95% bootstrap CIs (OR-Tools)
PER_SEED = "results/day3_combined_7scen.csv"         # per-seed runs behind that table (OR-Tools)
SUCCESS = "results/day2_success.csv"                 # predefined success criterion, A1 vs A0
DAY4 = "results/day4_eval/{backend}/day4_hypotheses_results.csv"
DAY4_METRICS = "results/day4_eval/{backend}/day4_eval_metrics.csv"
DAY4_TEXT = "results/day4_eval/day4_hypothesis_evaluation.md"
REFS = ("A0", "A0_none", "NominalPlanner")
SEEDS = "evaluation seeds 0-29"

CLAIMS = {
    "H1": "Advance warning helps: A2 has fewer unmet requests than A1",
    "H2": "False alarms have a cost",
    "H3": "Uncertainty-aware bidding adds to the warning: A2 has fewer unmet requests than Nominal_warn",
    "H4": "No gain without lead time (a sanity and leak check)",
}
ALLOWED = [
    "Calibrated forecasting and coordinated allocation run end to end, in simulation.",
    "False alarms have a measurable cost (extra vehicle moves, and extra unmet requests in shock scenarios).",
]
NOT_ALLOWED = [
    "A1 always has fewer unmet requests than A0.",
    "A1 does better than the strong baselines (A0_none, NominalPlanner).",
    "A2 does better than A1.",
    "ACI (adaptive calibration) improves allocation.",
    "Early warning always helps.",
    "MAVRYX does better than the clairvoyant Oracle.",
]
SCOPE = "All results are from simulation with synthetic demand; no real data was used."


def _f(x):
    """Float for JSON (None for NaN)."""
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def _read(rel: str) -> pd.DataFrame:
    return pd.read_csv(ROOT / rel)


def _verdict(lo: float, hi: float) -> str:
    """Neutral reading of a 95% interval of (reference - A1): above 0 means A1 had fewer unmet."""
    if lo > 0:
        return "A1 fewer (interval above 0)"
    if hi < 0:
        return "A1 more (interval below 0)"
    return "no clear difference (interval includes 0)"


def per_scenario() -> dict:
    tbl, raw, ok = _read(TABLE), _read(PER_SEED), _read(SUCCESS).set_index("scenario")
    a1 = tbl[tbl.policy == "A1"].set_index("scenario")
    rows, counts = [], {r: {"A1 fewer": 0, "no clear difference": 0, "A1 more": 0} for r in REFS}
    for scn in a1.index:
        piv = raw[raw.scenario == scn].pivot(index="seed", columns="policy", values="unmet_including_pending")
        comps = {}
        for ref in REFS:
            d = piv[ref] - piv["A1"]
            lo, hi = float(a1.loc[scn, f"vs_{ref}_lo"]), float(a1.loc[scn, f"vs_{ref}_hi"])
            v = _verdict(lo, hi)
            counts[ref][v.split(" (")[0]] += 1
            comps[ref] = {"diff": _f(a1.loc[scn, f"vs_{ref}"]), "lo": lo, "hi": hi, "reading": v,
                          "ref_unmet": _f(piv[ref].mean()),
                          "seeds_a1_fewer": int((d > 0).sum()), "seeds_equal": int((d == 0).sum()),
                          "seeds_a1_more": int((d < 0).sum()), "n_seeds": int(d.size)}
        rows.append({"scenario": scn, "tuning_scenario": scn == "TUNING", "a1_unmet": _f(a1.loc[scn, "unmet"]),
                     "comparisons": comps,
                     "criterion": {"c1": bool(ok.loc[scn, "C1_unmet_ci_excludes_0"]),
                                   "c2": bool(ok.loc[scn, "C2_recovers_faster"]), "met": bool(ok.loc[scn, "PASS"])}})
    met = sum(r["criterion"]["met"] for r in rows)
    return {"rows": rows, "counts": counts,
            "criterion": {"met": met, "of": len(rows),
                          "rule": "predefined before evaluation: (C1) A0 - A1 unmet, paired 95% bootstrap interval "
                                  "excludes 0, and (C2) faster mean adaptation after the first shock",
                          "source": SUCCESS},
            "sign": "difference = reference - A1 in unmet requests (incl. waiting at the end) per run; "
                    "positive means A1 had fewer",
            "source": {"files": [TABLE, PER_SEED], "backend": "ortools", "seeds": SEEDS,
                       "note": "paired 95% percentile bootstrap, 5000 resamples (evaluation/day3_report.py)"}}


def oracle_headroom() -> dict:
    tbl, raw = _read(TABLE), _read(PER_SEED)
    rows = []
    for scn in tbl[tbl.policy == "A1"].scenario:
        piv = raw[raw.scenario == scn].pivot(index="seed", columns="policy", values="unmet_including_pending")
        a0, a1, orc = piv["A0"].mean(), piv["A1"].mean(), piv["Oracle"].mean()
        gap = tbl[(tbl.scenario == scn) & (tbl.policy == "A1")].gap_closed.iloc[0]
        rows.append({"scenario": scn, "A0": _f(a0), "A1": _f(a1), "Oracle": _f(orc),
                     "a1_minus_oracle": _f(a1 - orc), "gap_closed": _f(gap), "n_seeds": int(piv["Oracle"].size)})
    nx, ot = _read(DAY4_METRICS.format(backend="networkx")), _read(DAY4_METRICS.format(backend="ortools"))
    by_backend = []
    for scn in sorted(set(nx[nx.policy == "Oracle"].scenario)):
        cell = lambda d: d[(d.policy == "Oracle") & (d.scenario == scn)].unmet_including_pending
        by_backend.append({"scenario": scn, "networkx": _f(cell(nx).mean()), "ortools": _f(cell(ot).mean()),
                           "n_seeds": int(cell(nx).size)})
    return {"rows": rows,
            "gap_note": "share of the A0-to-Oracle gap closed by A1 = (A0 - A1) / (A0 - Oracle)",
            "source": {"files": [PER_SEED, TABLE], "backend": "ortools", "seeds": SEEDS},
            "by_backend": {"rows": by_backend, "files": [DAY4_METRICS.format(backend="networkx"),
                                                         DAY4_METRICS.format(backend="ortools")],
                           "note": "Day 4 Oracle runs on each backend, same seeds 0-29; shown separately, "
                                   "never mixed with the table above"}}


def day4() -> dict:
    res = {b: _read(DAY4.format(backend=b)).set_index("id") for b in ("networkx", "ortools")}

    def cell(b, key):
        r = res[b].loc[key]
        return {"diff": _f(r["diff"]), "lo": _f(r["ci_lo"]), "hi": _f(r["ci_hi"]), "outcome": str(r["outcome"]),
                "test": str(r["test"])}

    def label(hid):
        outs = {res[b].loc[hid, "outcome"] for b in res}
        if hid in ("H1", "H3"):
            cis = [cell(b, hid) for b in res]
            if outs == {"not supported"} and all(c["lo"] <= 0 <= c["hi"] for c in cis):
                return "inconclusive (interval includes 0 on both backends; not supported)"
        if hid == "H4" and outs == {"supported"}:
            return "supported, trivially: a sanity and leak check that passes when the code is correct"
        return " / ".join(sorted(outs))

    rows = []
    for hid in ("H1", "H2", "H3", "H4"):
        if hid == "H2":
            parts = {b: {"H2a": cell(b, "H2a"), "H2b": cell(b, "H2b")} for b in res}
        elif hid == "H4":
            parts = {b: {k: cell(b, k) for k in ("H4 clean", "H4 moderate", "H4 poor")} for b in res}
        else:
            parts = {b: {hid: cell(b, hid)} for b in res}
        rows.append({"id": hid, "claim": CLAIMS[hid], "label": label(hid), "parts": parts,
                     "outcome": {b: str(res[b].loc[hid, "outcome"]) for b in res}})
    fa = {b: {"extra_moves_no_shock": cell(b, "H2a"), "extra_unmet_shock": cell(b, "H2b")} for b in res}
    return {"rows": rows, "false_alarm": fa,
            "false_alarm_note": "A2 at 3.0 false alarms per zone per 100 steps minus A2 with none, lead 5: "
                                "extra repositioning trips per NO_SHOCK run, and extra unmet requests pooled "
                                "over the shock scenarios",
            "primary_backend": "networkx",
            "source": {"files": [DAY4.format(backend="networkx"), DAY4.format(backend="ortools")],
                       "text": DAY4_TEXT, "seeds": "30 paired seeds",
                       "note": "Day 4 primary backend NetworkX; OR-Tools is the sensitivity run. A2 is the "
                               "early-warning policy evaluated on Day 4; it is not part of this demonstration "
                               "and never runs together with CUSUM (A1_cd)."}}


def build() -> dict:
    return {"per_scenario": per_scenario(), "oracle": oracle_headroom(), "day4": day4(),
            "claims": {"allowed": ALLOWED, "not_allowed": NOT_ALLOWED, "scope": SCOPE}}
