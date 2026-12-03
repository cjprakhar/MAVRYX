"""Templated situation summary, generated ONLY from a card (object or its ``to_dict()``).

Fixed sentence templates, no free text and no language model.  A sentence is emitted only when every
value it prints is present in the card; a missing field removes the clause, it is never replaced by a
guess or a default.  Every number printed is a value stored in the card.

Zones described: those with pending requests, those that are a source or destination of a move, those
with warnings or a risk score, and those on a change-detection hold.
"""
from __future__ import annotations


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _zone_sentence(z: dict) -> str:
    parts = [f"{_plural(z['pending'], 'pending request')}", f"{_plural(z['units_available'], 'vehicle')} available"]
    fc = z.get("forecast")
    if fc is not None:
        parts.append(f"forecast {fc['steps_ahead']} step(s) ahead: mean {fc['mean']} "
                     f"({fc['interval_level_pct']}% interval {fc['interval_lo']} to {fc['interval_hi']})")
    if z.get("reliability_flag") is not None:
        parts.append(f"forecast reliability {z['reliability_flag']} ({z['reliability']})")
    if z.get("change_detected_hold"):
        parts.append("demand change detected")
    if z.get("risk_score") is not None:
        parts.append(f"risk score {z['risk_score']}")
    text = f"Zone {z['zone']}: " + ", ".join(parts) + "."
    for w in z.get("warnings") or []:
        text += f" Warning for Zone {z['zone']}: {w}."
    return text


def _move_sentence(m: dict) -> str:
    text = (f"Proposed move {m['move_id']}: move {_plural(m['units'], 'vehicle')} from Zone {m['from_zone']} "
            f"to Zone {m['to_zone']} (travel {_plural(m['travel_steps'], 'step')}).")
    if m.get("expected_benefit") is not None:
        text += (f" Value at the arrival step only, from the policy's bids (not the planner's full "
                 f"multi-step objective): {m['expected_benefit']} at destination")
        if m.get("source_value_given_up") is not None:
            text += f", {m['source_value_given_up']} given up at source"
        text += "."
    else:
        text += " No benefit estimate is available from this policy."
    if m.get("confidence") is not None:
        text += f" Confidence {m['confidence_label']} ({m['confidence']})."
    else:
        text += " Confidence unknown."
    return text


def _uncertainty_sentences(card: dict) -> list[str]:
    zones = {z["zone"]: z for z in card["zones"]}
    out, seen = [], set()
    for m in card["moves"]:
        dst = m["to_zone"]
        fc = m.get("destination_forecast")
        reasons = []
        if zones[dst].get("reliability_flag") == "low":
            reasons.append("forecast reliability is low")
        if fc is not None and zones[dst].get("interval_wide") is not None and _is_wide(fc):
            reasons.append(f"the forecast interval at arrival is wide "
                           f"({fc['interval_lo']} to {fc['interval_hi']})")
        if reasons and dst not in seen:
            seen.add(dst)
            out.append(f"Uncertainty: for Zone {dst}, " + " and ".join(reasons) + ".")
    for z in card["zones"]:                         # zones in need but not a destination
        if z["zone"] in seen or not z["pending"]:
            continue
        reasons = []
        if z.get("reliability_flag") == "low":
            reasons.append("forecast reliability is low")
        if z.get("interval_wide"):
            fc = z["forecast"]
            reasons.append(f"the forecast interval is wide ({fc['interval_lo']} to {fc['interval_hi']})")
        if reasons:
            seen.add(z["zone"])
            out.append(f"Uncertainty: for Zone {z['zone']}, " + " and ".join(reasons) + ".")
    return out


def _is_wide(fc: dict) -> bool:
    from review.cards import WIDE_WIDTH
    return fc["interval_hi"] - fc["interval_lo"] >= WIDE_WIDTH


def summarise_card(card) -> str:
    """Plain-language situation summary of a :class:`RecommendationCard` or its dict form."""
    c = card if isinstance(card, dict) else card.to_dict()
    lines = [f"Step {c['step']}. Scenario {c['scenario']}, policy {c['policy']}."]
    involved = {m["from_zone"] for m in c["moves"]} | {m["to_zone"] for m in c["moves"]}
    shown = [z for z in c["zones"] if z["pending"] or z["zone"] in involved or z.get("warnings")
             or z.get("risk_score") is not None or z.get("change_detected_hold")]
    lines += [_zone_sentence(z) for z in shown]
    if not any(z["pending"] for z in c["zones"]):
        lines.append("No requests are pending in any zone.")
    for m in c.get("committed_moves") or []:
        lines.append(f"Already approved, delayed from step {m['proposed_at_step']} and being sent now: "
                     f"{_plural(m['units'], 'vehicle')} from Zone {m['from_zone']} to Zone {m['to_zone']}.")
    if c["moves"]:
        lines += [_move_sentence(m) for m in c["moves"]]
        lines += _uncertainty_sentences(c)
    else:
        lines.append("No action proposed.")
        lines += _uncertainty_sentences(c)
    return "\n".join(lines)
