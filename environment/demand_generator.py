"""Poisson demand generation with SPIKE / COLLAPSE / RAMP shocks.

Model: ``count[t, z] ~ Poisson(base_rate[z] * multiplier[t, z])``.

Shock semantics
---------------
* ``SPIKE``   : multiplier > 1 on ``zones`` for steps ``[start, start+duration)``.
* ``COLLAPSE``: multiplier in ``[0, 1)`` on ``zones`` for the same window.
* ``RAMP``    : multiplier moves linearly from ``start_multiplier`` (at step
  ``start``) to ``end_multiplier`` (at step ``start+duration-1``).  After the
  window the ``after`` option decides: ``"hold"`` (default) keeps
  ``end_multiplier``; ``"revert"`` returns to 1.
* SPIKE/COLLAPSE always return to multiplier 1 after their window.
* **Overlapping shocks multiply** (a x2 spike over a x1.5 ramp gives x3).

Randomness (D8): the whole ``[T, n_zones]`` trace is pre-generated from a
dedicated stream spawned from ``SeedSequence(seed)``; it never depends on any
policy action.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

import numpy as np

from .travel_matrix import ZONE_NAMES

DEFAULT_BASE_RATES: tuple[float, ...] = (0.40, 0.24, 0.36, 0.30, 0.50, 0.24, 0.36, 0.24)  # calibrated, see README


class ShockType(str, Enum):
    SPIKE = "SPIKE"
    COLLAPSE = "COLLAPSE"
    RAMP = "RAMP"


def zone_index(z: int | str) -> int:
    """Accept a zone index or letter ('A'..'H') and return the index."""
    if isinstance(z, str):
        if z.upper() not in ZONE_NAMES:
            raise ValueError(f"Unknown zone {z!r}; expected one of {ZONE_NAMES}.")
        return ZONE_NAMES.index(z.upper())
    return int(z)


@dataclass(frozen=True)
class Shock:
    """One demand shock. See module docstring for semantics."""
    kind: ShockType
    zones: tuple[int, ...]
    start: int
    duration: int
    multiplier: float | None = None          # SPIKE / COLLAPSE
    start_multiplier: float | None = None    # RAMP
    end_multiplier: float | None = None      # RAMP
    after: str = "hold"                      # RAMP: "hold" | "revert"

    def __post_init__(self) -> None:
        object.__setattr__(self, "kind", ShockType(self.kind))
        object.__setattr__(self, "zones", tuple(zone_index(z) for z in self.zones))
        if not self.zones:
            raise ValueError("Shock must affect at least one zone.")
        if self.start < 0 or self.duration < 1:
            raise ValueError("Shock needs start >= 0 and duration >= 1.")
        if self.kind is ShockType.SPIKE:
            if self.multiplier is None or self.multiplier <= 1:
                raise ValueError("SPIKE requires multiplier > 1.")
        elif self.kind is ShockType.COLLAPSE:
            if self.multiplier is None or not (0 <= self.multiplier < 1):
                raise ValueError("COLLAPSE requires 0 <= multiplier < 1.")
        else:
            if self.start_multiplier is None or self.end_multiplier is None:
                raise ValueError("RAMP requires start_multiplier and end_multiplier.")
            if self.start_multiplier < 0 or self.end_multiplier < 0:
                raise ValueError("RAMP multipliers must be >= 0.")
            if self.after not in ("hold", "revert"):
                raise ValueError("RAMP `after` must be 'hold' or 'revert'.")

    @classmethod
    def from_dict(cls, d: dict) -> "Shock":
        d = dict(d)
        d["kind"] = ShockType(str(d["kind"]).upper())
        d["zones"] = tuple(d["zones"])
        return cls(**d)

    def to_dict(self) -> dict:
        d = {"kind": self.kind.value, "zones": list(self.zones),
             "start": self.start, "duration": self.duration}
        if self.kind is ShockType.RAMP:
            d.update(start_multiplier=self.start_multiplier,
                     end_multiplier=self.end_multiplier, after=self.after)
        else:
            d["multiplier"] = self.multiplier
        return d

    def multiplier_series(self, horizon: int) -> np.ndarray:
        """Length-``horizon`` multiplier applied to each affected zone."""
        m = np.ones(horizon)
        lo, hi = self.start, min(self.start + self.duration, horizon)
        if lo >= horizon:
            return m
        if self.kind is not ShockType.RAMP:
            m[lo:hi] = self.multiplier
            return m
        n = self.duration
        k = np.arange(n)
        ramp = (np.full(n, float(self.end_multiplier)) if n == 1 else
                self.start_multiplier + (self.end_multiplier - self.start_multiplier) * k / (n - 1))
        m[lo:hi] = ramp[: hi - lo]
        if self.after == "hold" and self.start + self.duration < horizon:
            m[self.start + self.duration:] = self.end_multiplier
        return m


@dataclass(frozen=True)
class DemandConfig:
    """Demand process definition (horizon, base rates, shocks)."""
    horizon: int = 200
    base_rates: tuple[float, ...] = DEFAULT_BASE_RATES
    shocks: tuple[Shock, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.horizon < 1:
            raise ValueError("horizon must be >= 1.")
        rates = np.asarray(self.base_rates, dtype=float)
        if rates.ndim != 1 or len(rates) < 1:
            raise ValueError("base_rates must be a 1-D sequence.")
        if np.any(rates < 0) or not np.all(np.isfinite(rates)):
            raise ValueError("base_rates must be finite and non-negative.")
        object.__setattr__(self, "base_rates", tuple(float(r) for r in rates))
        object.__setattr__(self, "shocks", tuple(self.shocks))
        for s in self.shocks:
            if max(s.zones) >= len(rates) or min(s.zones) < 0:
                raise ValueError(f"Shock zone index out of range for {len(rates)} zones.")

    @property
    def n_zones(self) -> int:
        return len(self.base_rates)


@dataclass(frozen=True)
class DemandTrace:
    """Pre-generated demand: integer ``counts`` and true ``rates``, both ``[T, Z]``."""
    counts: np.ndarray
    rates: np.ndarray
    seed: int | None = None

    def fingerprint(self) -> bytes:
        return self.counts.astype(np.int64).tobytes()


def expected_rate_matrix(config: DemandConfig) -> np.ndarray:
    """True expected arrival rates ``[T, n_zones]`` (base rate x shock multipliers)."""
    T, Z = config.horizon, config.n_zones
    mult = np.ones((T, Z))
    for s in config.shocks:
        series = s.multiplier_series(T)
        for z in s.zones:
            mult[:, z] *= series            # overlapping shocks multiply
    return mult * np.asarray(config.base_rates)[None, :]


def spawn_streams(seed: int, n: int = 2) -> list[np.random.Generator]:
    """Independent RNG streams from one seed. Stream 0 = demand, 1 = other."""
    return [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(n)]


def generate_demand_trace(config: DemandConfig, seed: int) -> DemandTrace:
    """Sample the full demand trace for ``seed`` (policy independent)."""
    rates = expected_rate_matrix(config)
    demand_rng = spawn_streams(seed)[0]
    counts = demand_rng.poisson(rates).astype(np.int64)
    return DemandTrace(counts=counts, rates=rates, seed=seed)

