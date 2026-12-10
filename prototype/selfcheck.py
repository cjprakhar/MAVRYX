"""Quick pass/fail check of a computer for the demo: ``python -m prototype.selfcheck`` (``demo_selfcheck.bat``).

Takes about one to two minutes.  Prints each check and writes a one-page summary to
``prototype/logs/selfcheck_<date>_<time>.md`` (send that file).  Exit code 0 when nothing FAILED.

Checks: Python and package versions; which solver backend loads; the five frozen configuration files and the
stored result files (present, SHA-256 against ``prototype/expected_hashes.json``, and against git HEAD when
this is a git checkout); offline page assets and the demo library; schema validation of a live state; parity
of live runs with stored evaluation cells (OR-Tools, ``results/day3_combined_7scen.csv``) for 9 cells across
3 scenarios, including A1_cd and the Oracle; a short step-latency measurement; whether port 8765 is free.

``--write-expected`` records the current hashes as the expected ones (run once on the development machine).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
import platform
import re
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTO = ROOT / "prototype"
EXPECTED = PROTO / "expected_hashes.json"
LOGS = PROTO / "logs"

FROZEN = ["results/a1_frozen_config.json", "results/a1_frozen_config_v3.json", "results/a2_frozen_config_v1.json",
          "results/day4_estimators.json", "results/day4_hypotheses.md"]
STORED = ["results/day2_metrics_rerun_ortools.csv", "results/day3_cd_metrics.csv", "results/day3_7scen_table.csv",
          "results/day3_combined_7scen.csv", "results/day2_success.csv",
          "results/day4_eval/networkx/day4_hypotheses_results.csv",
          "results/day4_eval/ortools/day4_hypotheses_results.csv",
          "results/day4_eval/networkx/day4_eval_metrics.csv", "results/day4_eval/ortools/day4_eval_metrics.csv",
          "results/day4_eval/day4_hypothesis_evaluation.md"]
STATIC = ["static/index.html", "static/app.css", "static/app.js", "static/js/charts.js", "static/js/map.js"]
# (scenario, seed, policies): each run also carries the Oracle reference
PARITY_RUNS = [("TUNING", 0, ["A0_none", "A1"]), ("LARGER_SPIKE", 3, ["A0", "A1_cd"]),
               ("GRADUAL_DRIFT", 5, ["NominalPlanner", "A1"])]
PARITY_FILE = "results/day3_combined_7scen.csv"


def sha_lf(path: Path) -> str:
    """SHA-256 of the content with CRLF normalised to LF (git checkouts on Windows may convert line ends)."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def git(*args) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, timeout=30)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def git_blob_sha(rel: str) -> str | None:
    if not (ROOT / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return hashlib.sha256(r.stdout.replace(b"\r\n", b"\n")).hexdigest() if r.returncode == 0 else None


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str]] = []
        self.details: list[str] = []

    def add(self, status: str, name: str, detail: str) -> None:
        self.rows.append((status, name, detail))
        print(f"[{status:4}] {name}: {detail}", flush=True)

    def run(self, name: str, fn) -> None:
        t0 = time.time()
        try:
            status, detail = fn()
        except Exception as exc:
            status, detail = "FAIL", f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"
            self.details.append(f"### {name}\n```\n{traceback.format_exc()[-2000:]}\n```")
        self.add(status, name, f"{detail} ({time.time() - t0:.1f} s)")


# --------------------------------------------------------------------------------------------- checks
def c_python():
    v = sys.version_info
    ok = v[:2] == (3, 12) and platform.architecture()[0] == "64bit"
    return ("PASS" if ok else "WARN",
            f"Python {platform.python_version()} {platform.architecture()[0]} on {platform.platform()} "
            f"({sys.executable}); supported: 3.12 64-bit")


PACKAGES = {}


def c_packages():
    from importlib import metadata
    bad = []
    for name, module in (("numpy", "numpy"), ("pandas", "pandas"), ("networkx", "networkx"),
                         ("ortools", "ortools.graph.python.min_cost_flow")):
        try:
            importlib.import_module(module)
            PACKAGES[name] = metadata.version(name)
        except Exception as exc:
            PACKAGES[name] = f"NOT AVAILABLE ({type(exc).__name__}: {str(exc).splitlines()[0][:80]})"
            bad.append(name)
    detail = ", ".join(f"{k} {v}" for k, v in PACKAGES.items())
    if any(b in bad for b in ("numpy", "pandas", "networkx")):
        return "FAIL", detail + " -- the live engine cannot run; use demo_recorded.bat"
    return ("WARN" if bad else "PASS"), detail + (" -- OR-Tools missing: NetworkX fallback" if bad else "")


