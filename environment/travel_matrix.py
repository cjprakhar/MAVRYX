"""Travel-time matrix between zones.

Design decisions
----------------
* Times are **integer simulation steps** (illustratively 1 step ~ 2 minutes).
* The matrix is **symmetric by default** (``require_symmetric=True``); a supplied
  asymmetric matrix is rejected with an error that lists the offending pairs.
  Pass ``require_symmetric=False`` to allow directed travel times.
* Diagonal must be 0, off-diagonal entries must be positive integers.
* Triangle-inequality violations are reported as a **warning** only
  (:meth:`TravelMatrix.triangle_violations` returns them explicitly).
"""
from __future__ import annotations

import warnings
from typing import Sequence

import numpy as np

ZONE_NAMES: tuple[str, ...] = ("A", "B", "C", "D", "E", "F", "G", "H")
N_ZONES: int = len(ZONE_NAMES)

# Illustrative: zones laid out on a grid (A-C bottom row, D-F middle, G-H top)
# with time = ceil(0.8 * euclidean distance), minimum 1 step.
DEFAULT_TRAVEL_STEPS: tuple[tuple[int, ...], ...] = (
    (0, 3, 5, 3, 4, 6, 5, 6),
    (3, 0, 3, 4, 3, 4, 5, 5),
    (5, 3, 0, 6, 4, 3, 6, 5),
    (3, 4, 6, 0, 3, 5, 3, 5),
    (4, 3, 4, 3, 0, 3, 3, 3),
    (6, 4, 3, 5, 3, 0, 5, 3),
    (5, 5, 6, 3, 3, 5, 0, 3),
    (6, 5, 5, 5, 3, 3, 3, 0),
)


class TravelMatrixError(ValueError):
    """Raised when a travel matrix fails validation."""


class TravelMatrix:
    """Validated integer travel-time matrix with ``travel_time(i, j)`` lookup."""

    def __init__(self, matrix: Sequence[Sequence[int]] | np.ndarray | None = None,
                 require_symmetric: bool = True) -> None:
        raw = np.asarray(DEFAULT_TRAVEL_STEPS if matrix is None else matrix)
        self._validate(raw, require_symmetric)
        self._m = raw.astype(np.int64)
        self._m.setflags(write=False)
        self.require_symmetric = require_symmetric
        viol = self.triangle_violations()
        if viol:
            warnings.warn(
                f"Travel matrix violates the triangle inequality for {len(viol)} "
                f"(i, k, j) triples, e.g. {viol[0]}.", UserWarning, stacklevel=2)

    @staticmethod
    def _validate(raw: np.ndarray, require_symmetric: bool) -> None:
        if raw.ndim != 2 or raw.shape[0] != raw.shape[1]:
            raise TravelMatrixError(f"Travel matrix must be square 2-D, got shape {raw.shape}.")
        if raw.shape[0] < 1:
            raise TravelMatrixError("Travel matrix must have at least one zone.")
        if raw.dtype.kind not in "iuf":
            raise TravelMatrixError("Travel matrix entries must be numeric integers.")
        if raw.dtype.kind == "f" and not (np.all(np.isfinite(raw)) and np.all(raw == np.round(raw))):
            raise TravelMatrixError("Travel matrix entries must be integers (no fractions/NaN/inf).")
        if np.any(np.diag(raw) != 0):
            raise TravelMatrixError("Travel matrix diagonal must be 0.")
        off = ~np.eye(raw.shape[0], dtype=bool)
        if np.any(raw[off] <= 0):
            raise TravelMatrixError("Off-diagonal travel times must be positive integers (>= 1).")
        if require_symmetric and not np.array_equal(raw, raw.T):
            bad = [(int(i), int(j)) for i, j in zip(*np.nonzero(raw != raw.T)) if i < j]
            raise TravelMatrixError(
                f"Travel matrix is asymmetric at zone pairs {bad[:5]}; "
                "pass require_symmetric=False to allow directed times.")

    @property
    def n_zones(self) -> int:
        return int(self._m.shape[0])

    @property
    def array(self) -> np.ndarray:
        """Read-only integer array view."""
        return self._m

    def travel_time(self, i: int, j: int) -> int:
        """Steps needed to drive from zone ``i`` to zone ``j`` (0 if ``i == j``)."""
        return int(self._m[i, j])

    def triangle_violations(self) -> list[tuple[int, int, int]]:
        """Triples (i, k, j) where going i->k->j is strictly faster than i->j."""
        n = self.n_zones
        out = []
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                for k in range(n):
                    if k not in (i, j) and self._m[i, k] + self._m[k, j] < self._m[i, j]:
                        out.append((i, k, j))
        return out
