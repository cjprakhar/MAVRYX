"""Day-2 evaluation consistency tests (small, in-process runs)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from evaluation.day2_report import POLICY_ORDER, summarise, success_table
from evaluation.metrics import gap_closed, improvement_percent
from evaluation.scenarios import EVAL_SEEDS, TUNING_SEEDS, all_scenarios, tuning
from evaluation.suite import run_suite


@pytest.fixture(scope="module")
def small_df():
    sc = tuning().with_horizon(110)
    return run_suite([sc], POLICY_ORDER, [0, 1, 2], workers=1, progress=False)


def test_identity_total_served_unmet_pending_every_policy(small_df):
    assert set(small_df.policy) == set(POLICY_ORDER)
    assert (small_df.total_requests == small_df.requests_served + small_df.unmet_demand
            + small_df.pending_at_end).all()
    assert (small_df.unmet_including_pending == small_df.unmet_demand + small_df.pending_at_end).all()


def test_all_policies_share_the_same_trace_totals(small_df):
    per_seed = small_df.groupby("seed").total_requests.nunique()
    assert (per_seed == 1).all()


def test_gap_closed_and_improvement_consistent_with_summary(small_df):
    s = summarise(small_df.assign(scenario="TUNING"))
    piv = small_df.pivot(index="seed", columns="policy", values="unmet_including_pending")
    a0, orc = piv["A0"].mean(), piv["Oracle"].mean()
    for pol in ("A1", "NominalPlanner", "A0_none"):
        row = s[s.policy == pol].iloc[0]
        assert row.improvement_pct_vs_A0 == pytest.approx(improvement_percent(a0, piv[pol].mean()))
        assert row.gap_closed == pytest.approx(gap_closed(a0, piv[pol].mean(), orc))
        # identity linking the two: gap = improvement% * a0 / (a0 - oracle) / 100
        if a0 != orc:
            assert row.gap_closed == pytest.approx(row.improvement_pct_vs_A0 / 100 * a0 / (a0 - orc))
        assert row.diff_vs_A0_mean == pytest.approx(a0 - piv[pol].mean())
    assert s[s.policy == "Oracle"].iloc[0].gap_closed == pytest.approx(1.0)
    assert s[s.policy == "A0"].iloc[0].gap_closed == pytest.approx(0.0)


def test_success_table_uses_predefined_criterion(small_df):
    s = summarise(small_df.assign(scenario="TUNING"))
    t = success_table(s).iloc[0]
    assert t.PASS == (bool(t.C1_unmet_ci_excludes_0) and bool(t.C2_recovers_faster))
    assert t.C1_unmet_ci_excludes_0 == bool(t.diff_A0_minus_A1 > 0 and t.ci_lo > 0)


def test_seed_split_disjoint_and_scenarios_named():
    assert set(TUNING_SEEDS).isdisjoint(EVAL_SEEDS)
    assert (min(TUNING_SEEDS), max(TUNING_SEEDS)) == (1000, 1029) and (min(EVAL_SEEDS), max(EVAL_SEEDS)) == (0, 29)
    names = set(all_scenarios())
    assert names == {"TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE", "GRADUAL_DRIFT",
                     "SHOCK_PLUS_DRIFT", "LONG_HORIZON_REPEATED"}
    assert all_scenarios()["LONG_HORIZON_REPEATED"].horizon >= 600


def test_frozen_config_exists_and_matches_a1():
    import json
    from pathlib import Path
    from evaluation.suite import make_policy
    f = json.loads((Path(__file__).resolve().parent.parent / "results" / "a1_frozen_config.json").read_text())
    p = make_policy("A1")
    assert p.belief.cfg.gamma == f["A1"]["gamma"] and p.coordinator.cfg.move_cost == f["A1"]["move_cost"]
