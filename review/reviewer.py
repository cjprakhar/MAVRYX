"""Approve / override / reject: decisions, validation, ``ReviewedPolicy`` and reviewers.

``ReviewedPolicy(base_policy, reviewer)`` is an ``AllocationPolicy``.  Each step it:

1. releases moves delayed at the previous step (vehicles that were dispatched meanwhile are lost and
   logged; another idle vehicle in the same source zone may stand in);
2. shows the base policy those released moves as already under way, so it does not propose them again
   (the observation is unchanged when nothing was delayed);
3. calls the base policy, builds the card, asks the reviewer for one decision per proposed move;
4. validates ALL decisions, then applies them, logs them and returns the executed orders.

Dispatch of vehicles to requests is done by the simulator and is NOT reviewed; only repositioning is.

Decisions
---------
``approve`` | ``reject`` | ``modify`` (``to_zone`` and/or ``units``; the source cannot change) |
``delay`` (send one step later, without a second review).  Every proposed move needs exactly one.

Validation (an invalid decision is logged with ``"decision": "invalid"`` and raises
:class:`InvalidDecisionError`; nothing from that card is applied): known move id, no duplicates,
valid destination zone different from the source, positive integer unit count, only AVAILABLE vehicles
in the source zone, no vehicle used twice.  The final orders are re-checked by
:func:`validate_orders` (AVAILABLE only = the no-recall rule; fleet size conserved).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np

from environment.policy import RepositionOrder, StepObservation, VehicleStatus, VehicleView
from environment.travel_matrix import ZONE_NAMES

from review.adapters import PolicyAdapter, build_card, group_orders, make_adapter
from review.cards import CommittedMove, MoveCard, RecommendationCard
from review.summary import summarise_card

APPROVE, REJECT, MODIFY, DELAY = "approve", "reject", "modify", "delay"
ACTIONS = (APPROVE, REJECT, MODIFY, DELAY)


class InvalidDecisionError(ValueError):
    """A reviewer decision (or the resulting plan) breaks a rule of the system."""


@dataclass(frozen=True)
class MoveDecision:
    move_id: int
    action: str
    to_zone: str | None = None        # modify only
    units: int | None = None          # modify only
    reason: str = ""


@dataclass
class ReviewDecision:
    items: list[MoveDecision] = field(default_factory=list)

    @classmethod
    def all(cls, card: RecommendationCard, action: str, reason: str = "") -> "ReviewDecision":
        return cls([MoveDecision(m.move_id, action, reason=reason) for m in card.moves])

    @classmethod
    def approve_some(cls, card: RecommendationCard, move_ids, reason: str = "") -> "ReviewDecision":
        """Approve the listed moves, reject the rest."""
        ids = set(move_ids)
        unknown = ids - {m.move_id for m in card.moves}
        if unknown:
            raise InvalidDecisionError(f"unknown move id(s) {sorted(unknown)} on card {card.card_id}")
        return cls([MoveDecision(m.move_id, APPROVE if m.move_id in ids else REJECT, reason=reason)
                    for m in card.moves])


# ---------------------------------------------------------------------------------- reviewers
class ApproveAllReviewer:
    reviewer_id = "approve_all"

    def review(self, card: RecommendationCard) -> ReviewDecision:
        return ReviewDecision.all(card, APPROVE, "scripted: approve all")


class RejectAllReviewer:
    reviewer_id = "reject_all"

    def review(self, card: RecommendationCard) -> ReviewDecision:
        return ReviewDecision.all(card, REJECT, "scripted: reject all")


class ThresholdReviewer:
    """Rejects moves whose card confidence is below ``threshold`` (unknown confidence is rejected)."""

    def __init__(self, threshold: float) -> None:
        self.threshold = float(threshold)
        self.reviewer_id = f"threshold_{self.threshold:g}"

    def review(self, card: RecommendationCard) -> ReviewDecision:
        out = []
        for m in card.moves:
            ok = m.confidence is not None and m.confidence >= self.threshold
            out.append(MoveDecision(m.move_id, APPROVE if ok else REJECT,
                                    reason=f"confidence {m.confidence} vs threshold {self.threshold:g}"))
        return ReviewDecision(out)


class DelayReviewer:
    """Approves every proposed move but one step late (models review latency)."""

    reviewer_id = "delay_1"

    def review(self, card: RecommendationCard) -> ReviewDecision:
        return ReviewDecision.all(card, DELAY, "scripted: delay one step")


class CommandLineReviewer:
    """Demonstration only: prints the summary and asks approve / reject for the whole card.

    Cards with no proposed move are not prompted.  ``window=(first, last)`` limits prompting to those
    steps (other steps are approved automatically and logged as such).  End of input rejects."""

    reviewer_id = "cli"

    def __init__(self, input_fn: Callable[[str], str] = input, output_fn: Callable[[str], None] = print,
                 window: tuple[int, int] | None = None) -> None:
        self.input_fn, self.output_fn, self.window = input_fn, output_fn, window

    def review(self, card: RecommendationCard) -> ReviewDecision:
        if not card.moves:
            return ReviewDecision()
        if self.window and not self.window[0] <= card.step <= self.window[1]:
            return ReviewDecision.all(card, APPROVE, "auto-approved: outside the review window")
        self.output_fn("\n" + summarise_card(card))
        while True:
            try:
                ans = self.input_fn("Approve [a] or reject [r]? ").strip().lower()
            except EOFError:
                return ReviewDecision.all(card, REJECT, "no input: rejected")
            if ans in ("a", "approve"):
                return ReviewDecision.all(card, APPROVE, "approved at the command line")
            if ans in ("r", "reject"):
                return ReviewDecision.all(card, REJECT, "rejected at the command line")
            self.output_fn("Please answer 'a' or 'r'.")


# --------------------------------------------------------------------------------- validation
def validate_orders(obs: StepObservation, orders: Sequence[RepositionOrder]) -> None:
    """No-recall (AVAILABLE only), valid zones, no duplicates, fleet conserved."""
    by_id = {v.vehicle_id: v for v in obs.vehicles}
    seen: set[int] = set()
    after = np.zeros(obs.n_zones, dtype=int)
    for vid, zone in orders:
        if vid not in by_id:
            raise InvalidDecisionError(f"unknown vehicle {vid}")
        if not 0 <= zone < obs.n_zones:
            raise InvalidDecisionError(f"unknown destination zone {zone}")
        if vid in seen:
            raise InvalidDecisionError(f"vehicle {vid} ordered twice")
        seen.add(vid)
        if by_id[vid].status is not VehicleStatus.AVAILABLE:
            raise InvalidDecisionError(f"vehicle {vid} is {by_id[vid].status.value}: moving units cannot "
                                       f"be redirected or recalled")
    target = dict(orders)
    for v in obs.vehicles:
        after[target.get(v.vehicle_id, v.zone)] += 1
    if after.sum() != len(obs.vehicles):                      # pragma: no cover - guard
        raise InvalidDecisionError("fleet size not conserved")


def commit_view(obs: StepObservation, orders: Sequence[RepositionOrder]) -> StepObservation:
    """Observation in which ``orders`` already show as under way (same effect as ``end_step``)."""
    if not orders:
        return obs
    target = dict(orders)
    vehicles, enroute = [], obs.enroute_by_zone.copy()
    for v in obs.vehicles:
        to = target.get(v.vehicle_id)
        if to is None or to == v.zone:
            vehicles.append(v)
            continue
        vehicles.append(VehicleView(v.vehicle_id, to, VehicleStatus.TRAVELLING, v.home_zone,
                                    obs.step + obs.travel.travel_time(v.zone, to)))
        enroute[to] += 1
    return replace(obs, vehicles=tuple(vehicles), enroute_by_zone=enroute)


def _idle_by_zone(obs: StepObservation) -> dict[int, list[int]]:
    out: dict[int, list[int]] = {z: [] for z in range(obs.n_zones)}
    for v in obs.vehicles:
        if v.status is VehicleStatus.AVAILABLE:
            out[v.zone].append(v.vehicle_id)
    return {z: sorted(ids) for z, ids in out.items()}


@dataclass
class _Delayed:
    from_zone: int
    to_zone: int
    vehicle_ids: list[int]
    step: int
    card_id: str
    move_id: int


def resolve_decision(obs: StepObservation, card: RecommendationCard, decision: ReviewDecision):
    """Validate every item, then return ``(orders_now, delayed, rows)``; raises before any effect."""
    moves = {m.move_id: m for m in card.moves}
    items: dict[int, MoveDecision] = {}
    for it in decision.items:
        if it.move_id not in moves:
            raise InvalidDecisionError(f"unknown move id {it.move_id} on card {card.card_id}")
        if it.move_id in items:
            raise InvalidDecisionError(f"two decisions for move {it.move_id}")
        if it.action not in ACTIONS:
            raise InvalidDecisionError(f"unknown action {it.action!r}; choose one of {ACTIONS}")
        if it.action != MODIFY and (it.to_zone is not None or it.units is not None):
            raise InvalidDecisionError(f"to_zone/units are only allowed with 'modify' (move {it.move_id})")
        items[it.move_id] = it
    missing = sorted(set(moves) - set(items))
    if missing:
        raise InvalidDecisionError(f"no decision for move(s) {missing} on card {card.card_id}")

    names = {n: z for z, n in enumerate(ZONE_NAMES[: obs.n_zones])}
    idle = _idle_by_zone(obs)
    available = {v for ids in idle.values() for v in ids}
    claimed: set[int] = set()
    # approved and delayed moves keep their proposed vehicles; reserve them first
    for mid, it in items.items():
        if it.action in (APPROVE, DELAY):
            for vid in moves[mid].vehicle_ids:
                if vid not in available:
                    raise InvalidDecisionError(f"vehicle {vid} (move {mid}) is not AVAILABLE")
                claimed.add(vid)

    orders: list[RepositionOrder] = []
    delayed: list[_Delayed] = []
    rows: list[dict] = []
    for m in card.moves:                                     # card order = base policy order
        it = items[m.move_id]
        a, b = names[m.from_zone], names[m.to_zone]
        row = {"move_id": m.move_id, "decision": it.action, "reason": it.reason,
               "from_zone": m.from_zone, "to_zone": m.to_zone, "units": m.units,
               "confidence": m.confidence}
        if it.action == APPROVE:
            orders += [RepositionOrder(v, b) for v in m.vehicle_ids]
        elif it.action == DELAY:
            delayed.append(_Delayed(a, b, list(m.vehicle_ids), obs.step, card.card_id, m.move_id))
        elif it.action == MODIFY:
            to = m.to_zone if it.to_zone is None else it.to_zone
            n = m.units if it.units is None else it.units
            if to not in names:
                raise InvalidDecisionError(f"move {m.move_id}: {to!r} is not a zone")
            if names[to] == a:
                raise InvalidDecisionError(f"move {m.move_id}: destination equals source (use 'reject')")
            if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 1:
                raise InvalidDecisionError(f"move {m.move_id}: units must be a positive integer "
                                           f"(use 'reject' for none), got {n!r}")
            pool = [v for v in m.vehicle_ids if v not in claimed]
            pool += [v for v in idle[a] if v not in claimed and v not in m.vehicle_ids]
            if n > len(pool):
                raise InvalidDecisionError(f"move {m.move_id}: {n} units requested from Zone "
                                           f"{m.from_zone} but only {len(pool)} are available")
            claimed.update(pool[:n])
            orders += [RepositionOrder(v, names[to]) for v in pool[:n]]
            row.update(new_to_zone=to, new_units=int(n))
        rows.append(row)
    return orders, delayed, rows


# --------------------------------------------------------------------------------- the policy
STAT_KEYS = ("cards_with_moves", "moves_proposed", "units_proposed", "moves_approved", "moves_rejected",
             "units_rejected", "moves_modified", "moves_delayed", "units_delayed", "units_delayed_sent",
             "units_delayed_lost")


class ReviewedPolicy:
    """Base policy + human review step.  Implements ``AllocationPolicy``.

    ``log`` keeps every record in memory; with ``log_path`` they are also appended as JSON lines.
    ``keep_cards=True`` stores the cards (``self.cards``) for display or replay.
    """

    def __init__(self, base_policy, reviewer, scenario_name: str = "unspecified", run_id: str = "run",
                 log_path: str | Path | None = None, adapter: PolicyAdapter | None = None,
                 keep_cards: bool = False) -> None:
        self.base = base_policy
        self.reviewer = reviewer
        self.adapter = adapter or make_adapter(base_policy)
        self.scenario_name = scenario_name
        self.run_id = run_id
        self.log_path = Path(log_path) if log_path else None
        self.keep_cards = keep_cards
        self.name = f"{base_policy.name}+{reviewer.reviewer_id}"
        self._reset()
        if hasattr(base_policy, "bind_oracle"):       # forwarded only if the base policy has it
            self.bind_oracle = base_policy.bind_oracle

    def _reset(self) -> None:
        self.log: list[dict] = []
        self.cards: list[RecommendationCard] = []
        self.stats = dict.fromkeys(STAT_KEYS, 0)
        self._queue: list[_Delayed] = []

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        self._reset()
        return self.base.initial_allocation(fleet_size, n_zones)

    def episode_stats(self) -> dict:
        out = dict(self.base.episode_stats()) if hasattr(self.base, "episode_stats") else {}
        out.update({f"review_{k}": v for k, v in self.stats.items()})
        return out

    def _write(self, step: int, card_id: str, **record) -> None:
        rec = {"step": int(step), "card_id": card_id, "reviewer_id": self.reviewer.reviewer_id, **record}
        self.log.append(rec)
        if self.log_path:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, allow_nan=False) + "\n")

    def _release_delayed(self, obs: StepObservation):
        idle = _idle_by_zone(obs)
        claimed: set[int] = set()
        orders, committed = [], []
        for d in self._queue:
            pool = [v for v in d.vehicle_ids if v in idle[d.from_zone] and v not in claimed]
            pool += [v for v in idle[d.from_zone] if v not in claimed and v not in d.vehicle_ids]
            send = pool[: len(d.vehicle_ids)]
            claimed.update(send)
            lost = len(d.vehicle_ids) - len(send)
            orders += [RepositionOrder(v, d.to_zone) for v in send]
            self.stats["units_delayed_sent"] += len(send)
            self.stats["units_delayed_lost"] += lost
            if send:
                committed.append(CommittedMove(ZONE_NAMES[d.from_zone], ZONE_NAMES[d.to_zone],
                                               len(send), d.step))
            self._write(obs.step, d.card_id, decision="delayed_release", move_id=d.move_id,
                        units_sent=len(send), units_lost=lost,
                        reason="source zone had no idle vehicle left" if lost else "released after delay")
        self._queue = []
        return orders, committed

    def reposition(self, obs: StepObservation) -> list[RepositionOrder]:
        released, committed = self._release_delayed(obs)
        view = commit_view(obs, released)
        proposed = self.adapter.propose(view)
        validate_orders(view, proposed)                       # the base plan obeys the same rules
        card = build_card(self.adapter, view, proposed, self.scenario_name,
                          f"{self.run_id}:{self.scenario_name}:{self.adapter.name}:{obs.step:04d}", committed)
        if self.keep_cards:
            self.cards.append(card)
        try:
            decision = self.reviewer.review(card)
            orders, delayed, rows = resolve_decision(view, card, decision)
            validate_orders(obs, released + orders)
        except InvalidDecisionError as exc:
            self._write(obs.step, card.card_id, decision="invalid", reason=str(exc))
            raise
        self._count(card, rows)
        for row in rows:
            self._write(obs.step, card.card_id, **row)
        for d in delayed:
            if obs.step >= obs.horizon - 1:                   # no later step exists
                self.stats["units_delayed_lost"] += len(d.vehicle_ids)
                self._write(obs.step, d.card_id, decision="delayed_release", move_id=d.move_id,
                            units_sent=0, units_lost=len(d.vehicle_ids), reason="episode ended")
            else:
                self._queue.append(d)
        return released + orders

    def _count(self, card: RecommendationCard, rows: list[dict]) -> None:
        s = self.stats
        s["cards_with_moves"] += bool(card.moves)
        for row in rows:
            s["moves_proposed"] += 1
            s["units_proposed"] += row["units"]
            act = row["decision"]
            if act == APPROVE:
                s["moves_approved"] += 1
            elif act == REJECT:
                s["moves_rejected"] += 1
                s["units_rejected"] += row["units"]
            elif act == MODIFY:
                s["moves_modified"] += 1
                s["units_rejected"] += max(row["units"] - row["new_units"], 0)
            else:
                s["moves_delayed"] += 1
                s["units_delayed"] += row["units"]
