"""Tests for the interactive demonstration (``prototype/``).

The demonstration is a presentation layer, so the main property tested here is that a live lock-step run
gives the same result as the research runner on the same scenario, seed and backend.
"""
from __future__ import annotations

import http.client
import json
import sys
import threading
from pathlib import Path

import numpy as np
import pytest

from environment.simulation import Simulator
from evaluation.experiments import make_trace, run_episode
from optimization.coordinator import ortools_available
from prototype import engine
from prototype.registry import select_backend
from prototype.server import make_server

ROOT = Path(__file__).resolve().parent.parent
BACKEND = "ortools" if ortools_available() else "networkx"
needs_ortools = pytest.mark.skipif(not ortools_available(), reason="recorded values are OR-Tools runs")
SPIKE_ONSET = 90                      # SHOCK_PLUS_DRIFT


def finish(session: engine.Session) -> engine.Session:
    while not session.done:
        session.advance(25)
    return session


def unmet(run: engine.PolicyRun) -> int:
    return run.snapshot()["metrics"]["unmet_incl_pending"]


@pytest.fixture(scope="module")
def full_run() -> engine.Session:
    return finish(engine.Session("SHOCK_PLUS_DRIFT", 18, ("A0", "A1"), BACKEND))


# ------------------------------------------------------------------------------------ same algorithms
@pytest.mark.parametrize("name", ["A0", "A1"])
def test_live_run_equals_research_runner(full_run, name):
    scenario = engine.scenarios()["SHOCK_PLUS_DRIFT"]
    reference = run_episode(engine.build_policy(name, BACKEND), scenario, 18)
    live = full_run.run("A1") if name == "A1" else full_run.run("A0")
    result = live.sim.result()
    from evaluation.metrics import compute_metrics
    ours = compute_metrics(result)
    for key in ("total_requests", "requests_served", "unmet_demand", "unmet_including_pending",
                "dispatch_trips", "reposition_trips"):
        assert ours[key] == reference.metrics[key], key


@needs_ortools
@pytest.mark.parametrize("scenario,seed", [("SHOCK_PLUS_DRIFT", 8), ("LARGER_SPIKE", 0)])
def test_live_run_reproduces_recorded_results(scenario, seed):
    recorded = engine.recorded_run(scenario, seed)
    if recorded is None:
        pytest.skip("recorded results file is not present")
    session = finish(engine.Session(scenario, seed, ("A0", "A1"), "ortools"))
    assert unmet(session.run("A1")) == recorded["A1"]
    assert unmet(session.run("A0")) == recorded["A0"]


def test_solver_never_fell_back(full_run):
    assert full_run.run("A1").policy.coordinator.n_fallbacks == 0


# ------------------------------------------------------------------------------- identical conditions
def test_both_policies_share_demand_layout_and_constraints(full_run):
    a, b = full_run.run("A0"), full_run.run("A1")
    assert a.initial == b.initial
    assert a.sim._trace.counts is b.sim._trace.counts
    assert a.sim.config == b.sim.config
    scenario = engine.scenarios()["SHOCK_PLUS_DRIFT"]
    assert np.array_equal(full_run.trace.counts, make_trace(scenario, 18).counts)


def test_reset_is_reproducible(full_run):
    again = finish(engine.Session("SHOCK_PLUS_DRIFT", 18, ("A0", "A1"), BACKEND))
    first, second = full_run.state(), again.state()
    assert first["demand"] == second["demand"]
    for one, two in zip(first["policies"], second["policies"]):
        assert one["id"] == two["id"] and one["series"] == two["series"]


def test_shown_trips_match_simulator_counts(full_run):
    for run in full_run.runs:
        assert sum(p["kind"] == "dispatch" for p in run.trips) == run.sim.dispatch_trips
        assert sum(p["kind"] == "reposition" for p in run.trips) == run.sim.reposition_trips
        assert sum(s["unmet"] for s in run.series) == run.snapshot()["metrics"]["unmet"]


def test_fleet_is_conserved_at_every_step():
    session = engine.Session("TUNING", 3, ("NominalPlanner", "A1"), BACKEND)
    for _ in range(40):
        session.step()
        for run in session.runs:
            zones = run.snapshot()["zones"]
            assert sum(map(sum, (zones["idle"], zones["travelling"], zones["serving"]))) == 20


