"""Core discrete-time emergency-response simulator.

Dispatch (nearest AVAILABLE vehicle, deterministic tie-breaks) lives **here**
and is shared by every policy (D1).  Policies only reposition AVAILABLE vehicles.

Order of events within step ``t`` (D5, identical for all policies)::

    1. demand for step t arrives from the pre-generated trace
    2. vehicles finishing travel/service at step t update status/location
    3. pending requests with t > deadline_step expire -> UNMET
    4. dispatch: match AVAILABLE vehicles to pending requests (D6)
    5. policy sees the state and issues repositioning orders (AVAILABLE only)
    6. history row is recorded and the clock advances to t+1

Two-phase stepping API (used by :meth:`Simulator.run` and the PettingZoo wrapper)::

    obs = sim.begin_step()      # events 1-4, returns observation for event 5
    sim.end_step(orders)        # events 5-6

Definitions (D7): response time = (step the vehicle reaches the zone) - arrival;
waiting time = (assignment step) - arrival.  A request is SERVED when a vehicle is
*assigned* to it (even if service finishes after the horizon), UNMET when its
deadline expires unserved, PENDING if still queued at the horizon.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

from .demand_generator import DemandTrace
from .policy import (AllocationPolicy, RepositionOrder, StepObservation,
                     VehicleStatus, VehicleView)
from .travel_matrix import ZONE_NAMES, TravelMatrix


class RequestState(str, Enum):
    PENDING = "PENDING"
    SERVED = "SERVED"
    UNMET = "UNMET"


class InvalidOrderError(ValueError):
    """Raised for an illegal repositioning order (e.g. vehicle not AVAILABLE)."""


@dataclass
class Request:
    request_id: int
    zone: int
    arrival_step: int
    deadline_step: int
    state: RequestState = RequestState.PENDING
    assigned_step: int | None = None
    scene_step: int | None = None      # step the vehicle reaches the zone
    vehicle_id: int | None = None

    @property
    def response_time(self) -> int | None:
        return None if self.scene_step is None else self.scene_step - self.arrival_step

    @property
    def waiting_time(self) -> int | None:
        return None if self.assigned_step is None else self.assigned_step - self.arrival_step


@dataclass
class Vehicle:
    vehicle_id: int
    zone: int                 # current zone if AVAILABLE, else destination zone
    home_zone: int
    status: VehicleStatus = VehicleStatus.AVAILABLE
    free_step: int = 0        # step at which the vehicle becomes AVAILABLE
    scene_step: int | None = None   # step it reaches the scene (dispatch trips only)
    request_id: int | None = None

    def view(self) -> VehicleView:
        return VehicleView(self.vehicle_id, self.zone, self.status, self.home_zone, self.free_step)


@dataclass(frozen=True)
class SimConfig:
    """Static simulator parameters."""
    fleet_size: int = 20
    max_wait: int = 4                 # deadline_step = arrival_step + max_wait
    service_duration: int = 3         # steps on scene (deterministic, >= 1)
    travel: TravelMatrix = field(default_factory=TravelMatrix)
    # Day-2 rule shared by ALL policies: when True a vehicle is assigned to a request only if it
    # can reach the zone by the request's deadline (t + travel <= deadline_step); otherwise the
    # request waits for a nearer vehicle or expires.  False reproduces the Day-1 behaviour.
    dispatch_feasible_only: bool = True

    def __post_init__(self) -> None:
        if self.fleet_size < 1:
            raise ValueError("fleet_size must be >= 1.")
        if self.max_wait < 0:
            raise ValueError("max_wait must be >= 0.")
        if self.service_duration < 1:
            raise ValueError("service_duration must be >= 1.")


@dataclass
class SimulationResult:
    """Everything metrics need from a finished (or in-progress) run."""
    config: SimConfig
    n_zones: int
    horizon: int
    requests: list[Request]
    history: pd.DataFrame
    dispatch_trips: int           # dispatch trips with travel time > 0
    reposition_trips: int
    reposition_travel_steps: int
    dispatch_travel_steps: int
    vehicles: list[VehicleView]


class Simulator:
    """Discrete-time simulator. Independent of PettingZoo and of any policy."""

    def __init__(self, config: SimConfig, trace: DemandTrace) -> None:
        counts = np.asarray(trace.counts)
        if counts.ndim != 2:
            raise ValueError("trace.counts must be [T, n_zones].")
        if counts.shape[1] != config.travel.n_zones:
            raise ValueError(f"trace has {counts.shape[1]} zones but travel matrix has "
                             f"{config.travel.n_zones}.")
        if np.any(counts < 0):
            raise ValueError("trace.counts must be non-negative.")
        self.config = config
        self._trace = trace
        self.horizon = int(counts.shape[0])
        self.n_zones = int(counts.shape[1])
        self._ready = False

    # ------------------------------------------------------------------ oracle
    def oracle_demand_trace(self) -> DemandTrace:
        """ORACLE HOOK: the full future demand trace (counts and true rates).

        Only clairvoyant benchmarks may use this.  Non-clairvoyant policies
        (A0, A1) receive information solely through :class:`StepObservation`.
        TODO(Day 2): clairvoyant planner benchmark consumes this.
        """
        return self._trace

    # ------------------------------------------------------------------- reset
    def reset(self, allocation: Sequence[int]) -> None:
        """Place vehicles by per-zone ``allocation`` (ids assigned zone by zone)."""
        alloc = [int(a) for a in allocation]
        if len(alloc) != self.n_zones:
            raise ValueError(f"allocation must have {self.n_zones} entries.")
        if any(a < 0 for a in alloc):
            raise ValueError("allocation entries must be non-negative.")
        if sum(alloc) != self.config.fleet_size:
            raise ValueError(f"allocation sums to {sum(alloc)}, fleet is {self.config.fleet_size}.")
        self.vehicles: list[Vehicle] = []
        for z, n in enumerate(alloc):
            for _ in range(n):
                self.vehicles.append(Vehicle(len(self.vehicles), z, z))
        self.requests: list[Request] = []
        self.pending: list[Request] = []
        self.t = 0
        self._ready = True
        self._awaiting_orders = False
        self._rows: list[dict] = []
        self.dispatch_trips = 0
        self.reposition_trips = 0
        self.reposition_travel_steps = 0
        self.dispatch_travel_steps = 0
        self._step_served = np.zeros(self.n_zones, dtype=int)
        self._step_expired = np.zeros(self.n_zones, dtype=int)
        self._step_dispatches: list[tuple[int, int, int]] = []   # (vehicle, request, travel)
        self._last_step = -1

    def expired_last_step(self) -> np.ndarray:
        """Public accessor: per-zone requests that expired (became UNMET) in the step most
        recently processed by :meth:`begin_step`.  Returns a copy, shape ``[n_zones]``.
        (Replaces the PettingZoo wrapper's use of the private ``_step_expired`` field.)"""
        return self._step_expired.copy()

    @property
    def done(self) -> bool:
        return self.t >= self.horizon

    # -------------------------------------------------------------- phase 1-4
    def begin_step(self) -> StepObservation:
        """Run events 1-4 of step ``t`` and return the policy observation."""
        if not self._ready:
            raise RuntimeError("call reset() first.")
        if self.done:
            raise RuntimeError("episode finished.")
        if self._awaiting_orders:
            raise RuntimeError("end_step() must be called before the next begin_step().")
        t = self.t
        # 1. arrivals
        for z in range(self.n_zones):
            for _ in range(int(self._trace.counts[t, z])):
                r = Request(len(self.requests), z, t, t + self.config.max_wait)
                self.requests.append(r)
                self.pending.append(r)
        # 2. completions
        for v in self.vehicles:
            if (v.status is VehicleStatus.TRAVELLING and v.request_id is not None
                    and v.scene_step is not None and v.scene_step <= t):
                v.status = VehicleStatus.SERVING
            if v.status is not VehicleStatus.AVAILABLE and v.free_step <= t:
                v.status = VehicleStatus.AVAILABLE
                v.request_id = None
                v.scene_step = None
        # 3. expiry
        self._step_expired = np.zeros(self.n_zones, dtype=int)
        still = []
        for r in self.pending:
            if t > r.deadline_step:
                r.state = RequestState.UNMET
                self._step_expired[r.zone] += 1
            else:
                still.append(r)
        self.pending = still
        # 4. dispatch
        self._dispatch(t)
        self._last_step = t
        self._awaiting_orders = True
        return self.observation()

    def _dispatch(self, t: int) -> None:
        """Repeatedly pick the min (travel, arrival, request id, vehicle id) pair (D6)."""
        self._step_served = np.zeros(self.n_zones, dtype=int)
        self._step_dispatches = []
        tm = self.config.travel
        avail = [v for v in self.vehicles if v.status is VehicleStatus.AVAILABLE]
        while avail and self.pending:
            best = self._best_pair(avail, tm, t)
            if best is None:        # no feasible (vehicle, request) pair remains
                break
            _, v, r = best
            d = tm.travel_time(v.zone, r.zone)
            r.state = RequestState.SERVED
            r.assigned_step = t
            r.scene_step = t + d
            r.vehicle_id = v.vehicle_id
            if d > 0:
                self.dispatch_trips += 1
                self.dispatch_travel_steps += d
            v.zone = r.zone
            v.status = VehicleStatus.TRAVELLING if d > 0 else VehicleStatus.SERVING
            v.scene_step = t + d
            v.free_step = t + d + self.config.service_duration
            v.request_id = r.request_id
            self._step_served[r.zone] += 1
            self._step_dispatches.append((v.vehicle_id, r.request_id, d))
            avail.remove(v)
            self.pending.remove(r)

    def _best_pair(self, avail: list[Vehicle], tm: TravelMatrix, t: int):
        best = None
        feasible_only = self.config.dispatch_feasible_only
        for v in avail:
            for r in self.pending:
                d = tm.travel_time(v.zone, r.zone)
                if feasible_only and t + d > r.deadline_step:
                    continue
                key = (d, r.arrival_step, r.request_id, v.vehicle_id)
                if best is None or key < best[0]:
                    best = (key, v, r)
        return best

    # ---------------------------------------------------------------- observe
    def observation(self) -> StepObservation:
        """Observation of the current state (arrivals of the last processed step)."""
        last = max(self._last_step, 0)
        pending = np.zeros(self.n_zones, dtype=int)
        for r in self.pending:
            pending[r.zone] += 1
        deadlines: list[list[int]] = [[] for _ in range(self.n_zones)]
        for r in self.pending:
            deadlines[r.zone].append(r.deadline_step)
        enroute = np.zeros(self.n_zones, dtype=int)
        for v in self.vehicles:
            if v.status is VehicleStatus.TRAVELLING:
                enroute[v.zone] += 1
        if self._last_step < 0:
            arrivals = np.zeros(self.n_zones, dtype=int)
            past = np.zeros((0, self.n_zones), dtype=int)
        else:
            arrivals = self._trace.counts[last].copy()
            past = self._trace.counts[: last + 1].copy()
        return StepObservation(
            step=self._last_step, horizon=self.horizon,
            vehicles=tuple(v.view() for v in self.vehicles),
            pending_by_zone=pending, arrivals_by_zone=arrivals, past_arrivals=past,
            enroute_by_zone=enroute, travel=self.config.travel,
            pending_deadlines=tuple(tuple(sorted(d)) for d in deadlines),
            service_duration=self.config.service_duration, max_wait=self.config.max_wait)

    # -------------------------------------------------------------- phase 5-6
    def end_step(self, orders: Iterable[RepositionOrder] = ()) -> None:
        """Apply repositioning orders (event 5), record history, advance clock (6).

        Raises :class:`InvalidOrderError` for unknown vehicles/zones, duplicate
        orders, or any vehicle that is not AVAILABLE (no-recall rule, D4).
        """
        if not self._awaiting_orders:
            raise RuntimeError("begin_step() must be called before end_step().")
        t = self.t
        orders = [RepositionOrder(int(o[0]), int(o[1])) for o in orders]
        seen: set[int] = set()
        for vid, zone in orders:
            if not 0 <= vid < len(self.vehicles):
                raise InvalidOrderError(f"unknown vehicle {vid}.")
            if not 0 <= zone < self.n_zones:
                raise InvalidOrderError(f"unknown zone {zone}.")
            if vid in seen:
                raise InvalidOrderError(f"duplicate order for vehicle {vid}.")
            seen.add(vid)
            st = self.vehicles[vid].status
            if st is not VehicleStatus.AVAILABLE:
                raise InvalidOrderError(
                    f"vehicle {vid} is {st.value}; only AVAILABLE vehicles can be repositioned.")
        moved = 0
        for vid, zone in orders:
            v = self.vehicles[vid]
            if zone == v.zone:
                continue
            d = self.config.travel.travel_time(v.zone, zone)
            v.zone = zone
            v.status = VehicleStatus.TRAVELLING
            v.free_step = t + d
            v.scene_step = None
            v.request_id = None
            self.reposition_trips += 1
            self.reposition_travel_steps += d
            moved += 1
        self._record(t, moved)
        self.t += 1
        self._awaiting_orders = False

    def _record(self, t: int, repositioned: int) -> None:
        pend = np.zeros(self.n_zones, dtype=int)
        for r in self.pending:
            pend[r.zone] += 1
        n_av = sum(v.status is VehicleStatus.AVAILABLE for v in self.vehicles)
        n_tr = sum(v.status is VehicleStatus.TRAVELLING for v in self.vehicles)
        n_sv = sum(v.status is VehicleStatus.SERVING for v in self.vehicles)
        row = {
            "step": t,
            "arrivals": int(self._trace.counts[t].sum()),
            "expected_rate": float(self._trace.rates[t].sum()),
            "served_new": int(self._step_served.sum()),
            "unmet_new": int(self._step_expired.sum()),
            "pending": int(pend.sum()),
            "available": n_av, "travelling": n_tr, "serving": n_sv,
            "repositioned": repositioned,
            "dispatches": len(self._step_dispatches),
        }
        for z, name in enumerate(ZONE_NAMES[: self.n_zones]):
            row[f"arrivals_{name}"] = int(self._trace.counts[t, z])
            row[f"served_new_{name}"] = int(self._step_served[z])
            row[f"unmet_new_{name}"] = int(self._step_expired[z])
            row[f"pending_{name}"] = int(pend[z])
        self._rows.append(row)

    # ------------------------------------------------------------------ result
    def result(self) -> SimulationResult:
        return SimulationResult(
            config=self.config, n_zones=self.n_zones, horizon=self.horizon,
            requests=list(self.requests), history=pd.DataFrame(self._rows),
            dispatch_trips=self.dispatch_trips, reposition_trips=self.reposition_trips,
            reposition_travel_steps=self.reposition_travel_steps,
            dispatch_travel_steps=self.dispatch_travel_steps,
            vehicles=[v.view() for v in self.vehicles])

    def run(self, policy: AllocationPolicy) -> SimulationResult:
        """Run a full episode with ``policy`` (it only repositions; D1)."""
        self.reset(policy.initial_allocation(self.config.fleet_size, self.n_zones))
        while not self.done:
            obs = self.begin_step()
            self.end_step(policy.reposition(obs))
        return self.result()

