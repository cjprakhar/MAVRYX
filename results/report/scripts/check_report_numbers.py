"""Check every number quoted in the report against the stored source files.

READ-ONLY: reads the report, stored results, configs, docs, code and ``git log``; writes only
``results/report/number_check.txt``.

Method.  Every number token in the report (outside image links) is normalised (unicode minus -> '-',
thousands separators removed, sign dropped) and looked up in a corpus built from:
  * the text of every cited report / doc / config / code file (number tokens as written), and
  * every numeric cell of every cited CSV and every number in results/final_numbers.json, each added in the
    formats it could be quoted in (as stored; rounded to 0, 1, 2, 3 decimals; x100 rounded to 1 decimal for
    shares), and
  * the git history text (hashes, dates).
A token found nowhere is listed as UNMATCHED with the line it appears on, for manual review.  Small integers
(0-30) are matched trivially by the corpus and give only weak assurance; the list of unmatched tokens is the
useful output.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RES = ROOT / "results"
REPORT = RES / "report" / "MAVRYX_Complete_Technical_Report.md"
OUT = RES / "report" / "number_check.txt"

NUM = re.compile(r"(?<![\w.#/])[+\-−]?\d{1,3}(?:,\d{3})+(?:\.\d+)?(?![\w])|(?<![\w.#/])[+\-−]?\d+(?:\.\d+)?(?![\w])")


def norm(tok: str) -> str:
    t = tok.replace("−", "-").replace(",", "").lstrip("+-")
    if "." in t:
        t = t.rstrip("0").rstrip(".") if not t.endswith(".") else t
    return t or "0"


def variants(x: float) -> set[str]:
    out = set()
    for v in (x, abs(x)):
        out.add(norm(repr(v)))
        for d in range(0, 4):
            out.add(norm(f"{v:.{d}f}"))
    return out


def recompute_from_runs() -> list[str]:
    """Numbers the report computes itself from a per-run file (GreedyDemand and ablation means)."""
    import pandas as pd
    d = pd.read_csv(RES / "day2_metrics_rerun_ortools.csv")
    g = d.groupby(["scenario", "policy"]).unmet_including_pending.mean()
    a1 = g.xs("A1", level="policy")
    spread = max(abs(g.xs(p, level="policy") - a1).max() for p in ("A1_noReliability", "A1_noQuantiles"))
    return [f"GreedyDemand TUNING {g['TUNING', 'GreedyDemand']:.2f}, LARGER_SPIKE {g['LARGER_SPIKE', 'GreedyDemand']:.2f}, "
            f"LONG_HORIZON_REPEATED {g['LONG_HORIZON_REPEATED', 'GreedyDemand']:.2f}",
            "GreedyDemand worst in every scenario: " + str(all(
                g.xs(s, level="scenario").idxmax() == "GreedyDemand" for s in d.scenario.unique())),
            f"max |A1_noReliability or A1_noQuantiles - A1| = {spread:.2f}",
            f"A1_horizon1 == A0_none run for run (unmet): "
            f"{(d[d.policy == 'A1_horizon1'].sort_values(['scenario','seed']).unmet_including_pending.values == d[d.policy == 'A0_none'].sort_values(['scenario','seed']).unmet_including_pending.values).all()}"]


def text_tokens(text: str) -> set[str]:
    return {norm(m.group(0)) for m in NUM.finditer(text)}


def build_corpus() -> set[str]:
    corpus: set[str] = set()
    text_files = list(RES.glob("*.md")) + list((RES / "day4_eval").glob("*.md")) + list(RES.glob("*.json")) + [
        ROOT / "README.md", ROOT / "ENVIRONMENT.md", ROOT / "prototype" / "README.md",
        ROOT / "prototype" / "RUNBOOK_demo.md"]
    for pkg in ("environment", "evaluation", "forecasting", "earlywarn", "optimization", "agents", "prototype",
                "review", "replay"):
        text_files += list((ROOT / pkg).glob("*.py"))
    for f in text_files:
        if f.exists() and f.resolve() != REPORT.resolve():
            corpus |= text_tokens(f.read_text(encoding="utf-8", errors="replace"))
    # STRICT corpus: only summary tables, not the large per-run files (whose thousands of rounded cells
    # would match almost any 2-decimal number by accident).  Numbers computed for the report from a
    # per-run file are then reported as UNMATCHED and checked separately (see recompute_from_runs()).
    small = ["day2_success.csv", "day2_a1_vs_noaci.csv", "day2_a1_vs_a0none.csv", "day2_a1_vs_h1.csv",
             "day2_a1_vs_nominal.csv", "day3_7scen_table.csv", "day3_detection.csv", "day3_exploratory_table.csv",
             "day3_robust_table.csv", "day3_exploratory_detection.csv", "day4b_review_table.csv",
             "diag_current_rate_tuningseeds.csv", "bootstrap_sensitivity.csv", "day4_calibration_summary.csv"]
    csvs = [RES / s for s in small]
    for bk in ("networkx", "ortools"):
        csvs += [RES / "day4_eval" / bk / s for s in ("day4_lead_time_table.csv", "day4_fa_sweep_table.csv",
                                                      "day4_means.csv", "day4_hypotheses_results.csv",
                                                      "day4_false_alarm_cost.csv", "day4_win_tie_loss.csv")]
    for f in csvs:
        with open(f, newline="", encoding="utf-8", errors="replace") as fh:
            for row in csv.reader(fh):
                for cell in row:
                    try:
                        corpus |= variants(float(cell))
                    except ValueError:
                        corpus |= text_tokens(cell)

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            corpus.update(variants(float(o)))
        elif isinstance(o, str):
            corpus.update(text_tokens(o))
    walk(json.loads((RES / "final_numbers.json").read_text(encoding="utf-8")))
    log = subprocess.run(["git", "log", "--format=%h %H %ad %s", "--date=iso"], cwd=ROOT, capture_output=True,
                         text=True).stdout
    corpus |= text_tokens(log)
    return corpus


def main() -> int:
    corpus = build_corpus()
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    unmatched, total = [], 0
    for i, line in enumerate(lines, 1):
        body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)        # drop image links (file names)
        body = re.sub(r"`[^`]*\.(png|py|csv|md|json|svg|pdf|zip|bat)`", "", body)   # drop file names
        for m in NUM.finditer(body):
            total += 1
            if norm(m.group(0)) not in corpus:
                unmatched.append((i, m.group(0), line.strip()[:140]))
    rep = [f"numbers checked: {total}", f"unmatched: {len(unmatched)}", ""]
    rep += [f"line {i}: {tok}    | {ctx}" for i, tok, ctx in unmatched]
    rep += ["", "Recomputed from results/day2_metrics_rerun_ortools.csv (per-run file, not in the strict corpus):"]
    rep += recompute_from_runs()
    OUT.write_text("\n".join(rep) + "\n", encoding="utf-8")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
