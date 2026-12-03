"""Shock-probability estimator: per-zone logistic regression on causal signal features (NumPy only).

For each zone and step the estimator returns ``cum[z, k-1] = P(a SPIKE begins in (t, t+k])`` for
``k = 1..H``; ``p_t(z) = cum[z, H-1]`` and the time-to-onset distribution is the difference of ``cum``.
One logistic model per k, made monotone in k by a running maximum.  The model is shared by all zones.

Fitting uses ONLY :func:`training_schedule` episodes (random zones, onset times and durations) with the
training seeds; never an evaluation seed, never a held-out scenario's shock list.  One model is fitted per
warning setting (preset, lead time): this ASSUMES the operator knows the quality and typical lead of the
warning system from its own history, and that shocks occur at roughly the training frequency (1-3 per
200 steps).  Neither assumption is validated against real data.
"""
from __future__ import annotations

import numpy as np

from earlywarn.config import WarningConfig
from earlywarn.signals import generate_warnings
from environment.demand_generator import DemandConfig, Shock, ShockType

H = 6
TRAIN_SEEDS = tuple(range(2000, 2100))
SCHEDULE_STREAM = 0x53434844          # "SCHD"
FEATURE_NAMES = ("bias", "rain", "rain_mean3", "water", "flood_sum3", "road_sum3", "incidents_sum3",
                 "elevated_age", "elevated")
ELEVATED_RAIN = 0.6                   # 3-step mean rain above this counts as "elevated"
AGE_CAP = 15


def training_schedule(seed: int, horizon: int = 200, n_zones: int = 8) -> DemandConfig:
    """1-3 SPIKE shocks with random zone, onset (20..179) and duration (20..60).  Multipliers (3..12) do
    not influence the signals."""
    rng = np.random.default_rng(np.random.SeedSequence([int(seed), SCHEDULE_STREAM]))
    shocks = tuple(Shock("SPIKE", zones=(int(rng.integers(n_zones)),), start=int(rng.integers(20, 180)),
                         duration=int(rng.integers(20, 61)), multiplier=float(rng.uniform(3, 12)))
                   for _ in range(int(rng.integers(1, 4))))
    return DemandConfig(horizon=horizon, shocks=shocks)


def _rolling_sum(x: np.ndarray, w: int) -> np.ndarray:
    c = np.cumsum(x, axis=0)
    out = c.copy()
    out[w:] = c[w:] - c[:-w]
    return out


def features(sig) -> np.ndarray:
    """``[n, Z, F]`` causal features (row t uses rows <= t only).  ``sig``: signals or an observation."""
    rain = np.asarray(sig.rain, dtype=float)
    n, Z = rain.shape
    count = np.minimum(np.arange(1, n + 1), 3)[:, None]
    rain3 = _rolling_sum(rain, 3) / count
    high = rain3 > ELEVATED_RAIN
    age = np.zeros((n, Z))
    run = np.zeros(Z)
    for t in range(n):
        run = np.where(high[t], np.minimum(run + 1, AGE_CAP), 0)
        age[t] = run
    cols = (np.ones((n, Z)), rain, rain3, np.asarray(sig.water), _rolling_sum(np.asarray(sig.flood_flag), 3),
            _rolling_sum(np.asarray(sig.road_flag), 3), _rolling_sum(np.asarray(sig.incidents), 3) / 3.0,
            age / AGE_CAP, high.astype(float))
    return np.stack(cols, axis=2)


def onset_labels(demand: DemandConfig, horizon_k: int = H) -> np.ndarray:
    """``[T, Z, K]``: 1 if a SPIKE in zone z starts in (t, t+k].  Simulator-side truth."""
    T, Z = demand.horizon, demand.n_zones
    out = np.zeros((T, Z, horizon_k))
    for s in demand.shocks:
        if s.kind is not ShockType.SPIKE:
            continue
        for t in range(max(s.start - horizon_k, 0), min(s.start, T)):
            for z in s.zones:
                out[t, z, s.start - t - 1:] = 1.0
    return out


def dataset(cfg: WarningConfig, seeds, schedule=training_schedule) -> tuple[np.ndarray, np.ndarray]:
    X, Y = [], []
    for seed in seeds:
        demand = schedule(seed)
        X.append(features(generate_warnings(demand, seed, cfg)).reshape(-1, len(FEATURE_NAMES)))
        Y.append(onset_labels(demand).reshape(-1, H))
    return np.concatenate(X), np.concatenate(Y)


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -35, 35)))


def fit_logistic(X: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 60) -> np.ndarray:
    """Newton / IRLS with ridge ``l2`` on all weights but the bias (first column)."""
    n, F = X.shape
    w = np.zeros(F)
    base = min(max(y.mean(), 1e-6), 1 - 1e-6)
    w[0] = np.log(base / (1 - base))
    R = l2 * np.eye(F)
    R[0, 0] = 0.0

    def loss(v):
        z = X @ v
        return np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * v @ R @ v

    cur = loss(w)
    for _ in range(iters):
        p = _sigmoid(X @ w)
        g = X.T @ (p - y) + R @ w
        hess = (X * (p * (1 - p))[:, None]).T @ X + R + 1e-8 * np.eye(F)
        step = np.linalg.solve(hess, g)
        scale = 1.0
        while scale > 1e-4:                               # damped Newton
            new = loss(w - scale * step)
            if new <= cur:
                break
            scale /= 2
        else:
            break
        w = w - scale * step
        if cur - new < 1e-8:
            break
        cur = new
    return w


class ShockProbabilityEstimator:
    def __init__(self, coef: np.ndarray) -> None:
        coef = np.asarray(coef, dtype=float)
        if coef.shape != (H, len(FEATURE_NAMES)):
            raise ValueError(f"coef must be {(H, len(FEATURE_NAMES))}, got {coef.shape}")
        self.coef = coef

    @classmethod
    def fit(cls, X: np.ndarray, Y: np.ndarray) -> "ShockProbabilityEstimator":
        return cls(np.stack([fit_logistic(X, Y[:, k]) for k in range(H)]))

    def predict_features(self, X: np.ndarray) -> np.ndarray:
        """``X[..., F]`` -> cumulative onset probabilities ``[..., H]`` (non-decreasing in k)."""
        return np.maximum.accumulate(_sigmoid(X @ self.coef.T), axis=-1)

    def predict(self, obs) -> np.ndarray:
        """``[Z, H]`` for the current step of a :class:`WarningObservation`."""
        return self.predict_features(features(obs)[-1])

    @staticmethod
    def time_to_onset(cum: np.ndarray) -> np.ndarray:
        """P(onset exactly k steps ahead), k = 1..H."""
        return np.diff(cum, axis=-1, prepend=0.0)


def setting_key(preset: str, lead: int) -> str:
    return f"{preset}/L{lead}"


def reliability_table(p: np.ndarray, y: np.ndarray,
                      edges=(0.0, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5, 0.7, 1.0001)) -> list[dict]:
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi)
        rows.append({"bin_lo": lo, "bin_hi": min(hi, 1.0), "n": int(m.sum()),
                     "mean_predicted": float(p[m].mean()) if m.any() else float("nan"),
                     "observed": float(y[m].mean()) if m.any() else float("nan")})
    return rows
