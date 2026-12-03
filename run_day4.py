"""Day-4 driver.

    python run_day4.py estimators   # fit on seeds 2000-2099, calibration on tuning seeds 1000-1029
    python run_day4.py tune         # A2 / Nominal_warn / RiskHeuristic parameters, tuning seeds ONLY
    python run_day4.py eval         # pre-registered experiment, evaluation seeds 0-29
    python run_day4.py report       # tables from the eval file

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
from evaluation.scenarios import TUNING_SEEDS, tuning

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


if __name__ == "__main__":
    {"estimators": do_estimators}[sys.argv[1]]()
