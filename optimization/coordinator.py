"""Rolling-horizon min-cost-flow coordinator (IMPLEMENTED, Stage A).

Time-expanded network over ``H`` plan steps; nodes are ``(zone, k)``, ``k = 0..H`` where ``k`` is
the number of steps from now (``k = 0`` is the current step ``t0``).  Node ``(z, k)`` means "a unit
is free in zone z at step t0+k and can be dispatched to demand arriving at that step".

Supply
  * every AVAILABLE vehicle: +1 at ``(zone, 0)``;
  * every TRAVELLING/SERVING vehicle (never recalled - no-recall rule): +1 at
    ``(destination zone, max(1, free_step - t0))`` if that is ``<= H`` (it is fixed supply that
    appears when it becomes free); vehicles that free up after the horizon are ignored.
Arcs
  * stay   ``(z,k) -> (z,k+1)``   cost 0, capacity = fleet
  * move   ``(i,k) -> (j,k+tau_ij)`` cost ``move_cost`` (thrashing penalty), only if ``k+tau <= H``
  * value ("serve") ``(z,k) -> (z, min(k+S, H))`` for ``k = 1..H`` and ``u = 0,1,..`` where ``S`` is
    the service duration: capacity 1, cost ``-value(z,k,u)`` with values non-increasing in ``u``
    (so the parallel unit arcs form an exact convex cost; the cheapest arcs are filled first).
    A unit that serves is busy for S steps and then continues in the flow, so it can serve again.
    (The task text sketches "value arcs to a sink"; a first implementation did exactly that and
    double-counted overlapping demand windows - see bidding.py / README - hence this variant.
    The network is still an exact min-cost flow with a sink for terminal idle units.)
  * idle   ``(z,H) -> sink``  cost 0 (units that end the horizon wherever they are)
Integer costs: ``cost_int = round(cost * COST_SCALE)`` with ``COST_SCALE = 10_000``.

Each step: solve, take the flow on move arcs leaving ``k = 0`` as :class:`RepositionOrder` s for
AVAILABLE vehicles only (lowest vehicle id first within a zone), execute one step, replan.

Solver backends
  * ``ortools``  - ``ortools.graph.python.min_cost_flow.SimpleMinCostFlow`` (the specified solver).
  * ``networkx`` - ``networkx.network_simplex`` (exact integer min-cost flow).
NOTE (environment): at the start of Day 2 the OR-Tools DLL was blocked by a Windows Application
Control policy on the development machine (networkx was used for early development); later in the
session OR-Tools 9.15 became loadable.  Both backends solve the same exact problem and gave identical
unmet/moves on 8 replayed evaluation cells; The backend is explicit
(default ``ortools``; unavailable -> BackendUnavailableError, never a silent switch) and is recorded in every
episode (``solver_backend``, ``solver_version``, ``python_version``).

Guard: if the solver raises, reports infeasible, or takes longer than ``time_budget_s`` the step
falls back to a documented greedy marginal-value rule and the fallback is counted.  (The time
budget is checked after the solve returns; neither backend supports pre-emption.)

Prices: neither backend exposes exact duals.  ``Plan.prices`` is an APPROXIMATE per-zone unit
price - the value of the last (lowest-value) value arc that carries flow in that zone, 0 if the
zone receives no unit.  It is NOT a dual variable.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field

import numpy as np

from environment.policy import RepositionOrder, StepObservation, VehicleStatus

COST_SCALE = 10_000


class SolverError(RuntimeError):
    pass


class BackendUnavailableError(RuntimeError):
    """The explicitly requested solver backend cannot be used."""


@dataclass
class CoordinatorConfig:
    horizon: int = 6
    move_cost: float = 0.03          # per move arc, in value units (probability of serving)
    time_budget_s: float = 0.5
    backend: str = field(default_factory=lambda: os.environ.get("MAVRYX_BACKEND", "ortools"))
    # ortools | networkx - explicit; env var MAVRYX_BACKEND overrides the default; NO silent fallback
    max_units_per_node: int = 30     # cap on parallel value arcs per (zone, k)


@dataclass
class Plan:
    orders: list[RepositionOrder]
    fallback: bool
    solve_time: float
    status: str
    prices: np.ndarray               # [Z] approximate unit price (NOT an exact dual)
    objective: float | None = None   # total value - move cost (in value units), None on fallback
    flows: dict = field(default_factory=dict)   # (i,j) -> units moved at k=0


@dataclass
class _Network:
    n_nodes: int
    tails: list[int]
    heads: list[int]
    caps: list[int]
    costs: list[int]
    kinds: list[tuple]               # ("stay"|"move"|"value"|"idle", ...)
    supply: list[int]


def node_id(z: int, k: int, H: int) -> int:
    return z * (H + 1) + k


def build_network(obs: StepObservation, values: np.ndarray, cfg: CoordinatorConfig,
                  move_cost: float | None = None) -> _Network:
    """Assemble the time-expanded network (see module docstring)."""
    Z, H = obs.n_zones, cfg.horizon
    tm = obs.travel
    t0 = obs.step
    n_nodes = Z * (H + 1) + 1
    sink = n_nodes - 1
    supply = [0] * n_nodes
    total = 0
    for v in obs.vehicles:
        if v.status is VehicleStatus.AVAILABLE:
            supply[node_id(v.zone, 0, H)] += 1
            total += 1
        else:
            k = max(1, v.free_step - t0)
            if k <= H:
                supply[node_id(v.zone, k, H)] += 1
                total += 1
    supply[sink] = -total
    net = _Network(n_nodes, [], [], [], [], [], supply)

    def add(u, v, cap, cost, kind):
        net.tails.append(u); net.heads.append(v); net.caps.append(cap)
        net.costs.append(cost); net.kinds.append(kind)

    mc = int(round((cfg.move_cost if move_cost is None else move_cost) * COST_SCALE))
    for z in range(Z):
        for k in range(H):
            add(node_id(z, k, H), node_id(z, k + 1, H), total, 0, ("stay", z, k))
    for i in range(Z):
        for j in range(Z):
            if i == j:
                continue
            tau = tm.travel_time(i, j)
            for k in range(0, H - tau + 1):
                add(node_id(i, k, H), node_id(j, k + tau, H), total, mc, ("move", i, j, k))
    U = min(values.shape[2], cfg.max_units_per_node, max(total, 1))
    S = obs.service_duration
    for z in range(Z):
        for k in range(1, H + 1):
            for u in range(U):
                c = -int(round(float(values[z, k, u]) * COST_SCALE))
                if c >= 0:
                    break                      # non-increasing values: nothing valuable left
                add(node_id(z, k, H), node_id(z, min(k + S, H), H), 1, c, ("value", z, k, u))
    for z in range(Z):
        add(node_id(z, H, H), sink, total, 0, ("idle", z))
    return net


# ------------------------------------------------------------------------------------ backends
def _solve_networkx(net: _Network) -> list[int]:
    import networkx as nx
    g = nx.MultiDiGraph()
    for n, s in enumerate(net.supply):
        g.add_node(n, demand=-s)
    for e, (u, v) in enumerate(zip(net.tails, net.heads)):
        g.add_edge(u, v, key=e, capacity=net.caps[e], weight=net.costs[e])
    try:
        _, flow = nx.network_simplex(g)
    except nx.NetworkXUnfeasible as exc:
        raise SolverError(f"infeasible: {exc}") from exc
    return [int(flow[u][v][e]) for e, (u, v) in enumerate(zip(net.tails, net.heads))]


def _solve_ortools(net: _Network) -> list[int]:                # pragma: no cover - not runnable here
    from ortools.graph.python import min_cost_flow
    smcf = min_cost_flow.SimpleMinCostFlow()
    arcs = [smcf.add_arc_with_capacity_and_unit_cost(u, v, c, w)
            for u, v, c, w in zip(net.tails, net.heads, net.caps, net.costs)]
    for n, s in enumerate(net.supply):
        smcf.set_node_supply(n, s)
    status = smcf.solve()
    if status != smcf.OPTIMAL:
        raise SolverError(f"ortools status {status}")
    return [int(smcf.flow(a)) for a in arcs]


def ortools_available() -> bool:
    try:
        import ortools.graph.python.min_cost_flow  # noqa: F401
        return True
    except Exception:                                           # blocked DLL raises OSError
        return False


BACKENDS = {"networkx": _solve_networkx, "ortools": _solve_ortools}


class Coordinator:
    """Plans repositioning with a min-cost flow; counts solves, fallbacks and solve times."""

    def __init__(self, cfg: CoordinatorConfig | None = None, solver=None) -> None:
        self.cfg = cfg or CoordinatorConfig()
        if solver is not None:
            self._solver, self.backend = solver, "custom"
        else:
            b = self.cfg.backend
            if b not in BACKENDS:
                raise ValueError(f"unknown backend {b!r}; choose one of {sorted(BACKENDS)}")
            if b == "ortools" and not ortools_available():
                raise BackendUnavailableError(
                    "backend 'ortools' requested but OR-Tools cannot be imported "
                    "(not installed, or its native DLL is blocked). Install it or request "
                    "backend='networkx' explicitly - there is no automatic fallback.")
            self._solver, self.backend = BACKENDS[b], b
            if b == "networkx":
                import networkx  # noqa: F401  (warm the import so it is not charged to solve time)
        self.version = self._lib_version()
        self.reset_stats()

    def _lib_version(self) -> str:
        if self.backend == "ortools":
            import ortools
            return f"ortools {ortools.__version__}"
        if self.backend == "networkx":
            import networkx
            return f"networkx {networkx.__version__}"
        return "custom"

    def reset_stats(self) -> None:
        self.n_solves = 0
        self.n_fallbacks = 0
        self.solve_times: list[float] = []

    # ------------------------------------------------------------------------------- planning
    def plan(self, obs: StepObservation, values: np.ndarray, move_cost: float | None = None) -> Plan:
        """``values[z, k, u]`` marginal values, ``k = 0..H`` (see bidding.marginal_values)."""
        if not any(v.status is VehicleStatus.AVAILABLE for v in obs.vehicles):
            return Plan([], False, 0.0, "no_idle", np.zeros(obs.n_zones), 0.0)
        net = build_network(obs, values, self.cfg, move_cost)
        t = time.perf_counter()
        self.n_solves += 1
        try:
            flow = self._solver(net)
            elapsed = time.perf_counter() - t
            if elapsed > self.cfg.time_budget_s:
                raise SolverError(f"time budget exceeded ({elapsed:.3f}s)")
        except Exception as exc:                                # solver failure -> greedy fallback
            elapsed = time.perf_counter() - t
            self.n_fallbacks += 1
            self.solve_times.append(elapsed)
            orders = self.greedy_orders(obs, values, move_cost)
            return Plan(orders, True, elapsed, f"fallback:{type(exc).__name__}",
                        np.zeros(obs.n_zones), None, {})
        self.solve_times.append(elapsed)
        return self._extract(obs, net, flow, elapsed)

    def _extract(self, obs, net, flow, elapsed) -> Plan:
        Z = obs.n_zones
        moves: dict[tuple[int, int], int] = {}
        prices = np.zeros(Z)
        objective = 0.0
        for kind, f, c in zip(net.kinds, flow, net.costs):
            if f <= 0:
                continue
            objective -= f * c / COST_SCALE
            if kind[0] == "move" and kind[3] == 0:
                moves[(kind[1], kind[2])] = moves.get((kind[1], kind[2]), 0) + f
            elif kind[0] == "value":
                v = -c / COST_SCALE
                prices[kind[1]] = v if prices[kind[1]] == 0 else min(prices[kind[1]], v)
        orders = self._moves_to_orders(obs, moves)
        return Plan(orders, False, elapsed, "optimal", prices, float(objective), moves)

    @staticmethod
    def _moves_to_orders(obs: StepObservation, moves: dict) -> list[RepositionOrder]:
        """Deterministic: within an origin zone, lowest vehicle id gets the lowest destination."""
        idle: dict[int, list[int]] = {}
        for v in obs.vehicles:
            if v.status is VehicleStatus.AVAILABLE:
                idle.setdefault(v.zone, []).append(v.vehicle_id)
        orders: list[RepositionOrder] = []
        for (i, j) in sorted(moves):
            ids = sorted(idle.get(i, []))
            for _ in range(moves[(i, j)]):
                if not ids:
                    break
                vid = ids.pop(0)
                idle[i].remove(vid)
                orders.append(RepositionOrder(vid, j))
        return orders

    # ------------------------------------------------------------------------------ fallback
    def greedy_orders(self, obs: StepObservation, values: np.ndarray,
                      move_cost: float | None = None) -> list[RepositionOrder]:
        """Greedy marginal-value rule (documented fallback).

        Vehicles are processed in id order.  A vehicle's candidate gain for zone ``z`` is
        ``value(z, k, u_z) - move_cost`` (``k = max(1, tau)``; ``u_z`` = number of units already
        in / assigned to z, so a crowded zone is worth less); staying costs nothing.  The vehicle
        moves only if some other zone strictly beats staying; ties go to the lower zone index.
        """
        Z, H = obs.n_zones, self.cfg.horizon
        mc = self.cfg.move_cost if move_cost is None else move_cost
        used = np.zeros(Z, dtype=int)
        for v in obs.vehicles:
            if v.status is not VehicleStatus.AVAILABLE:
                used[v.zone] += 1                  # busy units count at their destination
        idle = sorted((v for v in obs.vehicles if v.status is VehicleStatus.AVAILABLE),
                      key=lambda v: v.vehicle_id)
        U = values.shape[2]

        def gain(z, tau, move):
            k = min(max(1, tau), H)
            u = min(int(used[z]), U - 1)
            return float(values[z, k, u]) - (mc if move else 0.0)

        orders = []
        for v in idle:
            best_z, best_g = v.zone, gain(v.zone, 0, False)
            for z in range(Z):
                if z == v.zone:
                    continue
                g = gain(z, obs.travel.travel_time(v.zone, z), True)
                if g > best_g + 1e-12:
                    best_z, best_g = z, g
            used[best_z] += 1
            if best_z != v.zone:
                orders.append(RepositionOrder(v.vehicle_id, best_z))
        return orders
