"""Regenerate the frontend fixtures from REAL runs: ``python -m prototype.make_fixtures``.

Writes ``prototype/fixtures/`` only.  Both files come from the research code through the engine (OR-Tools if
it loads, otherwise NetworkX; the backend is recorded inside each file).  Ids are fixed so the files are
stable between runs; every other value is a real output.
"""
from __future__ import annotations

import json
from pathlib import Path

from prototype import engine, recording

OUT = Path(__file__).resolve().parent / "fixtures"


def build() -> dict[str, dict]:
    live = engine.Session("TUNING", 0, ("A0", "A1", "A1_cd"), "auto")
    live.session_id, live.run_id = "fixture-live", 1
    for _ in range(4):
        live.advance(25)
    state = live.state()

    rec = engine.Session("TUNING", 0, ("A0", "A1_cd"), "auto")
    rec.session_id, rec.run_id = "fixture-recorded", 2
    rec.advance(20)
    rec.inject_shock(["B"], 4.0, 15)           # a what-if, so the fixture shows the label fields
    rec.advance(20)
    return {"state_live_a0_a1_a1cd_step100.json": state, "recording_tuning_seed0_whatif.json": rec.export()}


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, doc in build().items():
        recording.validate(doc, "recording" if doc["kind"] == "recording" else "state")
        (OUT / name).write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        print(f"{name}: {(OUT / name).stat().st_size // 1024} KiB")


if __name__ == "__main__":
    main()
