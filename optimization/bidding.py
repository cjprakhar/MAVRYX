"""Marginal-value bids: discrete demand beliefs -> value of the u-th unit.

IMPLEMENTED (Stage B/C).  Shared by every comparator (Nominal planner, A1, Oracle), so any
difference between them comes from the *belief*, not from the bidding rule.

Inputs are **per-step pmfs** ``pmf[z, h, c] = P(demand in zone z at step t0+h+1 equals c)`` for
``h = 0 .. Hf-1``, truncated at ``K = pmf.shape[2]-1`` with the tail mass folded into the last bin.

Marginal value of the u-th unit (u = 0,1,2,..) at plan time k (step t0+k) in zone z:

    value(z, k, u) = P(D_{z,k} + pending_{z,k} > u) = 1 - CDF(u)

i.e. the probability that the (u+1)-th simultaneously available unit in the zone still has a request
to serve.  Non-increasing in u by construction (a survival function), and asserted.

Service-duration approximation
------------------------------
Per-step demand is NOT convolved into windows.  Instead the coordinator models service time
structurally: a unit that takes the u-th *service arc* at ``(z, k)`` is busy for ``service_duration``
steps and re-appears at ``(z, k + S)`` (it can serve again later).  Each arrival is therefore credited
to exactly one step, so there is no double counting across overlapping windows.  (A first version
credited a unit once for the demand of a whole S-step window with a single exit arc; with overlapping
windows this counted each request up to S times and made even the clairvoyant benchmark worse than
A0 on the tuning scenario - see README "Stage A findings".)  Approximations that remain: a request is
only credited to the step it arrives (a unit arriving up to ``max_wait`` steps later could also serve
it) and the pending backlog is credited once, at the latest step by which a unit can still serve it.
"""
from __future__ import annotations

import numpy as np

# --------------------------------------------------------------------------- pmf building blocks


def poisson_pmf(rate: float, k_max: int) -> np.ndarray:
    """Poisson pmf on 0..k_max (tail mass folded into the last bin). Pure-Python, no SciPy."""
    from math import exp
    lam = max(float(rate), 0.0)
    out = np.zeros(k_max + 1)
    if lam == 0.0:
        out[0] = 1.0
        return out
    # recursion in log space start: p0 = e^-lam can underflow for lam > ~700; rates here are < 50
    p = exp(-lam)
    out[0] = p
    for c in range(1, k_max + 1):
        p *= lam / c
        out[c] = p
    out[k_max] += max(0.0, 1.0 - out.sum())
    return out


def point_mass(count: int, k_max: int) -> np.ndarray:
    out = np.zeros(k_max + 1)
    out[min(max(int(count), 0), k_max)] = 1.0
    return out


def survival(pmf: np.ndarray, n: int) -> np.ndarray:
    """``s[u] = P(X > u)`` for u = 0..n-1 (zero padded beyond the support)."""
    cdf = np.cumsum(pmf)
    s = np.zeros(n)
    m = min(n, len(cdf))
    s[:m] = 1.0 - cdf[:m]
    return np.clip(s, 0.0, 1.0)


def marginal_values(pmf: np.ndarray, horizon: int, n_units: int,
                    pending_at: np.ndarray | None = None) -> np.ndarray:
    """Marginal-value tensor ``values[z, k, u]`` for ``k = 0..horizon`` (row ``k = 0`` is zero).

    ``pmf``: ``[Z, Hf, K+1]`` per-step demand pmfs with ``Hf >= horizon`` (``pmf[:, k-1]`` is the
    demand at plan time ``k``).  ``pending_at``: optional ``[Z, horizon+1]`` integer count of
    currently pending requests credited at plan time ``k`` (see :func:`pending_credit`).
    """
    Z = pmf.shape[0]
    vals = np.zeros((Z, horizon + 1, n_units))
    for z in range(Z):
        for k in range(1, horizon + 1):
            step = pmf[z, k - 1] if k - 1 < pmf.shape[1] else point_mass(0, pmf.shape[2] - 1)
            pend = int(pending_at[z, k]) if pending_at is not None else 0
            if pend:
                step = np.concatenate([np.zeros(pend), step])
            vals[z, k, :] = survival(step, n_units)
    assert_nonincreasing(vals)
    return vals


def assert_nonincreasing(values: np.ndarray, tol: float = 1e-12) -> None:
    """Assert values are non-increasing along the last (unit) axis."""
    if np.any(np.diff(values, axis=-1) > tol):
        raise AssertionError("marginal values must be non-increasing in u")


def pending_credit(pending_deadlines, t0: int, horizon: int) -> np.ndarray:
    """``out[z, k]``: pending requests credited at plan time ``k``.

    Each pending request is credited ONCE, at ``k = min(horizon, deadline - t0)`` (the latest step a
    unit can still reach it; earlier arrivals reach that node through free stay arcs).  Requests whose
    deadline is already ``<= t0`` cannot be served by a repositioned unit and are skipped.
    """
    Z = len(pending_deadlines)
    out = np.zeros((Z, horizon + 1), dtype=int)
    for z, dls in enumerate(pending_deadlines):
        for d in dls:
            k = min(horizon, d - t0)
            if k >= 1:
                out[z, k] += 1
    return out


# ----------------------------------------------------------------- calibrated quantiles -> pmf
def quantiles_to_pmf(q: np.ndarray, levels, k_max: int, n_grid: int = 400) -> np.ndarray:
    """Discrete count pmf from continuous quantiles (monotone CDF interpolation).

    The quantile function is the piecewise-linear interpolation of ``(level_i, q_i)`` with two
    anchors: ``Q(0) = max(0, q_lo - 2 (q_2 - q_lo))`` and ``Q(1) = q_hi + 2 (q_hi - q_2') + 1``
    (a bounded tail beyond the outer levels).  Counts are obtained by evaluating ``Q`` at ``n_grid``
    mid-point levels ``p`` and rounding to the nearest integer, ``P(X = c) = #{p: round(Q(p)) = c}/n_grid``.
    ``q`` must be non-negative and sorted (non-crossing); tail mass beyond ``k_max`` folds into the
    last bin.
    """
    q = np.asarray(q, dtype=float)
    lv = np.asarray(levels, dtype=float)
    if np.any(np.diff(q) < -1e-9):
        raise ValueError("quantiles must be non-decreasing (non-crossing).")
    lo = max(0.0, q[0] - 2.0 * (q[1] - q[0]))
    hi = q[-1] + 2.0 * (q[-1] - q[-2]) + 1.0
    ps = np.concatenate([[0.0], lv, [1.0]])
    xs = np.concatenate([[lo], q, [hi]])
    p = (np.arange(n_grid) + 0.5) / n_grid
    x = np.interp(p, ps, xs)
    c = np.minimum(np.floor(x + 0.5).astype(int), k_max)
    return np.bincount(c, minlength=k_max + 1).astype(float) / n_grid
