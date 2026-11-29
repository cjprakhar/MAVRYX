"""A0 baseline: historical-share placement, return-to-home repositioning.

Contains NO forecasting, ML, ACI, bidding or min-cost flow.

* Initial allocation: largest-remainder apportionment of the fleet over
  configurable historical demand shares; the zone a vehicle starts in is its
  **home zone**.
* ``rebalance_mode="return_home"`` (default): every AVAILABLE vehicle that is
  away from its home zone is sent home.  Travel counts toward "units moved".
* ``rebalance_mode="none"``: never repositions (vehicles stay wherever their
  last service ended).

Dispatch is NOT done here; the simulator dispatches identically for all
policies (D1).  Return-home is what makes A0 a fair baseline: without it A0's
fleet would drift towards wherever demand happened and the comparison would be
against a strawman.
"""
from __future__ import annotations

from typing import Sequence

import numpy as np

from environment.demand_generator import DEFAULT_BASE_RATES
from environment.policy import (RepositionOrder, StepObservation, VehicleStatus,
                                largest_remainder)

REBALANCE_MODES = ("return_home", "none")


class A0Policy:
    """Historical-share baseline implementing :class:`environment.policy.AllocationPolicy`."""

    def __init__(self, historical_shares: Sequence[float] = DEFAULT_BASE_RATES,
                 rebalance_mode: str = "return_home", name: str | None = None) -> None:
        shares = np.asarray(historical_shares, dtype=float)
        if shares.ndim != 1 or len(shares) == 0:
            raise ValueError("historical_shares must be a non-empty 1-D sequence.")
        if np.any(shares < 0) or not np.all(np.isfinite(shares)):
            raise ValueError("historical_shares must be finite and non-negative.")
        if shares.sum() <= 0:
            raise ValueError("historical_shares must not all be zero.")
        if rebalance_mode not in REBALANCE_MODES:
            raise ValueError(f"rebalance_mode must be one of {REBALANCE_MODES}.")
        self.shares = shares / shares.sum()
        self.rebalance_mode = rebalance_mode
        self.name = name or f"A0[{rebalance_mode}]"

    def initial_allocation(self, fleet_size: int, n_zones: int) -> list[int]:
        if n_zones != len(self.shares):
            raise ValueError(f"policy has {len(self.shares)} shares but env has {n_zones} zones.")
        return largest_remainder(self.shares, fleet_size)

    def reposition(self, observation: StepObservation) -> list[RepositionOrder]:
        if self.rebalance_mode == "none":
            return []
        return [RepositionOrder(v.vehicle_id, v.home_zone)
                for v in observation.vehicles
                if v.status is VehicleStatus.AVAILABLE and v.zone != v.home_zone]
