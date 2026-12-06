"""Day-4 driver.

    python run_day4.py estimators   # fit on seeds 2000-2099, calibration on tuning seeds 1000-1029
    python run_day4.py tune         # A2 / Nominal_warn / RiskHeuristic parameters, tuning seeds ONLY
    python run_day4.py eval         # pre-registered experiment, evaluation seeds 0-29
    python run_day4.py fa_sweep     # exploratory false-alarm-rate sweep, seeds 0-29
    python run_day4.py report       # tables from the eval files

The solver backend is explicit.  Day-4 results were produced with MAVRYX_BACKEND=networkx (OR-Tools
import blocked on the machine); this script sets it unless the variable is already set.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("MAVRYX_BACKEND", "networkx")

import numpy as np
import pandas as pd

from earlywarn.config import LEAD_TIMES, PRESETS, preset
from earlywarn.estimator import (FEATURE_NAMES, H, TRAIN_SEEDS, ShockProbabilityEstimator, dataset,
                                 reliability_table, setting_key, training_schedule)
from evaluation.run_meta import run_meta, write_meta
from evaluation.scenarios import EVAL_SEEDS, TUNING_SEEDS, tuning

R = Path(__file__).resolve().parent / "results"
ESTIMATORS = R / "day4_estimators.json"


def do_estimators() -> None:
    coefs, summary, rel = {}, [], []
    for pname in PRESETS:
        for lead in LEAD_TIMES:
            cfg = preset(pname, lead)
            X, Y = dataset(cfg, TRAIN_SEEDS)
            est = ShockProbabilityEstimator.fit(X, Y)
            key = setting_key(pname, lead)
            coefs[key] = est.coef.tolist()
            base_train = Y.mean(axis=0)
            for label, schedule in (("random schedules", training_schedule),
                                    ("TUNING scenario", lambda s: tuning().demand)):
                Xv, Yv = dataset(cfg, TUNING_SEEDS, schedule)
                P = est.predict_features(Xv)
                for k in (2, H):
                    p, y = P[:, k - 1], Yv[:, k - 1]
                    brier = float(np.mean((p - y) ** 2))
                    ref = float(np.mean((base_train[k - 1] - y) ** 2))
                    summary.append({"preset": pname, "lead": lead, "data": label, "k": k, "n": len(y),
                                    "event_rate": float(y.mean()), "mean_predicted": float(p.mean()),
                                    "brier": brier, "brier_constant": ref,
                                    "brier_skill": 1 - brier / ref, "max_predicted": float(p.max())})
                    if k == H:
                        rel += [{"preset": pname, "lead": lead, "data": label, **row}
                                for row in reliability_table(p, y)]
            print(key, "fitted")
    ESTIMATORS.write_text(json.dumps({"features": FEATURE_NAMES, "horizon": H,
                                      "train_seeds": [TRAIN_SEEDS[0], TRAIN_SEEDS[-1]],
                                      "calibration_seeds": [TUNING_SEEDS[0], TUNING_SEEDS[-1]],
                                      "run_meta": run_meta(), "coef": coefs}, indent=1), encoding="utf-8")
    pd.DataFrame(summary).to_csv(R / "day4_calibration_summary.csv", index=False)
    pd.DataFrame(rel).to_csv(R / "day4_calibration_reliability.csv", index=False)
    write_meta(R / "day4_calibration_summary.csv", train_seeds="2000-2099", calibration_seeds="1000-1029")
    s = pd.DataFrame(summary)
    print(s[s.k == H].round(5).to_string(index=False))


TUNE_SETTINGS = (("moderate", 5), ("clean", 10))
WORKERS = 10


def _tune_eval(kind, configs, seeds=TUNING_SEEDS):
    """Mean over the tuning settings, TUNING scenario, tuning seeds.  ``configs``: list of parameter dicts."""
    from earlywarn.evaluate import run_jobs
    jobs = tuple((kind, p, l, cfg, i) for i, cfg in enumerate(configs) for p, l in TUNE_SETTINGS)
    df = run_jobs([tuning()], jobs, seeds, WORKERS)
    out = []
    for i, cfg in enumerate(configs):
        g = df[df.tag == i]
        out.append({"policy": kind, **cfg, "unmet": g.unmet_including_pending.mean(),
                    "moves": g.reposition_trips.mean(),
                    **{f"unmet_{p}_L{l}": g[(g.preset == p) & (g.lead == l)].unmet_including_pending.mean()
                       for p, l in TUNE_SETTINGS}})
    return out


def _best(rows, keys):
    r = min(rows, key=lambda r: (round(r["unmet"], 4), r["moves"]))
    return {k: r[k] for k in keys}


def do_tune() -> None:
    from earlywarn.belief import MixtureParams
    from earlywarn.evaluate import run_jobs
    from earlywarn.policies import FROZEN_FILE
    if FROZEN_FILE.exists():
        raise SystemExit(f"{FROZEN_FILE.name} already exists; a frozen config is never re-tuned.")
    log = []

    def stage(name, kind, base, grid, keys):
        rows = _tune_eval(kind, [{**base, **g} for g in grid])
        log.extend({"stage": name, **r} for r in rows)
        pd.DataFrame(log).to_csv(R / "day4_tuning_log.csv", index=False)
        best = _best(rows, keys)
        print(name, kind, "best", best, "unmet", round(min(r["unmet"] for r in rows), 3), flush=True)
        return best

    ref = run_jobs([tuning()], tuple((n, "-", -1) for n in ("A0_none", "NominalPlanner", "A1", "Oracle")),
                   TUNING_SEEDS, WORKERS)
    refs = ref.groupby("policy").unmet_including_pending.mean().round(3).to_dict()
    print("references (tuning seeds):", refs, flush=True)

    mix = MixtureParams().to_dict()
    keys = list(mix)
    mix = stage("s1 threshold x move cost", "A2", mix,
                [dict(threshold=t, alert_move_cost=m) for t in (0.05, 0.1, 0.2, 0.35) for m in (0.05, 0.1, 0.25, 0.5)], keys)
    mix = stage("s2 strength x amplitude", "A2", mix,
                [dict(strength=a, amp_scale=b) for a in (0.5, 1.0, 2.0) for b in (0.5, 1.0, 1.5)], keys)
    mix = stage("s3 persist", "A2", mix, [dict(persist=v) for v in (0, 3, 5, 8)], keys)
    risk = stage("risk threshold x units", "RiskHeuristic", dict(persist=mix["persist"]),
                 [dict(threshold=t, units=u) for t in (0.05, 0.1, 0.2, 0.35) for u in (2, 3, 4, 6)],
                 ["threshold", "units", "persist"])
    # sensitivity only (NOT used to choose parameters): Nominal_warn over the first grid
    stage("sensitivity Nominal_warn", "Nominal_warn", mix,
          [dict(threshold=t, alert_move_cost=m) for t in (0.05, 0.1, 0.2) for m in (0.1, 0.25, 0.5)], keys)
    at = _tune_eval("Nominal_warn", [mix])[0]
    FROZEN_FILE.write_text(json.dumps({
        "frozen_on": "TUNING scenario, tuning seeds 1000-1029 ONLY, before any evaluation seed was run "
                     "with a warning-informed policy",
        "tuning_settings (preset, lead)": TUNE_SETTINGS,
        "base_A1": "results/a1_frozen_config.json (v1, unchanged)",
        "base_NominalPlanner": "frozen registry entry (window 20, move cost 0.25, H 6)",
        "mixture": mix, "mixture_note": "shared by A2 and Nominal_warn; chosen on A2 only",
        "amplitude_prior_multipliers": [2, 4, 6, 10, 14],
        "RiskHeuristic": risk,
        "estimators": "results/day4_estimators.json (fit on seeds 2000-2099)",
        "tuning_seed_unmet": {**refs, "A2 (selected)": round(_tune_eval("A2", [mix])[0]["unmet"], 3),
                              "Nominal_warn (same params)": round(at["unmet"], 3)},
        "tuning_log": "results/day4_tuning_log.csv", "run_meta": run_meta()}, indent=2), encoding="utf-8")
    write_meta(R / "day4_tuning_log.csv", seeds="1000-1029", scenario="TUNING", settings=TUNE_SETTINGS)
    print(FROZEN_FILE.read_text())


BASE_JOBS = tuple((n, "-", -1) for n in ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Oracle"))
FA_SWEEP = (0.0, 0.1, 0.5, 1.5, 3.0)          # exploratory: only the false-alarm rate varies
FA_SWEEP_LEAD = 5


def do_eval() -> None:
    """Pre-registered experiment (results/day4_hypotheses.md), evaluation seeds 0-29."""
    from earlywarn.evaluate import day4_scenarios, run_jobs
    from earlywarn.policies import WARNING_POLICIES, load_frozen
    load_frozen()                                              # fail early if not frozen
    jobs = BASE_JOBS + tuple((n, p, l) for p in PRESETS for l in LEAD_TIMES for n in WARNING_POLICIES)
    df = run_jobs(list(day4_scenarios().values()), jobs, EVAL_SEEDS, WORKERS, progress=True)
    df.to_csv(R / "day4_eval_metrics.csv", index=False)
    write_meta(R / "day4_eval_metrics.csv", seeds="0-29", frozen="results/a2_frozen_config_v1.json",
               scenarios=list(day4_scenarios()))
    print("rows", len(df), "solver fallbacks", int(df.solver_fallbacks.fillna(0).sum()))


def do_fa_sweep() -> None:
    """EXPLORATORY: A2 at lead 5, clean miss/noise/leak, only the false-alarm rate changes (seeds 0-29)."""
    from dataclasses import replace
    from earlywarn.evaluate import day4_scenarios, episode_row
    from earlywarn.fa_sweep import run_sweep
    df = run_sweep(list(day4_scenarios().values()), FA_SWEEP, FA_SWEEP_LEAD, EVAL_SEEDS, WORKERS)
    df.to_csv(R / "day4_fa_sweep_metrics.csv", index=False)
    write_meta(R / "day4_fa_sweep_metrics.csv", seeds="0-29", lead=FA_SWEEP_LEAD, rates=FA_SWEEP,
               label="EXPLORATORY")
    print("rows", len(df))


def do_report() -> None:
    from earlywarn import report as rp
    df = pd.read_csv(R / "day4_eval_metrics.csv")
    rp.means_table(df).to_csv(R / "day4_means.csv", index=False)
    comp = rp.comparisons(df)
    comp.to_csv(R / "day4_comparisons.csv", index=False)
    lead = pd.concat([rp.smallest_lead(comp, "A2", ref, m) for ref in ("A1", "Nominal_warn")
                      for m in ("unmet_including_pending", "unmet_post20")])
    lead.to_csv(R / "day4_smallest_lead.csv", index=False)
    rp.win_tie_loss(comp).to_csv(R / "day4_win_tie_loss.csv", index=False)
    rp.false_alarm_cost(df).to_csv(R / "day4_false_alarm_cost.csv", index=False)
    sweep = R / "day4_fa_sweep_metrics.csv"
    if sweep.exists():
        from earlywarn.fa_sweep import summarise
        summarise(pd.read_csv(sweep), df).to_csv(R / "day4_fa_sweep_table.csv", index=False)
    print(lead[lead.scenario == rp.POOLED].to_string(index=False))


if __name__ == "__main__":
    {"estimators": do_estimators, "tune": do_tune, "eval": do_eval, "fa_sweep": do_fa_sweep, "report": do_report}[sys.argv[1]]()
