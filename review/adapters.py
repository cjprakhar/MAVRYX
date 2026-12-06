"""Read-only adapters: how a policy exposes information for recommendation cards.

PLUG-IN INTERFACE (for A2 and any later policy)
-----------------------------------------------
Subclass :class:`PolicyAdapter` and override only what the policy can really provide; every other
card field stays ``None`` and is listed in ``card.unavailable_fields``.  Then register it::

    register_adapter(lambda p: isinstance(p, A2Policy), A2Adapter)

Hooks (all optional; each is called AFTER ``propose`` for the same observation):

    propose(obs)        -> list[RepositionOrder]   default: policy.reposition(obs)
    forecast_pmfs(obs)  -> array [Z, H, K+1] | None    demand pmfs for steps t+1 .. t+H
    reliability(obs)    -> list[float | None] | None   per zone, in [0, 1]
    change_hold(obs)    -> list[bool] | None           per zone
    prices(obs)         -> list[float | None] | None   coordinator unit prices (approximate)
    marginal_values(obs)-> array [Z, H+1, U] | None    the policy's own bids
    risk_scores(obs)    -> list[float | None] | None   <- A2 warning signals plug in here
    warnings(obs)       -> list[list[str]] | None      <- and here (one list of strings per zone)

Rules: a hook must not change the policy's state (it would make the reviewed run differ from the
unreviewed one - ``tests/test_review_reviewer.py`` checks approve-all == baseline), and must use only
what the policy itself may see (no future demand).

Which fields each adapter fills
-------------------------------
=====================  ====  =====  ==============  =========  =======
card field             A1    A1_cd  NominalPlanner  Nominal_cd generic
=====================  ====  =====  ==============  =========  =======
pending / unit counts  yes   yes    yes             yes        yes
moves, travel steps    yes   yes    yes             yes        yes
forecast + interval    yes   yes    yes (Poisson)   yes        no
reliability (+flag)    yes   yes*   no              no         no
change_detected_hold   no    yes    no              yes        no
approx_price           yes+  yes+   yes+            yes+       no
expected_benefit       yes   yes    yes             yes        no
confidence             yes   yes    yes (width only)yes        no
risk_score / warnings  no    no     no              no         no
=====================  ====  =====  ==============  =========  =======
``*`` null for a zone while the change detector has replaced its forecast (the reliability monitor
scores the quantile model, not the replacement).  ``+`` null when the coordinator did not solve a flow
at that step (no idle vehicle, or greedy fallback).

``expected_benefit`` is NOT a dual price (neither solver backend exposes exact duals).  It is computed
from the policy's own marginal-value bids: the sum, over the moved units, of the destination bid at the
arrival step (the probability-like value that the extra unit has a request to serve at that one step).
It is gross: ``source_value_given_up`` reports the same quantity for the units leaving the source.  The
coordinator optimises jointly over several steps, so a single move's two numbers need not explain it.
"""
from __future__ import annotations

from typing import Callable, Sequence

import numpy as np

from environment.policy import RepositionOrder, StepObservation, VehicleStatus
from environment.travel_matrix import ZONE_NAMES

from review.cards import (INTERVAL_LEVEL_PCT, CommittedMove, Forecast, MoveCard, RecommendationCard,
                          ZoneCard, confidence_label, confidence_score, reliability_flag, rnd)

BENEFIT_BASIS = ("sum of the destination zone's marginal-value bids at the arrival step for the moved "
                 "units (gross; from the policy's bids, not a dual price)")


class PolicyAdapter:
    """Base class and interface.  Used directly it is the *generic* adapter: moves only."""

    kind = "generic"

    def __init__(self, policy) -> None:
        self.policy = policy
        self.name = policy.name

    # -------------------------------------------------------------------------------- hooks
    def propose(self, obs: StepObservation) -> list[RepositionOrder]:
        return list(self.policy.reposition(obs))

    def forecast_pmfs(self, obs): return None
    def reliability(self, obs): return None
    def change_hold(self, obs): return None
    def prices(self, obs): return None
    def marginal_values(self, obs): return None
    def risk_scores(self, obs): return None
    def warnings(self, obs): return None

    def unavailable(self) -> dict[str, str]:
        why = f"policy {self.name!r} does not expose it"
        return {f: why for f in ("forecast", "reliability", "change_detected_hold", "approx_price",
                                 "expected_benefit", "confidence", "risk_score", "warnings")}


