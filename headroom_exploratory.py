"""Stage 4 headroom check for the EXPLORATORY misspecified-demand scenarios: A0 and Oracle only, seeds 0-29."""
import sys
import pandas as pd
from evaluation.scenarios import EVAL_SEEDS, exploratory_scenarios
from evaluation.suite import run_suite
from headroom import headroom_table


def main():
    scs = exploratory_scenarios()
    df = run_suite(list(scs.values()), ["A0", "A0_none", "Oracle"], list(EVAL_SEEDS), 6, progress=False)
    t = headroom_table(df)
    t["A0_none"] = df[df.policy == "A0_none"].groupby("scenario").unmet_including_pending.mean()
    t.to_csv("results/headroom_exploratory.csv")
    print(t.round(2).to_string())


if __name__ == "__main__":
    main()
