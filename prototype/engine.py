"""Live, lock-step execution of N policies on one shared demand trace.

Reuses the research code unchanged: ``Simulator`` (environment, dispatch, metrics inputs),
``evaluation.suite.make_policy`` through :mod:`prototype.registry` (frozen configurations),
``review.adapters`` (read-only view of A1's forecasts, bids and moves); per-step metrics follow
``evaluation.metrics.compute_metrics`` (pinned equal by a test).  Nothing is written to disk; ``results/`` is only read.

State contract: ``prototype/schema/mavryx_state.schema.json`` (schema_version 2).
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import math
import uuid
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from environment.demand_generator import DemandTrace, Shock
from environment.policy import VehicleStatus
from environment.simulation import RequestState, Simulator
from environment.travel_matrix import ZONE_NAMES
from evaluation.experiments import make_trace
from evaluation.metrics import to_jsonable
from evaluation.scenarios import EVAL_SEEDS, TUNING_SEEDS, all_scenarios, no_shock
from review.adapters import _forecast, build_card, group_orders, make_adapter
from review.cards import INTERVAL_LEVEL_PCT, reliability_flag

from prototype import overlay, recording
from prototype.registry import (DEFAULT_POLICIES, INTERNALS_NONE, MAX_POLICIES, ORACLE_LABEL, REFERENCES,
                                REGISTRY, BackendInfo,
                                build_policy, describe, select_backend)

RESULTS = Path(__file__).resolve().parent.parent / "results"
RECORDED_RUNS = RESULTS / "day2_metrics_rerun_ortools.csv"      # per seed, OR-Tools: A0, A0_none, Nominal, A1
RECORDED_CD = RESULTS / "day3_cd_metrics.csv"                   # per seed, OR-Tools: A1_cd
RECORDED_TABLE = RESULTS / "day3_7scen_table.csv"               # means and 95% CIs

BASELINES = {n: s.label for n, s in REGISTRY.items() if s.kind in ("baseline", "planner")}
MAX_SEED = 2 ** 31 - 1
BID_UNITS = 8        # display limit only: bid curves are sent for the first 8 units of each zone
PRICE_NOTE = "approximate unit price: a coordinator OUTPUT, never a planning input"
NO_INTERNALS_YET = "no decision has been made yet (before the first step)"


def scenarios() -> dict:
    return {**all_scenarios(), "NO_SHOCK": no_shock()}


def resolve_backend(requested: str) -> str:
    """Name of the backend that will be used (kept for callers that want only the name)."""
    return select_backend(requested).active


def _shock_dict(s: Shock, injected: bool, horizon: int) -> dict:
    mult = s.multiplier if s.multiplier is not None else s.end_multiplier
    return {"kind": s.kind.value, "zones": [ZONE_NAMES[z] for z in s.zones], "start": s.start,
            "end": min(s.start + s.duration, horizon) - 1, "multiplier": mult,
            "holds": s.kind.value == "RAMP" and s.after == "hold", "injected": injected}


def _r(x, n: int = 3):
    x = float(x)
    return None if math.isnan(x) else round(x, n)


class PolicyRun:
    """One policy on one simulator. Advances exactly as ``Simulator.run`` does."""

    def __init__(self, name: str, sim_config, trace: DemandTrace, backend: str) -> None:
        self.name = name
        self.spec = REGISTRY[name] if name in REGISTRY else REFERENCES[name]
        self.header_info = describe(name)
        self.policy = build_policy(name, backend)
        self.adapter = make_adapter(self.policy)
        self.sim = Simulator(sim_config, trace)
        if hasattr(self.policy, "bind_oracle"):     # same call as evaluation.experiments.run_episode
            self.policy.bind_oracle(self.sim.oracle_demand_trace())
        self.initial = [int(x) for x in self.policy.initial_allocation(sim_config.fleet_size, self.sim.n_zones)]
        self.sim.reset(self.initial)
        self.trips: list[dict] = []
        self.last_moves: list[dict] = []
        self.cum_unmet = np.zeros(self.sim.n_zones, dtype=int)
        self.cum_served = np.zeros(self.sim.n_zones, dtype=int)
        self.series: list[dict] = []
        self.frames: list[dict] = []          # frames[k] = state after k processed steps (frames[0] = start)
        self.frames.append(self._frame(internals=None, reason=NO_INTERNALS_YET))

    @property
    def kind(self) -> str:
        return self.spec.kind

    @property
    def has_internals(self) -> bool:
        return self.spec.internals is not None

    @property
    def header(self) -> dict:
        return {**self.header_info, "initial": list(self.initial)}

    @property
    def internals(self) -> dict | None:
        return self.frames[-1]["internals"]

    def step(self) -> bool:
        """Process one step. Returns True if the policy ordered at least one repositioning move."""
        sim = self.sim
        zones_before = [v.zone for v in sim.vehicles]
        obs = sim.begin_step()
        t = obs.step
        expired = sim.expired_last_step()

        # dispatch movements (shared simulator rule): vehicles whose zone changed during begin_step
        dispatched = 0
        for v, origin in zip(sim.vehicles, zones_before):
            if v.zone != origin:
                self.trips.append({"vehicle": v.vehicle_id, "kind": "dispatch", "from": origin, "to": v.zone,
                                   "depart": t, "arrive": t + obs.travel.travel_time(origin, v.zone)})
                dispatched += 1
        served_now = np.zeros(sim.n_zones, dtype=int)
        for r in sim.requests:
            if r.assigned_step == t:
                served_now[r.zone] += 1

        orders = self.adapter.propose(obs)
        grouped = group_orders(obs, orders)
        moves = [{"from": ZONE_NAMES[a], "to": ZONE_NAMES[b], "units": len(ids),
                  "travel": obs.travel.travel_time(a, b)} for (a, b), ids in grouped.items()]
        for (a, b), ids in grouped.items():
            tau = obs.travel.travel_time(a, b)
            self.trips += [{"vehicle": int(vid), "kind": "reposition", "from": a, "to": b, "depart": t,
                            "arrive": t + tau} for vid in ids]
        internals, reason = None, self._no_internals_reason()
        if self.has_internals:          # reads only; the policy state is unchanged (parity tests)
            card = build_card(self.adapter, obs, orders, "prototype")
            for m, c in zip(moves, card.moves):
                m.update(benefit=c.expected_benefit, given_up=c.source_value_given_up,
                         dest_mean=None if c.destination_forecast is None else c.destination_forecast.mean,
                         dest_lo=None if c.destination_forecast is None else c.destination_forecast.interval_lo,
                         dest_hi=None if c.destination_forecast is None else c.destination_forecast.interval_hi)
            internals, reason = self._internals(obs, card, moves), None
        self.last_moves = moves
        sim.end_step(orders)

        self.cum_unmet += expired
        self.cum_served += served_now
        statuses = [v.status for v in sim.vehicles]
        self.series.append({
            "unmet": int(expired.sum()), "served": int(served_now.sum()),
            "cum_unmet": int(self.cum_unmet.sum()), "pending": len(sim.pending),
            "idle": statuses.count(VehicleStatus.AVAILABLE),
            "travelling": statuses.count(VehicleStatus.TRAVELLING),
            "serving": statuses.count(VehicleStatus.SERVING),
            "dispatch_moves": dispatched, "reposition_moves": sum(m["units"] for m in moves),
            "cum_moves": sim.dispatch_trips + sim.reposition_trips,
        })
        self.frames.append(self._frame(internals=internals, reason=reason))
        return bool(moves)

    def _no_internals_reason(self) -> str | None:
        if self.has_internals:
            return None
        if self.kind == "reference":
            return "reference run: only its unmet requests are shown"
        if self.kind == "planner":
            return ("the nominal planner's internals are not shown in this demo (it uses a simple Poisson "
                    "recent-rate forecast and the same coordinator)")
        return INTERNALS_NONE

    # ------------------------------------------------------------------ A1 / A1_cd internals
    def _internals(self, obs, card, moves) -> dict:
        """Read-only view of what A1 (or A1_cd) used at this step. Only values the policy computed."""
        belief = self.policy.belief
        core = getattr(belief, "base", belief)           # A1_cd wraps the A1 belief
        t = obs.step
        pmfs = self.adapter.forecast_pmfs(obs)
        values = self.adapter.marginal_values(obs)
        reliability = self.adapter.reliability(obs)
        hold = self.adapter.change_hold(obs)             # None for A1
        prices = self.adapter.prices(obs)
        raw = core.forecaster.predict(obs.past_arrivals, t)      # None during cold start
        plan = self.policy.last_plan
        unavailable: dict[str, str] = {}
        if raw is None:
            unavailable["raw_quantiles"] = "the quantile model is not trained yet (cold start)"
        if prices is None:
            unavailable["prices"] = ("the coordinator solved no flow at this step "
                                     "(no idle unit, or its greedy fallback was used)")
        zones = []
        for z, (zc, agent) in enumerate(zip(card.zones, core.agents)):
            horizons = []
            for h in range(1, self.policy.horizon + 1):
                f = _forecast(pmfs, z, h)
                horizons.append({
                    "h": h, "mean": f.mean, "lo": f.interval_lo, "hi": f.interval_hi,
                    "raw": None if raw is None else [_r(q, 2) for q in raw[z, h - 1]],
                    "aci_alpha": _r(agent.aci[h - 1].alpha) if len(agent.aci) >= h else None,
                    "bids": [_r(v) for v in values[z, h, :BID_UNITS]],
                })
            rel = None if reliability is None else (None if reliability[z] is None else _r(reliability[z]))
            on_hold = None if hold is None else bool(hold[z])
            if rel is None:
                unavailable[f"reliability.{zc.zone}"] = (
                    "zone is on change-detection hold: the monitor scores the quantile model, which the "
                    "detector has replaced here" if on_hold else "the reliability monitor has no score yet")
            if on_hold:
                unavailable[f"forecast.{zc.zone}"] = (
                    "zone is on change-detection hold: the forecast shown is the detector's fast Poisson "
                    "rate, not the calibrated quantile forecast")
            mon = agent.monitor
            zones.append({
                "zone": zc.zone, "arrivals": zc.arrivals_now, "pending": zc.pending,
                "idle": zc.units_available, "busy_or_inbound": zc.units_busy_or_inbound,
                "reliability": rel, "reliability_flag": reliability_flag(rel),
                "coverage": _r(mon.coverage), "calibration_error": _r(mon.calibration_error),
                "scored": int(mon.n), "price": zc.approx_price, "change_hold": on_hold, "horizons": horizons,
            })
        cusum, cusum_reason = None, "A1 has no change detector (this is not A1_cd)"
        if self.kind == "a1_cd":
            det, cfg = belief.det, belief.det.cfg
            in_hold = belief.in_hold(t)
            cusum = {
                "threshold": float(cfg.h), "ratio_up": float(cfg.ratio_up), "hold_steps": int(cfg.hold),
                "zones": [{"zone": ZONE_NAMES[z], "stat_up": _r(det.sp[z]), "stat_down": _r(det.sm[z]),
                           "run_up": int(det.run_up[z]), "run_down": int(det.run_dn[z]),
                           "baseline_rate": _r(det.base[z]), "on_hold": bool(in_hold[z]),
                           "hold_until": int(belief.hold_until[z]) if belief.hold_until[z] >= 0 else None,
                           "onset_estimate": int(belief.onset[z]) if belief.hold_until[z] >= 0 else None}
                          for z in range(self.sim.n_zones)],
                "detections": [{"step": int(s), "zone": ZONE_NAMES[z], "direction": d}
                               for s, z, d in belief.log]}
            cusum_reason = None
        return {
            "kind": self.kind, "step": int(t), "quantile_model": raw is not None,
            "quantile_levels": [float(q) for q in core.cfg.quantiles], "refits": int(core.n_refits),
            "coverage_target": round(1 - core.cfg.alpha_target, 3), "interval_level_pct": INTERVAL_LEVEL_PCT,
            "move_penalty": float(self.policy.coordinator.cfg.move_cost),
            "planning_horizon": int(self.policy.horizon),
            "solver": {"status": plan.status, "ms": _r(plan.solve_time * 1000, 1),
                       "objective": None if plan.objective is None else _r(plan.objective, 2),
                       "fallbacks": int(self.policy.coordinator.n_fallbacks)},
            "zones": zones, "coordinator_moves": [dict(m) for m in moves],
            "prices": None if prices is None else [_r(p, 4) for p in prices], "price_note": PRICE_NOTE,
            "cusum": cusum, "cusum_reason": cusum_reason, "unavailable": unavailable,
        }

    # ------------------------------------------------------------------------------ output
    def _frame(self, internals, reason) -> dict:
        sim = self.sim
        t = sim.t - 1                                      # last processed step (-1: initial)
        Z = sim.n_zones
        zones = {k: [0] * Z for k in ("idle", "travelling", "serving", "pending")}
        key = {VehicleStatus.AVAILABLE: "idle", VehicleStatus.TRAVELLING: "travelling",
               VehicleStatus.SERVING: "serving"}
        for v in sim.vehicles:
            zones[key[v.status]][v.zone] += 1
        for r in sim.pending:
            zones["pending"][r.zone] += 1
        zones["cum_unmet"] = [int(x) for x in self.cum_unmet]
        zones["cum_served"] = [int(x) for x in self.cum_served]
        return {
            "t": t, "zones": zones,
            "vehicles": [{"id": int(v.vehicle_id), "status": key[v.status], "zone": int(v.zone),
                          "free_step": int(v.free_step)} for v in sim.vehicles],
            "in_transit": [dict(p) for p in self.trips if p["arrive"] > t and p["depart"] <= t],
            "moves": [dict(m) for m in self.last_moves],
            "series_point": dict(self.series[-1]) if self.series else None,
            "metrics": self._metrics(), "internals": internals, "internals_reason": reason,
        }

    def snapshot(self) -> dict:
        return recording.policy_state(self.header, self.frames[-1], self.frames)

    def _metrics(self) -> dict:
        """Same definitions as ``evaluation.metrics.compute_metrics`` for the fields shown, read straight from
        the simulator's request list.  ``compute_metrics`` builds DataFrames and took about half of each
        tick; ``tests/test_prototype_engine.py::test_fast_metrics_equal_compute_metrics`` pins the two
        together at several steps for every policy."""
        n = len(self.series)
        if n == 0:
            return {"requests": 0, "served": 0, "unmet": 0, "pending": 0, "unmet_incl_pending": 0,
                    "service_rate": None, "avg_response": None, "units_moved": 0, "dispatch_trips": 0,
                    "reposition_trips": 0, "utilisation": None, "served_per_move": None}
        sim = self.sim
        counts = {RequestState.SERVED: 0, RequestState.UNMET: 0, RequestState.PENDING: 0}
        response = []
        for r in sim.requests:
            counts[r.state] += 1
            if r.state is RequestState.SERVED:
                response.append(r.response_time)
        served, unmet, pending = (counts[RequestState.SERVED], counts[RequestState.UNMET],
                                  counts[RequestState.PENDING])
        total = len(sim.requests)
        if total != served + unmet + pending:                      # pragma: no cover - guard
            raise AssertionError("total != served + unmet + pending")
        resolved = served + unmet
        fleet = sim.config.fleet_size
        busy = sum(s["travelling"] + s["serving"] for s in self.series)
        moved = sim.dispatch_trips + sim.reposition_trips
        return {
            "requests": total, "served": served, "unmet": unmet, "pending": pending,
            "unmet_incl_pending": unmet + pending,
            "service_rate": _r(served / resolved) if resolved else None,
            "avg_response": _r(np.array(response, dtype=float).mean(), 2) if response else None,
            "units_moved": moved, "dispatch_trips": sim.dispatch_trips,
            "reposition_trips": sim.reposition_trips,
            "utilisation": _r(busy / (fleet * n)),       # elapsed steps only
            "served_per_move": _r(served / moved, 2) if moved else None,
        }


class SessionError(RuntimeError):
    """The session is no longer consistent (a step failed); start a new one."""


class Session:
    """N policies stepping together, tick by tick, on the same demand arrays."""

    _ids = itertools.count(1)

    def __init__(self, scenario: str = "SHOCK_PLUS_DRIFT", seed: int = 0, policies=DEFAULT_POLICIES,
                 backend="auto", reference: bool = False) -> None:
        table = scenarios()
        if scenario not in table:
            raise ValueError(f"unknown scenario {scenario!r}")
        if isinstance(policies, str) or not isinstance(policies, (list, tuple)):
            raise ValueError("policies must be a list of names")
        names = list(policies)
        if not 1 <= len(names) <= MAX_POLICIES:
            raise ValueError(f"choose between 1 and {MAX_POLICIES} policies")
        if len(set(names)) != len(names):
            raise ValueError("a policy can be listed only once")
        for n in names:
            if n not in REGISTRY:
                raise ValueError(f"unknown policy {n!r}; choose from {sorted(REGISTRY)}")
        if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED:
            raise ValueError("seed must be a whole number between 0 and 2147483647")
        self.backend_info = backend if isinstance(backend, BackendInfo) else select_backend(backend)
        self.run_id = next(self._ids)
        self.session_id = uuid.uuid4().hex[:12]
        self.scenario = table[scenario]
        self.seed = seed
        self.failed: str | None = None
        base = make_trace(self.scenario, seed)
        # one pair of arrays shared by every simulator, so the demand is identical by construction
        self.trace = DemandTrace(base.counts.copy(), base.rates.copy(), seed)
        self.overlays: list[dict] = []
        self.runs = [PolicyRun(n, self.scenario.sim, self.trace, self.backend_info.active) for n in names]
        if len({tuple(r.initial) for r in self.runs}) != 1:
            raise AssertionError("policies must start from the same layout")
        # optional clairvoyant reference (the Oracle): same trace, stepped with the policies, never one of them
        if not isinstance(reference, bool):
            raise ValueError("reference must be true or false")
        self.reference = PolicyRun("Oracle", self.scenario.sim, self.trace, self.backend_info.active)             if reference else None
        if any(r.sim._trace.counts is not self.trace.counts for r in self._all_runs()):
            raise AssertionError("every simulator must read the shared demand arrays")

    # ------------------------------------------------------------------------------ basics
    @property
    def backend(self) -> str:
        return self.backend_info.active

    def run(self, name: str) -> PolicyRun:
        for r in self.runs:
            if r.name == name:
                return r
        raise KeyError(name)

    def _all_runs(self) -> list:
        return self.runs + ([self.reference] if self.reference is not None else [])

    @property
    def names(self) -> list[str]:
        return [r.name for r in self.runs]

    @property
    def t(self) -> int:
        """Number of steps processed (also the index of the next step)."""
        return self.runs[0].sim.t

    @property
    def horizon(self) -> int:
        return self.runs[0].sim.horizon

    @property
    def done(self) -> bool:
        return self.runs[0].sim.done

    def clone(self) -> "Session":
        """Independent snapshot (a checkpoint). Shared arrays stay shared inside the copy."""
        return copy.deepcopy(self)

    def shock_onsets(self) -> list[int]:
        """Start steps of the scenario's abrupt shocks (ramps only if there is nothing else)."""
        shocks = self.scenario.demand.shocks
        abrupt = {s.start for s in shocks if s.kind.value != "RAMP"}
        return sorted(abrupt or {s.start for s in shocks})

    # ---------------------------------------------------------------------------- stepping
    def step(self) -> bool:
        """Advance every policy by one step. Returns True if an A1-family policy repositioned."""
        if self.failed:
            raise SessionError(f"this run stopped after an error ({self.failed}); press Reset")
        if self.done:
            return False
        try:
            moved = [run.step() for run in self.runs]
            if self.reference is not None:
                self.reference.step()
            if len({run.sim.t for run in self._all_runs()}) != 1:
                raise AssertionError("policies are no longer on the same step")
        except Exception as exc:
            self.failed = f"{type(exc).__name__}: {exc}"
            raise
        return any(m for m, r in zip(moved, self.runs) if r.kind in ("a1", "a1_cd"))

    def advance(self, n: int = 1, until: str | None = None) -> bool:
        """Advance up to ``n`` steps. With ``until`` stop early when reached; returns reached."""
        if until not in (None, "shock", "a1_move", "end"):
            raise ValueError("until must be shock, a1_move or end")
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValueError("n must be a positive whole number")
        target = None
        if until == "shock":
            later = [s for s in self.shock_onsets() if s > self.t]
            if not later:
                raise ValueError("no later abrupt shock in this run")
            target = later[0]                      # stop with the onset step NOT yet processed
        if until == "a1_move" and not any(r.kind in ("a1", "a1_cd") for r in self.runs):
            raise ValueError("no A1-family policy in this run")
        for _ in range(n):
            if self.done:
                return True
            if target is not None and self.t >= target:
                return True
            moved = self.step()
            if until == "a1_move" and moved:
                return True
        if until == "shock":
            return self.t >= target
        return self.done if until else True

    # ------------------------------------------------------------------------ what-if shock
    def inject_shock(self, zones: list[str], multiplier: float, duration: int, start: int | None = None) -> dict:
        """Add a what-if SPIKE from ``start`` (default: the next unprocessed step; superposition, see
        ``overlay``).  ``start`` may lie in the future but never in the past: steps already processed
        keep the demand every policy has seen."""
        if self.failed:
            raise SessionError(f"this run stopped after an error ({self.failed}); press Reset")
        if start is None:
            start = self.t
        if isinstance(start, bool) or not isinstance(start, int) or not self.t <= start < self.horizon:
            raise ValueError(f"start step must be a whole number between {self.t} (the next step) "
                             f"and {self.horizon - 1}")
        record = overlay.apply_whatif_shock(self.trace, self.seed, zones, multiplier, duration, start)
        self.overlays.append(record)
        return record

    # ------------------------------------------------------------------------------ output
    def _meta(self) -> dict:
        sc = self.scenario
        return {
            "scenario": sc.name, "evaluated_scenario": not self.overlays, "seed": self.seed,
            "seed_set": "evaluation (0-29)" if self.seed in EVAL_SEEDS else
                        "tuning (1000-1029)" if self.seed in TUNING_SEEDS else "unrecorded",
            "horizon": self.horizon, "fleet": sc.sim.fleet_size, "max_wait": sc.sim.max_wait,
            "service_duration": sc.sim.service_duration, "zones": list(ZONE_NAMES),
            "travel": sc.sim.travel.array.tolist(),
            "shocks": [_shock_dict(s, False, self.horizon) for s in sc.demand.shocks]
                      + [{"kind": "SPIKE", "zones": o["zones"], "start": o["start"], "end": o["end"],
                          "multiplier": o["multiplier"], "holds": False, "injected": True}
                         for o in self.overlays],
            "modified": bool(self.overlays),
        }

    def _backend_dict(self) -> dict:
        coords = [r.policy.coordinator.version for r in self.runs if hasattr(r.policy, "coordinator")]
        return self.backend_info.to_dict(coords[0] if coords else None)

    def _trace_block(self, t: int) -> dict:
        return {"shared": True, "sha256": recording.sha256_counts(self.trace.counts),
                "prefix_sha256": recording.sha256_counts(self.trace.counts[:t]),
                "what_if": bool(self.overlays),
                "what_if_label": overlay.WHATIF_LABEL if self.overlays else None,
                "overlays": [dict(o) for o in self.overlays]}

    def recorded(self) -> dict | None:
        return None if self.overlays else recorded_run(self.scenario.name, self.seed)

    def state(self) -> dict:
        t = self.t
        return recording.derive(to_jsonable({
            "schema_version": recording.SCHEMA_VERSION, "kind": "live", "banner": recording.LIVE_BANNER,
            "session": {"id": self.session_id, "run_id": self.run_id, "complete": self.done},
            "meta": self._meta(), "backend": self._backend_dict(), "t": t, "done": self.done,
            "failed": self.failed, "trace": self._trace_block(t),
            "demand": self.trace.counts[:t].tolist(),
            "true_rate": np.round(self.trace.rates[:t], 3).tolist(),
            "policies": [r.snapshot() for r in self.runs],
            "recorded": self.recorded(),
            "reference": self._reference_block(t),
        }))

    def _reference_block(self, t: int) -> dict | None:
        """The Oracle's unmet series so far, or None when the session runs without it."""
        if self.reference is None:
            return None
        series = self.reference.series[:t]
        return reference_block(series, self.scenario.name, self.seed, self.backend_info.active,
                               self.overlays != [])

    def export(self) -> dict:
        """The whole session so far as a recording (no policy code needed to replay it)."""
        frames = [{"t": k - 1, "policies": {r.name: r.frames[k] for r in self.runs}}
                  for k in range(self.t + 1)]
        return to_jsonable({
            "schema_version": recording.SCHEMA_VERSION, "kind": "recording", "banner": recording.RECORDED_BANNER,
            "session": {"id": self.session_id, "run_id": self.run_id, "exported_from": "live session"},
            "meta": self._meta(), "backend": self._backend_dict(),
            "trace": {"counts": self.trace.counts.tolist(), "rates": self.trace.rates.tolist(),
                      "what_if": bool(self.overlays),
                      "what_if_label": overlay.WHATIF_LABEL if self.overlays else None,
                      "overlays": [dict(o) for o in self.overlays]},
            "policies": [r.header for r in self.runs], "frames": frames, "complete": self.done,
            "recorded": recorded_run(self.scenario.name, self.seed),     # of the unmodified scenario
            "reference": None if self.reference is None else
                         reference_block([dict(x) for x in self.reference.series], self.scenario.name,
                                         self.seed, self.backend_info.active, self.overlays != []),
        })


