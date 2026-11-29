"""Adaptive Conformal Inference (ACI) + reliability monitor (IMPLEMENTED, Stage C).

Granularity
-----------
One ACI state per **(zone, horizon)** pair (8 x H states).  Horizon-specific because forecast errors
grow with ``h``; zone-specific because a shock hits zones differently.  The outcome for horizon ``h``
becomes known ``h`` steps after the forecast was issued, so each state is updated with that delay.

Update rule (Gibbs & Candes 2021)
---------------------------------
    alpha_{t+1} = clip( alpha_t + gamma * (alpha_target - err_t), alpha_min, alpha_max )
    err_t       = 1 if the outcome fell OUTSIDE the central (1 - alpha_t) interval of the BASE forecast.
``gamma`` is a constructor argument (default 0.03; tuned only on TUNING / seeds 1000-1029).
``alpha_target`` = 0.2 (nominal 80 % central interval = quantile levels 0.1..0.9).

Discrete counts: randomized PIT
-------------------------------
For integer counts a fixed-endpoint interval over-covers systematically (e.g. [0,1] covers 96 % of
Poisson(0.3)), which would make ACI chase an unreachable target.  We therefore score coverage with the
randomized probability integral transform ``u = F(y-1) + V * p(y)``, ``V ~ U(0,1)``: for a calibrated
forecast ``u`` is exactly uniform, and "inside the central (1-alpha) interval" means
``alpha/2 <= u <= 1 - alpha/2``.  ``V`` comes from a generator seeded at episode reset
(reproducible).

How the adjusted level modifies the forecast
--------------------------------------------
The ACI state ``alpha_t`` is unbounded below (floor -1) as in the original ACI, so a badly stale model
accumulates "debt" and keeps intervals maximal until errors average to ``alpha_target``.  The forecast
itself uses ``alpha_eff = max(alpha_t, 0)`` (``s <= 1.25``: the widest re-spread the discrete pmf can
express) and the REPORTED coverage is that of ``alpha_eff``, i.e. of the distribution actually used.
Let ``s = (1 - alpha_t) / (1 - alpha_target)``.  The calibrated quantile function is
``Q_cal(p) = Q_base(clip(0.5 + (p - 0.5) * s, 0, 1))``: the central ``1-alpha_target`` interval of the
calibrated forecast equals the central ``1-alpha_t`` interval of the base forecast.  ``alpha_t <
alpha_target`` (the base under-covers) gives ``s > 1`` and widens the distribution; ``alpha_t >
alpha_target`` narrows it.  :func:`respread_pmf` implements this exactly on a discrete pmf.

Reliability monitor
-------------------
Per zone it keeps the last ``window`` (30) one-step-ahead outcomes of the calibrated forecast
(inside / outside its nominal interval, via the PIT above) and the interval width.  It exposes

    reliability r_z = clip(1 - |coverage - (1 - alpha_target)| / tol, 0, 1)       (tol = 0.30)

with ``r_z = 0`` until ``min_obs`` (10) outcomes exist (cold start).  Also tracked and reported:
calibration error ``|coverage - target|`` and mean interval width.

Policy behaviour when reliability is low (``use_reliability=True``): the zone's demand pmf is the
mixture ``r_z * pmf_calibrated + (1 - r_z) * pmf_poisson_fallback`` - i.e. it blends smoothly toward
the Poisson fallback (and fully uses it at cold start).  Intervals are NOT widened further by the
monitor (ACI is the only widening mechanism).
"""
from __future__ import annotations

from collections import deque

import numpy as np

ALPHA_MIN, ALPHA_MAX = -1.0, 0.99   # alpha <= 0 -> interval is the whole support; negative = ACI 'debt'


def pit_value(pmf: np.ndarray, y: int, rng: np.random.Generator) -> float:
    """Randomized PIT ``u = F(y-1) + V * p(y)`` of integer ``y`` under ``pmf``."""
    y = int(min(max(y, 0), len(pmf) - 1))
    below = float(pmf[:y].sum())
    return below + float(rng.random()) * float(pmf[y])


def respread_pmf(pmf: np.ndarray, alpha_t: float, alpha_target: float) -> np.ndarray:
    """Calibrated pmf: ``Q_cal(p) = Q(clip(0.5 + (p-0.5) s))`` with ``s = (1-alpha_t)/(1-alpha_target)``."""
    s = (1.0 - alpha_t) / (1.0 - alpha_target)
    if abs(s - 1.0) < 1e-12:
        return pmf
    F = np.cumsum(pmf)
    F[-1] = 1.0
    Fc = np.clip(0.5 + (F - 0.5) / s, 0.0, 1.0)
    below_support = F <= 1e-12
    Fc[below_support] = 0.0
    top = int(np.argmax(F >= 1.0 - 1e-12))
    Fc[top:] = 1.0
    out = np.diff(np.concatenate([[0.0], Fc]))
    out = np.maximum(out, 0.0)
    return out / out.sum()


class ACIState:
    """Adaptive conformal level for one (zone, horizon)."""

    def __init__(self, alpha_target: float = 0.2, gamma: float = 0.03) -> None:
        self.alpha_target = alpha_target
        self.gamma = gamma
        self.alpha = alpha_target
        self.n = 0
        self.n_err = 0

    def covered(self, u: float, alpha: float | None = None) -> bool:
        a = self.alpha if alpha is None else alpha
        return a / 2.0 <= u <= 1.0 - a / 2.0

    def update(self, u: float, alpha_used: float | None = None) -> bool:
        """Score outcome ``u`` against ``alpha_used`` (the level the forecast was ISSUED with; the
        current alpha if omitted), then update the current alpha. Returns covered?"""
        cov = self.covered(u, alpha_used)
        err = 0.0 if cov else 1.0
        self.alpha = float(np.clip(self.alpha + self.gamma * (self.alpha_target - err),
                                   ALPHA_MIN, ALPHA_MAX))
        self.n += 1
        self.n_err += int(err)
        return cov


class ReliabilityMonitor:
    """Rolling coverage / calibration error / interval width for one zone."""

    def __init__(self, alpha_target: float = 0.2, window: int = 30, min_obs: int = 10,
                 tol: float = 0.30) -> None:
        self.alpha_target = alpha_target
        self.min_obs = min_obs
        self.tol = tol
        self.cov: deque[float] = deque(maxlen=window)
        self.width: deque[float] = deque(maxlen=window)

    def record(self, covered: bool, width: float) -> None:
        self.cov.append(1.0 if covered else 0.0)
        self.width.append(float(width))

    @property
    def n(self) -> int:
        return len(self.cov)

    @property
    def coverage(self) -> float:
        return float(np.mean(self.cov)) if self.cov else float("nan")

    @property
    def calibration_error(self) -> float:
        return abs(self.coverage - (1 - self.alpha_target)) if self.cov else float("nan")

    @property
    def mean_width(self) -> float:
        return float(np.mean(self.width)) if self.width else float("nan")

    @property
    def reliability(self) -> float:
        if self.n < self.min_obs:
            return 0.0
        return float(np.clip(1.0 - self.calibration_error / self.tol, 0.0, 1.0))
