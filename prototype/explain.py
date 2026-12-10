"""Plain-language "why this move" text, generated ONLY from one policy's state (standard library only).

Fixed sentence templates in the style of the Day 4B situation summary (``review/summary.py``): a sentence
is emitted only when every value it prints is present; a missing value removes the sentence, it is never
replaced by a guess.  Every number printed is a value stored in the state (``tests/test_prototype_phase4.py``
checks this).  No free text, no language model.  ``review`` itself is not imported, so a saved session can
be replayed without any research-code package.
"""
from __future__ import annotations

MAX_ZONE_SENTENCES = 4


def _num(x) -> str:
    """The value exactly as JSON writes it, so the text can be checked against the state."""
    return str(x)


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def why(policy: dict) -> list[str]:
    """Sentences explaining the current step of an A1-family policy; [] when it has no internals."""
    E = policy.get("internals")
    if not E:
        return []
    zones = {z["zone"]: z for z in E["zones"]}
    out = []
    moves = policy.get("moves") or []
    for m in moves:
        text = f"Zone {m['to']}:"
        if m.get("dest_mean") is not None and m.get("dest_lo") is not None and m.get("dest_hi") is not None:
            text += (f" forecast {_num(m['dest_mean'])} (interval {_num(m['dest_lo'])}–{_num(m['dest_hi'])}) "
                     f"when the vehicles arrive,")
        if m.get("benefit") is not None:
            text += f" marginal value {_num(m['benefit'])};"
        text += (f" {_plural(m['units'], 'vehicle')} proposed from {m['from']} "
                 f"(travel {_plural(m['travel'], 'step')}).")
        if m.get("given_up") is not None:
            text += f" Value given up at {m['from']}: {_num(m['given_up'])}."
        out.append(text)
    if not moves:
        if E["solver"]["status"] == "no_idle":
            out.append(f"No move at step {E['step']}: no vehicle is idle, so there is nothing to reposition.")
        else:
            out.append(f"No move at step {E['step']}: in the {_num(E['planning_horizon'])}-step plan no move "
                       f"gains more than the move penalty of {_num(E['move_penalty'])} per vehicle.")
    shown = 0
    for z in E["zones"]:
        if shown >= MAX_ZONE_SENTENCES or not z["pending"]:
            continue
        h = z["horizons"][0]
        text = f"Zone {z['zone']}: {_plural(z['pending'], 'request')} waiting, {z['idle']} available"
        text += f", forecast next step {_num(h['mean'])} (interval {_num(h['lo'])}–{_num(h['hi'])})"
        if z["idle"] < len(h["bids"]):
            text += f", marginal value of one more vehicle {_num(h['bids'][z['idle']])}"
        out.append(text + ".")
        shown += 1
    for z in E["zones"]:
        if z.get("change_hold"):
            hold = None
            if E.get("cusum"):
                hold = next((c for c in E["cusum"]["zones"] if c["zone"] == z["zone"]), None)
            until = f" until step {hold['hold_until']}" if hold and hold.get("hold_until") is not None else ""
            out.append(f"Zone {z['zone']} is on change-detection hold{until}: the fast-adapting belief replaces "
                       f"the calibrated forecast there, so no reliability score is shown.")
        elif z.get("reliability_flag") == "low" and z.get("reliability") is not None:
            out.append(f"Zone {z['zone']}: forecast reliability is low ({_num(z['reliability'])}).")
    if E.get("cusum"):
        recent = [d for d in E["cusum"]["detections"] if d["step"] == E["step"]]
        for d in recent:
            out.append(f"CUSUM alarm at step {d['step']} in zone {d['zone']} (demand {d['direction']}).")
    return out
