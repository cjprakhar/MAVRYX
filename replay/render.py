"""Render a saved trace: static Matplotlib frames and an overview, plus one self-contained HTML page.

Colour follows the entity (same policy colours as ``visualization/day2_figures.py``); every series is
also directly labelled or separable by line style, and vehicle states carry a legend.
"""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator

from replay.trace import onset_of_abrupt_shock

INK, MUTED, GRID = "#191919", "#666666", "#e3e3e3"
STATE = (("available", "#257de0"), ("travelling", "#f2a600"), ("serving", "#00b894"))
POLICY_STYLE = {"A0": ("#666666", "-"), "A0_none": ("#8a8a8a", "--"), "NominalPlanner": ("#f47230", "-."),
                "A1": ("#257de0", "-"), "A1_cd": ("#257de0", "-"), "Oracle": ("#008a17", ":"),
                "A2": ("#6a4ce2", "-")}
PENDING = "#c62828"


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors=MUTED, labelsize=8)


def _title(meta, trace):
    return (f"Illustrative replay (one run, not an evaluation): scenario {meta['scenario']}, tuning-set seed "
            f"{meta['seed']}, commit {meta['git_commit']}") if 1000 <= meta["seed"] < 1030 else (
        f"Illustrative replay (one run, not an evaluation): scenario {meta['scenario']}, seed {meta['seed']}, "
        f"commit {meta['git_commit']}")


def frame_steps(trace, card_step: int, n: int = 5) -> list[int]:
    """Just before the abrupt shock, three points after onset, and the card step."""
    t0 = onset_of_abrupt_shock(trace["meta"])
    last = trace["meta"]["horizon"] - 1
    wanted = [t0 - 2, t0 + 4, t0 + 10, t0 + 30, card_step]
    return sorted({min(max(s, 0), last) for s in wanted})[:n]


def render_frames(trace: dict, out, card_step: int, steps=None) -> Path:
    """Columns = policies (side by side), rows = chosen steps."""
    meta, pols = trace["meta"], list(trace["policies"])
    steps = steps or frame_steps(trace, card_step)
    zones = meta["zones"]
    shocked = {z for s in meta["shocks"] if s["start"] == onset_of_abrupt_shock(meta) for z in s["zones"]}
    ymax = max(a + b + c for p in pols for s in steps for a, b, c in zip(
        *(trace["policies"][p]["steps"][s][k] for k, _ in STATE))) + 2
    fig, axes = plt.subplots(len(steps), len(pols), figsize=(3.9 * len(pols), 2.2 * len(steps) + 1.2),
                             sharex=True, sharey=True, squeeze=False)
    for j, p in enumerate(pols):
        for i, step in enumerate(steps):
            ax, row = axes[i, j], trace["policies"][p]["steps"][step]
            bottom = [0] * len(zones)
            for key, colour in STATE:
                ax.bar(range(len(zones)), row[key], bottom=bottom, color=colour, edgecolor="white", lw=1)
                bottom = [b + v for b, v in zip(bottom, row[key])]
            for z, n in enumerate(row["pending"]):
                if n:
                    ax.text(z, bottom[z] + 0.2, f"{n}p", ha="center", color=PENDING, fontsize=8, weight="bold")
            moves = ", ".join(f"{m['units']} {m['from']}→{m['to']}" for m in row["moves"]) or "none"
            marker = "  (card step)" if step == card_step else ""
            ax.set_title(f"step {step}{marker} · cum. unmet {row['cum_unmet']}\nmoves ordered: {moves}",
                         fontsize=8, color=INK, loc="left")
            ax.set_ylim(0, ymax)
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax.set_xticks(range(len(zones)))
            ax.set_xticklabels([f"{z}*" if z in shocked else z for z in zones])
            _style(ax)
        axes[0, j].annotate(p + (" (clairvoyant)" if p == "Oracle" else ""), (0, 1), xytext=(0, 34),
                            xycoords="axes fraction", textcoords="offset points", fontsize=12,
                            weight="bold", color=INK)
    handles = [Patch(color=c, label=k) for k, c in STATE] + [Patch(color=PENDING, label="Np = N pending requests")]
    h = fig.get_figheight()
    fig.legend(handles=handles, loc="upper right", ncol=4, frameon=False, fontsize=9,
               bbox_to_anchor=(0.995, 1 - 0.28 / h))
    fig.suptitle(_title(meta, trace), x=0.005, y=1 - 0.08 / h, ha="left", fontsize=11, color=INK)
    fig.text(0.005, 1 - 0.40 / h, f"Vehicles per zone after the step's orders (busy units at destination). "
             f"* = zone of the abrupt shock starting at step {onset_of_abrupt_shock(meta)}.",
             fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0, 1, 1 - 0.55 / h))
    fig.savefig(out, dpi=110)
    plt.close(fig)
    return Path(out)


