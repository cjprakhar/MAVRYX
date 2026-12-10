"""Day-4 evaluation driver.  Same jobs, cell function and seeds as ``run_day4.py eval`` / ``fa_sweep``;
adds a checkpoint per cell, a log, and explicit failure reporting.  Writes only below results/day4_eval/.

    python results/day4_eval/scripts/run_eval.py networkx|ortools
"""
from __future__ import annotations

import os
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run_stage(name, fn, cells, keys, out_dir):
    """``cells``: argument tuples for ``fn``; ``keys``: matching (scenario, seed).  Returns all rows in order."""
    import pandas as pd
    ck = out_dir / "cells" / name
    ck.mkdir(parents=True, exist_ok=False)          # never reuse or overwrite an earlier run
    done, failed, t0 = {}, [], time.time()
    with ProcessPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(fn, c): i for i, c in enumerate(cells)}
        for n, f in enumerate(as_completed(futs), 1):
            i = futs[f]
            scn, seed = keys[i]
            try:
                done[i] = f.result()
                pd.DataFrame(done[i]).to_csv(ck / f"{scn}_seed{seed:02d}.csv", index=False)
                print(f"{time.strftime('%H:%M:%S')} {name} ok   {n}/{len(cells)} {scn} seed {seed} "
                      f"rows {len(done[i])}", flush=True)
            except Exception:
                failed.append((scn, seed))
                print(f"{name} FAILED {scn} seed {seed}\n{traceback.format_exc()}", flush=True)
    print(f"{name}: {len(done)}/{len(cells)} cells completed, {len(failed)} failed, "
          f"{time.time() - t0:.0f} s", flush=True)
    if failed:
        raise SystemExit(f"{name}: failed cells {failed}; no combined file written")
    return pd.DataFrame([row for i in range(len(cells)) for row in done[i]])


def main(backend: str) -> None:
    os.environ["MAVRYX_BACKEND"] = backend
    import run_day4 as drv
    from earlywarn import fa_sweep as fs
    from earlywarn.config import LEAD_TIMES, PRESETS
    from earlywarn.estimator import TRAIN_SEEDS, ShockProbabilityEstimator, dataset
    from earlywarn.evaluate import _cell, day4_scenarios
    from earlywarn.policies import WARNING_POLICIES, load_frozen
    from evaluation.run_meta import write_meta
    from evaluation.scenarios import EVAL_SEEDS

    load_frozen()
    out = OUT / backend
    out.mkdir(exist_ok=True)
    for f in ("day4_eval_metrics.csv", "day4_fa_sweep_metrics.csv"):
        if (out / f).exists():
            raise SystemExit(f"{out / f} exists; refusing to overwrite")
    scs = list(day4_scenarios().values())
    jobs = drv.BASE_JOBS + tuple((n, p, l) for p in PRESETS for l in LEAD_TIMES for n in WARNING_POLICIES)
    keys = [(s.name, int(seed)) for s in scs for seed in EVAL_SEEDS]

    df = run_stage("eval", _cell, [(s, int(seed), jobs) for s in scs for seed in EVAL_SEEDS], keys, out)
    df.to_csv(out / "day4_eval_metrics.csv", index=False)
    write_meta(out / "day4_eval_metrics.csv", seeds="0-29", frozen="results/a2_frozen_config_v1.json",
               scenarios=[s.name for s in scs], jobs_per_cell=len(jobs))

    items = [(r, ShockProbabilityEstimator.fit(*dataset(fs.sweep_config(r, drv.FA_SWEEP_LEAD), TRAIN_SEEDS)).coef)
             for r in drv.FA_SWEEP]
    sw = run_stage("fa_sweep", fs._cell, [(s, int(seed), items, drv.FA_SWEEP_LEAD) for s in scs for seed in EVAL_SEEDS],
                   keys, out)
    sw.to_csv(out / "day4_fa_sweep_metrics.csv", index=False)
    write_meta(out / "day4_fa_sweep_metrics.csv", seeds="0-29", lead=drv.FA_SWEEP_LEAD, rates=drv.FA_SWEEP,
               label="EXPLORATORY")
    print(f"{backend}: eval rows {len(df)}, sweep rows {len(sw)}, solver fallbacks "
          f"{int(df.solver_fallbacks.fillna(0).sum())} + {int(sw.solver_fallbacks.fillna(0).sum())}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
