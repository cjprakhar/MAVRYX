"""Synthetic warning-signal generator (the SIMULATOR side; it sees the true shock schedule).

Which shocks have precursors: abrupt ``SPIKE`` shocks only.  Gradual ``RAMP`` drifts and ``COLLAPSE``
shocks produce none (a drift is visible in the demand history itself).

Latent precursor intensity ``s[t, z]``: for a non-missed SPIKE with onset T and lead L > 0 the intensity
starts at step T-L at 0.6, rises linearly to 1.0 at step T and stays 1.0 until step
``T + persist_after - 1``.  False alarms are episodes with the SAME shape that follow no shock.  With
``lead_time = 0`` real shocks produce nothing at all (only false alarms and noise remain), so the signals
are independent of the shock schedule.  A fraction ``spatial_leak`` of a zone's intensity appears in
neighbouring zones.

Observable signals per zone and step, all driven only by ``s`` plus noise:

* ``rain``        max(0, 0.2 + s + N(0, noise_sd))                       "rainfall intensity"
* ``water``       0.7 water[t-1] + 0.3 rain[t] + N(0, noise_sd/2), >= 0  "upstream water level"
* ``flood_flag``  Bernoulli(0.02 + 0.78 s)                               "flood alert"
* ``road_flag``   Bernoulli(0.01 + 0.39 s)                               "road-closure alert"
* ``incidents``   Poisson(0.2 + 1.5 s)                                   "incident reports"

Randomness: a dedicated stream ``SeedSequence([seed, WARNING_STREAM])``, separate from the demand stream
(``SeedSequence(seed).spawn``).  Every random number is drawn with a fixed shape and order, independent of
the schedule and of ``lead_time``, so different warning settings share common random numbers.

Leak guard: :class:`WarningSignals` holds only the observable arrays (no schedule), and a policy is only
ever given a :class:`WarningObservation`, a copy of the values up to the current step.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from environment.demand_generator import DemandConfig, ShockType
from environment.travel_matrix import TravelMatrix
from earlywarn.config import WarningConfig

WARNING_STREAM = 0x5741524E          # "WARN"
CHANNELS = ("rain", "water", "flood_flag", "road_flag", "incidents")
FALSE_LEAD_WHEN_NO_LEAD = 5          # length parameter of false episodes when lead_time = 0


@dataclass(frozen=True)
class WarningObservation:
    """What a policy may see at step ``step``: signal values for steps ``0..step`` only, ``[step+1, Z]``."""
    step: int
    rain: np.ndarray
    water: np.ndarray
    flood_flag: np.ndarray
    road_flag: np.ndarray
    incidents: np.ndarray


@dataclass(frozen=True)
class WarningSignals:
    """Pre-generated observable signals of one episode, ``[T, Z]`` each.  Holds no shock information."""
    rain: np.ndarray
    water: np.ndarray
    flood_flag: np.ndarray
    road_flag: np.ndarray
    incidents: np.ndarray

    def observation(self, step: int) -> WarningObservation:
        if not 0 <= step < len(self.rain):
            raise IndexError("step outside the episode")
        vals = {c: np.array(getattr(self, c)[: step + 1], copy=True) for c in CHANNELS}
        for v in vals.values():
            v.setflags(write=False)
        return WarningObservation(step=step, **vals)

    def fingerprint(self) -> bytes:
        return b"".join(np.ascontiguousarray(getattr(self, c), dtype=float).tobytes() for c in CHANNELS)


@dataclass(frozen=True)
class PrecursorTruth:
    """SIMULATOR/TEST side only: what actually happened.  Never given to a policy."""
    intensity: np.ndarray                          # [T, Z] after spatial leak
    real: tuple[tuple[int, int, bool], ...]        # (zone, onset, warned)
    false_starts: tuple[tuple[int, int], ...]      # (step, zone)


def _streams(seed: int, T: int, Z: int):
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), WARNING_STREAM]))
    return dict(miss=rng.random((T, Z)), false=rng.random((T, Z)),
                n_rain=rng.standard_normal((T, Z)), n_water=rng.standard_normal((T, Z)),
                u_flood=rng.random((T, Z)), u_road=rng.random((T, Z)), u_inc=rng.random((T, Z)))


def _add_episode(own: np.ndarray, z: int, onset: int, lead: int, persist: int) -> None:
    T = own.shape[0]
    for t in range(max(onset - lead, 0), min(onset + persist, T)):
        frac = min((t - (onset - lead)) / lead, 1.0)
        own[t, z] = max(own[t, z], 0.6 + 0.4 * frac)


def _poisson_ppf(u: np.ndarray, lam: np.ndarray, k_max: int = 25) -> np.ndarray:
    """Inverse-CDF Poisson draw (one uniform per value keeps the random numbers common)."""
    p = np.exp(-lam)
    cdf = p.copy()
    out = np.zeros(u.shape)
    for k in range(1, k_max + 1):
        out += u > cdf
        p = p * lam / k
        cdf = cdf + p
    return out


def generate_with_truth(demand: DemandConfig, seed: int, cfg: WarningConfig,
                        travel: TravelMatrix | None = None) -> tuple[WarningSignals, PrecursorTruth]:
    T, Z = demand.horizon, demand.n_zones
    tm = (travel or TravelMatrix()).array
    r = _streams(seed, T, Z)
    own = np.zeros((T, Z))
    real = []
    for s in sorted(demand.shocks, key=lambda s: s.start):
        if s.kind is not ShockType.SPIKE or s.start >= T:
            continue
        for z in s.zones:
            warned = cfg.lead_time > 0 and bool(r["miss"][s.start, z] >= cfg.miss_rate)
            real.append((z, s.start, warned))
            if warned:
                _add_episode(own, z, s.start, cfg.lead_time, cfg.persist_after)
    lead = cfg.lead_time or FALSE_LEAD_WHEN_NO_LEAD
    false_starts = []
    for t, z in zip(*np.nonzero(r["false"] < cfg.false_alarm_rate / 100.0)):
        false_starts.append((int(t), int(z)))
        _add_episode(own, int(z), int(t) + lead, lead, cfg.persist_after)
    neigh = (tm[:Z, :Z] <= cfg.neighbour_travel) & ~np.eye(Z, dtype=bool)
    leaked = np.stack([own[:, neigh[z]].max(axis=1) if neigh[z].any() else np.zeros(T) for z in range(Z)], axis=1)
    s = np.maximum(own, cfg.spatial_leak * leaked)

    rain = np.maximum(0.2 + s + cfg.noise_sd * r["n_rain"], 0.0)
    water = np.zeros((T, Z))
    prev = np.full(Z, 0.2)
    for t in range(T):
        prev = np.maximum(0.7 * prev + 0.3 * rain[t] + 0.5 * cfg.noise_sd * r["n_water"][t], 0.0)
        water[t] = prev
    flood = (r["u_flood"] < 0.02 + 0.78 * s).astype(float)
    road = (r["u_road"] < 0.01 + 0.39 * s).astype(float)
    inc = _poisson_ppf(r["u_inc"], 0.2 + 1.5 * s)
    return (WarningSignals(rain, water, flood, road, inc),
            PrecursorTruth(s, tuple(real), tuple(false_starts)))


def generate_warnings(demand: DemandConfig, seed: int, cfg: WarningConfig,
                      travel: TravelMatrix | None = None) -> WarningSignals:
    return generate_with_truth(demand, seed, cfg, travel)[0]
