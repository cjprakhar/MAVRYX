"""Basic Matplotlib helpers (static charts only; no web dashboard)."""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from environment.demand_generator import Shock  # noqa: E402


def plot_demand_and_unmet(history: pd.DataFrame, shocks: Sequence[Shock], path: str | Path,
                          title: str = "MAVRYX A0 - demand and unmet demand", smooth: int = 5) -> Path:
    """Arrivals (with expected rate) and unmet requests per step, shock windows marked."""
    path = Path(path)
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax1.plot(history["step"], history["arrivals"], color="#9aa5b1", lw=0.8, label="arrivals")
    ax1.plot(history["step"], history["arrivals"].rolling(smooth, min_periods=1).mean(),
             color="#1f77b4", lw=1.8, label=f"arrivals ({smooth}-step mean)")
    ax1.plot(history["step"], history["expected_rate"], color="#222222", ls="--", lw=1.2,
             label="true expected rate")
    ax1.set_ylabel("requests / step")
    ax1.legend(loc="upper left", fontsize=8, frameon=False)
    ax2.bar(history["step"], history["unmet_new"], color="#d62728", width=1.0, label="newly unmet (expired)")
    ax2.plot(history["step"], history["pending"], color="#ff7f0e", lw=1.2, label="pending queue")
    ax2.set_ylabel("requests")
    ax2.set_xlabel("step")
    ax2.legend(loc="upper left", fontsize=8, frameon=False)
    for s in shocks:
        for ax in (ax1, ax2):
            ax.axvspan(s.start, s.start + s.duration, color="#f2c14e", alpha=0.15)
            ax.axvline(s.start, color="#b8860b", lw=1.0, ls=":")
        ax1.annotate(s.kind.value, (s.start, ax1.get_ylim()[1]), fontsize=8, color="#7a5c00",
                     xytext=(3, -10), textcoords="offset points")
    for ax in (ax1, ax2):
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(title)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return path
