"""Integration of the Day-4 (early warning, A2) and Day-4B (review, replay) lines of work.

Supported composition: ``ReviewedPolicy(WarningHarness(A2, signals), reviewer)``.  The card then comes from
the generic adapter (moves only): A2 has no registration with the review adapters yet.
"""
from __future__ import annotations

import pytest

from earlywarn.config import preset
from earlywarn.policies import WarningHarness, load_estimator, make_warning_policy
from earlywarn.signals import generate_warnings
from evaluation.experiments import run_episode
from evaluation.scenarios import all_scenarios, no_shock, tuning
from review.reviewer import ApproveAllReviewer, RejectAllReviewer, ReviewedPolicy

SEED = 1000                                                      # a tuning seed
MIX = dict(strength=1.0, threshold=0.05, amp_scale=1.0, alert_move_cost=0.1, persist=5)


def harness(sc):
    a2 = make_warning_policy("A2", load_estimator("clean", 5), MIX)
    return WarningHarness(a2, generate_warnings(sc.demand, SEED, preset("clean", 5)))


def test_scenarios_keep_both_lines():
    assert {"TUNING", "LARGER_SPIKE"} <= set(all_scenarios())
    assert no_shock().name == "NO_SHOCK" and "NO_SHOCK" not in all_scenarios()


def test_approve_all_over_a2_equals_unreviewed_a2():
    sc = tuning().with_horizon(110)
    plain = run_episode(harness(sc), sc, SEED)
    reviewed = ReviewedPolicy(harness(sc), ApproveAllReviewer(), scenario_name=sc.name)
    rec = run_episode(reviewed, sc, SEED)
    assert rec.result.history.equals(plain.result.history)
    assert reviewed.stats["moves_proposed"] == reviewed.stats["moves_approved"] > 0
    assert reviewed.base.policy.belief.n_alert_steps > 0          # warnings reached A2 through the review layer


def test_reject_all_over_a2_moves_nothing():
    sc = tuning().with_horizon(110)
    reviewed = ReviewedPolicy(harness(sc), RejectAllReviewer(), scenario_name=sc.name)
    rec = run_episode(reviewed, sc, SEED)
    assert reviewed.stats["moves_rejected"] > 0
    assert rec.metrics["reposition_trips"] == 0


@pytest.mark.parametrize("module", [
    "agents.a1", "environment.simulation", "forecasting.change_detection", "optimization.coordinator",
    "earlywarn.evaluate", "earlywarn.fa_sweep", "earlywarn.report", "replay.run", "review.demo",
    "review.experiment", "evaluation.run_meta", "visualization.dashboard", "run_day2", "run_day3",
])
def test_module_imports_from_unified_root(module, monkeypatch):
    import importlib
    import os
    monkeypatch.setattr(os, "environ", dict(os.environ))
    importlib.import_module(module)