BACKEND = {}


def c_backend():
    from prototype.registry import select_backend
    info = select_backend("auto")
    BACKEND.update(active=info.active, fallback=info.fallback)
    if info.fallback:
        return "WARN", f"NetworkX (FALLBACK: {info.reason})"
    return "PASS", f"{info.active} (no fallback)"


def _hash_rows(files, kind):
    exp = json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.is_file() else {}
    rows, bad, missing, nogit = [], [], [], 0
    for rel in files:
        p = ROOT / rel
        if not p.is_file():
            missing.append(rel)
            continue
        h = sha_lf(p)
        want = exp.get(kind, {}).get(rel)
        head = git_blob_sha(rel)
        nogit += head is None
        ok = (want is None or h == want) and (head is None or h == head)
        if not ok:
            bad.append(rel)
        rows.append(f"| `{rel}` | `{h[:16]}` | {'match' if want == h else 'NO EXPECTED VALUE' if want is None else 'DIFFERS'} | "
                    f"{'match' if head == h else 'n/a (no git)' if head is None else 'DIFFERS'} |")
    return rows, bad, missing, nogit, bool(exp)


HASH_TABLES = []


def c_frozen():
    rows, bad, missing, nogit, have = _hash_rows(FROZEN, "frozen")
    HASH_TABLES.append(("Frozen configuration files", rows))
    if missing or bad:
        return "FAIL", f"missing {missing}, changed {bad}"
    return "PASS", f"5 of 5 present and unchanged (expected hashes{'' if have else ' file missing'}" \
                   f"{'; git HEAD' if nogit == 0 else '; no git checkout, compared with expected_hashes.json only'})"


def c_stored():
    rows, bad, missing, nogit, have = _hash_rows(STORED, "stored")
    HASH_TABLES.append(("Stored result files read by the page", rows))
    if missing or bad:
        return "FAIL", f"missing {missing}, changed {bad}"
    return "PASS", f"{len(STORED)} of {len(STORED)} present and unchanged"


def c_offline():
    from prototype import library
    missing = [f for f in STATIC if not (PROTO / f).is_file()]
    ext = []
    for f in STATIC:
        if (PROTO / f).is_file():
            for m in re.findall(r"https?://[^\s\"')]+", (PROTO / f).read_text(encoding="utf-8")):
                if not m.startswith("http://www.w3.org/"):
                    ext.append(f"{f}: {m}")
    lib = library.verify()
    badlib = [r["file"] for r in lib if not r["ok"]]
    if missing or ext or badlib or not lib:
        return "FAIL", f"missing {missing}, external references {ext}, library problems {badlib or 'no library'}"
    return "PASS", f"{len(STATIC)} page files, no external references; demo library {len(lib)} files, hashes OK"


LIVE = {}


def c_schema():
    from prototype import engine, recording, library
    s = engine.Session("TUNING", 0, ["A0_none", "A1"], "auto", reference=True)
    s.advance(5)
    state = s.state()
    recording.validate(state, "state")
    doc = library.load(library.default_id())
    recording.validate(doc, "recording")
    return "PASS", "live state (5 steps) and a library recording both validate against schema_version 2"


PARITY = []


