"""A1 policy (IMPLEMENTED, Stage C): zone agents' calibrated bids + min-cost-flow coordinator.

``A1Policy`` is a :class:`PlannerPolicy` whose belief is the :class:`CalibratedQuantileBelief` and
whose bids are produced by the per-zone agents.  Ablations are configurations, not copies:

    A1Policy(A1Config())                              full A1
    A1Policy(A1Config(use_aci=False))                 A1 without ACI
    A1Policy(A1Config(horizon=1), CoordinatorConfig(horizon=1))   A1 with planning horizon 1
    A1Policy(A1Config(use_quantiles=False, use_aci=False, use_reliability=False))
                                                      ~ Nominal planner (Poisson window rate)
"""
from __future__ import annotations

import numpy as np

from agents.planner_policy import PlannerPolicy
from environment.policy import StepObservation
from forecasting.calibrated_belief import A1Config, CalibratedQuantileBelief
from optimization.bidding import pending_credit
from optimization.coordinator import CoordinatorConfig


class A1Policy(PlannerPolicy):
    def __init__(self, cfg: A1Config | None = None, coordinator_cfg: CoordinatorConfig | None = None,
                 name: str = "A1", cd=None, **kw) -> None:
        cfg = cfg or A1Config()
        ccfg = coordinator_cfg or CoordinatorConfig(horizon=cfg.horizon)
        if ccfg.horizon != cfg.horizon:
            raise ValueError("A1Config.horizon and CoordinatorConfig.horizon must match.")
        belief = CalibratedQuantileBelief(cfg)
        if cd is not None:                       # A1_cd: full A1 + change detection (a configuration)
            from forecasting.change_detection import ChangeDetectionBelief
            belief = ChangeDetectionBelief(belief, cd)
        super().__init__(belief, ccfg, name, **kw)
        self.cfg = cfg

    def bids(self, obs: StepObservation) -> np.ndarray:
        """Each zone agent submits its calibrated marginal-value bid; the coordinator stacks them."""
        H, n_units = self.horizon, len(obs.vehicles)
        pmf = self.belief.step_pmfs(obs, H)
        pend = pending_credit(obs.pending_deadlines, obs.step, H)
        return np.stack([ag.bid(pmf[z], pend[z], n_units) for z, ag in enumerate(self.belief.agents)])