class _PlannerAdapter(PolicyAdapter):
    """Shared reading code for belief-driven planners (``agents.planner_policy.PlannerPolicy``)."""

    def forecast_pmfs(self, obs):
        return self.policy.belief.step_pmfs(obs, self.policy.horizon)      # pure read after update()

    def marginal_values(self, obs):
        return self.policy.bids(obs)                                       # pure read after update()

    def prices(self, obs):
        plan = self.policy.last_plan
        if plan is None or plan.status != "optimal":
            return None
        return [float(p) for p in plan.prices]

    def change_hold(self, obs):
        in_hold = getattr(self.policy.belief, "in_hold", None)
        return None if in_hold is None else [bool(x) for x in in_hold(obs.step)]

    def unavailable(self) -> dict[str, str]:
        out = {"risk_score": "no warning-signal provider is attached",
               "warnings": "no warning-signal provider is attached"}
        if not hasattr(self.policy.belief, "in_hold"):
            out["change_detected_hold"] = "policy has no change detector"
        return out


class NominalAdapter(_PlannerAdapter):
    """NominalPlanner / Nominal_cd: Poisson(sliding-window rate) forecast, no reliability signal."""

    kind = "nominal"

    def unavailable(self) -> dict[str, str]:
        out = super().unavailable()
        out["reliability"] = "the nominal Poisson belief has no reliability monitor"
        return out


class A1Adapter(_PlannerAdapter):
    """A1 / A1_cd: calibrated quantile forecast and per-zone reliability monitor."""

    kind = "a1"

    def reliability(self, obs):
        if not self.policy.cfg.use_reliability:
            return None
        hold = self.change_hold(obs)
        return [None if hold is not None and hold[z] else float(ag.last_reliability)
                for z, ag in enumerate(self.policy.belief.agents)]

    def unavailable(self) -> dict[str, str]:
        out = super().unavailable()
        if not self.policy.cfg.use_reliability:
            out["reliability"] = "this configuration runs without the reliability monitor"
        elif hasattr(self.policy.belief, "in_hold"):
            out["reliability (zones on change-detection hold)"] = (
                "the monitor scores the quantile model, which the detector has replaced there")
        return out


# ------------------------------------------------------------------------------------ registry
_REGISTRY: list[tuple[Callable[[object], bool], type]] = []


def register_adapter(matches: Callable[[object], bool], adapter_cls: type) -> None:
    """Later registrations take priority (so an A2 subclass of A1Policy can override A1Adapter)."""
    _REGISTRY.append((matches, adapter_cls))


def _register_builtin() -> None:
    from agents.a1 import A1Policy
    from agents.planner_policy import NominalPlannerPolicy
    register_adapter(lambda p: isinstance(p, A1Policy), A1Adapter)
    register_adapter(lambda p: isinstance(p, NominalPlannerPolicy), NominalAdapter)


_register_builtin()


def make_adapter(policy) -> PolicyAdapter:
    """Adapter for ``policy``; unknown policies (A0, Oracle, ...) get the generic moves-only one.

    The Oracle deliberately gets the generic adapter: its "forecast" is the true future demand."""
    for matches, cls in reversed(_REGISTRY):
        if matches(policy):
            return cls(policy)
    return PolicyAdapter(policy)


# -------------------------------------------------------------------------------- card building
def _forecast(pmfs, z: int, steps_ahead: int) -> Forecast:
    p = np.asarray(pmfs[z, steps_ahead - 1], dtype=float)
    cdf = np.cumsum(p)
    tail = (100 - INTERVAL_LEVEL_PCT) / 200.0
    lo = min(int(np.searchsorted(cdf, tail - 1e-12)), len(p) - 1)
    hi = min(int(np.searchsorted(cdf, 1.0 - tail - 1e-12)), len(p) - 1)
    return Forecast(steps_ahead, rnd(p @ np.arange(len(p))), lo, hi)


def group_orders(obs: StepObservation, orders: Sequence[RepositionOrder]) -> dict[tuple[int, int], list[int]]:
    """``(from, to) -> vehicle ids`` in order of first appearance; no-op orders are left out."""
    zone_of = {v.vehicle_id: v.zone for v in obs.vehicles}
    out: dict[tuple[int, int], list[int]] = {}
    for vid, to in orders:
        frm = zone_of[vid]
        if frm != to:
            out.setdefault((frm, int(to)), []).append(int(vid))
    return out


