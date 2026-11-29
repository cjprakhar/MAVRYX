"""Fast change detection (Day 3, Stage 3): per-zone Poisson CUSUM + a belief wrapper.

NEW in Day 3.  Motivation: after an abrupt demand shock a model trained on past demand lags (A1's mean
forecast for a x6 spike zone was 1.3 vs a true 3.0 four steps after onset), and the Oracle's advantage over
every reactive policy sat in those first ~20 steps.

Detector (``PoissonCUSUM``)
---------------------------
Two one-sided CUSUMs per zone on the raw counts, the log-likelihood-ratio form for Poisson rate shifts
from ``lam0`` to ``lam0 * r``::

    S+_t = max(0, S+_{t-1} + x_t * ln r_up   - lam0 * (r_up   - 1))      alarm when S+ > h   (surge)
    S-_t = max(0, S-_{t-1} + x_t * ln r_down - lam0 * (r_down - 1))      alarm when S- > h   (collapse)

``lam0`` is a slow EWMA baseline (span ``baseline_span``) of the zone's counts, floored at ``min_rate`` and
frozen while a CUSUM is above 0 (a suspected change must not be absorbed into the baseline).  No alarm
before ``warmup`` steps.  The change onset is estimated as ``t - run_length`` (steps since the CUSUM last
left 0).  After an alarm both CUSUMs reset and the baseline is re-seeded from the post-onset mean.

What happens on detection (``ChangeDetectionBelief``)
-----------------------------------------------------
For ``hold`` steps after an alarm in zone z the zone's belief is REPLACED by a fast-adapting Poisson whose rate is
the mean of the counts since the estimated onset (sliding over the last ``fast_window`` steps once that many
exist).  While any zone is in hold the coordinator's move penalty is multiplied by ``move_cost_factor``
(default 1 = unchanged) so the planner can reposition faster.  Every detection is logged
``(zone, step, direction)`` so delay and false alarms can be measured against the known shock windows.
The wrapper only reads past observations (leak guard unchanged) and only changes the *belief*; orders still
go through the same coordinator (AVAILABLE vehicles only, no recall).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from environment.policy import StepObservation
from optimization.bidding import poisson_pmf

K_MAX = 40


@dataclass(frozen=True)
class CDConfig:
    h: float = 8.0                 # CUSUM threshold
    ratio_up: float = 3.0          # surge to detect: lam1 = ratio_up * lam0
    ratio_down: float = 0.4        # collapse to detect
    baseline_span: float = 40.0
    min_rate: float = 0.3          # floor of the reference rate lam0
    warmup: int = 20
    hold: int = 20                 # steps the fast belief is used after an alarm
    fast_window: int = 5
    move_cost_factor: float = 1.0  # multiplies the coordinator move penalty while any zone is in hold
    detect_down: bool = False      # collapse detection is too slow/noisy at these sparse rates (see README)


class PoissonCUSUM:
    def __init__(self, n_zones: int, cfg: CDConfig) -> None:
        self.cfg = cfg
        self.reset(n_zones)

    def reset(self, n_zones: int | None = None) -> None:
        if n_zones is not None:
            self.n = n_zones
        self.base = np.zeros(self.n)
        self.sp = np.zeros(self.n)
        self.sm = np.zeros(self.n)
        self.run_up = np.zeros(self.n, dtype=int)
        self.run_dn = np.zeros(self.n, dtype=int)
        self.t_seen = 0

    def update(self, x: np.ndarray, t: int) -> list[tuple[int, str, int]]:
        """Ingest counts ``x`` at step ``t``; return alarms as ``(zone, 'up'|'down', onset_estimate)``."""
        c = self.cfg
        x = np.asarray(x, dtype=float)
        alarms: list[tuple[int, str, int]] = []
        a = 2.0 / (c.baseline_span + 1.0)
        for z in range(self.n):
            if self.t_seen == 0:
                self.base[z] = x[z]
            lam0 = max(self.base[z], c.min_rate)
            if self.t_seen >= c.warmup:
                self.sp[z] = max(0.0, self.sp[z] + x[z] * np.log(c.ratio_up) - lam0 * (c.ratio_up - 1.0))
                self.run_up[z] = self.run_up[z] + 1 if self.sp[z] > 0 else 0
                if c.detect_down:
                    self.sm[z] = max(0.0, self.sm[z] + x[z] * np.log(c.ratio_down) - lam0 * (c.ratio_down - 1.0))
                    self.run_dn[z] = self.run_dn[z] + 1 if self.sm[z] > 0 else 0
                if self.sp[z] > c.h:
                    alarms.append((z, "up", t - int(self.run_up[z]) + 1))
                elif c.detect_down and self.sm[z] > c.h:
                    alarms.append((z, "down", t - int(self.run_dn[z]) + 1))
            if self.sp[z] == 0.0 and self.sm[z] == 0.0:
                self.base[z] = (1 - a) * self.base[z] + a * x[z] if self.t_seen > 0 else x[z]
        for z, _, _ in alarms:
            self.sp[z] = self.sm[z] = 0.0
            self.run_up[z] = self.run_dn[z] = 0
        self.t_seen += 1
        return alarms

    def reseed(self, z: int, rate: float) -> None:
        self.base[z] = rate


class ChangeDetectionBelief:
    """Wraps any belief provider; fast Poisson override for zones on hold after a CUSUM alarm."""

    def __init__(self, base, cfg: CDConfig | None = None, name: str | None = None) -> None:
        self.base = base
        self.cfg = cfg or CDConfig()
        self.name = name or f"{getattr(base, 'name', 'belief')}+cd"
        self.reset(8)

    @property
    def agents(self):                      # A1's zone agents (for bid generation)
        return self.base.agents

    def reset(self, n_zones: int) -> None:
        self.base.reset(n_zones)
        self.n_zones = n_zones
        self.det = PoissonCUSUM(n_zones, self.cfg)
        self.hold_until = np.full(n_zones, -1)
        self.onset = np.zeros(n_zones, dtype=int)
        self.log: list[tuple[int, int, str]] = []        # (step, zone, direction)

    def update(self, obs: StepObservation) -> None:
        self.base.update(obs)
        t = obs.step
        for z, d, onset in self.det.update(obs.arrivals_by_zone, t):
            self.hold_until[z] = t + self.cfg.hold
            self.onset[z] = max(onset, 0)
            self.log.append((t, z, d))
            post = obs.past_arrivals[self.onset[z]: t + 1, z]
            self.det.reseed(z, float(post.mean()) if len(post) else 0.0)

    def in_hold(self, t: int) -> np.ndarray:
        return self.hold_until >= t

    def step_pmfs(self, obs: StepObservation, n_steps: int) -> np.ndarray:
        pm = np.array(self.base.step_pmfs(obs, n_steps), copy=True)
        t = obs.step
        for z in np.nonzero(self.in_hold(t))[0]:
            lo = max(int(self.onset[z]), t - self.cfg.fast_window + 1)
            rate = max(float(obs.past_arrivals[lo: t + 1, z].mean()), 0.05)
            pm[z, :, :] = poisson_pmf(rate, pm.shape[2] - 1)[None, :]
        return pm

    def move_cost_factor(self, t: int) -> float:
        return self.cfg.move_cost_factor if bool(self.in_hold(t).any()) else 1.0

    def episode_stats(self) -> dict:
        out = dict(self.base.episode_stats()) if hasattr(self.base, "episode_stats") else {}
        out["cd_n_detections"] = len(self.log)
        out["cd_log"] = ";".join(f"{t}:{z}:{d}" for t, z, d in self.log)
        return out