def stored_oracle(scenario: str, seed: int) -> float | None:
    """The stored OR-Tools Oracle result (unmet incl. pending) for this scenario and seed, or None."""
    df = _read_csv(RECORDED_RUNS)
    if df is None:
        return None
    row = df[(df.scenario == scenario) & (df.seed == seed) & (df.policy == "Oracle")]
    return None if row.empty else int(row.unmet_including_pending.iloc[0])


def reference_block(series: list[dict], scenario: str, seed: int, backend: str, modified: bool) -> dict:
    stored = None if modified or backend != "ortools" else stored_oracle(scenario, seed)
    why = ("what-if shock added: no stored counterpart" if modified else
           f"stored Oracle runs are OR-Tools runs; this session uses {backend}" if backend != "ortools" else
           None if stored is not None else f"no stored Oracle run for {scenario} seed {seed}")
    return {"id": "Oracle", "label": ORACLE_LABEL, "backend": backend, "series": series,
            "cum_unmet": series[-1]["cum_unmet"] if series else 0,
            "pending": series[-1]["pending"] if series else 0,
            "stored_unmet_incl_pending": stored, "stored_reason": why,
            "stored_source": "results/day2_metrics_rerun_ortools.csv (OR-Tools, seeds 0-29)"}


# ------------------------------------------------------------------------ recorded results (read-only)
_CSV_CACHE: dict = {}