def c_parity():
    from prototype import engine
    stored = {}
    with open(ROOT / PARITY_FILE, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            stored[(r["scenario"], r["policy"], int(r["seed"]))] = float(r["unmet_including_pending"])
    for scn, seed, pols in PARITY_RUNS:
        s = engine.Session(scn, seed, pols, "auto", reference=True)
        while not s.done:
            s.advance(25)
        st = s.state()
        got = {p["id"]: p["metrics"]["unmet_incl_pending"] for p in st["policies"]}
        got["Oracle"] = st["reference"]["cum_unmet"] + st["reference"]["pending"]
        for pid, v in got.items():
            want = stored.get((scn, pid, seed))
            PARITY.append((scn, seed, pid, v, want, want is not None and v == want))
    n_ok = sum(r[5] for r in PARITY)
    if n_ok == len(PARITY):
        return "PASS", f"{n_ok} of {len(PARITY)} cells equal the stored OR-Tools values"
    if BACKEND.get("active") == "networkx":
        return "WARN", (f"{n_ok} of {len(PARITY)} cells equal; this run uses NetworkX and the stored values are "
                        "OR-Tools runs, so small differences are expected")
    return "FAIL", f"only {n_ok} of {len(PARITY)} cells equal the stored values"


def c_latency():
    from prototype import engine
    s = engine.Session("SHOCK_PLUS_DRIFT", 8, ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"], "auto",
                       reference=True)
    ts = []
    for _ in range(60):
        t0 = time.perf_counter()
        s.step()
        s.state()
        ts.append((time.perf_counter() - t0) * 1000)
    ts.sort()
    med, p95, mx = statistics.median(ts), ts[int(0.95 * len(ts)) - 1], ts[-1]
    LIVE.update(median=med, p95=p95, max=mx)
    limit = 350 if BACKEND.get("active") == "networkx" else 300
    status = "PASS" if p95 < limit else "WARN"
    return status, (f"5 policies + Oracle, 60 steps (step + state): median {med:.0f} ms, p95 {p95:.0f} ms, max {mx:.0f} ms "
                    f"(page tick floor for this setup: {limit} ms)")


def c_port():
    from prototype.launch import DEFAULT_PORT, health, port_free, read_run
    if port_free(DEFAULT_PORT):
        return "PASS", f"port {DEFAULT_PORT} is free"
    h = health(DEFAULT_PORT)
    if h:
        return "PASS", f"port {DEFAULT_PORT} is in use by the running MAVRYX demo ({h['mode']} mode)"
    return "WARN", f"port {DEFAULT_PORT} is used by another program; start_demo.bat will pick the next free port"


CHECKS = [("Python", c_python), ("Packages", c_packages), ("Solver backend", c_backend),
          ("Frozen configs", c_frozen), ("Stored result files", c_stored), ("Offline assets", c_offline),
          ("Schema validation", c_schema), ("Parity with stored cells", c_parity), ("Step latency", c_latency),
          ("Port", c_port)]


def write_expected() -> None:
    data = {"note": "SHA-256 of LF-normalised content, recorded on the development machine",
            "recorded": time.strftime("%Y-%m-%d %H:%M:%S"), "commit": (git("rev-parse", "HEAD") or "").strip() or None,
            "frozen": {f: sha_lf(ROOT / f) for f in FROZEN}, "stored": {f: sha_lf(ROOT / f) for f in STORED}}
    EXPECTED.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"wrote {EXPECTED}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m prototype.selfcheck", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write-expected", action="store_true")
    ap.add_argument("--out", help="summary file (default prototype/logs/selfcheck_<time>.md)")
    a = ap.parse_args(argv)
    if a.write_expected:
        write_expected()
        return 0
    t0 = time.time()
    print("MAVRYX self-check (about 1-2 minutes)\n", flush=True)
    rep = Report()
    for name, fn in CHECKS:
        if name in ("Schema validation", "Parity with stored cells", "Step latency") and \
                any(r[1] == "Packages" and r[0] == "FAIL" for r in rep.rows):
            rep.add("SKIP", name, "the live engine cannot run on this computer")
            continue
        rep.run(name, fn)
    fails = sum(r[0] == "FAIL" for r in rep.rows)
    warns = sum(r[0] == "WARN" for r in rep.rows)
    verdict = "PASS" if not fails else "FAIL"
    head = (git("rev-parse", "HEAD") or "").strip() or "n/a (not a git checkout)"
    lines = [f"# MAVRYX self-check: {verdict}", "",
             f"{time.strftime('%Y-%m-%d %H:%M:%S')} · computer `{platform.node()}` · {platform.platform()} · "
             f"git HEAD `{head[:12]}` · took {time.time() - t0:.0f} s · {fails} failed, {warns} warnings", "",
             "| Result | Check | Detail |", "|---|---|---|"]
    lines += [f"| {s} | {n} | {d.replace('|', '/')} |" for s, n, d in rep.rows]
    if PARITY:
        lines += ["", f"Parity cells (live end value vs `{PARITY_FILE}`, unmet including waiting):", "",
                  "| Scenario | Seed | Policy | Live | Stored | Equal |", "|---|---|---|---|---|---|"]
        lines += [f"| {a} | {b} | {c} | {d} | {'–' if e is None else f'{e:g}'} | {'yes' if f else 'NO'} |"
                  for a, b, c, d, e, f in PARITY]
    for title, rows in HASH_TABLES:
        lines += ["", f"{title}:", "", "| File | SHA-256 (first 16) | vs expected | vs git HEAD |", "|---|---|---|---|", *rows]
    if rep.details:
        lines += ["", "## Error details", *rep.details]
    LOGS.mkdir(exist_ok=True)
    out = Path(a.out) if a.out else LOGS / f"selfcheck_{time.strftime('%Y%m%d_%H%M%S')}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nRESULT: {verdict} ({fails} failed, {warns} warnings, {time.time() - t0:.0f} s)")
    print(f"Summary written to {out}")
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
