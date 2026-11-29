"""Stage 3 diagnostic: how much could PERFECT instantaneous change detection (no foresight) deliver?
Tuning scenario, TUNING SEEDS 1000-1029 only.  Compare CurrentRateOracle (true current rate, zero delay)
with A0_none, NominalPlanner, A1, Oracle (full foresight)."""
from evaluation.scenarios import TUNING_SEEDS, tuning
from evaluation.suite import run_suite


def main():
    names = ["A0", "A0_none", "NominalPlanner", "A1", "Oracle"] + [f"CROracle(mc={m})" for m in (0.05, 0.1, 0.25, 0.5)]
    df = run_suite([tuning()], names, list(TUNING_SEEDS), workers=6, progress=False)
    df.to_csv("results/diag_current_rate_tuningseeds.csv", index=False)
    g = df.groupby("policy").agg(unmet=("unmet_including_pending", "mean"), moved=("units_moved", "mean"),
                                 repo=("reposition_trips", "mean"))
    print(g.loc[names].round(2).to_string())


if __name__ == "__main__":
    main()