def _read_csv(path: Path) -> pd.DataFrame | None:
    key = str(path)
    if key not in _CSV_CACHE:
        _CSV_CACHE[key] = pd.read_csv(path) if path.is_file() else None
    return _CSV_CACHE[key]


def recorded_run(scenario: str, seed: int) -> dict | None:
    """Unmet (incl. pending) recorded for this scenario and evaluation seed, by policy (OR-Tools runs)."""
    out: dict = {}
    for path in (RECORDED_RUNS, RECORDED_CD):
        d = _read_csv(path)
        if d is None:
            continue
        d = d[(d.scenario == scenario) & (d.seed == seed) & d.policy.isin(list(REGISTRY))]
        out.update({p: int(v) for p, v in zip(d.policy, d.unmet_including_pending)})
    return out or None


def evidence() -> list[dict]:
    """Recorded 30-seed comparison of A1 with each baseline (positive = A1 has fewer unmet)."""
    table = _read_csv(RECORDED_TABLE)
    if table is None:
        return []
    out = []
    for name, group in table.groupby("scenario", sort=False):
        rows = group.set_index("policy")
        a1 = rows.loc["A1"]

        def versus(ref: str, cols: str) -> dict:
            diff, lo, hi = (float(a1[c]) for c in (cols, f"{cols}_lo", f"{cols}_hi"))
            return {"ref": ref, "diff": round(diff, 2), "lo": round(lo, 2), "hi": round(hi, 2),
                    "verdict": "A1 better" if lo > 0 else "A1 worse" if hi < 0 else "no clear difference"}

        out.append({"scenario": name, "tuning_scenario": name == "TUNING",
                    "a1_unmet": round(float(a1.unmet), 2),
                    "a1_repositions": round(float(a1.repo_trips), 2),
                    "comparisons": {"A0": versus("A0", "vs_A0"), "A0_none": versus("A0_none", "vs_A0_none"),
                                    "NominalPlanner": versus("NominalPlanner", "vs_NominalPlanner")}})
    return out


