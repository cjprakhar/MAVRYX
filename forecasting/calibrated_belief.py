"""CalibratedQuantileBelief (IMPLEMENTED, Stage C): zone agents + pooled quantile forecaster.

Per step (``update``): every zone agent ingests the new arrivals (resolving earlier forecasts,
updating ACI and the reliability monitor); the pooled forecaster is retrained if due; fresh
quantile forecasts are issued and each agent turns them into its calibrated, reliability-blended
pmfs.  ``step_pmfs`` returns those pmfs (the DemandBeliefProvider interface); the zone agents also
produce the marginal-value bids directly (see ``agents/zone_agent.py``).

Configuration flags (``A1Config``): ``use_quantiles`` (else nominal Poisson base), ``use_aci``,
``use_reliability``, ``horizon`` and the tunable hyperparameters (gamma, train window, retrain
interval, quantile levels).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from agents.zone_agent import K_MAX, ZoneAgent
from environment.policy import StepObservation
from forecasting.poisson_fallback import PoissonEWMA
from forecasting.quantile_forecaster import QUANTILES, QuantileForecaster
from optimization.bidding import poisson_pmf


@dataclass(frozen=True)
class A1Config:
    use_quantiles: bool = True
    use_aci: bool = True
    use_reliability: bool = True
    horizon: int = 6
    gamma: float = 0.03
    alpha_target: float = 0.2
    train_window: int = 120
    retrain_every: int = 20
    min_train: int = 40
    quantiles: tuple = QUANTILES
    nominal_window: int = 20          # window of the nominal Poisson used when use_quantiles=False
    ewma_span: float = 12.0           # Poisson fallback
    monitor_window: int = 30
    seed: int = 0                     # RNG for randomized PIT (fixed -> reproducible)


class CalibratedQuantileBelief:
    name = "calibrated_quantile"

    def __init__(self, cfg: A1Config | None = None) -> None:
        self.cfg = cfg or A1Config()
        self.agents: list[ZoneAgent] = []
        self.reset(8)

    # ------------------------------------------------------------------------------ lifecycle
    def reset(self, n_zones: int) -> None:
        c = self.cfg
        self.n_zones = n_zones
        self.agents = [ZoneAgent(z, c.horizon, c.alpha_target, c.gamma, c.use_aci, c.use_reliability,
                                 c.monitor_window, c.quantiles) for z in range(n_zones)]
        self.forecaster = QuantileForecaster(c.horizon, c.train_window, c.retrain_every,
                                             c.min_train, c.quantiles)
        self.fallback = PoissonEWMA(n_zones, c.ewma_span)
        self.rng = np.random.default_rng(c.seed)
        self._last_step = -1
        self._pmf: np.ndarray | None = None
        self.n_refits = 0

    def update(self, obs: StepObservation) -> None:
        t = obs.step
        if t == self._last_step:
            return
        self._last_step = t
        c = self.cfg
        y = obs.arrivals_by_zone
        for z, ag in enumerate(self.agents):
            ag.observe(t, int(y[z]), self.rng)
        self.fallback.update(y)
        hist = obs.past_arrivals
        if c.use_quantiles and self.forecaster.maybe_retrain(hist, t):
            self.n_refits += 1
        qs = self.forecaster.predict(hist, t) if c.use_quantiles else None
        window = hist[-c.nominal_window:].mean(axis=0)
        pmfs = []
        for z, ag in enumerate(self.agents):
            nominal = poisson_pmf(max(float(window[z]), 0.02), K_MAX)
            fb = self.fallback.zone_pmf(z, K_MAX)
            pmfs.append(ag.forecast(t, None if qs is None else qs[z], nominal, fb, c.use_quantiles))
        self._pmf = np.stack(pmfs)                                  # [Z, H, K+1]

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        assert self._pmf is not None, "call update(obs) first"
        if n_steps <= self._pmf.shape[1]:
            return self._pmf[:, :n_steps]
        pad = np.repeat(self._pmf[:, -1:], n_steps - self._pmf.shape[1], axis=1)
        return np.concatenate([self._pmf, pad], axis=1)

    # ------------------------------------------------------------------------------- stats
    def episode_stats(self) -> dict:
        cc = [ag.coverage() for ag in self.agents]
        n = sum(x[2] for x in cc)
        if n == 0:
            return {"cov_calibrated": float("nan"), "cov_nominal": float("nan"), "cov_n": 0,
                    "mean_reliability": float("nan"), "n_refits": self.n_refits}
        cal = sum(x[0] * x[2] for x in cc if x[2]) / n
        nom = sum(x[1] * x[2] for x in cc if x[2]) / n
        return {"cov_calibrated": cal, "cov_nominal": nom, "cov_n": n,
                "mean_reliability": float(np.mean([ag.last_reliability for ag in self.agents])),
                "n_refits": self.n_refits}
