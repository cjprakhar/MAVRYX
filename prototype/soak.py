"""Soak tests for the demonstration server and page (``python -m prototype.soak``).

Five cases, each counting what it did and failing loudly on the first inconsistency:

1. ``sessions``   50 consecutive full sessions over HTTP (evaluated scenarios in turn, seeds 0-29), each run
                  to the end, then state + export; end values checked against the stored OR-Tools runs
                  (policies and the Oracle reference) whenever the stored cell exists.
2. ``long``       one long run with all 5 policies plus the Oracle, one step per request; latency recorded.
3. ``two_tabs``   two browser tabs on the same server, one playing while the other steps and resets.
4. ``clicks``     rapid random Start/Pause/Resume/Step/Reset clicking in one tab.
5. ``roundtrip``  repeated export -> import -> replay to the end; replayed values equal the live ones.

Cases 3 and 4 need Edge or Chrome and are skipped (and reported as skipped) without one.
The summary is printed and written to ``prototype/logs/soak_<time>.json``; the server's request log goes
to ``prototype/logs/soak_server.log``.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from prototype import cdp
from prototype.registry import select_backend
from prototype.server import LOG_DIR, make_server

IDLE = "window.MAVRYX && MAVRYX.state && !MAVRYX.ui.busy && !MAVRYX.ui.playing && !MAVRYX.ui.seeking"
ALL5 = ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]


class SoakFailure(AssertionError):
    pass


def check(cond, msg):
    if not cond:
        raise SoakFailure(msg)


class Client:
    """Plain HTTP client for the local server; counts requests and status codes."""

    def __init__(self, port: int) -> None:
        self.base = f"http://127.0.0.1:{port}"
        self.requests = 0
        self.status: dict[int, int] = {}

    def call(self, path: str, body=None, expect=200, timeout=300):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data=data, method="GET" if body is None else "POST",
                                     headers={"Content-Type": "application/json"} if data else {})
        self.requests += 1
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                code, payload = r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            code, payload = e.code, json.loads(e.read() or b"{}")
        self.status[code] = self.status.get(code, 0) + 1
        check(code == expect, f"{path}: HTTP {code} (expected {expect}): {payload.get('error')}")
        return payload


# --------------------------------------------------------------------------------------------- cases
def case_sessions(c: Client, n: int = 50) -> dict:
    scen = [s["name"] for s in c.call("/api/options")["scenarios"] if s["evaluated"]]
    stored_checks = oracle_checks = steps = 0
    for i in range(n):
        scenario, seed = scen[i % len(scen)], i % 30
        S = c.call("/api/reset", {"scenario": scenario, "seed": seed, "policies": ["A0_none", "A1"]})
        while not S["done"]:
            S = c.call("/api/step", {"run_id": S["session"]["run_id"], "n": 25})
        H = S["meta"]["horizon"]
        check(S["t"] == H and all(len(p["series"]) == H for p in S["policies"]), f"session {i}: incomplete series")
        check(len(S["reference"]["series"]) == H, f"session {i}: Oracle series incomplete")
        steps += H
        for p in S["policies"]:
            if S["recorded"] and S["recorded"].get(p["id"]) is not None:
                check(p["metrics"]["unmet_incl_pending"] == S["recorded"][p["id"]],
                      f"{scenario} seed {seed} {p['id']}: {p['metrics']['unmet_incl_pending']} != stored {S['recorded'][p['id']]}")
                stored_checks += 1
        R = S["reference"]
        if R["stored_unmet_incl_pending"] is not None:
            check(R["cum_unmet"] + R["pending"] == R["stored_unmet_incl_pending"],
                  f"{scenario} seed {seed} Oracle: {R['cum_unmet'] + R['pending']} != stored {R['stored_unmet_incl_pending']}")
            oracle_checks += 1
        doc = c.call("/api/export")
        check(len(doc["frames"]) == H + 1, f"session {i}: export has {len(doc['frames'])} frames")
    return {"sessions": n, "steps": steps, "stored_policy_cells_equal": stored_checks, "stored_oracle_cells_equal": oracle_checks}


def case_long(c: Client, scenario: str = "LONG_HORIZON_REPEATED", seed: int = 0) -> dict:
    S = c.call("/api/reset", {"scenario": scenario, "seed": seed, "policies": ALL5})
    lat = []
    while not S["done"]:
        t0 = time.perf_counter()
        S = c.call("/api/step", {"run_id": S["session"]["run_id"], "n": 1})
        lat.append((time.perf_counter() - t0) * 1000)
    H = S["meta"]["horizon"]
    check(S["t"] == H and len(S["policies"]) == 5, "long run incomplete")
    R = S["reference"]
    if R["stored_unmet_incl_pending"] is not None:
        check(R["cum_unmet"] + R["pending"] == R["stored_unmet_incl_pending"], "long run: Oracle differs from stored")
    lat.sort()
    return {"scenario": scenario, "seed": seed, "policies": 5, "reference": "Oracle", "steps": H,
            "step_ms_median": round(statistics.median(lat), 1), "step_ms_p95": round(lat[int(0.95 * len(lat)) - 1], 1),
            "step_ms_max": round(lat[-1], 1),
            "stored_equal": {p["id"]: p["metrics"]["unmet_incl_pending"] == S["recorded"].get(p["id"])
                             for p in S["policies"] if S["recorded"] and S["recorded"].get(p["id"]) is not None}}


def case_roundtrip(c: Client, n: int = 30) -> dict:
    compared = 0
    for i in range(n):
        S = c.call("/api/reset", {"scenario": "TUNING", "seed": i % 30, "policies": ["A0_none", "A1", "A1_cd"]})
        S = c.call("/api/step", {"run_id": S["session"]["run_id"], "n": 25})
        S = c.call("/api/step", {"run_id": S["session"]["run_id"], "n": 15})
        if i % 3 == 0:                                      # every third cycle carries a what-if shock
            S = c.call("/api/shock", {"run_id": S["session"]["run_id"], "zones": ["B"], "multiplier": 3,
                                      "start": S["t"], "duration": 10})
        S = c.call("/api/step", {"run_id": S["session"]["run_id"], "n": 25})
        live = S
        doc = c.call("/api/export")
        R = c.call("/api/import", {"recording": json.loads(json.dumps(doc))})
        check(R["kind"] == "recorded" and R["t"] == 0, "import did not start a replay at step 0")
        while R["t"] < live["t"]:
            R = c.call("/api/step", {"run_id": R["session"]["run_id"], "n": 7})
        check(R["t"] == live["t"] and R["done"], "replay did not end where the recording ends")
        for rp, lp in zip(R["policies"], live["policies"]):
            for key in ("metrics", "zones", "series", "internals", "calibration", "why", "allocation"):
                check(rp[key] == lp[key], f"cycle {i}: replay differs in {rp['id']}.{key}")
                compared += 1
        check(R["reference"]["series"] == live["reference"]["series"], f"cycle {i}: replay Oracle differs")
        check(R["trace"]["what_if"] == live["trace"]["what_if"], f"cycle {i}: what-if flag lost")
    return {"cycles": n, "with_whatif": len(range(0, n, 3)), "fields_compared_equal": compared}


def _page(browser, port, tab=None):
    p = tab or browser.open()
    p.viewport(1366, 768)
    p.navigate(f"http://127.0.0.1:{port}/")
    p.wait(IDLE, 60, "first state")
    return p


def case_two_tabs(exe: str, port: int, rounds: int = 25) -> dict:
    b = cdp.Browser(exe, 1366, 768)
    try:
        a = _page(b, port)
        z = _page(b, port, b.new_tab())
        conflicts = steps_b = resets_b = 0

        def use(tab):                                   # a person switches tabs before clicking in one
            tab.call("Page.bringToFront")
            return tab
        for r in range(rounds):
            use(a).click("#reset"); a.wait(IDLE, 60)
            a.click("#start")
            a.wait("MAVRYX.state.t >= 2", 30, "tab A running")
            use(z).click("#reset"); z.wait(IDLE, 60); resets_b += 1    # tab B takes over while A keeps playing
            a.wait("!document.getElementById('alert').hidden || !MAVRYX.ui.playing", 60, "tab A notices")
            if a.visible("#alert"):
                conflicts += 1
                check("Press Reset" in a.text("#alert-text"), "tab A: conflict message without a way out")
            a.wait(IDLE, 60)
            for _ in range(3):
                if z.click("#step"):
                    z.wait(IDLE, 60); steps_b += 1
            check(a.eval("MAVRYX.state.session.run_id") <= z.eval("MAVRYX.state.session.run_id"), "tabs out of order")
        use(a).click("#reset"); a.wait(IDLE, 60)
        use(z).click("#step"); z.wait(IDLE, 60)                         # B is now stale: reports, recovers
        errors = a.errors + z.errors
        check(errors == [], f"page errors: {errors}")
        return {"rounds": rounds, "conflicts_reported_in_tab_A": conflicts, "tab_B_resets": resets_b,
                "tab_B_steps": steps_b, "page_errors": 0}
    finally:
        b.close()


def case_clicks(exe: str, port: int, clicks: int = 400, seed: int = 1) -> dict:
    rng = random.Random(seed)
    b = cdp.Browser(exe, 1366, 768)
    try:
        p = _page(b, port)
        buttons = ["#start", "#pause", "#resume", "#step", "#reset"]
        weights = [3, 3, 3, 5, 1]
        enabled = {k: 0 for k in buttons}
        ignored = 0
        for _ in range(clicks):
            sel = rng.choices(buttons, weights)[0]
            if p.click(sel):
                enabled[sel] += 1
            else:
                ignored += 1
            time.sleep(rng.uniform(0, 0.06))
        p.click("#pause")
        p.wait(IDLE, 120, "idle after the clicking")
        S = p.eval("MAVRYX.state")
        check(all(len(x["series"]) == S["t"] for x in S["policies"]), "series length differs from t")
        check(len(S["reference"]["series"]) == S["t"], "Oracle series length differs from t")
        check(not S["failed"] and not p.visible("#alert"), f"page left in an error state: {p.text('#alert-text')}")
        check(p.errors == [], f"page errors: {p.errors}")
        p.click("#step"); p.wait(IDLE, 60)                              # still works afterwards
        return {"clicks": clicks, "acted_on": enabled, "ignored_disabled": ignored, "final_t": S["t"], "page_errors": 0}
    finally:
        b.close()


# --------------------------------------------------------------------------------------------- driver
def run(repeat: int = 1, cases=("sessions", "long", "two_tabs", "clicks", "roundtrip"), sessions: int = 50,
        browser: str | None = None) -> dict:
    found = cdp.find_browsers()
    exe = browser or (found[0][1] if found else None)
    srv = make_server(0, select_backend("auto"), log_path=LOG_DIR / "soak_server.log")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    out = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "backend": srv.app.backend_info.active,
           "browser": exe, "repeat": repeat, "runs": []}
    try:
        for k in range(repeat):
            c = Client(port)
            res = {}
            for name in cases:
                t0 = time.time()
                if name in ("two_tabs", "clicks") and not exe:
                    res[name] = {"skipped": "no headless browser found"}
                    continue
                if name == "sessions":
                    res[name] = case_sessions(c, sessions)
                elif name == "long":
                    res[name] = case_long(c)
                elif name == "roundtrip":
                    res[name] = case_roundtrip(c)
                elif name == "two_tabs":
                    res[name] = case_two_tabs(exe, port)
                elif name == "clicks":
                    res[name] = case_clicks(exe, port, seed=k + 1)
                res[name]["seconds"] = round(time.time() - t0, 1)
                res[name]["passed"] = True
                print(f"  run {k + 1} {name}: {json.dumps(res[name])}", flush=True)
            res["http"] = {"requests": c.requests, "status": c.status}
            out["runs"].append(res)
    finally:
        srv.shutdown(); srv.server_close()
    text = (LOG_DIR / "soak_server.log").read_text(encoding="utf-8")
    out["server_log"] = {"path": "prototype/logs/soak_server.log", "tracebacks": text.count("Traceback"),
                         "disconnects": text.count("disconnected")}
    out["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--cases", default="sessions,long,two_tabs,clicks,roundtrip")
    ap.add_argument("--sessions", type=int, default=50)
    ap.add_argument("--browser")
    a = ap.parse_args()
    out = run(a.repeat, tuple(a.cases.split(",")), a.sessions, a.browser)
    path = LOG_DIR / f"soak_{time.strftime('%Y%m%d_%H%M%S')}.json"
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"all soak cases passed; summary in {path}")


if __name__ == "__main__":
    main()
