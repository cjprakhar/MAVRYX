"""Recommendation cards: the structured record a human reviewer sees for one planning step.

A card is built from (a) the policy-visible :class:`StepObservation`, (b) the orders the policy
proposes and (c) whatever extra information a :class:`~review.adapters.PolicyAdapter` can read from the
policy.  A field the adapter cannot fill is ``None`` (JSON ``null``) - it is never estimated here.

Floats are rounded to 3 decimals when the card is built, so the card is exactly what the templated
summary (:mod:`review.summary`) prints.

Confidence rule (per proposed move)
-----------------------------------
Confidence describes **how much the destination zone's demand forecast can be trusted** at the step
the units would arrive.  It is NOT the probability that the move is a good decision.

    if the policy exposes no forecast:            confidence = None, label "unknown"
    width     = interval_hi - interval_lo          (central 80 % interval of the destination forecast,
                                                    in requests per step, at the arrival step)
    sharpness = 1 / (1 + width / 2)                (width 0 -> 1.0, 2 -> 0.5, 4 -> 0.333, 6 -> 0.25)
    rel       = destination reliability in [0, 1] if the policy has one, else 0.5 (neutral)
    confidence = 0.5 * rel + 0.5 * sharpness
    label      = "low" if confidence < 0.4, "high" if confidence >= 0.7, else "medium"

The weights and cut-offs are hand-set conventions fixed before any experiment; they were not fitted.
Consequences worth knowing: a policy without a reliability signal can reach at most 0.75, and a
high-demand zone has a wider count interval (hence lower confidence) than a quiet one.

Other fixed conventions: reliability flag "low" iff reliability < 0.5; interval "wide" iff
width >= 3 requests per step.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field

RELIABILITY_LOW = 0.5
WIDE_WIDTH = 3
LOW_CONFIDENCE, HIGH_CONFIDENCE = 0.4, 0.7
INTERVAL_LEVEL_PCT = 80
DIGITS = 3


def rnd(x):
    return None if x is None else round(float(x), DIGITS)


def confidence_score(interval_lo, interval_hi, reliability) -> float | None:
    """The documented rule (module docstring)."""
    if interval_lo is None or interval_hi is None:
        return None
    sharpness = 1.0 / (1.0 + max(interval_hi - interval_lo, 0) / 2.0)
    rel = 0.5 if reliability is None else min(max(float(reliability), 0.0), 1.0)
    return rnd(0.5 * rel + 0.5 * sharpness)


def confidence_label(score: float | None) -> str:
    if score is None:
        return "unknown"
    if score < LOW_CONFIDENCE:
        return "low"
    return "high" if score >= HIGH_CONFIDENCE else "medium"


def reliability_flag(reliability) -> str | None:
    if reliability is None:
        return None
    return "low" if reliability < RELIABILITY_LOW else "ok"


@dataclass
class Forecast:
    """Demand forecast for ONE step ahead of the card's step (``steps_ahead``)."""
    steps_ahead: int
    mean: float
    interval_lo: int
    interval_hi: int
    interval_level_pct: int = INTERVAL_LEVEL_PCT

    @property
    def wide(self) -> bool:
        return self.interval_hi - self.interval_lo >= WIDE_WIDTH


@dataclass
class ZoneCard:
    zone: str
    pending: int                              # requests waiting now (after dispatch)
    arrivals_now: int                         # requests that arrived this step
    units_available: int
    units_busy_or_inbound: int                # TRAVELLING/SERVING vehicles counted at destination
    forecast: Forecast | None = None          # next step (steps_ahead = 1)
    interval_wide: bool | None = None
    reliability: float | None = None
    reliability_flag: str | None = None       # "ok" | "low" | None
    change_detected_hold: bool | None = None  # True: change detector has replaced this zone's forecast
    approx_price: float | None = None         # coordinator's APPROXIMATE unit price - NOT a dual
    risk_score: float | None = None           # hook for a future A2 (empty today)
    warnings: list[str] = field(default_factory=list)      # hook for a future A2 (empty today)


@dataclass
class MoveCard:
    move_id: int
    from_zone: str
    to_zone: str
    units: int
    travel_steps: int
    vehicle_ids: list[int]
    reason: str
    expected_benefit: float | None = None     # see benefit_basis
    source_value_given_up: float | None = None
    benefit_basis: str | None = None
    destination_forecast: Forecast | None = None   # at the arrival step
    destination_reliability: float | None = None
    confidence: float | None = None
    confidence_label: str = "unknown"


@dataclass
class CommittedMove:
    """A move delayed at an earlier step that is executed now (not open for review again)."""
    from_zone: str
    to_zone: str
    units: int
    proposed_at_step: int


@dataclass
class RecommendationCard:
    card_id: str
    step: int
    scenario: str
    policy: str
    zones: list[ZoneCard]
    moves: list[MoveCard]
    committed_moves: list[CommittedMove] = field(default_factory=list)
    unavailable_fields: dict[str, str] = field(default_factory=dict)   # field -> why it is null

    def zone(self, name: str) -> ZoneCard:
        for z in self.zones:
            if z.zone == name:
                return z
        raise KeyError(name)

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, **kw) -> str:
        return json.dumps(self.to_dict(), allow_nan=False, **kw)
