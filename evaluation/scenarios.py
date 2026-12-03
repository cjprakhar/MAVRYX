"""Named, documented scenarios (A2).  All parameters are ILLUSTRATIVE, not calibrated to a city.

Sets
----
* ``TUNING``  - the Day-1 demo scenario (one abrupt SPIKE in zone E, one RAMP in zone C).  The only
  scenario on which A1 hyperparameters may be tuned, and only with tuning seeds 1000-1029.
* Held-out families - never used to choose hyperparameters:
  ``LARGER_SPIKE``, ``MULTI_ZONE_SIMULTANEOUS``, ``COLLAPSE``, ``GRADUAL_DRIFT``,
  ``SHOCK_PLUS_DRIFT`` and ``LONG_HORIZON_REPEATED`` (600 steps, several shifts).

Seeds: tuning 1000-1029, evaluation 0-29.  Evaluation seeds are never used for tuning.

Scenario-edit rule: parameters may be changed ONLY from A0 and clairvoyant-oracle results (to
guarantee measurable headroom).  Never from A1 results.  Every change is logged in
``SCENARIO_CHANGELOG`` below and in the README.
"""
from __future__ import annotations

from dataclasses import replace

from environment.demand_generator import DemandConfig, Shock
from environment.simulation import SimConfig
from evaluation.experiments import Scenario, default_scenario

TUNING_SEEDS = tuple(range(1000, 1030))
EVAL_SEEDS = tuple(range(0, 30))

# (scenario, what changed, why).  Only A0 / clairvoyant-oracle evidence was used (sweeps on tuning
# seeds 1000-1009, then the final table on evaluation seeds); NO A1 result was ever consulted.
SCENARIO_CHANGELOG: list[tuple[str, str, str]] = [
    ("TUNING", "SPIKE E x10 -> x6; RAMP C end multiplier 5 -> 3",
     "At x10/x5 the fleet was saturated (~16.5 of 20 units serving, 0.5 idle): oracle headroom 12% "
     "(and 6% of A0 unmet gap in the first draft).  At x6/x3 oracle headroom is 33% (A0 24.0 vs "
     "oracle 16.1 unmet on tuning seeds 1000-1009)."),
    ("LARGER_SPIKE", "SPIKE D x14 -> x12", "x14 saturated the fleet (headroom 17%); x12 gives ~20% "
     "headroom with A0 unmet ~40/run, still 2x the TUNING spike intensity."),
    ("MULTI_ZONE_SIMULTANEOUS", "SPIKE B,F,G x6 -> x4", "x6 had 6.3% headroom (< 10%, saturated); "
     "x4 gives ~26% headroom, A0 unmet ~19/run."),
    ("COLLAPSE", "added SPIKE x3.5 on the non-collapsed zones B,D,F,G,H during the collapse",
     "Pure collapse (A,C,E x0.1) left A0 with 0.2 unmet/run: no scarcity, nothing to demonstrate "
     "(percent headroom meaningless).  Demand now *relocates*: x3.5 gives A0 ~15 unmet/run, ~42% headroom."),
    ("GRADUAL_DRIFT", "RAMP H 1->6 became 1->10; added RAMP F 1->6; E ramp down to 0.3 kept",
     "A0 unmet was 2.3/run (trivial).  Stronger drift gives A0 ~45/run, ~28% headroom."),
    ("SHOCK_PLUS_DRIFT / LONG_HORIZON_REPEATED", "unchanged",
     "Already had 50% / 32% headroom and 20-50 A0 unmet per run."),
]


def _sc(name: str, shocks: tuple[Shock, ...], horizon: int = 200, **sim_kw) -> Scenario:
    base = default_scenario()
    sim = replace(base.sim, **sim_kw) if sim_kw else base.sim
    return Scenario(name=name, demand=replace(base.demand, horizon=horizon, shocks=shocks), sim=sim)


def tuning() -> Scenario:
    """SPIKE x6 zone E steps 80-129, RAMP 1->3 zone C steps 100-159 (held).  (Day-1 demo was x10 / 1->5.)"""
    base = default_scenario()
    shocks = (Shock("SPIKE", zones=("E",), start=80, duration=50, multiplier=6.0),
              Shock("RAMP", zones=("C",), start=100, duration=60, start_multiplier=1.0,
                    end_multiplier=3.0, after="hold"))
    return replace(base, name="TUNING", demand=replace(base.demand, shocks=shocks))


def larger_spike() -> Scenario:
    """Single, larger and longer abrupt spike in a different zone (D, x12, steps 60-119)."""
    return _sc("LARGER_SPIKE", (Shock("SPIKE", zones=("D",), start=60, duration=60, multiplier=12.0),))


