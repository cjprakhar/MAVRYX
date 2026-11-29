"""Per-zone agent (IMPLEMENTED, Stage C): the "competing zone agents" of the abstract.

Each :class:`ZoneAgent` owns, for ONE zone:
  * its demand history,
  * its forecast state (the base pmfs it issued, kept until their outcomes are known),
  * its calibration state (one :class:`~forecasting.calibration.ACIState` per horizon),
  * its :class:`~forecasting.calibration.ReliabilityMonitor`, and
  * bid generation: ``bid(...)`` returns the zone's marginal-value matrix ``values[k, u]``
    (probability that the u-th extra unit still has a request to serve at plan time k).

The agents do not talk to each other directly; they send their bids to the central coordinator
(min-cost flow), which resolves the competition for the shared fleet.  Quantile forecasts come from
the single pooled :class:`~forecasting.quantile_forecaster.QuantileForecaster` (shared model, zone
specific features / calibration).
"""
from __future__ import annotations

import numpy as np

from forecasting.calibration import (ACIState, ReliabilityMonitor, pit_value, respread_pmf)
from optimization.bidding import marginal_values, poisson_pmf, quantiles_to_pmf

K_MAX = 40


class ZoneAgent:
    def __init__(self, zone: int, horizon: int, alpha_target: float = 0.2, gamma: float = 0.03,
                 use_aci: bool = True, use_reliability: bool = True,
                 monitor_window: int = 30, levels=(0.1, 0.25, 0.5, 0.75, 0.9)) -> None:
        self.zone = zone
        self.H = horizon
        self.alpha_target = alpha_target
        self.use_aci = use_aci
        self.use_reliability = use_reliability
        self.levels = levels
        self.aci = [ACIState(alpha_target, gamma) for _ in range(horizon)]
        self.monitor = ReliabilityMonitor(alpha_target, window=monitor_window)
        self.history: list[int] = []
        self._issued: dict[int, tuple[np.ndarray, np.ndarray] | None] = {}   # origin -> (base [H,K+1], alphas [H])
        # evaluation log: (step, h, covered_calibrated, covered_nominal) for every resolved forecast
        self.eval_log: list[tuple[int, int, bool, bool]] = []
        self.last_reliability = 0.0

    # ----------------------------------------------------------------------------- observe
    def observe(self, t: int, y: int, rng: np.random.Generator) -> None:
        """Ingest the zone's arrivals at step ``t`` and resolve forecasts whose target is ``t``."""
        self.history.append(int(y))
        for h in range(1, self.H + 1):
            rec = self._issued.get(t - h)
            if rec is None:
                continue
            base, alphas = rec
            u = pit_value(base[h - 1], y, rng)
            a_issue = float(alphas[h - 1])
            st = self.aci[h - 1]
            cov_cal = st.covered(u, max(a_issue, 0.0))      # coverage of the distribution actually used
            cov_nom = self.alpha_target / 2 <= u <= 1 - self.alpha_target / 2
            if self.use_aci:
                st.update(u, a_issue)
            self.eval_log.append((t, h, bool(cov_cal), bool(cov_nom)))
            if h == 1:
                width = self._central_width(base[0], max(a_issue, 0.0) if self.use_aci else self.alpha_target)
                self.monitor.record(cov_cal if self.use_aci else cov_nom, width)
        for o in [o for o in self._issued if o < t - self.H]:
            del self._issued[o]

    @staticmethod
    def _central_width(pmf: np.ndarray, alpha: float) -> float:
        F = np.cumsum(pmf)
        lo = int(np.searchsorted(F, alpha / 2, side="left"))
        hi = int(np.searchsorted(F, 1 - alpha / 2, side="left"))
        return float(max(hi - lo, 0))

    # ---------------------------------------------------------------------------- forecast
    def forecast(self, t: int, quantiles: np.ndarray | None, nominal_poisson: np.ndarray,
                 fallback_poisson: np.ndarray, use_quantiles: bool = True) -> np.ndarray:
        """Issue the zone's pmfs for steps ``t+1..t+H``; returns the pmf actually used ``[H, K+1]``.

        Three cases:
        * ``use_quantiles`` and ``quantiles is None`` (cold start): the Poisson EWMA fallback is
          used as is, nothing is tracked, reliability = 0.
        * ``use_quantiles`` and quantiles given: base = quantile pmf; ACI re-spreads it;
          if ``use_reliability`` the result is blended ``r*cal + (1-r)*fallback``.
        * ``not use_quantiles``: base = nominal sliding-window Poisson (``nominal_poisson``); ACI may
          still re-spread it; no blending (there is no quantile model to distrust).
        ``quantiles`` is ``[H, n_q]`` (non-crossing, >= 0) from the pooled forecaster.
        """
        if use_quantiles and quantiles is None:
            self.last_reliability = 0.0
            return np.repeat(fallback_poisson[None], self.H, axis=0)
        if use_quantiles:
            base = np.stack([quantiles_to_pmf(quantiles[h], self.levels, K_MAX) for h in range(self.H)])
        else:
            base = np.repeat(nominal_poisson[None], self.H, axis=0)
        alphas = np.array([a.alpha if self.use_aci else self.alpha_target for a in self.aci])
        self._issued[t] = (base, alphas)
        cal = np.stack([respread_pmf(base[h], max(float(alphas[h]), 0.0), self.alpha_target)
                        for h in range(self.H)])
        if use_quantiles and self.use_reliability:
            r = self.monitor.reliability
            self.last_reliability = r
            return r * cal + (1.0 - r) * fallback_poisson[None]
        self.last_reliability = 1.0
        return cal

    # ------------------------------------------------------------------------------- bids
    def bid(self, pmf: np.ndarray, pending_credit: np.ndarray, n_units: int) -> np.ndarray:
        """Calibrated marginal-value bid ``values[k, u]`` (``k = 0..H``) for this zone."""
        return marginal_values(pmf[None], self.H, n_units, pending_credit[None])[0]

    # ------------------------------------------------------------------------------ stats
    def coverage(self, last: int | None = None) -> tuple[float, float, int]:
        """(calibrated coverage, nominal-interval coverage, n) over resolved forecasts."""
        log = self.eval_log[-last:] if last else self.eval_log
        if not log:
            return float("nan"), float("nan"), 0
        a = np.array([[c, n] for _, _, c, n in log], dtype=float)
        return float(a[:, 0].mean()), float(a[:, 1].mean()), len(log)
