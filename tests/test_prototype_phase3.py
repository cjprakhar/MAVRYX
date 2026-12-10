"""Server-side additions for the Step 3 page (no browser needed): default session, scenario flags, tick
floors, what-if shock with a chosen start step, and static file serving."""
from __future__ import annotations

import http.client
import json
import threading

import numpy as np
import pytest

from prototype import engine, overlay
from prototype.registry import ortools_available
from prototype.server import STATIC, make_server, static_file

BACKEND = "ortools" if ortools_available() else "networkx"


@pytest.fixture(scope="module")
def server():
    httpd = make_server(0, BACKEND)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield httpd
    httpd.shutdown(); httpd.server_close()


def call(server, method, path, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=120)
    conn.request(method, path, None if body is None else json.dumps(body),
                 {"Content-Type": "application/json"} if body is not None else {})
    res = conn.getresponse()
    raw = res.read()
    ctype = res.getheader("Content-Type", "")
    conn.close()
    return res.status, (json.loads(raw) if ctype.startswith("application/json") else raw), ctype


def test_page_opens_on_tuning_with_a0_none_and_a1(server):
    status, st, _ = call(server, "GET", "/api/state")
    assert status == 200
    assert st["meta"]["scenario"] == "TUNING" and st["meta"]["seed"] == 0
    assert [p["id"] for p in st["policies"]] == ["A0_none", "A1"]


def test_options_flag_evaluated_scenarios_and_tick_floors(server):
    _, opts, _ = call(server, "GET", "/api/options")
    evaluated = {s["name"] for s in opts["scenarios"] if s["evaluated"]}
    assert evaluated == {"TUNING", "LARGER_SPIKE", "MULTI_ZONE_SIMULTANEOUS", "COLLAPSE", "GRADUAL_DRIFT",
                         "SHOCK_PLUS_DRIFT", "LONG_HORIZON_REPEATED"}
    assert "NO_SHOCK" not in evaluated
    assert opts["tick_ms"] == {"two_policies": 200, "three_to_five_policies": 300, "networkx": 350}
    assert opts["ui_default"] == {"scenario": "TUNING", "seed": 0, "policies": ["A0_none", "A1"]}


def test_shock_with_a_future_start_changes_only_that_window():
    s = engine.Session("TUNING", 4, ("A0_none", "A1"), BACKEND)
    s.advance(10)
    before = s.trace.counts.copy()
    rec = s.inject_shock(["C"], 3.0, 5, start=30)
    after = s.trace.counts
    z = 2
    assert rec["start"] == 30 and rec["end"] == 34
    changed = np.argwhere(after != before)
    assert all(30 <= r < 35 and c == z for r, c in changed)
    assert (after[:30] == before[:30]).all() and (after[35:] == before[35:]).all()
    # same draws as an overlay applied directly at that start (independent per-cell stream)
    trace = engine.make_trace(engine.scenarios()["TUNING"], 4)
    overlay.apply_whatif_shock(trace, 4, ["C"], 3.0, 5, 30)
    assert (trace.counts == after).all()
    meta = s.state()["meta"]
    assert meta["shocks"][-1] == {"kind": "SPIKE", "zones": ["C"], "start": 30, "end": 34, "multiplier": 3.0,
                                  "holds": False, "injected": True}


@pytest.mark.parametrize("start", [5, 9, -1, 200, 12.0, True, "20"])
def test_shock_start_in_the_past_or_invalid_is_refused(start):
    s = engine.Session("TUNING", 4, ("A0_none", "A1"), BACKEND)
    s.advance(10)
    before = s.trace.counts.copy()
    with pytest.raises(ValueError):
        s.inject_shock(["C"], 3.0, 5, start=start)
    assert (s.trace.counts == before).all() and s.overlays == []


def test_server_passes_the_start_step(server):
    _, st, _ = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 2, "policies": ["A0_none", "A1"]})
    rid = st["session"]["run_id"]
    _, st, _ = call(server, "POST", "/api/step", {"run_id": rid, "n": 3})
    status, st, _ = call(server, "POST", "/api/shock", {"run_id": rid, "zones": ["F"], "multiplier": 2.5,
                                                        "duration": 4, "start": 12})
    assert status == 200 and st["trace"]["overlays"][0]["start"] == 12 and st["meta"]["modified"]
    status, err, _ = call(server, "POST", "/api/shock", {"run_id": rid, "zones": ["F"], "multiplier": 2.5,
                                                         "duration": 4, "start": 1})
    assert status == 400 and "start step" in err["error"]


@pytest.mark.parametrize("path,marker,ctype", [
    ("/", b"MAVRYX", "text/html"), ("/index.html", b"<script src=\"app.js\">", "text/html"),
    ("/app.js", b"function render", "text/javascript"), ("/app.css", b":root", "text/css"),
    ("/js/charts.js", b"MX.lineChart", "text/javascript"), ("/js/map.js", b"MX.drawMap", "text/javascript")])
def test_static_files_are_served(server, path, marker, ctype):
    status, body, got = call(server, "GET", path)
    assert status == 200 and marker in body and got.startswith(ctype)


@pytest.mark.parametrize("path", ["/../engine.py", "/js/../../server.py", "/..\\server.py", "/schema/x.json",
                                  "/missing.js", "/fixtures/state_live_a0_a1_a1cd_step100.json", "/%2e%2e/engine.py"])
def test_static_serving_stays_inside_the_folder(server, path):
    status, _, _ = call(server, "GET", path)
    assert status == 404
    assert static_file(path) is None


def test_page_loads_nothing_from_the_internet():
    """No http(s) URL to another host, no CDN, no web font in any served file."""
    for f in STATIC.rglob("*"):
        if f.suffix in (".html", ".js", ".css"):
            text = f.read_text(encoding="utf-8")
            assert "http://" not in text and "https://" not in text, f
            assert "@import" not in text and "fonts.googleapis" not in text, f