def multi_zone_simultaneous() -> Scenario:
    """Three zones spike at the same time (B, F, G x4, steps 70-119)."""
    return _sc("MULTI_ZONE_SIMULTANEOUS",
               (Shock("SPIKE", zones=("B", "F", "G"), start=70, duration=50, multiplier=4.0),))


def collapse() -> Scenario:
    """Demand relocates: collapse (x0.1) in the historically busiest zones A, C, E for 60 steps while
    the other five zones run at x3.5 (a pure collapse leaves nothing unmet - see changelog)."""
    return _sc("COLLAPSE", (
        Shock("COLLAPSE", zones=("A", "C", "E"), start=70, duration=60, multiplier=0.1),
        Shock("SPIKE", zones=("B", "D", "F", "G", "H"), start=70, duration=60, multiplier=3.5),
    ))


def gradual_drift() -> Scenario:
    """Slow spatial drift over 120 steps (held): H 1->10, F 1->6 up; E 1->0.3 down."""
    return _sc("GRADUAL_DRIFT", (
        Shock("RAMP", zones=("H",), start=40, duration=120, start_multiplier=1.0, end_multiplier=10.0),
        Shock("RAMP", zones=("F",), start=40, duration=120, start_multiplier=1.0, end_multiplier=6.0),
        Shock("RAMP", zones=("E",), start=40, duration=120, start_multiplier=1.0, end_multiplier=0.3),
    ))


def shock_plus_drift() -> Scenario:
    """Abrupt spike (B x8, steps 90-129) on top of a gradual drift (G 1->5 over steps 50-169)."""
    return _sc("SHOCK_PLUS_DRIFT", (
        Shock("SPIKE", zones=("B",), start=90, duration=40, multiplier=8.0),
        Shock("RAMP", zones=("G",), start=50, duration=120, start_multiplier=1.0, end_multiplier=5.0),
    ))


def long_horizon_repeated() -> Scenario:
    """600 steps, several shifts: spikes in E, B, G at different times, collapse in A, a ramp in D."""
    return _sc("LONG_HORIZON_REPEATED", (
        Shock("SPIKE", zones=("E",), start=80, duration=40, multiplier=8.0),
        Shock("SPIKE", zones=("B",), start=220, duration=40, multiplier=8.0),
        Shock("COLLAPSE", zones=("A", "C"), start=300, duration=60, multiplier=0.1),
        Shock("SPIKE", zones=("G",), start=380, duration=40, multiplier=8.0),
        Shock("RAMP", zones=("D",), start=450, duration=80, start_multiplier=1.0, end_multiplier=5.0,
              after="revert"),
    ), horizon=600)


HELD_OUT_BUILDERS = {
    "LARGER_SPIKE": larger_spike,
    "MULTI_ZONE_SIMULTANEOUS": multi_zone_simultaneous,
    "COLLAPSE": collapse,
    "GRADUAL_DRIFT": gradual_drift,
    "SHOCK_PLUS_DRIFT": shock_plus_drift,
    "LONG_HORIZON_REPEATED": long_horizon_repeated,
}


def all_scenarios() -> dict[str, Scenario]:
    """TUNING first, then every held-out family."""
    out = {"TUNING": tuning()}
    out.update({k: f() for k, f in HELD_OUT_BUILDERS.items()})
    return out


# Day 4 (NEW, additive): stationary demand, used to measure the cost of false alarms.  Not part of
# ``all_scenarios()``; no existing scenario changed.
def no_shock() -> Scenario:
    """TUNING without its shocks (stationary Poisson demand at the base rates)."""
    return _sc("NO_SHOCK", ())


# ------------------------------------------------------------------------------------------------
# EXPLORATORY (post-hoc, Day 3): misspecified-demand family.  Added AFTER seeing the Day-2 results to test
# the hypothesis that uncertainty-aware calibration helps when the Poisson belief is wrong.  Same shock
# pattern as TUNING; only the count distribution around the mean changes.  Not part of ``all_scenarios()``.
# ------------------------------------------------------------------------------------------------
EXPLORATORY_PARAMS = {
    "OVERDISPERSED": ("negbin", (1.5,)),         # var = mean + mean^2/1.5  (Fano factor 1 + mean/1.5)
    "BURSTY": ("bursty", (3.0, 0.2, 5.0)),       # burst x3 (20% of time, mean length 5), calm x0.5
    "NOISY_RATE": ("noisy", (0.6, 10)),          # lognormal sigma 0.6 per 10-step block and zone
}


def exploratory_scenarios() -> dict[str, Scenario]:
    out = {}
    for name, (model, params) in EXPLORATORY_PARAMS.items():
        t = tuning()
        out[name] = replace(t, name=name, demand=replace(t.demand, count_model=model, count_params=params))
    return out


def shock_onsets(sc: Scenario) -> list[int]:
    """Start step of each shock (used for adaptation-time analysis)."""
    return sorted(s.start for s in sc.demand.shocks)
