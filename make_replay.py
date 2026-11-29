"""Stage 7: static side-by-side replay frames (A0, NominalPlanner, A1_cd, Oracle) on ONE seeded TUNING trace
around the abrupt spike in zone E (onset step 80).  Each cell: units per zone (status colour) + pending
requests, live cumulative unmet.   python make_replay.py -> results/fig_replay.png
"""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from environment.policy import VehicleStatus
from environment.simulation import Simulator
from environment.travel_matrix import ZONE_NAMES
from evaluation.experiments import make_trace
from evaluation.scenarios import tuning
from evaluation.suite import make_policy

SEED, FRAMES = 0, (78, 84, 90, 100)
POLS = ["A0", "NominalPlanner", "A1_cd", "Oracle"]
COL = {VehicleStatus.AVAILABLE: "#257de0", VehicleStatus.TRAVELLING: "#f2a600", VehicleStatus.SERVING: "#666666"}


def record(name):
    sc = tuning()
    trace = make_trace(sc, SEED)
    pol = make_policy(name)
    sim = Simulator(sc.sim, trace)
    if hasattr(pol, "bind_oracle"):
        pol.bind_oracle(sim.oracle_demand_trace())
    sim.reset(pol.initial_allocation(sc.sim.fleet_size, 8))
    snaps, cum = {}, 0
    while not sim.done:
        obs = sim.begin_step()
        cum += int(sim.expired_last_step().sum())
        orders = pol.reposition(obs)
        if obs.step in FRAMES:
            cnt = {s: np.zeros(8, int) for s in VehicleStatus}
            for v in obs.vehicles:
                cnt[v.status][v.zone] += 1
            snaps[obs.step] = (cnt, obs.pending_by_zone.copy(), cum, len(orders))
        sim.end_step(orders)
    return snaps


def main():
    data = {p: record(p) for p in POLS}
    fig, axes = plt.subplots(len(POLS), len(FRAMES), figsize=(16, 9), sharey=True)
    for i, p in enumerate(POLS):
        for j, f in enumerate(FRAMES):
            ax = axes[i, j]
            cnt, pend, cum, nmov = data[p][f]
            bottom = np.zeros(8)
            for s in (VehicleStatus.AVAILABLE, VehicleStatus.TRAVELLING, VehicleStatus.SERVING):
                ax.bar(range(8), cnt[s], bottom=bottom, color=COL[s], label=s.value.lower(), edgecolor="white", lw=0.5)
                bottom += cnt[s]
            ax.scatter(range(8), -0.9 - 0 * pend, s=0)           # keep axis stable
            for z in np.nonzero(pend)[0]:
                ax.text(z, bottom[z] + 0.3, f"{pend[z]}p", ha="center", color="#ec4647", fontsize=8)
            ax.set_xticks(range(8)); ax.set_xticklabels(ZONE_NAMES, fontsize=8)
            ax.set_title(f"{p} - step {f}\ncum. unmet {cum}, moves ordered {nmov}", fontsize=9, loc="left")
            ax.spines[["top", "right"]].set_visible(False)
            if i == 0 and j == 0:
                ax.legend(frameon=False, fontsize=7)
    fig.suptitle(f"Replay, TUNING seed {SEED}: units per zone (busy units counted at destination), red = pending requests; spike hits zone E at step 80",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig("results/fig_replay.png", dpi=120)
    print("wrote results/fig_replay.png")


if __name__ == "__main__":
    main()