# SHOCK_PLUS_DRIFT evaluation seeds on which A1 repositions at or after the spike onset (step 90).  Found by
# running all 30 seeds live with OR-Tools; the recorded CSV has no move timing.  The tests check that these
# three seeds do; they do not re-run the other 27.
REPOSITION_AFTER_ONSET = (1, 17, 18)


def presets() -> list[dict]:
    """Demo runs chosen by a stated rule from the recorded per-seed results (not hand-picked)."""
    d = _read_csv(RECORDED_RUNS)
    if d is None:
        return []
    out = []

    def add(key, label, scenario, mode):
        rows = d[d.scenario == scenario]
        w = rows.pivot(index="seed", columns="policy", values="unmet_including_pending")
        moves = rows[rows.policy == "A1"].set_index("seed").reposition_trips
        diff = w.A0 - w.A1
        if mode == "moving":
            diff = diff[list(REPOSITION_AFTER_ONSET)]
            gap = (diff - diff.mean()).abs()
            rule = (f"A1 repositions at or after the shock on only {len(diff)} of 30 seeds "
                    f"({', '.join(map(str, REPOSITION_AFTER_ONSET))}); this is the one whose A0 minus A1 gap is "
                    "closest to their mean")
        elif mode == "typical":
            gap = (diff - diff.mean()).abs()
            rule = "the lowest seed whose A0 minus A1 gap is closest to the 30-seed mean"
        else:
            gap = diff - diff.min()
            rule = "the recorded seed where A1 did worst against A0"
        seed = int(gap[gap == gap.min()].index.min())
        out.append({"key": key, "label": label, "scenario": scenario, "seed": seed, "rule": rule,
                    "a1_repositions": int(moves[seed]),
                    "recorded": {k: int(w[k][seed]) for k in ("A0", "A0_none", "NominalPlanner", "A1")},
                    "mean_a0": round(float(w.A0.mean()), 2), "mean_a1": round(float(w.A1.mean()), 2)})

    add("main", "1. Main demo: sudden shock on gradual drift (typical seed)", "SHOCK_PLUS_DRIFT", "typical")
    add("moving", "2. Same scenario, a run where A1 repositions after the shock", "SHOCK_PLUS_DRIFT", "moving")
    add("tuning", "3. Tuning scenario: shock and ramp (typical seed)", "TUNING", "typical")
    add("larger", "4. Counter-example: one large spike, no clear difference", "LARGER_SPIKE", "typical")
    add("larger_worst", "5. Failure case: the large spike where A1 did worst", "LARGER_SPIKE", "worst")
    return out


