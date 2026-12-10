"""Policy registry and solver-backend selection for the demonstration.

The registry names the five live policies, says where each one's configuration comes from and builds
the policy through the research code's own factory (``evaluation.suite.make_policy``).  Nothing is
re-implemented here and no configuration file is written; the frozen files are only read.

Backend rule (decision 3 of the Phase 1 review)::

    auto (default)  OR-Tools if it imports and loads, otherwise NetworkX.  The outcome is a
                    :class:`BackendInfo` that carries ``fallback`` and the reason, so the page can
                    show it.  The backend never changes during a session.
    ortools         OR-Tools or an error (no fallback).
    networkx        NetworkX.
"""
from __future__ import annotations

import hashlib
import os
import threading
from dataclasses import dataclass, replace
from pathlib import Path

from evaluation.suite import make_policy
from optimization.coordinator import Coordinator, ortools_available

RESULTS = Path(__file__).resolve().parent.parent / "results"
A1_CONFIG = "results/a1_frozen_config.json"
CD_CONFIG = "results/a1_frozen_config_v3.json"

INTERNALS_NONE = ("rule-based baseline: it keeps no forecast, bids, prices or detector, "
                  "so there is nothing to show")


@dataclass(frozen=True)
class PolicySpec:
    name: str
    label: str
    kind: str                         # baseline | planner | a1 | a1_cd
    config_source: tuple[str, ...]    # files / code the configuration is read from
    internals: str | None             # None = the policy exposes no internals (reason in the text)
    note: str = ""


REGISTRY: dict[str, PolicySpec] = {s.name: s for s in (
    PolicySpec("A0", "A0 rule-based: historical-share layout, idle units return home", "baseline",
               ("evaluation/policies_registry.py: A0Policy(rebalance_mode='return_home')",), None),
    PolicySpec("A0_none", "A0 without return trips: units stay where their last service ended", "baseline",
               ("evaluation/policies_registry.py: A0Policy(rebalance_mode='none')",), None),
    PolicySpec("NominalPlanner", "Nominal planner: Poisson recent-rate forecast + the same coordinator",
               "planner", ("evaluation/policies_registry.py: NominalPlannerPolicy(window=20, move_cost=0.25)",),
               None, "chosen on tuning seeds 1000-1029 only"),
    PolicySpec("A1", "A1: calibrated quantile forecast, zone bids, min-cost-flow coordinator", "a1",
               (A1_CONFIG,), "a1"),
    PolicySpec("A1_cd", "A1 + Poisson CUSUM change detection (a separate variant, not A2)", "a1_cd",
               (A1_CONFIG, CD_CONFIG), "a1_cd"),
)}
DEFAULT_POLICIES = ("A0", "A1")

# Reference runs: drawn for comparison only, never selectable as a policy and never counted as one.
ORACLE_LABEL = "clairvoyant benchmark (sees future demand), not a deployable policy"
REFERENCES: dict[str, PolicySpec] = {"Oracle": PolicySpec(
    "Oracle", "Oracle: " + ORACLE_LABEL, "reference",
    ("evaluation/policies_registry.py: OraclePolicy(CoordinatorConfig(horizon=6, move_cost=0.1)); "
     "future demand bound as in evaluation.experiments.run_episode",), None,
    "receives the shared trace through Simulator.oracle_demand_trace(), the harness's only oracle path")}
MAX_POLICIES = len(REGISTRY)


def config_fingerprint(spec: PolicySpec) -> dict:
    """SHA-256 prefix (line endings normalised) of each frozen file a policy reads."""
    out = {}
    for src in spec.config_source:
        if src.startswith("results/"):
            data = (RESULTS.parent / src).read_bytes().replace(b"\r\n", b"\n")
            out[src] = hashlib.sha256(data).hexdigest()[:16]
    return out


def describe(name: str) -> dict:
    spec = REGISTRY[name] if name in REGISTRY else REFERENCES[name]
    return {"id": spec.name, "label": spec.label, "kind": spec.kind,
            "config_source": list(spec.config_source), "config_sha256": config_fingerprint(spec),
            "note": spec.note}


# ----------------------------------------------------------------------------------------- backend
class BackendUnavailable(RuntimeError):
    """The solver backend that was explicitly requested cannot be used."""


@dataclass(frozen=True)
class BackendInfo:
    requested: str
    active: str
    fallback: bool
    reason: str | None

    def to_dict(self, solver_version: str | None = None) -> dict:
        return {"requested": self.requested, "active": self.active, "fallback": self.fallback,
                "reason": self.reason, "solver_version": solver_version}


def select_backend(requested: str = "auto") -> BackendInfo:
    """Resolve the request once.  ``fallback`` is True only when OR-Tools was wanted and not usable."""
    if requested not in ("auto", "ortools", "networkx"):
        raise ValueError("backend must be auto, ortools or networkx")
    if requested == "networkx":
        return BackendInfo("networkx", "networkx", False, None)
    if ortools_available():
        return BackendInfo(requested, "ortools", False, None)
    why = ("OR-Tools could not be imported or loaded (not installed, or its native library is blocked); "
           "stored comparison figures come from OR-Tools and may differ slightly on NetworkX")
    if requested == "ortools":
        raise BackendUnavailable(why + ". Start with --backend networkx to use NetworkX explicitly.")
    return BackendInfo("auto", "networkx", True, why)


# ------------------------------------------------------------------------------------------ factory
_ENV_LOCK = threading.Lock()


def build_policy(name: str, backend: str):
    """The registered policy with its coordinator on ``backend`` ('ortools' or 'networkx').

    ``CoordinatorConfig`` reads its default backend from ``MAVRYX_BACKEND`` when the policy is
    constructed (research code, not changed here), so the variable is set for that one call under a
    lock and restored.  The policy is then checked: a mismatch is an error, never a silent switch.
    """
    if name not in REGISTRY and name not in REFERENCES:
        raise ValueError(f"unknown policy {name!r}; choose from {sorted(REGISTRY)}")
    if backend not in ("ortools", "networkx"):
        raise ValueError("backend must be 'ortools' or 'networkx' here")
    with _ENV_LOCK:
        previous = os.environ.get("MAVRYX_BACKEND")
        os.environ["MAVRYX_BACKEND"] = backend
        try:
            policy = make_policy(name)
        finally:
            if previous is None:
                os.environ.pop("MAVRYX_BACKEND", None)
            else:
                os.environ["MAVRYX_BACKEND"] = previous
    coordinator = getattr(policy, "coordinator", None)
    if coordinator is not None and coordinator.backend != backend:
        policy.coordinator = Coordinator(replace(coordinator.cfg, backend=backend))
    if coordinator is not None and policy.coordinator.backend != backend:
        raise AssertionError(f"policy {name} runs on {policy.coordinator.backend}, expected {backend}")
    return policy