def test_state_is_json_and_explanation_comes_from_the_policy():
    session = engine.Session("SHOCK_PLUS_DRIFT", 8, ("A0", "A1"), BACKEND)
    session.advance(25)
    session.advance(25)
    state = session.state()
    json.dumps(state, allow_nan=False)
    explain = state["policies"][1]["internals"]
    assert explain["step"] == session.t - 1
    assert [z["zone"] for z in explain["zones"]] == list("ABCDEFGH")
    assert explain["move_penalty"] == session.run("A1").policy.coordinator.cfg.move_cost
    for zone in explain["zones"]:
        assert 0.0 <= zone["reliability"] <= 1.0
        for horizon in zone["horizons"]:
            assert horizon["lo"] <= horizon["hi"]
            assert horizon["bids"] == sorted(horizon["bids"], reverse=True)   # diminishing value


# --------------------------------------------------------------------------------------------- shocks
def test_run_to_shock_stops_before_the_onset_step():
    session = engine.Session("SHOCK_PLUS_DRIFT", 8, ("A0", "A1"), BACKEND)
    while not session.advance(25, "shock"):
        pass
    assert session.t == SPIKE_ONSET


def test_injected_shock_keeps_the_past_and_changes_the_future_for_both():
    session = engine.Session("NO_SHOCK", 3, ("A0", "A1"), BACKEND)
    session.advance(10)
    before = session.trace.counts.copy()
    session.inject_shock(["H"], 8.0, 40)
    after = session.trace.counts
    assert np.array_equal(before[:10], after[:10])
    assert after[10:50, 7].sum() > before[10:50, 7].sum()
    assert session.run("A0").sim._trace.counts is session.run("A1").sim._trace.counts
    state = session.state()
    assert state["meta"]["modified"] and state["recorded"] is None
    finish(session)
    for run in session.runs:                                    # the added demand reached both simulators
        assert run.snapshot()["metrics"]["requests"] == session.trace.counts.sum()


@pytest.mark.parametrize("zones,multiplier,duration", [
    ([], 6, 10), (["Z"], 6, 10), (["A"], 1.0, 10), (["A"], 16, 10), (["A"], float("nan"), 10), (["A"], 6, 0)])
def test_invalid_shocks_are_rejected_without_changing_demand(zones, multiplier, duration):
    session = engine.Session("NO_SHOCK", 0, ("A0", "A1"), BACKEND)
    before = session.trace.counts.copy()
    with pytest.raises(ValueError):
        session.inject_shock(zones, multiplier, duration)
    assert np.array_equal(before, session.trace.counts)


@pytest.mark.parametrize("kwargs", [{"scenario": "nope"}, {"policies": ["A9"]}, {"seed": -1}, {"seed": 1.5},
                                    {"seed": True}])
def test_invalid_session_settings_are_rejected(kwargs):
    with pytest.raises(ValueError):
        engine.Session(**{"backend": BACKEND, **kwargs})


# -------------------------------------------------------------------------------------------- presets
def test_presets_follow_their_stated_rules():
    presets = {p["key"]: p for p in engine.presets()}
    if not presets:
        pytest.skip("recorded results file is not present")
    import pandas as pd
    runs = pd.read_csv(engine.RECORDED_RUNS)
    for key in ("main", "tuning", "larger", "larger_worst"):
        p = presets[key]
        w = runs[runs.scenario == p["scenario"]].pivot(index="seed", columns="policy",
                                                       values="unmet_including_pending")
        diff = w.A0 - w.A1
        gap = diff - diff.min() if key == "larger_worst" else (diff - diff.mean()).abs()
        assert p["seed"] == gap[gap == gap.min()].index.min(), key
    assert presets["moving"]["seed"] in engine.REPOSITION_AFTER_ONSET
    assert presets["larger_worst"]["recorded"]["A1"] > presets["larger_worst"]["recorded"]["A0"]


@needs_ortools
@pytest.mark.parametrize("seed", engine.REPOSITION_AFTER_ONSET)
def test_listed_seeds_reposition_after_the_spike_onset(seed):
    session = finish(engine.Session("SHOCK_PLUS_DRIFT", seed, ("A0", "A1"), "ortools"))
    assert any(f["t"] >= SPIKE_ONSET and f["moves"] for f in session.run("A1").frames)


def test_evidence_reports_losses_as_well_as_wins():
    rows = engine.evidence()
    if not rows:
        pytest.skip("recorded results file is not present")
    verdicts = {c["verdict"] for r in rows for c in r["comparisons"].values()}
    assert verdicts == {"A1 better", "A1 worse", "no clear difference"}


