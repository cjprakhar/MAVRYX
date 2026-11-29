"""Policy registry for the evaluation suite (name -> zero-arg factory)."""
from __future__ import annotations

from agents.planner_policy import GreedyDemandPolicy, NominalPlannerPolicy, OraclePolicy
from evaluation.baseline import A0Policy
from evaluation.suite import register_policy

register_policy("A0", lambda: A0Policy(rebalance_mode="return_home", name="A0"))
register_policy("A0_none", lambda: A0Policy(rebalance_mode="none", name="A0_none"))
register_policy("GreedyDemand", lambda: GreedyDemandPolicy())
register_policy("NominalPlanner", lambda: NominalPlannerPolicy())
register_policy("Oracle", lambda: OraclePolicy())
