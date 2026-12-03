"""Templated summary (Day 4B, stage 2)."""
from __future__ import annotations

import re

import pytest

from review.cards import Forecast, MoveCard, RecommendationCard, ZoneCard
from review.summary import summarise_card
from tests.test_review_cards import collect_cards

NUMBER = re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?![\w]|\.\d)")


def card_numbers(obj) -> set[float]:
    if isinstance(obj, dict):
        return set().union(set(), *(card_numbers(v) for v in obj.values()))
    if isinstance(obj, list):
        return set().union(set(), *(card_numbers(v) for v in obj))
    if isinstance(obj, (int, float)) and not isinstance(obj, bool):
        return {float(obj)}
    return set()


def assert_numbers_come_from_card(card: dict, text: str):
    # the policy name ("A1", "A1_cd") is an identifier, not a quantity
    body = text.replace(f"policy {card['policy']}", "policy")
    allowed = card_numbers(card)
    found = [float(x) for x in NUMBER.findall(body)]
    assert found, text
    assert not [x for x in found if x not in allowed], (text, card)


@pytest.mark.parametrize("name", ["A1", "A1_cd", "NominalPlanner", "A0"])
def test_numbers_in_text_appear_in_card_and_text_is_deterministic(name):
    _, cards = collect_cards(name)
    for _, _, card in cards:
        d = card.to_dict()
        text = summarise_card(card)
        assert text == summarise_card(d) == summarise_card(card)
        assert "None" not in text and "nan" not in text
        assert_numbers_come_from_card(d, text)
        if not card.moves:
            assert "No action proposed." in text and "Proposed move" not in text
        else:
            assert "No action proposed." not in text
            assert text.count("Proposed move") == len(card.moves)


def bare_card(**move_kw) -> RecommendationCard:
    zones = [ZoneCard("C", pending=0, arrivals_now=0, units_available=3, units_busy_or_inbound=0),
             ZoneCard("F", pending=6, arrivals_now=2, units_available=0, units_busy_or_inbound=1)]
    moves = [MoveCard(0, "C", "F", 2, 3, [4, 5], "r", **move_kw)]
    return RecommendationCard("x", 42, "S", "P", zones, moves)


def test_missing_fields_produce_no_invented_statements():
    text = summarise_card(bare_card())
    assert "move 2 vehicles from Zone C to Zone F (travel 3 steps)" in text
    assert "Zone F: 6 pending requests" in text
    assert "No benefit estimate is available" in text and "Confidence unknown." in text
    for word in ("forecast", "reliability", "Uncertainty", "risk", "Warning", "change detected", "None"):
        assert word not in text, word


def test_uncertainty_sentence_for_low_reliability_and_wide_interval():
    card = bare_card(confidence=0.2, confidence_label="low",
                     destination_forecast=Forecast(3, 2.5, 0, 6), expected_benefit=0.9)
    card.zones[1].forecast = Forecast(1, 2.4, 0, 5)
    card.zones[1].interval_wide = True
    card.zones[1].reliability = 0.1
    card.zones[1].reliability_flag = "low"
    text = summarise_card(card)
    assert ("Uncertainty: for Zone F, forecast reliability is low and the forecast interval at arrival "
            "is wide (0 to 6).") in text
    assert_numbers_come_from_card(card.to_dict(), text)


def test_no_uncertainty_sentence_when_reliable_and_narrow():
    card = bare_card(destination_forecast=Forecast(3, 0.4, 0, 1))
    card.zones[1].interval_wide = False
    card.zones[1].forecast = Forecast(1, 0.4, 0, 1)
    card.zones[1].reliability, card.zones[1].reliability_flag = 0.9, "ok"
    assert "Uncertainty" not in summarise_card(card)


def test_empty_card():
    card = bare_card()
    card.moves = []
    for z in card.zones:
        z.pending = 0
    text = summarise_card(card)
    assert "No action proposed." in text and "No requests are pending in any zone." in text
    assert "Zone C" not in text
