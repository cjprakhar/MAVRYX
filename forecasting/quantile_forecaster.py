"""Pooled short-horizon quantile forecaster (IMPLEMENTED, Stage C).

*** Deviation from the spec (environment): scikit-learn cannot be loaded on the development
machine (its native extension is blocked by a Windows Application Control policy), so instead of
``GradientBoostingRegressor(loss="quantile")`` this module implements a **linear quantile
regression in pure NumPy**, fitted by iteratively-reweighted least squares (IRLS) on the pinball
(check) loss with a small ridge term.  Everything else follows the spec. ***

Model
-----
* ONE pooled model across all zones and all horizons.  For each quantile level ``q`` in
  ``QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)`` a linear model predicts the count that arrives
  ``h`` steps ahead (``h = 1..H``) from features available at the forecast origin ``t``:

      [1, lag1, ma3, ma10, ma_long, trend, h, h*ma3, h*trend, scale_z]

  ``lag1`` = latest count, ``ma3``/``ma10`` = rolling means, ``ma_long`` = long rolling mean (zone
  level scale, 60 steps), ``trend = ma5 - ma(10..20 steps back)`` (rolling trend), ``h`` the horizon
  and ``scale_z`` = log1p of the zone's long-run mean (zone identity through its scale).
* Retrained on a sliding window of the last ``train_window`` origins every ``retrain_every`` steps.
* Targets are raw non-negative counts.  Predictions are clipped at 0 and **sorted across quantile
  levels** (non-crossing).

Continuous quantiles -> counts: the forecaster returns *continuous* quantiles.  They are converted
to a discrete pmf by ``optimization.bidding.quantiles_to_pmf`` (monotone CDF interpolation through the
quantile levels, then ``P(X = c) = F(c + 0.5) - F(c - 0.5)``); see that function.

Cold start: until ``min_train`` origins are available ``predict`` returns ``None`` and the caller
uses the Poisson fallback.
"""
from __future__ import annotations

import numpy as np

QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)
N_FEATURES = 10


def make_features(history: np.ndarray, t: int, h: int) -> np.ndarray:
    """Feature matrix ``[Z, N_FEATURES]`` for forecast origin ``t`` (uses ``history[: t + 1]``)."""
    x = history[: t + 1].astype(float)
    Z = x.shape[1]
    lag1 = x[-1]
    ma3 = x[-3:].mean(axis=0)
    ma5 = x[-5:].mean(axis=0)
    ma10 = x[-10:].mean(axis=0)
    ma_long = x[-60:].mean(axis=0)
    older = x[-20:-10].mean(axis=0) if len(x) > 10 else ma_long
    trend = ma5 - older
    scale = np.log1p(ma_long)
    return np.column_stack([np.ones(Z), lag1, ma3, ma10, ma_long, trend,
                            np.full(Z, h), h * ma3, h * trend, scale])


def fit_quantile_irls(X: np.ndarray, y: np.ndarray, q: float, n_iter: int = 30,
                      ridge: float = 1e-3, eps: float = 1e-2) -> np.ndarray:
    """Linear quantile regression (pinball loss) by IRLS; returns the coefficient vector."""
    n, d = X.shape
    R = ridge * np.eye(d); R[0, 0] = 0.0
    beta = np.linalg.solve(X.T @ X + R + 1e-9 * np.eye(d), X.T @ y)       # OLS start
    for _ in range(n_iter):
        r = y - X @ beta
        w = np.where(r >= 0, q, 1.0 - q) / np.maximum(np.abs(r), eps)
        Xw = X * w[:, None]
        new = np.linalg.solve(X.T @ Xw + R + 1e-9 * np.eye(d), Xw.T @ y)
        if np.max(np.abs(new - beta)) < 1e-6:
            beta = new
            break
        beta = new
    return beta


class QuantileForecaster:
    """Pooled sliding-window quantile forecaster (see module docstring)."""

    def __init__(self, horizon: int = 6, train_window: int = 120, retrain_every: int = 20,
                 min_train: int = 40, quantiles=QUANTILES) -> None:
        self.H = horizon
        self.train_window = train_window
        self.retrain_every = retrain_every
        self.min_train = min_train
        self.quantiles = tuple(quantiles)
        self.reset()

    def reset(self) -> None:
        self.coefs: np.ndarray | None = None        # [n_q, N_FEATURES]
        self.last_fit_step = -10 ** 9
        self.n_fits = 0

    # ---------------------------------------------------------------------------- training
    def _training_set(self, history: np.ndarray, t: int):
        lo = max(15, t - self.train_window - self.H)
        Xs, ys = [], []
        for origin in range(lo, t - 1):
            for h in range(1, self.H + 1):
                tgt = origin + h
                if tgt > t:
                    break
                Xs.append(make_features(history, origin, h))
                ys.append(history[tgt].astype(float))
        if not Xs:
            return None, None
        return np.concatenate(Xs), np.concatenate(ys)

    def maybe_retrain(self, history: np.ndarray, t: int) -> bool:
        """Retrain if due. ``history[: t+1]`` is the observed past. Returns True if refit."""
        if t + 1 < self.min_train:
            return False
        if self.coefs is not None and t - self.last_fit_step < self.retrain_every:
            return False
        X, y = self._training_set(history, t)
        if X is None or len(y) < 50:
            return False
        self.coefs = np.stack([fit_quantile_irls(X, y, q) for q in self.quantiles])
        self.last_fit_step = t
        self.n_fits += 1
        return True

    # ---------------------------------------------------------------------------- inference
    @property
    def ready(self) -> bool:
        return self.coefs is not None

    def predict(self, history: np.ndarray, t: int) -> np.ndarray | None:
        """Quantile forecasts ``[Z, H, n_q]`` for steps ``t+1..t+H``; ``None`` before cold start ends.

        Non-negative and sorted along the quantile axis (non-crossing).
        """
        if self.coefs is None:
            return None
        Z = history.shape[1]
        out = np.zeros((Z, self.H, len(self.quantiles)))
        for h in range(1, self.H + 1):
            F = make_features(history, t, h)
            out[:, h - 1, :] = F @ self.coefs.T
        out = np.maximum(out, 0.0)
        return np.sort(out, axis=2)