def _units_free_by(obs: StepObservation, k: int) -> np.ndarray:
    """Per zone: units that are (or will be) free there within ``k`` steps."""
    n = np.zeros(obs.n_zones, dtype=int)
    for v in obs.vehicles:
        if v.status is VehicleStatus.AVAILABLE or v.free_step - obs.step <= k:
            n[v.zone] += 1
    return n


def _reason(adapter: PolicyAdapter, src: ZoneCard, dst: ZoneCard, fc: Forecast | None, solved: bool) -> str:
    how = {True: "part of the min-cost-flow plan", False: f"proposed by policy {adapter.name}"}[solved]
    text = (f"{how}; {dst.zone} has {dst.pending} pending and {dst.units_available} available, "
            f"{src.zone} has {src.pending} pending and {src.units_available} available")
    if fc is not None:
        text += (f"; forecast for {dst.zone} {fc.steps_ahead} step(s) ahead: mean {fc.mean} "
                 f"({fc.interval_level_pct}% interval {fc.interval_lo} to {fc.interval_hi})")
    return text


def build_card(adapter: PolicyAdapter, obs: StepObservation, orders: Sequence[RepositionOrder],
               scenario: str, card_id: str | None = None,
               committed: Sequence[CommittedMove] = ()) -> RecommendationCard:
    """Card for the ``orders`` that ``adapter.propose(obs)`` just returned."""
    Z = obs.n_zones
    names = ZONE_NAMES[:Z]
    pmfs = adapter.forecast_pmfs(obs)
    rel = adapter.reliability(obs)
    hold = adapter.change_hold(obs)
    prices = adapter.prices(obs)
    values = adapter.marginal_values(obs)
    risk = adapter.risk_scores(obs)
    warns = adapter.warnings(obs)

    zones = []
    for z in range(Z):
        here = [v for v in obs.vehicles if v.zone == z]
        avail = sum(v.status is VehicleStatus.AVAILABLE for v in here)
        fc = None if pmfs is None else _forecast(pmfs, z, 1)
        r = None if rel is None else rnd(rel[z])
        zones.append(ZoneCard(
            zone=names[z], pending=int(obs.pending_by_zone[z]), arrivals_now=int(obs.arrivals_by_zone[z]),
            units_available=avail, units_busy_or_inbound=len(here) - avail,
            forecast=fc, interval_wide=None if fc is None else fc.wide,
            reliability=r, reliability_flag=reliability_flag(r),
            change_detected_hold=None if hold is None else bool(hold[z]),
            approx_price=None if prices is None else rnd(prices[z]),
            risk_score=None if risk is None else rnd(risk[z]),
            warnings=[] if warns is None else [str(w) for w in warns[z]]))

    moves: list[MoveCard] = []
    arrived = np.zeros(Z, dtype=int)          # units already credited to a destination by earlier moves
    left = np.zeros(Z, dtype=int)             # units already taken from a source by earlier moves
    for i, ((a, b), vids) in enumerate(group_orders(obs, orders).items()):
        tau, n = obs.travel.travel_time(a, b), len(vids)
        benefit = given_up = basis = None
        if values is not None:
            H, U = values.shape[1] - 1, values.shape[2]
            k = min(max(1, tau), H)
            free = _units_free_by(obs, k)
            u_to = free[b] + arrived[b]
            u_from = free[a] - left[a]
            benefit = rnd(sum(values[b, k, u] for u in range(u_to, u_to + n) if u < U))
            given_up = rnd(sum(values[a, k, u] for u in range(max(u_from - n, 0), u_from) if u < U))
            basis = BENEFIT_BASIS
            arrived[b] += n
            left[a] += n
        fc = None
        if pmfs is not None:
            fc = _forecast(pmfs, b, min(max(1, tau), pmfs.shape[1]))
        drel = zones[b].reliability
        conf = None if fc is None else confidence_score(fc.interval_lo, fc.interval_hi, drel)
        moves.append(MoveCard(
            move_id=i + 1, from_zone=names[a], to_zone=names[b], units=n, travel_steps=tau,
            vehicle_ids=list(vids),
            reason=_reason(adapter, zones[a], zones[b], fc, prices is not None),
            expected_benefit=benefit, source_value_given_up=given_up, benefit_basis=basis,
            destination_forecast=fc, destination_reliability=drel,
            confidence=conf, confidence_label=confidence_label(conf)))

    return RecommendationCard(
        card_id=card_id or f"{scenario}:{adapter.name}:{obs.step:04d}", step=int(obs.step),
        scenario=scenario, policy=adapter.name, zones=zones, moves=moves,
        committed_moves=list(committed), unavailable_fields=adapter.unavailable())