def render_overview(trace: dict, out, card_step: int, card_policy: str) -> Path:
    """Cumulative unmet per policy, shock / warning timeline and the card summary of one step."""
    meta, pols = trace["meta"], trace["policies"]
    summary = pols[card_policy]["steps"][card_step]["summary"]
    wrapped = "\n".join(textwrap.fill(line, 150, subsequent_indent="    ") for line in summary.splitlines())
    n_lines = wrapped.count("\n") + 1
    card_h = 0.17 * n_lines + 0.6
    fig, (ax, lane, txt) = plt.subplots(3, 1, figsize=(13, 4.0 + 1.7 + card_h),
                                        gridspec_kw={"height_ratios": [4.0, 1.7, card_h]})
    onset = onset_of_abrupt_shock(meta)
    xs = range(meta["horizon"])
    ends = []
    for name, d in pols.items():
        colour, ls = POLICY_STYLE.get(name, ("#ee7fac", "-"))
        ys = [s["cum_unmet"] for s in d["steps"]]
        ax.step(xs, ys, where="post", color=colour, ls=ls, lw=2, label=name)
        ends.append([ys[-1], name])
    ends.sort()
    top = max(max(v for v, _ in ends), 1)
    placed = -1e9
    for v, name in ends:                              # direct labels, nudged apart
        placed = max(v, placed + 0.07 * top)
        ax.annotate(f"{name} {v}", (meta["horizon"] - 1, placed), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9, color=INK, annotation_clip=False)
    for a in (ax, lane):
        a.set_xlim(0, meta["horizon"])
        a.axvline(onset, color=INK, lw=1)
        a.axvline(card_step, color=MUTED, lw=1, ls="--")
    ax.set_title("Cumulative unmet (expired) requests; requests still pending at the end are not counted here", loc="left", fontsize=10, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    _style(ax)

    rows = [f"{s['kind']} {','.join(s['zones'])}" for s in meta["shocks"]]
    for i, s in enumerate(meta["shocks"]):
        lane.barh(i, s["end"] - s["start"] + 1, left=s["start"], height=0.55, color="#9c9c9c")
        lane.text(s["start"] + 1, i, f"starts {s['start']}", va="center", fontsize=8, color=INK)
    names = rows + ["warning issued"]
    warns = [(w["step"], p) for p, d in pols.items() for w in d["warnings"]]
    for step, p in warns:
        lane.plot(step, len(rows), "v", color=POLICY_STYLE.get(p, ("#ee7fac", "-"))[0], ms=8)
    if not warns:
        lane.text(2, len(rows), "(empty: no policy in this replay issues warnings yet)", va="center",
                  fontsize=8, color=MUTED)
    lane.set_yticks(range(len(names)))
    lane.set_yticklabels(names)
    lane.set_ylim(len(names) - 0.5, -0.5)
    lane.set_xlabel(f"step   (solid line: abrupt shock onset {onset}; dashed: card step {card_step})", fontsize=9)
    lane.set_title("Timeline", loc="left", fontsize=10, color=INK)
    _style(lane)

    txt.axis("off")
    txt.set_title(f"Recommendation card shown to the reviewer: {card_policy}, step {card_step} "
                  f"(templated from the card)", loc="left", fontsize=10, color=INK)
    txt.text(0, 0.97, wrapped, va="top", ha="left", fontsize=8.5, family="monospace", color=INK,
             transform=txt.transAxes)
    fig.suptitle(_title(meta, trace), x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout(rect=(0, 0, 0.93, 0.98))
    fig.savefig(out, dpi=120)
    plt.close(fig)
    return Path(out)


def render_html(trace: dict, out, card_step: int, card_policy: str) -> Path:
    """One file, no server, no network: the trace is embedded and drawn with inline SVG."""
    template = (Path(__file__).with_name("template.html")).read_text(encoding="utf-8")
    payload = {"trace": trace, "cardStep": card_step, "cardPolicy": card_policy,
               "onset": onset_of_abrupt_shock(trace["meta"]), "title": _title(trace["meta"], trace),
               "colours": {p: POLICY_STYLE.get(p, ("#ee7fac", "-"))[0] for p in trace["policies"]}}
    data = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    Path(out).write_text(template.replace("__DATA__", data), encoding="utf-8")
    return Path(out)