# --------------------------------------------------------------------------------------------- server
@pytest.fixture(scope="module")
def server():
    httpd = make_server(0, BACKEND)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def call(server, method, path, body=None, headers=None, raw=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=60)
    data = raw if raw is not None else None if body is None else json.dumps(body)
    connection.request(method, path, data, headers if headers is not None
                       else ({"Content-Type": "application/json"} if data is not None else {}))
    response = connection.getresponse()
    payload = response.read()
    connection.close()
    kind = response.getheader("Content-Type", "")
    return response.status, json.loads(payload) if kind.startswith("application/json") else payload.decode()


@pytest.mark.parametrize("path,marker", [("/", "MAVRYX"), ("/app.js", "function render"), ("/app.css", ":root")])
def test_server_serves_the_page(server, path, marker):
    status, text = call(server, "GET", path)
    assert status == 200 and marker in text


def test_server_journey(server):
    status, options = call(server, "GET", "/api/options")
    assert status == 200 and {s["name"] for s in options["scenarios"]} >= {"SHOCK_PLUS_DRIFT", "NO_SHOCK"}
    status, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 11, "policies": ["A0", "A1"]})
    assert status == 200 and state["t"] == 0
    old = state["session"]["run_id"]
    status, state = call(server, "POST", "/api/step", {"run_id": old, "n": 3})
    assert status == 200 and state["t"] == 3 and len(state["policies"][1]["series"]) == 3
    status, state = call(server, "POST", "/api/shock",
                         {"run_id": old, "zones": ["H"], "multiplier": 5, "duration": 10})
    assert status == 200 and state["meta"]["modified"]
    call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 11, "policies": ["A0", "A1"]})
    status, error = call(server, "POST", "/api/step", {"run_id": old, "n": 1})
    assert status == 409 and "reset" in error["error"]


def test_server_reports_bad_requests(server):
    run_id = call(server, "GET", "/api/state")[1]["session"]["run_id"]
    assert call(server, "POST", "/api/reset", {"scenario": "nope"})[0] == 400
    assert call(server, "POST", "/api/step", {"run_id": run_id, "n": 10_000})[0] == 400
    assert call(server, "POST", "/api/step", raw="not json")[0] == 400
    assert call(server, "POST", "/api/step", raw="[]")[0] == 400
    assert call(server, "POST", "/api/step", raw="x" * 20_000)[0] == 400
    assert call(server, "POST", "/api/reset", body={}, headers={"Content-Type": "text/plain"})[0] == 400
    assert call(server, "GET", "/api/nothing")[0] == 404
    assert call(server, "GET", "/../engine.py")[0] == 404
    assert call(server, "GET", "/api/state", headers={"Host": "example.com"})[0] == 403


def test_server_error_does_not_stop_the_server(server, monkeypatch):
    def boom(self, *a, **k):
        raise RuntimeError("solver failed")
    run_id = call(server, "GET", "/api/state")[1]["session"]["run_id"]
    monkeypatch.setattr(engine.Session, "advance", boom)
    status, error = call(server, "POST", "/api/step", {"run_id": run_id, "n": 1})
    assert status == 500 and "solver failed" in error["error"]
    monkeypatch.undo()
    assert call(server, "GET", "/api/state")[0] == 200


# ------------------------------------------------------------------------------- nothing is written
_watch: list | None = None


def _audit(event, args):
    if _watch is not None and event == "open" and isinstance(args[0], (str, bytes)):
        path, mode = str(args[0]), args[1] or ""
        if any(c in mode for c in "wax+") and "__pycache__" not in path:
            _watch.append(path)


sys.addaudithook(_audit)             # inactive unless _watch is a list


def test_a_demonstration_writes_no_files():
    global _watch
    _watch = []
    try:
        session = engine.Session("SHOCK_PLUS_DRIFT", 8, ("A0", "A1"), BACKEND)
        engine.options(select_backend(BACKEND))
        session.advance(25)
        session.inject_shock(["A"], 4.0, 5)
        session.advance(5)
        session.state()
        written = list(_watch)
    finally:
        _watch = None
    assert written == []


def test_simulator_class_is_the_research_one(full_run):
    assert type(full_run.run("A1").sim) is Simulator and type(full_run.run("A0").sim) is Simulator
