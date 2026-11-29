"""Policy interface shared by A0 and (later) A1.

Policies only decide **repositioning of AVAILABLE vehicles** (D1/D2).  Emergency
dispatch lives in the simulator and is identical for every policy.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import NamedTuple, Protocol, Sequence, runtime_checkable

import numpy as np

from .travel_matrix import TravelMatrix


class VehicleStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    TRAVELLING = "TRAVELLING"
    SERVING = "SERVING"


class RepositionOrder(NamedTuple):
    """Send AVAILABLE vehicle ``vehicle_id`` to ``target_zone``."""
    vehicle_id: int
    target_zone: int


@dataclass(frozen=True)
class VehicleView:
    """Read-only snapshot of one vehicle.

    ``zone`` is the current zone for AVAILABLE vehicles, and the *destination*
    zone for TRAVELLING / SERVING vehicles (vehicles are never recalled).
    """
    vehicle_id: int
    zone: int
    status: VehicleStatus
    home_zone: int
    free_step: int


@dataclass(frozen=True)
class StepObservation:
    """What a policy may see at step ``step`` after dispatch (event 5 in D5).

    Only information available at time ``step`` is included; the future demand
    trace is NOT exposed here (it is available only through the simulator's
    explicit oracle hook).
    """
    step: int
    horizon: int
    vehicles: tuple[VehicleView, ...]
    pending_by_zone: np.ndarray        # [Z] requests still waiting
    arrivals_by_zone: np.ndarray       # [Z] arrivals revealed at this step
    past_arrivals: np.ndarray          # [step+1, Z] arrivals observed so far
    enroute_by_zone: np.ndarray        # [Z] TRAVELLING vehicles heading to zone
    travel: TravelMatrix
    # Observable deadlines of the requests currently pending, per zone (sorted). Past/present
    # information only - never future demand.
    pending_deadlines: tuple[tuple[int, ...], ...] = ()
    # Static, publicly known environment parameters (not demand information).
    service_duration: int = 3
    max_wait: int = 4

    @property
    def n_zones(self) -> int:
        return int(self.pending_by_zone.shape[0])

    def available(self) -> list[VehicleView]:
        return [v for v in self.vehicles if v.status is VehicleStatus.AVAILABLE]


@runtime_checkable
class AllocationPolicy(Protocol):
    """Interface every strategy implements (D2)."""

    name: str

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        """Vehicles per zone at step 0 (length ``n_zones``, sums to ``fleet_size``)."""
        ...

    def reposition(self, observation: StepObservation) -> list[RepositionOrder]:
        """Orders for AVAILABLE vehicles only."""
        ...


def largest_remainder(weights: Sequence[float], total: int) -> list[int]:
    """Apportion ``total`` integer units proportionally to ``weights``.

    Largest-remainder (Hamilton) method; ties on the fractional remainder go to
    the lower index.  Result is non-negative and sums to ``total``.  All-zero
    weights are rejected.
    """
    w = np.asarray(weights, dtype=float)
    if w.ndim != 1 or len(w) == 0:
        raise ValueError("weights must be a non-empty 1-D sequence.")
    if np.any(w < 0) or not np.all(np.isfinite(w)):
        raise ValueError("weights must be finite and non-negative.")
    if total < 0:
        raise ValueError("total must be >= 0.")
    s = w.sum()
    if s <= 0:
        raise ValueError("weights must not all be zero.")
    quota = total * w / s
    base = np.floor(quota).astype(int)
    rem = int(total - base.sum())
    frac = quota - base
    order = sorted(range(len(w)), key=lambda i: (-frac[i], i))
    for i in order[:rem]:
        base[i] += 1
    return [int(x) for x in base]
