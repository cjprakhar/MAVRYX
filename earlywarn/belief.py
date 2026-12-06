"""WarningMixtureBelief: wraps any demand belief and mixes in a warning-informed shock component.

For zone z and plan step k (k = 1..H)::

    pmf[z, k] = (1 - pi[z, k]) * base[z, k] + pi[z, k] * shocked[z]

* ``base``     the wrapped belief (A1's calibrated pmfs, or the nominal Poisson), unchanged.
* ``shocked``  broad amplitude prior: equal-weight mixture of Poisson(historical_base_rate[z] * m') with
               m' = 1 + (m - 1) * amp_scale for m in AMPLITUDE_PRIOR.  The prior is NOT the magnitude of
               any evaluation scenario.
* ``pi``       min(1, strength * P(onset <= t+k)) if p_t(z) = P(onset within H) >= threshold, else 0.
               Estimates from up to ``persist`` earlier steps are carried forward (shifted in time, so
               "onset in 5 steps" issued 3 steps ago reads as "in 2 steps") and the maximum is used; this
               keeps an alert alive for a short while after the predicted onset.

While any zone is alerted the coordinator's move penalty becomes ``alert_move_cost``; otherwise the
wrapped policy's own penalty is used.  With no warning observation, or when no zone passes the threshold,
the wrapper changes nothing, so the policy behaves exactly like the policy it wraps.

Leak guard: the only warning input is :class:`~earlywarn.signals.WarningObservation` (past values).
"""
from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass

import numpy as np

from earlywarn.estimator import H, ShockProbabilityEstimator
from earlywarn.signals import WarningObservation
from environment.demand_generator import DEFAULT_BASE_RATES
from environment.policy import StepObservation
from optimization.bidding import poisson_pmf

AMPLITUDE_PRIOR = (2.0, 4.0, 6.0, 10.0, 14.0)


@dataclass(frozen=True)
class MixtureParams:
    strength: float = 1.0
    threshold: float = 0.1
    amp_scale: float = 1.0
    alert_move_cost: float = 0.25
    persist: int = 5

    def to_dict(self) -> dict:
        return asdict(self)


class AlertTracker:
    """Turns warning observations into persisted cumulative onset probabilities ``[Z, H]``."""

    def __init__(self, estimator: ShockProbabilityEstimator, persist: int) -> None:
        self.estimator = estimator
        self.persist = int(persist)
        self.reset()

    def reset(self) -> None:
        self._obs: WarningObservation | None = None
        self._history: deque = deque(maxlen=self.persist + 1)       # (step, cum [Z, H])
        self.raw: np.ndarray | None = None
        self.cum: np.ndarray | None = None

    def observe(self, wobs: WarningObservation) -> None:
        self._obs = wobs

    def update(self, step: int, n_zones: int) -> np.ndarray:
        """Cumulative onset probabilities used at ``step`` (zeros if no warning observation arrived)."""
        if self._obs is None:
            self.raw = self.cum = np.zeros((n_zones, H))
            return self.cum
        if self._obs.step != step:
            raise ValueError(f"warning observation is for step {self._obs.step}, planner is at step {step}")
        if self._history and self._history[-1][0] == step:
            return self.cum
        self.raw = self.estimator.predict(self._obs)
        self._history.append((step, self.raw))
        cum = self.raw
        for s, old in self._history:
            age = step - s
            if age:
                idx = np.minimum(np.arange(H) + age, H - 1)
                cum = np.maximum(cum, old[:, idx])
        self.cum = cum
        return cum


class WarningMixtureBelief:
    def __init__(self, base, estimator: ShockProbabilityEstimator, params: MixtureParams,
                 base_move_cost: float, base_rates=DEFAULT_BASE_RATES, k_max: int = 40) -> None:
        if base_move_cost <= 0:
            raise ValueError("base_move_cost must be > 0")
        self.base = base
        self.params = params
        self.base_move_cost = float(base_move_cost)
        self.tracker = AlertTracker(estimator, params.persist)
        self.name = f"{getattr(base, 'name', 'belief')}+warn"
        mults = [1.0 + (m - 1.0) * params.amp_scale for m in AMPLITUDE_PRIOR]
        self.shocked = np.stack([np.mean([poisson_pmf(r * m, k_max) for m in mults], axis=0)
                                 for r in base_rates])                 # [Z, K+1]
        self._reset_state()

    def _reset_state(self) -> None:
        self.tracker.reset()
        self.pi: np.ndarray | None = None
        self.n_alert_steps = 0
        self.n_alert_zone_steps = 0
        self._alert_now = False

    @property
    def agents(self):                      # A1's zone agents (for bid generation)
        return self.base.agents

    def reset(self, n_zones: int) -> None:
        self.base.reset(n_zones)
        self._reset_state()

    def observe_warning(self, wobs: WarningObservation) -> None:
        self.tracker.observe(wobs)

    def update(self, obs: StepObservation) -> None:
        self.base.update(obs)
        cum = self.tracker.update(obs.step, obs.n_zones)
        on = cum[:, -1] >= self.params.threshold
        self.pi = np.where(on[:, None], np.minimum(self.params.strength * cum, 1.0), 0.0)
        self._alert_now = bool((self.pi > 0).any())
        self.n_alert_steps += self._alert_now
        self.n_alert_zone_steps += int((self.pi > 0).any(axis=1).sum())

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        pm = np.asarray(self.base.step_pmfs(obs, n_steps))
        if self.pi is None or not (self.pi > 0).any():
            return pm
        pi = self.pi[:, np.minimum(np.arange(n_steps), self.pi.shape[1] - 1)]
        return (1.0 - pi[..., None]) * pm + pi[..., None] * self.shocked[:, None, : pm.shape[2]]

    def move_cost_factor(self, t: int) -> float:
        return self.params.alert_move_cost / self.base_move_cost if self._alert_now else 1.0

    def episode_stats(self) -> dict:
        out = dict(self.base.episode_stats()) if hasattr(self.base, "episode_stats") else {}
        out["alert_steps"] = self.n_alert_steps
        out["alert_zone_steps"] = self.n_alert_zone_steps
        return out
