"""Demand-belief interface shared by every planner-based comparator (A3).

A *belief provider* answers, for the current step ``t0``: for each zone ``z`` and each future
step ``h = 1..Hf`` (``h = 1`` is step ``t0 + 1``), a discrete distribution over the demand count.
The returned tensor is ``pmf[z, h-1, c]`` for ``c = 0..K`` (tail mass folded into bin K).

Providers
---------
* :class:`OracleBelief`   - point mass on the TRUE future counts. Perfect information. The trace
  is passed explicitly via ``bind(trace)``; nothing else in the code base can read the future.
* :class:`NominalBelief`  - Poisson with the rate = mean of the last ``window`` observed steps.
  No uncertainty adaptation (this is the "nominal forecast" comparator).
* ``CalibratedQuantileBelief`` lives in ``forecasting/calibrated_belief.py`` (Stage C).

Leak guard: ``StepObservation`` contains only past/present information.  Only the oracle path
(``Simulator.oracle_demand_trace`` -> harness -> ``OraclePolicy.bind_oracle`` -> ``OracleBelief.bind``)
carries future demand; there is a test for it (tests/test_leak_guard.py).
"""
from __future__ import annotations

from typing import Protocol

import numpy as np

from environment.demand_generator import DemandTrace
from environment.policy import StepObservation
from optimization.bidding import point_mass, poisson_pmf

K_MAX = 40          # max per-step count represented (tail folded into the last bin)


class DemandBeliefProvider(Protocol):
    name: str

    def reset(self, n_zones: int) -> None: ...

    def update(self, obs: StepObservation) -> None:
        """Ingest the observation of the current step (call exactly once per step)."""

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        """``[Z, n_steps, K+1]`` pmfs for steps ``t0+1 .. t0+n_steps``."""


class OracleBelief:
    """Point mass on the true future counts (clairvoyant benchmark ONLY)."""
    name = "oracle"

    def __init__(self) -> None:
        self._trace: DemandTrace | None = None

    def bind(self, trace: DemandTrace) -> None:
        self._trace = trace

    def reset(self, n_zones: int) -> None:
        pass

    def update(self, obs: StepObservation) -> None:
        pass

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        if self._trace is None:
            raise RuntimeError("OracleBelief needs bind(trace) before use.")
        counts = self._trace.counts
        Z = counts.shape[1]
        out = np.zeros((Z, n_steps, K_MAX + 1))
        for h in range(1, n_steps + 1):
            t = obs.step + h
            for z in range(Z):
                out[z, h - 1] = point_mass(int(counts[t, z]) if t < counts.shape[0] else 0, K_MAX)
        return out


class NominalBelief:
    """Poisson, rate = sliding-window mean of the last ``window`` observed steps (per zone).

    The rate is constant over the horizon (no trend, no uncertainty adaptation).  Cold start:
    with no observations the rate is ``prior_rate`` (default: tiny floor).  A floor ``min_rate``
    keeps pmfs well defined.
    """

    def __init__(self, window: int = 20, min_rate: float = 0.02, name: str = "nominal") -> None:
        if window < 1:
            raise ValueError("window must be >= 1")
        self.window = window
        self.min_rate = min_rate
        self.name = name

    def reset(self, n_zones: int) -> None:
        pass

    def update(self, obs: StepObservation) -> None:
        pass

    def rates(self, obs: StepObservation) -> np.ndarray:
        past = obs.past_arrivals
        if past.shape[0] == 0:
            return np.full(obs.n_zones, self.min_rate)
        return np.maximum(past[-self.window:].mean(axis=0), self.min_rate)

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        rates = self.rates(obs)
        base = np.stack([poisson_pmf(r, K_MAX) for r in rates])          # [Z, K+1]
        return np.repeat(base[:, None, :], n_steps, axis=1)


class CurrentRateOracleBelief:
    """DIAGNOSTIC ONLY (Day 3): knows the TRUE current rate (zero detection delay) but has no foresight.

    pmf for every future step = Poisson(true rate at the current step t).  Upper bound on what perfect,
    instantaneous change detection could deliver without anticipating the shock.  Uses the oracle trace
    (explicit ``bind``), so it is not a deployable policy.
    """
    name = "current_rate_oracle"

    def __init__(self) -> None:
        self._trace: DemandTrace | None = None

    def bind(self, trace: DemandTrace) -> None:
        self._trace = trace

    def reset(self, n_zones: int) -> None:
        pass

    def update(self, obs: StepObservation) -> None:
        pass

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        if self._trace is None:
            raise RuntimeError("needs bind(trace)")
        t = min(obs.step, self._trace.rates.shape[0] - 1)
        base = np.stack([poisson_pmf(max(float(r), 0.0), K_MAX) for r in self._trace.rates[t]])
        return np.repeat(base[:, None, :], n_steps, axis=1)
