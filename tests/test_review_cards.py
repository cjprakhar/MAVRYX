"""Recommendation cards (Day 4B, stage 1)."""
from __future__ import annotations

import json

import numpy as np
import pytest

from environment.simulation import Simulator
from environment.travel_matrix import ZONE_NAMES
from evaluation.experiments import make_trace
from evaluation.scenarios import tuning
from evaluation.suite import make_policy
from review.adapters import (A1Adapter, NominalAdapter, PolicyAdapter, build_card, make_adapter,
                             register_adapter, _REGISTRY)
from review.cards import confidence_label, confidence_score

SC = tuning().with_horizon(110)


def collect_cards(name: str, seed: int = 1000, scenario=SC):
    trace = make_trace(scenario, seed)
    pol = make_policy(name)
    sim = Simulator(scenario.sim, trace)
    if hasattr(pol, "bind_oracle"):
        pol.bind_oracle(sim.oracle_demand_trace())
    sim.reset(pol.initial_allocation(scenario.sim.fleet_size, 8))
    ad = make_adapter(pol)
    out = []
    while not sim.done:
        obs = sim.begin_step()
        orders = ad.propose(obs)
        out.append((obs, orders, build_card(ad, obs, orders, scenario.name)))
        sim.end_step(orders)
    return ad, out


@pytest.fixture(scope="module", params=["A1", "A1_cd", "NominalPlanner"])
def run(request):
    return request.param, *collect_cards(request.param)


def test_adapter_type(run):
    name, ad, _ = run
    assert isinstance(ad, NominalAdapter if name == "NominalPlanner" else A1Adapter)


def test_cards_are_json_serialisable_and_consistent_with_orders(run):
    name, _, cards = run
    assert any(c.moves for _, _, c in cards), "expected at least one proposed move"
    for obs, orders, card in cards:
        json.loads(card.to_json())
        assert [z.zone for z in card.zones] == list(ZONE_NAMES)
        assert sum(z.units_available + z.units_busy_or_inbound for z in card.zones) == 20
        assert [z.pending for z in card.zones] == list(obs.pending_by_zone)
        assert sorted(v for m in card.moves for v in m.vehicle_ids) == sorted(o.vehicle_id for o in orders)
        for m in card.moves:
            assert m.units == len(m.vehicle_ids) >= 1
            assert m.travel_steps == obs.travel.travel_time(ZONE_NAMES.index(m.from_zone),
                                                            ZONE_NAMES.index(m.to_zone))
            assert m.reason and m.expected_benefit is not None and 0 <= m.expected_benefit <= m.units
            assert m.confidence is not None and 0 <= m.confidence <= 1
            assert m.confidence_label == confidence_label(m.confidence)


def test_field_support_per_policy(run):
    name, _, cards = run
    for _, _, card in cards:
        for z in card.zones:
            assert z.forecast is not None and z.forecast.interval_lo <= z.forecast.interval_hi
            assert z.risk_score is None and z.warnings == []
            if name == "NominalPlanner":
                assert z.reliability is None and z.reliability_flag is None and z.change_detected_hold is None
            elif name == "A1":
                assert 0 <= z.reliability <= 1 and z.change_detected_hold is None
            else:
                assert z.change_detected_hold is not None
                assert (z.reliability is None) == z.change_detected_hold


def test_generic_adapter_fills_moves_only_and_never_shows_oracle_future():
    for name in ("A0", "Oracle"):
        ad, cards = collect_cards(name)
        assert type(ad) is PolicyAdapter
        assert any(c.moves for _, _, c in cards)
        for _, _, card in cards:
            assert all(z.forecast is None and z.reliability is None for z in card.zones)
            for m in card.moves:
                assert m.expected_benefit is None and m.confidence is None and m.confidence_label == "unknown"
        assert "expected_benefit" in cards[0][2].unavailable_fields


def test_confidence_rule():
    assert confidence_score(None, None, 0.9) is None
    assert confidence_score(0, 0, 1.0) == 1.0
    assert confidence_score(0, 2, None) == 0.5
    assert confidence_score(0, 6, 0.0) == 0.125
    assert [confidence_label(x) for x in (None, 0.39, 0.4, 0.7)] == ["unknown", "low", "medium", "high"]


def test_a_new_adapter_can_supply_warnings_without_editing_the_policy():
    class Warned(NominalAdapter):
        def risk_scores(self, obs):
            return np.linspace(0, 1, obs.n_zones)

        def warnings(self, obs):
            return [["test warning"] if z == 4 else [] for z in range(obs.n_zones)]

    n = len(_REGISTRY)
    register_adapter(lambda p: p.name == "NominalPlanner", Warned)
    try:
        ad, cards = collect_cards("NominalPlanner", scenario=SC.with_horizon(5))
        assert isinstance(ad, Warned)
        card = cards[-1][2]
        assert card.zone("E").warnings == ["test warning"] and card.zone("H").risk_score == 1.0
    finally:
        del _REGISTRY[n:]