# The page opens on this session (Step 3 brief: A0_none and A1 on TUNING).
UI_DEFAULT = {"scenario": "TUNING", "seed": 0, "policies": ("A0_none", "A1")}
# Minimum browser tick interval in ms, from the Phase 2 latency measurements
# (results/prototype_phase2_report.md, section 7).  The page never offers a faster speed.
TICK_MS = {"two_policies": 200, "three_to_five_policies": 300, "networkx": 350}


def evaluated_scenarios() -> set[str]:
    """Scenarios with stored 30-seed results (the evaluated set)."""
    table = _read_csv(RECORDED_TABLE)
    return set() if table is None else set(table["scenario"])


def options(backend) -> dict:
    """What the page needs to build its controls. ``backend`` is a :class:`BackendInfo`."""
    evaluated = evaluated_scenarios()
    return {
        "scenarios": [{"name": n, "horizon": sc.horizon, "evaluated": n in evaluated,
                       "shocks": [_shock_dict(x, False, sc.horizon) for x in sc.demand.shocks]}
                      for n, sc in scenarios().items()],
        "ui_default": dict(UI_DEFAULT), "tick_ms": dict(TICK_MS),
        "baselines": [{"name": k, "label": v} for k, v in BASELINES.items()],
        "policies": [describe(n) for n in REGISTRY], "default_policies": list(DEFAULT_POLICIES),
        "zones": list(ZONE_NAMES), "presets": presets(), "evidence": evidence(),
        "backend": backend.to_dict(), "whatif_label": overlay.WHATIF_LABEL, "oracle_label": ORACLE_LABEL,
        "shock_limits": {"max_multiplier": overlay.MAX_MULTIPLIER},
    }
