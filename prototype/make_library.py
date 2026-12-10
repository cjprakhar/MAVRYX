"""Record the demo library from REAL live runs: ``python -m prototype.make_library``.

Writes ``prototype/recorded/`` only: five gzip-compressed recordings (each a full run exported by the live
engine, with the Oracle reference), ``options.json`` (the page's control options), ``results.json`` (a
snapshot of the stored-results panel, read from ``results/`` now) and ``manifest.json`` (scenario, seed,
policies, backend, git commit, whether the working tree was clean, SHA-256 and size of every file, and each
policy's end-of-run value next to the stored evaluation value for the same cell).
"""
from __future__ import annotations

import gzip
import json
import subprocess
import time
from pathlib import Path

from prototype import engine, library, recording, results_panel
from prototype.registry import select_backend

ROOT = Path(__file__).resolve().parent.parent
OUT = library.LIB

ITEMS = [
    {"id": "tuning_default", "label": "1. TUNING, seed 0: A0_none and A1 (the default pair)",
     "description": "The page's opening run, recorded to the end.",
     "scenario": "TUNING", "seed": 0, "policies": ["A0_none", "A1"]},
    {"id": "larger_spike", "label": "2. LARGER_SPIKE, seed 7: A0 and A1 (no clear difference)",
     "description": "A scenario where the 30-seed comparison shows no clear difference between A1 and A0 "
                    "(seed chosen by the same rule as the page preset).",
     "scenario": "LARGER_SPIKE", "seed": 7, "policies": ["A0", "A1"]},
    {"id": "shock_plus_drift", "label": "3. SHOCK_PLUS_DRIFT, seed 8: A0 and A1",
     "description": "Sudden shock on a gradual drift (the main preset seed).",
     "scenario": "SHOCK_PLUS_DRIFT", "seed": 8, "policies": ["A0", "A1"]},
    {"id": "five_policies", "label": "4. SHOCK_PLUS_DRIFT, seed 18: all five policies",
     "description": "A0, A0_none, NominalPlanner, A1 and A1_cd on one trace (a seed where A1 repositions after "
                    "the shock).",
     "scenario": "SHOCK_PLUS_DRIFT", "seed": 18, "policies": ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]},
    {"id": "whatif_shock", "label": "5. WHAT-IF: TUNING, seed 0, zone B x6 from step 40 (not evaluated)",
     "description": "A what-if shock added to TUNING seed 0 (zone B, multiplier 6, steps 40 to 59). Not an "
                    "evaluated scenario and has no stored counterpart.",
     "scenario": "TUNING", "seed": 0, "policies": ["A0_none", "A1", "A1_cd"],
     "shock": {"zones": ["B"], "multiplier": 6.0, "start": 40, "duration": 20}},
]


def git_info() -> dict:
    def run(*args):
        try:
            return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return None
    head = run("rev-parse", "HEAD")
    status = run("status", "--porcelain")
    return {"commit": head or None, "tree_clean": (status == "") if status is not None else None,
            "changed_or_untracked_files": len(status.splitlines()) if status else 0}


def record(spec: dict, backend) -> tuple[dict, dict]:
    s = engine.Session(spec["scenario"], spec["seed"], spec["policies"], backend, reference=True)
    s.session_id = f"library-{spec['id']}"
    sh = spec.get("shock")
    while not s.done:
        if sh and s.t == sh["start"] and not s.state()["trace"]["what_if"]:
            s.inject_shock(sh["zones"], sh["multiplier"], sh["duration"], sh["start"])
        s.advance(1)
    doc = s.export()
    recording.validate(doc, "recording")
    st = s.state()
    ends = {p["id"]: p["metrics"]["unmet_incl_pending"] for p in st["policies"]}
    ref = st["reference"]
    ends["Oracle"] = ref["cum_unmet"] + ref["pending"]
    stored = dict(st["recorded"] or {}) if not st["meta"]["modified"] else {}
    if ref["stored_unmet_incl_pending"] is not None:
        stored["Oracle"] = ref["stored_unmet_incl_pending"]
    return doc, {"end_unmet_incl_pending": ends, "stored_unmet_incl_pending": stored,
                 "what_if": st["trace"]["what_if"], "steps": st["t"]}


def write_gz(path: Path, doc: dict) -> None:
    raw = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode("utf-8")
    with open(path, "wb") as f, gzip.GzipFile(fileobj=f, mode="wb", mtime=0, compresslevel=9) as gz:
        gz.write(raw)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    info = select_backend("auto")
    git = git_info()
    made = time.strftime("%Y-%m-%d %H:%M:%S")
    entries = []
    for spec in ITEMS:
        t0 = time.time()
        doc, facts = record(spec, info)
        path = OUT / f"{spec['id']}.json.gz"
        write_gz(path, doc)
        entry = {k: spec[k] for k in ("id", "label", "description", "scenario", "seed", "policies")}
        entry.update({"reference": "Oracle", "what_if": facts["what_if"], "shock": spec.get("shock"),
                      "backend": doc["backend"], "steps": facts["steps"],
                      "end_unmet_incl_pending": facts["end_unmet_incl_pending"],
                      "stored_unmet_incl_pending": facts["stored_unmet_incl_pending"],
                      "file": path.name, "sha256": library.sha256(path), "bytes": path.stat().st_size,
                      "recorded_at": made, **git})
        entries.append(entry)
        print(f"{path.name}: {path.stat().st_size // 1024} KiB, {facts['steps']} steps, "
              f"end {facts['end_unmet_incl_pending']}, stored {facts['stored_unmet_incl_pending']} "
              f"({time.time() - t0:.0f} s)", flush=True)
    opts = engine.options(info)
    (OUT / "options.json").write_text(json.dumps(opts, indent=1), encoding="utf-8")
    res = results_panel.build()
    res["snapshot"] = {"taken": made, "note": "snapshot of the stored-results panel saved with the demo library; "
                       "in recorded-only mode the result files are not read again"}
    (OUT / "results.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    side = {k: {"file": f"{k}.json", "sha256": library.sha256(OUT / f"{k}.json")} for k in ("options", "results")}
    manifest = {"schema_version": recording.SCHEMA_VERSION, "built": made, "default": "tuning_default",
                "backend": info.active, "fallback": info.fallback, **git, "items": entries, **side}
    library.MANIFEST.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"manifest: {library.MANIFEST} ({len(entries)} sessions, commit {git['commit']}, tree clean: {git['tree_clean']})")


if __name__ == "__main__":
    main()
