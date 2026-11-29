"""Policy registry for the evaluation suite (name -> zero-arg factory)."""
from __future__ import annotations

from agents.planner_policy import GreedyDemandPolicy, NominalPlannerPolicy, OraclePolicy
from evaluation.baseline import A0Policy
from evaluation.suite import register_policy

register_policy("A0", lambda: A0Policy(rebalance_mode="return_home", name="A0"))
register_policy("A0_none", lambda: A0Policy(rebalance_mode="none", name="A0_none"))
register_policy("GreedyDemand", lambda: GreedyDemandPolicy())
from optimization.coordinator import CoordinatorConfig

# Settings below were chosen on TUNING seeds 1000-1029 only (stage B grid, see README).
register_policy("NominalPlanner", lambda: NominalPlannerPolicy(
    window=20, coordinator_cfg=CoordinatorConfig(horizon=6, move_cost=0.25), name="NominalPlanner"))
register_policy("Oracle", lambda: OraclePolicy(CoordinatorConfig(horizon=6, move_cost=0.1)))


def parse_parametrised(name: str):
    """``Nominal(w=10,mc=0.03,H=6)`` -> NominalPlannerPolicy with those settings."""
    import re
    m = re.fullmatch(r"(\w+)\((.*)\)", name)
    if not m:
        raise KeyError(f"unknown policy {name!r}")
    kind, body = m.group(1), m.group(2)
    kw = dict(p.split("=") for p in body.split(",") if p)
    from optimization.coordinator import CoordinatorConfig
    cfg = CoordinatorConfig(horizon=int(kw.get("H", 6)), move_cost=float(kw.get("mc", 0.03)))
    if kind == "Nominal":
        return NominalPlannerPolicy(window=int(kw.get("w", 20)), coordinator_cfg=cfg, name=name)
    if kind == "A1":
        from agents.a1 import A1Policy
        from forecasting.calibrated_belief import A1Config
        H = int(kw.get("H", 6))
        acfg = A1Config(use_quantiles=bool(int(kw.get("q", 1))), use_aci=bool(int(kw.get("aci", 1))),
                        use_reliability=bool(int(kw.get("rel", 1))), horizon=H,
                        gamma=float(kw.get("g", 0.03)), train_window=int(kw.get("tw", 120)),
                        retrain_every=int(kw.get("re", 20)), nominal_window=int(kw.get("nw", 20)))
        return A1Policy(acfg, CoordinatorConfig(horizon=H, move_cost=float(kw.get("mc", 0.25))), name=name)
    if kind in ("A1cd", "Nomcd"):
        from forecasting.change_detection import CDConfig
        cd = CDConfig(h=float(kw.get("h", 8)), ratio_up=float(kw.get("ru", 3.0)), hold=int(kw.get("hold", 20)),
                      fast_window=int(kw.get("fw", 5)), move_cost_factor=float(kw.get("mcf", 1.0)))
        if kind == "A1cd":
            return _frozen_a1(name, cd=cd, cfg_file=kw.get("cfg", "a1_frozen_config.json"))
        return NominalPlannerPolicy(window=20, coordinator_cfg=CoordinatorConfig(horizon=6, move_cost=0.25),
                                    name=name, cd=cd)
    if kind == "CROracle":
        from agents.planner_policy import CurrentRateOraclePolicy
        return CurrentRateOraclePolicy(CoordinatorConfig(horizon=6, move_cost=float(kw.get("mc", 0.25))), name=name)
    if kind == "OracleP":
        return OraclePolicy(coordinator_cfg=cfg, name=name)
    raise KeyError(f"unknown policy kind {kind!r}")


# ---- frozen A1 family (results/a1_frozen_config.json); ablations are CONFIGURATIONS of one class ----
def _frozen_a1(name: str, cd=None, cfg_file: str = "a1_frozen_config.json", **override):
    import json
    from pathlib import Path
    from agents.a1 import A1Policy
    from forecasting.calibrated_belief import A1Config
    f = json.loads((Path(__file__).resolve().parent.parent / "results" / cfg_file).read_text())["A1"]
    kw = dict(use_quantiles=f["use_quantiles"], use_aci=f["use_aci"], use_reliability=f["use_reliability"],
              horizon=f["horizon"], gamma=f["gamma"], alpha_target=f["alpha_target"],
              train_window=f["train_window"], retrain_every=f["retrain_every"], min_train=f["min_train"],
              quantiles=tuple(f["quantile_levels"]), nominal_window=f["nominal_window"],
              ewma_span=f["ewma_span"], monitor_window=f["monitor_window"])
    kw.update(override)
    return A1Policy(A1Config(**kw), CoordinatorConfig(horizon=kw["horizon"], move_cost=f["move_cost"]), name=name, cd=cd)


register_policy("A1", lambda: _frozen_a1("A1"))
register_policy("A1_noACI", lambda: _frozen_a1("A1_noACI", use_aci=False))
register_policy("A1_horizon1", lambda: _frozen_a1("A1_horizon1", horizon=1))
register_policy("A1_noReliability", lambda: _frozen_a1("A1_noReliability", use_reliability=False))
register_policy("A1_noQuantiles", lambda: _frozen_a1("A1_noQuantiles", use_quantiles=False))


# ---- Day 3: change-detection variants, frozen in results/a1_frozen_config_v3.json ----
def _cd_cfg():
    import json
    from pathlib import Path
    from forecasting.change_detection import CDConfig
    f = json.loads((Path(__file__).resolve().parent.parent / "results" / "a1_frozen_config_v3.json").read_text())["change_detector"]
    return CDConfig(h=f["h"], ratio_up=f["ratio_up"], baseline_span=f["baseline_span"], min_rate=f["min_rate"],
                    warmup=f["warmup"], hold=f["hold"], fast_window=f["fast_window"],
                    move_cost_factor=f["move_cost_factor"], detect_down=f["detect_down"])


register_policy("A1_cd", lambda: _frozen_a1("A1_cd", cd=_cd_cfg()))
register_policy("Nominal_cd", lambda: NominalPlannerPolicy(
    window=20, coordinator_cfg=CoordinatorConfig(horizon=6, move_cost=0.25), name="Nominal_cd", cd=_cd_cfg()))
