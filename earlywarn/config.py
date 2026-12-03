"""Warning-system quality parameters and the three documented presets.

The presets were written down BEFORE any evaluation seed was run with a warning-informed policy and are
not changed afterwards.  All numbers are illustrative assumptions, not measurements of any real system.

=========  =========  ======================  ========  ============
preset     miss_rate  false_alarm_rate        noise_sd  spatial_leak
=========  =========  ======================  ========  ============
clean      0.05       0.1 /zone/100 steps     0.10      0.10
moderate   0.20       0.5 /zone/100 steps     0.30      0.25
poor       0.40       1.5 /zone/100 steps     0.60      0.40
=========  =========  ======================  ========  ============
"""
from __future__ import annotations

from dataclasses import dataclass

LEAD_TIMES = (0, 2, 5, 10)


@dataclass(frozen=True)
class WarningConfig:
    lead_time: int = 5               # steps before onset at which the precursor starts; 0 = no warning
    miss_rate: float = 0.2           # P(a real shock in a zone produces no precursor)
    false_alarm_rate: float = 0.5    # false precursor episodes per zone per 100 steps
    noise_sd: float = 0.3            # noise on the continuous signals
    spatial_leak: float = 0.25       # fraction of a zone's precursor seen in neighbouring zones
    persist_after: int = 3           # steps the precursor persists after the onset
    neighbour_travel: int = 3        # zones within this travel time are neighbours
    preset: str = "custom"

    def __post_init__(self) -> None:
        if self.lead_time < 0 or self.persist_after < 0:
            raise ValueError("lead_time and persist_after must be >= 0")
        if not 0 <= self.miss_rate <= 1 or not 0 <= self.spatial_leak <= 1:
            raise ValueError("miss_rate and spatial_leak must be in [0, 1]")
        if self.false_alarm_rate < 0 or self.noise_sd < 0:
            raise ValueError("false_alarm_rate and noise_sd must be >= 0")


PRESETS = {
    "clean": dict(miss_rate=0.05, false_alarm_rate=0.1, noise_sd=0.10, spatial_leak=0.10),
    "moderate": dict(miss_rate=0.20, false_alarm_rate=0.5, noise_sd=0.30, spatial_leak=0.25),
    "poor": dict(miss_rate=0.40, false_alarm_rate=1.5, noise_sd=0.60, spatial_leak=0.40),
}


def preset(name: str, lead_time: int) -> WarningConfig:
    return WarningConfig(lead_time=lead_time, preset=name, **PRESETS[name])
