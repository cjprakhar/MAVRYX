"""Saved sessions: schema validation and a replay that needs no policy code.

This module imports only the standard library, on purpose: a recorded session must open on a machine
where the simulator, OR-Tools and the policies are not usable.  ``tests/test_prototype_engine.py`` checks
this by importing the module in a fresh interpreter and looking at ``sys.modules``.

A recording holds the whole demand trace (including any what-if overlay) and one ``policy_frame`` per
processed step and policy (frame 0 is the state before the first step).  Replaying it rebuilds exactly
the state object the live API returns, with ``kind = "recorded"`` and a banner saying so.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SCHEMA_VERSION = 2
SCHEMA_PATH = Path(__file__).resolve().parent / "schema" / "mavryx_state.schema.json"
RECORDED_BANNER = ("RECORDED SESSION: a saved replay of an earlier run. No policy code is running; "
                   "nothing here is computed now, and what-if shocks cannot be added.")
LIVE_BANNER = "LIVE SIMULATION: the policies are running now on the shared demand trace."
MOVE_LOG_KEEP = 60


class SchemaError(ValueError):
    """The document does not match the schema (the message names the failing path)."""


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------ small validator
_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
}


def _check(value, schema: dict, root: dict, path: str) -> None:
    if "$ref" in schema:
        node = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node[part]
        _check(value, node, root, path)
    for sub in schema.get("allOf", ()):
        _check(value, sub, root, path)
    if "oneOf" in schema:
        errors = []
        for sub in schema["oneOf"]:
            try:
                _check(value, sub, root, path)
                break
            except SchemaError as exc:
                errors.append(str(exc))
        else:
            raise SchemaError(f"{path}: matches none of the allowed shapes ({'; '.join(errors)})")
    if "const" in schema and value != schema["const"]:
        raise SchemaError(f"{path}: must be {schema['const']!r}, got {value!r}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: {value!r} not in {schema['enum']}")
    kinds = schema.get("type")
    if kinds is not None:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if not any(_TYPES[k](value) for k in kinds):
            raise SchemaError(f"{path}: expected {'/'.join(kinds)}, got {type(value).__name__}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise SchemaError(f"{path}: {value} is below {schema['minimum']}")
        if isinstance(value, float) and value != value:
            raise SchemaError(f"{path}: NaN is not allowed")
    if isinstance(value, dict):
        for key in schema.get("required", ()):
            if key not in value:
                raise SchemaError(f"{path}: missing '{key}'")
        props = schema.get("properties", {})
        for key, sub in props.items():
            if key in value:
                _check(value[key], sub, root, f"{path}.{key}")
        extra = schema.get("additionalProperties")
        if isinstance(extra, dict):
            for key, v in value.items():
                if key not in props:
                    _check(v, extra, root, f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise SchemaError(f"{path}: needs at least {schema['minItems']} item(s)")
        if "items" in schema:
            for i, v in enumerate(value):
                _check(v, schema["items"], root, f"{path}[{i}]")


def validate(doc, which: str = "state", schema: dict | None = None) -> None:
    """Raise :class:`SchemaError` unless ``doc`` is a valid ``state`` or ``recording``."""
    schema = schema or load_schema()
    _check(doc, {"$ref": f"#/$defs/{which}"}, schema, "$")


# ----------------------------------------------------------------------------------- shared pieces
def sha256_counts(counts) -> str:
    h = hashlib.sha256()
    for row in counts:
        h.update((",".join(str(int(x)) for x in row) + ";").encode())
    return h.hexdigest()


def policy_state(header: dict, frame: dict, frames_upto: list[dict]) -> dict:
    """Header + current frame + the cumulative lists rebuilt from every frame so far."""
    series = [f["series_point"] for f in frames_upto if f["series_point"] is not None]
    log = [{"step": f["t"], "moves": f["moves"]} for f in frames_upto if f["moves"]]
    return {**header, **frame, "series": series, "move_log": log[-MOVE_LOG_KEEP:],
            "forecast_history": forecast_history(frames_upto)}


def forecast_history(frames_upto: list[dict]) -> dict | None:
    """The one-step-ahead forecast each decision used, per step and zone (A1 family only, else None).

    ``steps[k]`` is the step at which the decision was made; its forecast is for arrivals at
    ``steps[k] + 1``.  ``hold`` (A1_cd) marks zones where the fast-adapting belief replaced the forecast."""
    rows = [f for f in frames_upto if f.get("internals")]
    if not rows:
        return None
    pick = lambda key: [[z["horizons"][0][key] for z in f["internals"]["zones"]] for f in rows]
    holds = [[z.get("change_hold") for z in f["internals"]["zones"]] for f in rows]
    return {"steps": [f["internals"]["step"] for f in rows], "mean": pick("mean"), "lo": pick("lo"),
            "hi": pick("hi"), "hold": holds if any(h is not None for r in holds for h in r) else None}


CALIBRATION_NOTE = ("computed from this run: share of (step, zone) one-step-ahead forecasts whose interval "
                    "contained the arrivals that then occurred")


def running_calibration(history: dict | None, demand: list, target: float | None, zones: list[str]) -> dict | None:
    """Empirical interval coverage so far, from the forecast history and the realised demand."""
    if history is None:
        return None
    covered, scored = [0] * len(zones), [0] * len(zones)
    held_scored = 0
    for k, step in enumerate(history["steps"]):
        if step + 1 >= len(demand):
            continue                                   # the step it forecasts has not happened yet
        for z in range(len(zones)):
            real = demand[step + 1][z]
            scored[z] += 1
            covered[z] += int(history["lo"][k][z] <= real <= history["hi"][k][z])
            if history["hold"] is not None and history["hold"][k][z]:
                held_scored += 1
    total, hit = sum(scored), sum(covered)
    return {"target": target, "covered": hit, "scored": total,
            "rate": round(hit / total, 3) if total else None,
            "rate_reason": None if total else "no forecast can be scored yet (its step has not happened)",
            "per_zone": [{"zone": zones[z], "covered": covered[z], "scored": scored[z],
                          "rate": round(covered[z] / scored[z], 3) if scored[z] else None}
                         for z in range(len(zones))],
            "scored_on_hold": held_scored if history["hold"] is not None else None,
            "note": CALIBRATION_NOTE}


def derive(state: dict) -> dict:
    """Values computed from the state itself (same code for live and recorded sessions)."""
    from prototype import explain                    # standard library only
    zones = state["meta"]["zones"]
    for p in state["policies"]:
        E = p.get("internals")
        target = E["coverage_target"] if E else None
        p["calibration"] = running_calibration(p.get("forecast_history"), state["demand"], target, zones)
        p["allocation"] = allocation(p)
        p["why"] = explain.why(p)
    return state


def allocation(policy: dict) -> list | None:
    """Idle vehicles per zone at the decision, and after this step's proposed moves are applied
    (idle - sent + received; the received vehicles arrive after their travel time)."""
    E = policy.get("internals")
    if not E:
        return None
    rows = []
    for z in E["zones"]:
        sent = sum(m["units"] for m in policy.get("moves") or [] if m["from"] == z["zone"])
        received = sum(m["units"] for m in policy.get("moves") or [] if m["to"] == z["zone"])
        rows.append({"zone": z["zone"], "idle": z["idle"], "sent": sent, "received": received,
                     "after": z["idle"] - sent + received})
    return rows


def reference_at(block: dict | None, t: int) -> dict | None:
    """A stored reference block (from an export) cut to the first ``t`` steps."""
    if block is None:
        return None
    series = block["series"][:t]
    return {**block, "series": series, "cum_unmet": series[-1]["cum_unmet"] if series else 0,
            "pending": series[-1]["pending"] if series else 0}


# ----------------------------------------------------------------------------------------- replay
class RecordedSession:
    """Plays a recording back.  Same state shape as the live session, no policy code involved."""

    def __init__(self, doc: dict, run_id: int | None = None) -> None:
        validate(doc, "recording")
        if doc["schema_version"] != SCHEMA_VERSION:
            raise SchemaError(f"unsupported schema_version {doc['schema_version']}")
        frames = doc["frames"]
        if not frames:
            raise SchemaError("a recording needs at least the initial frame")
        ids = [p["id"] for p in doc["policies"]]
        for k, fr in enumerate(frames):
            if fr["t"] != k - 1:
                raise SchemaError(f"$.frames[{k}]: step index {fr['t']} out of order")
            if sorted(fr["policies"]) != sorted(ids):
                raise SchemaError(f"$.frames[{k}]: policies differ from the header")
        horizon = doc["meta"]["horizon"]
        if len(doc["trace"]["counts"]) != horizon or len(doc["trace"]["rates"]) != horizon:
            raise SchemaError("the stored trace does not cover the horizon")
        if len(frames) - 1 > horizon:
            raise SchemaError("more frames than steps in the horizon")
        self.doc = doc
        self.t = 0
        self.n_steps = len(frames) - 1
        self.run_id = int(doc["session"]["run_id"] if run_id is None else run_id)

    @property
    def done(self) -> bool:
        return self.t >= self.n_steps

    @property
    def complete(self) -> bool:
        return bool(self.doc["complete"])

    def advance(self, n: int = 1) -> bool:
        self.t = min(self.t + int(n), self.n_steps)
        return self.done

    def seek(self, step: int) -> None:
        if isinstance(step, bool) or not isinstance(step, int) or not 0 <= step <= self.n_steps:
            raise ValueError(f"step must be a whole number between 0 and {self.n_steps}")
        self.t = step

    def state(self) -> dict:
        d, t = self.doc, self.t
        overlays = [o for o in d["trace"]["overlays"] if o["start"] <= t]
        meta = dict(d["meta"])
        base_shocks = [s for s in meta["shocks"] if not s["injected"]]
        meta["shocks"] = base_shocks + [
            {"kind": "SPIKE", "zones": o["zones"], "start": o["start"], "end": o["end"],
             "multiplier": o["multiplier"], "holds": False, "injected": True} for o in overlays]
        meta["modified"] = bool(overlays)
        meta["evaluated_scenario"] = not overlays
        counts = d["trace"]["counts"]
        policies = []
        for header in d["policies"]:
            frames = [fr["policies"][header["id"]] for fr in d["frames"][: t + 1]]
            policies.append(policy_state(header, frames[-1], frames))
        return derive({
            "schema_version": SCHEMA_VERSION, "kind": "recorded", "banner": RECORDED_BANNER,
            "session": {"id": d["session"]["id"], "run_id": self.run_id, "complete": self.complete},
            "meta": meta, "backend": d["backend"], "t": t, "done": self.done, "failed": None,
            "trace": {"shared": True, "sha256": sha256_counts(counts),
                      "prefix_sha256": sha256_counts(counts[:t]), "what_if": bool(overlays),
                      "what_if_label": overlays[0]["label"] if overlays else None, "overlays": overlays},
            "demand": counts[:t], "true_rate": [[round(x, 3) for x in r] for r in d["trace"]["rates"][:t]],
            "policies": policies, "recorded": None if overlays else d.get("recorded"),
            "reference": reference_at(d.get("reference"), t),
        })


def load_recording(path) -> RecordedSession:
    return RecordedSession(json.loads(Path(path).read_text(encoding="utf-8")))
