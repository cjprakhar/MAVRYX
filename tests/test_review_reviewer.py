"""Approve / override / reject (Day 4B, stage 3)."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from environment.policy import RepositionOrder, VehicleStatus
from environment.simulation import Simulator
from environment.travel_matrix import ZONE_NAMES
from evaluation.experiments import make_trace, run_episode
from evaluation.scenarios import tuning
from evaluation.suite import make_policy
from review.reviewer import (APPROVE, DELAY, MODIFY, REJECT, ApproveAllReviewer, CommandLineReviewer,
                             DelayReviewer, InvalidDecisionError, MoveDecision, RejectAllReviewer,
                             ReviewDecision, ReviewedPolicy, ThresholdReviewer, validate_orders)

SC = tuning()                 # full 200 steps: A1 proposes only a handful of moves
SEED = 1000
TIMING = ("solve_time_mean", "solve_time_max")


def episode(policy, scenario=SC, seed=SEED):
    return run_episode(policy, scenario, seed, trace=make_trace(scenario, seed))


def assert_identity(rec):
    m = rec.metrics
    assert m["total_requests"] == m["requests_served"] + m["unmet_demand"] + m["pending_at_end"]


@pytest.mark.parametrize("name", ["A1", "A1_cd", "NominalPlanner", "A0"])
def test_approve_all_is_identical_to_the_base_policy(name):
    base = episode(make_policy(name))
    rev = episode(ReviewedPolicy(make_policy(name), ApproveAllReviewer(), SC.name))
    pd.testing.assert_frame_equal(base.result.history, rev.result.history)
    assert base.result.vehicles == rev.result.vehicles
    assert [(r.state, r.vehicle_id, r.scene_step) for r in base.result.requests] == \
           [(r.state, r.vehicle_id, r.scene_step) for r in rev.result.requests]
    for k, v in base.metrics.items():
        if k not in TIMING:
            assert rev.metrics[k] == v or (v != v and rev.metrics[k] != rev.metrics[k]), k
    assert rev.metrics["review_units_proposed"] == base.metrics["reposition_trips"]


class NoRecallChecker:
    """Wraps a policy and asserts every executed order targets an AVAILABLE vehicle."""

    def __init__(self, inner):
        self.inner, self.name, self.n_orders = inner, inner.name, 0

    def initial_allocation(self, fleet, zones):
        return self.inner.initial_allocation(fleet, zones)

    def reposition(self, obs):
        orders = self.inner.reposition(obs)
        status = {v.vehicle_id: v.status for v in obs.vehicles}
        ids = [o.vehicle_id for o in orders]
        assert len(ids) == len(set(ids))
        assert all(status[i] is VehicleStatus.AVAILABLE for i in ids)
        self.n_orders += len(ids)
        return orders


class RandomReviewer:
    reviewer_id = "random_test"

    def __init__(self):
        import numpy as np
        self.rng = np.random.default_rng(5)

    def review(self, card):
        items = []
        for m in card.moves:
            act = [APPROVE, REJECT, MODIFY, DELAY][int(self.rng.integers(4))]
            if act == MODIFY:
                other = [z for z in ZONE_NAMES if z != m.from_zone]
                items.append(MoveDecision(m.move_id, act, to_zone=other[int(self.rng.integers(7))],
                                          units=1 + int(self.rng.integers(m.units))))
            else:
                items.append(MoveDecision(m.move_id, act))
        return ReviewDecision(items)


@pytest.mark.parametrize("reviewer", [RejectAllReviewer, DelayReviewer, RandomReviewer,
                                      lambda: ThresholdReviewer(0.5)])
@pytest.mark.parametrize("name", ["NominalPlanner", "A1_cd"])
def test_identity_and_no_recall_with_reviewer_in_the_loop(reviewer, name):
    pol = ReviewedPolicy(make_policy(name), reviewer(), SC.name)
    checked = NoRecallChecker(pol)
    rec = episode(checked)                    # the simulator would also raise InvalidOrderError
    assert_identity(rec)
    s = pol.stats
    assert s["moves_proposed"] > 0
    assert s["units_delayed"] == s["units_delayed_sent"] + s["units_delayed_lost"]
    assert checked.n_orders >= rec.result.reposition_trips
    assert sum(1 for v in rec.result.vehicles) == SC.sim.fleet_size


def test_reject_all_never_repositions():
    rec = episode(ReviewedPolicy(make_policy("NominalPlanner"), RejectAllReviewer(), SC.name))
    assert rec.result.reposition_trips == 0 and rec.metrics["review_moves_rejected"] > 0


def test_delay_sends_one_step_later_and_is_not_proposed_again():
    pol = ReviewedPolicy(make_policy("NominalPlanner"), DelayReviewer(), SC.name, keep_cards=True)
    rec = episode(pol)
    hist = rec.result.history.set_index("step")
    sent = {}
    for r in pol.log:
        if r["decision"] == "delayed_release" and r["units_sent"]:
            sent[r["step"]] = sent.get(r["step"], 0) + r["units_sent"]
    assert sent and {s: int(hist.repositioned[s]) for s in sent} == sent
    assert hist.repositioned.sum() == sum(sent.values())
    for r in pol.log:
        if r["decision"] == DELAY:
            assert any(x["decision"] == "delayed_release" and x["move_id"] == r["move_id"]
                       and x["card_id"] == r["card_id"] and x["step"] == r["step"] + 1 for x in pol.log)
    assert any(c.committed_moves for c in pol.cards)


def first_card_with_moves():
    """Drive NominalPlanner until its first proposal; returns (sim, obs, card, policy)."""
    trace = make_trace(SC, SEED)
    holder = {}

    class Capture:
        reviewer_id = "capture"

        def review(self, card):
            holder["card"] = card
            return ReviewDecision.all(card, APPROVE)

    pol = ReviewedPolicy(make_policy("NominalPlanner"), Capture(), SC.name)
    sim = Simulator(SC.sim, trace)
    sim.reset(pol.initial_allocation(SC.sim.fleet_size, 8))
    while True:
        obs = sim.begin_step()
        orders = pol.reposition(obs)
        if holder["card"].moves:
            return obs, holder["card"], orders
        sim.end_step(orders)


def decide(obs_card_decision, tmp_path=None):
    """Run one policy up to its first proposal and answer it with ``obs_card_decision(card)``."""
    class Once:
        reviewer_id = "tester"

        def review(self, card):
            return obs_card_decision(card) if card.moves else ReviewDecision()

    trace = make_trace(SC, SEED)
    pol = ReviewedPolicy(make_policy("NominalPlanner"), Once(), SC.name,
                         log_path=None if tmp_path is None else tmp_path / "log.jsonl")
    sim = Simulator(SC.sim, trace)
    sim.reset(pol.initial_allocation(SC.sim.fleet_size, 8))
    while True:
        obs = sim.begin_step()
        orders = pol.reposition(obs)
        sim.end_step(orders)
        if pol.stats["moves_proposed"]:
            return pol, obs, orders


def one(card, **kw):
    first = MoveDecision(card.moves[0].move_id, **kw)
    return ReviewDecision([first] + [MoveDecision(m.move_id, REJECT) for m in card.moves[1:]])


def test_modify_destination_and_count():
    chosen = {}

    def modify(card):
        m = card.moves[0]
        chosen["to"] = next(z for z in ZONE_NAMES if z not in (m.from_zone, m.to_zone))
        return one(card, action=MODIFY, to_zone=chosen["to"], units=1)

    pol, obs, orders = decide(modify)
    assert [o.target_zone for o in orders] == [ZONE_NAMES.index(chosen["to"])]
    assert pol.stats["moves_modified"] == 1


def test_approve_some():
    def first_only(card):
        return ReviewDecision.approve_some(card, [card.moves[0].move_id])

    pol, _, orders = decide(first_only)
    assert pol.stats["moves_approved"] == 1
    assert pol.stats["moves_approved"] + pol.stats["moves_rejected"] == pol.stats["moves_proposed"]
    assert len(orders) == pol.stats["units_proposed"] - pol.stats["units_rejected"]


@pytest.mark.parametrize("bad, message", [
    (dict(action=MODIFY, to_zone="Z"), "not a zone"),
    (dict(action=MODIFY, units=99), "only"),
    (dict(action=MODIFY, units=0), "positive integer"),
    (dict(action=MODIFY, units=1.5), "positive integer"),
    (dict(action="teleport"), "unknown action"),
    (dict(action=APPROVE, units=2), "only allowed with 'modify'"),
])
def test_invalid_overrides_raise_and_are_logged(tmp_path, bad, message):
    with pytest.raises(InvalidDecisionError, match=message):
        decide(lambda c: one(c, **bad), tmp_path)
    rows = [json.loads(x) for x in (tmp_path / "log.jsonl").read_text().splitlines()]
    assert rows[-1]["decision"] == "invalid" and message.split()[0] in rows[-1]["reason"]
    assert {"step", "card_id", "decision", "reviewer_id", "reason"} <= set(rows[-1])


@pytest.mark.parametrize("make, message", [
    (lambda c: one(c, action=MODIFY, to_zone=c.moves[0].from_zone), "equals source"),
    (lambda c: ReviewDecision(), "no decision"),
    (lambda c: ReviewDecision([MoveDecision(77, APPROVE)]), "unknown move id"),
    (lambda c: ReviewDecision([MoveDecision(1, APPROVE), MoveDecision(1, REJECT)]), "two decisions"),
])
def test_other_invalid_decisions(make, message):
    with pytest.raises(InvalidDecisionError, match=message):
        decide(make)


def test_moving_a_busy_vehicle_is_rejected():
    trace = make_trace(SC, SEED)
    sim = Simulator(SC.sim, trace)
    sim.reset(make_policy("A0").initial_allocation(20, 8))
    while True:
        obs = sim.begin_step()
        busy = [v for v in obs.vehicles if v.status is not VehicleStatus.AVAILABLE]
        if busy:
            break
        sim.end_step([])
    with pytest.raises(InvalidDecisionError, match="recalled"):
        validate_orders(obs, [RepositionOrder(busy[0].vehicle_id, (busy[0].zone + 1) % 8)])
    idle = obs.available()[0].vehicle_id
    with pytest.raises(InvalidDecisionError, match="twice"):
        validate_orders(obs, [RepositionOrder(idle, 1), RepositionOrder(idle, 2)])
    with pytest.raises(InvalidDecisionError, match="destination zone"):
        validate_orders(obs, [RepositionOrder(idle, 8)])


def test_log_lines(tmp_path):
    path = tmp_path / "d.jsonl"
    pol = ReviewedPolicy(make_policy("NominalPlanner"), ThresholdReviewer(0.4), SC.name, log_path=path)
    episode(pol)
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    assert rows == pol.log and len(rows) == pol.stats["moves_proposed"]
    for r in rows:
        assert {"step", "card_id", "decision", "reviewer_id", "reason"} <= set(r)
        assert r["decision"] == (APPROVE if r["confidence"] >= 0.4 else REJECT)


def test_command_line_reviewer():
    answers = iter(["huh", "r"])
    out = []

    def fake_input(prompt):
        return next(answers, "a")

    pol = ReviewedPolicy(make_policy("NominalPlanner"), CommandLineReviewer(fake_input, out.append), SC.name)
    episode(pol, SC.with_horizon(10))
    assert pol.stats["moves_rejected"] >= 1 and pol.stats["moves_approved"] >= 1
    assert any("Proposed move" in x for x in out) and any("Please answer" in x for x in out)

    def eof(prompt):
        raise EOFError

    pol = ReviewedPolicy(make_policy("NominalPlanner"), CommandLineReviewer(eof, out.append), SC.name)
    rec = episode(pol, SC.with_horizon(10))
    assert rec.result.reposition_trips == 0
