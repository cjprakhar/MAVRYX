"""Poisson fallback forecaster (IMPLEMENTED, Stage C).

Poisson forecast with an exponentially weighted moving-average rate per zone.  Used (a) at cold
start before the quantile model has data and (b) blended in whenever the reliability monitor says
the quantile model is not trustworthy.  Rate: ``lam_t = (1-a)*lam_{t-1} + a*x_t`` with
``a = 2/(span+1)``; the forecast is flat over the horizon.
"""
from __future__ import annotations

import numpy as np

from optimization.bidding import poisson_pmf


class PoissonEWMA:
    def __init__(self, n_zones: int, span: float = 12.0, min_rate: float = 0.02,
                 init_rate: float | np.ndarray = 0.3) -> None:
        self.alpha = 2.0 / (span + 1.0)
        self.min_rate = min_rate
        self.rate = np.full(n_zones, float(init_rate)) if np.isscalar(init_rate) \
            else np.asarray(init_rate, dtype=float).copy()
        self.n_obs = 0

    def update(self, arrivals: np.ndarray) -> None:
        x = np.asarray(arrivals, dtype=float)
        if self.n_obs == 0:
            self.rate = np.maximum(x, self.min_rate) * 0.5 + self.rate * 0.5
        else:
            self.rate = (1 - self.alpha) * self.rate + self.alpha * x
        self.n_obs += 1

    def rates(self) -> np.ndarray:
        return np.maximum(self.rate, self.min_rate)

    def zone_pmf(self, z: int, k_max: int) -> np.ndarray:
        return poisson_pmf(float(self.rates()[z]), k_max)
