"""Latency of one full lock-step tick: ``python -m prototype.benchmark [--backends ortools networkx]``.

Prints a Markdown table; writes nothing.  A "tick" is ``Session.step()`` (all policies, internals read-out
and the per-step frame).  "Request" adds what the server does per click: ``state()`` + JSON encoding, and
for ``http`` the real round trip over loopback.  Refit steps are those where any A1-family forecaster
refitted (the slow steps).  Timings depend on the machine and its load; they are measurements, not limits.
"""
from __future__ import annotations

import argparse
import http.client
import json
import platform
import statistics
import threading
import time

import numpy as np

from prototype import engine
from prototype.registry import select_backend
from prototype.server import make_server

SETS = {2: ("A0", "A1"), 3: ("A0", "A1", "A1_cd"), 5: ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd")}


def _refits(session) -> int:
    n = 0
    for r in session.runs:
        belief = getattr(r.policy, "belief", None)
        core = getattr(belief, "base", belief)
        n += int(getattr(core, "n_refits", 0))
    return n


def pct(x, q):
    return float(np.percentile(x, q)) if len(x) else float("nan")


def tick_times(scenario: str, seed: int, names, backend: str, reference: bool = False):
    s = engine.Session(scenario, seed, names, backend, reference=reference)
    ticks, refit, plain, req = [], [], [], []
    while not s.done:
        before = _refits(s)
        t0 = time.perf_counter()
        s.step()
        dt = (time.perf_counter() - t0) * 1000
        ticks.append(dt)
        (refit if _refits(s) > before else plain).append(dt)
        t1 = time.perf_counter()
        json.dumps(s.state(), allow_nan=False)
        req.append((time.perf_counter() - t1) * 1000)
    return ticks, refit, plain, req


def http_times(names, backend: str, steps: int = 120, reference: bool = True):
    httpd = make_server(0, backend)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]

    def call(path, body):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
        c.request("POST", path, json.dumps(body), {"Content-Type": "application/json"})
        r = c.getresponse()
        data = json.loads(r.read())
        c.close()
        return data
    state = call("/api/reset", {"scenario": "TUNING", "seed": 0, "policies": list(names), "reference": reference})
    rid, out = state["session"]["run_id"], []
    for _ in range(steps):
        t0 = time.perf_counter()
        call("/api/step", {"run_id": rid, "n": 1})
        out.append((time.perf_counter() - t0) * 1000)
    httpd.shutdown()
    httpd.server_close()
    return out


def row(label, x):
    return (f"| {label} | {len(x)} | {statistics.mean(x):.1f} | {statistics.median(x):.1f} | "
            f"{pct(x, 95):.1f} | {max(x):.1f} |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backends", nargs="+", default=["ortools", "networkx"])
    ap.add_argument("--no-http", action="store_true")
    ap.add_argument("--reference", choices=("on", "off", "both"), default="both",
                    help="run the Oracle reference alongside (the server's default is on)")
    a = ap.parse_args(argv)
    print(f"Python {platform.python_version()}, {platform.platform()}\n")
    for backend in a.backends:
        info = select_backend(backend)
        print(f"### Backend {info.active}\n")
        print("| measurement (ms) | n | mean | median | p95 | max |\n|---|---|---|---|---|---|")
        refs = {"on": [True], "off": [False], "both": [False, True]}[a.reference]
        for ref in refs:
            tag = " + Oracle" if ref else ""
            for n, names in SETS.items():
                ticks, refit, plain, req = tick_times("TUNING", 0, names, info.active, ref)
                print(row(f"{n} policies{tag}, TUNING seed 0: tick, all steps", ticks))
                print(row(f"{n} policies{tag}: tick, steps with a forecaster refit", refit))
                print(row(f"{n} policies{tag}: tick, other steps", plain))
                print(row(f"{n} policies{tag}: state() + JSON per request", req))
                if not a.no_http:
                    print(row(f"{n} policies{tag}: HTTP step request, 120 steps", http_times(names, info.active, reference=ref)))
            ticks, refit, plain, req = tick_times("SHOCK_PLUS_DRIFT", 8, SETS[5], info.active, ref)
            print(row(f"5 policies{tag}, SHOCK_PLUS_DRIFT seed 8: tick, all steps", ticks))
            print(row(f"5 policies{tag}, SHOCK_PLUS_DRIFT seed 8: tick, refit steps", refit))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
