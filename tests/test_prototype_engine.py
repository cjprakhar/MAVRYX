"""Phase 2 tests: lock-step N-policy engine, state contract, what-if overlay, saved sessions, server.

Parity cells (OR-Tools only; the stored rows are OR-Tools runs):
    TUNING seed 0, SHOCK_PLUS_DRIFT seed 8, LARGER_SPIKE seed 0  x  A0, A0_none, NominalPlanner, A1, A1_cd
    = 15 cells, stepped by the prototype engine with all five policies at once on one shared trace.
"""
from __future__ import annotations

import copy
import http.client
import json
import random
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from environment.simulation import Simulator
from evaluation.experiments import make_trace
from optimization.coordinator import ortools_available
from prototype import engine, overlay, recording, registry
from prototype.registry import BackendUnavailable, select_backend
from prototype.server import make_server

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
ALL = ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd")
BACKEND = "ortools" if ortools_available() else "networkx"
needs_ortools = pytest.mark.skipif(not ortools_available(), reason="stored rows are OR-Tools runs")
PARITY_CELLS = [("TUNING", 0), ("SHOCK_PLUS_DRIFT", 8), ("LARGER_SPIKE", 0)]
FIELDS = {"total_requests": "requests", "requests_served": "served", "unmet_demand": "unmet",
          "unmet_including_pending": "unmet_incl_pending", "units_moved": "units_moved",
          "dispatch_trips": "dispatch_trips", "reposition_trips": "reposition_trips"}


def finish(session):
    while not session.done:
        session.advance(25)
    return session


def stored(name: str) -> pd.DataFrame:
    return pd.read_csv(RESULTS / ("day3_cd_metrics.csv" if name == "A1_cd" else "day2_metrics_rerun_ortools.csv"))


@pytest.fixture(scope="module")
def parity_sessions():
    """Three finished five-policy sessions, stepped by hand through the engine."""
    out = {}
    for scenario, seed in PARITY_CELLS:
        s = engine.Session(scenario, seed, ALL, "ortools")
        out[(scenario, seed)] = finish(s)
    return out


# ------------------------------------------------------------------------------------------ parity
@needs_ortools
@pytest.mark.parametrize("cell", PARITY_CELLS)
@pytest.mark.parametrize("policy", ALL)
def test_parity_with_stored_evaluation_cells(parity_sessions, cell, policy):
    session = parity_sessions[cell]
    d = stored(policy)
    row = d[(d.scenario == cell[0]) & (d.seed == cell[1]) & (d.policy == policy)]
    assert len(row) == 1, "stored cell missing"
    metrics = session.run(policy).snapshot()["metrics"]
    for csv_col, key in FIELDS.items():
        assert metrics[key] == int(row.iloc[0][csv_col]), f"{cell} {policy} {csv_col}"


@needs_ortools
def test_a1_cd_detections_match_the_stored_log(parity_sessions):
    run = parity_sessions[("TUNING", 0)].run("A1_cd")
    live = ";".join(f"{d['step']}:{engine.ZONE_NAMES.index(d['zone'])}:{d['direction']}"
                    for d in run.internals["cusum"]["detections"])
    d = stored("A1_cd")
    row = d[(d.scenario == "TUNING") & (d.seed == 0) & (d.policy == "A1_cd")].iloc[0]
    assert live == row["cd_log"]


@needs_ortools
def test_conservation_every_step_for_every_policy(parity_sessions):
    for session in parity_sessions.values():
        for run in session.runs:
            for k, frame in enumerate(run.frames):
                m = frame["metrics"]
                assert m["requests"] == m["served"] + m["unmet"] + m["pending"], (run.name, k)
                z = frame["zones"]
                assert sum(map(sum, (z["idle"], z["travelling"], z["serving"]))) == session.scenario.sim.fleet_size


@needs_ortools
def test_solver_never_fell_back_to_greedy(parity_sessions):
    for session in parity_sessions.values():
        for run in session.runs:
            coordinator = getattr(run.policy, "coordinator", None)
            if coordinator is not None:
                assert coordinator.n_fallbacks == 0


def test_fast_metrics_equal_compute_metrics():
    from evaluation.metrics import compute_metrics
    s = engine.Session("SHOCK_PLUS_DRIFT", 8, ALL, BACKEND)
    for stop in (1, 7, 60, 120, 200):
        while s.t < stop:
            s.step()
        for run in s.runs:
            m, ref = run.snapshot()["metrics"], compute_metrics(run.sim.result())
            assert (m["requests"], m["served"], m["unmet"], m["pending"]) == (
                ref["total_requests"], ref["requests_served"], ref["unmet_demand"], ref["pending_at_end"])
            assert m["unmet_incl_pending"] == ref["unmet_including_pending"]
            assert (m["units_moved"], m["dispatch_trips"], m["reposition_trips"]) == (
                ref["units_moved"], ref["dispatch_trips"], ref["reposition_trips"])
            resolved = ref["requests_served"] + ref["unmet_demand"]
            assert m["service_rate"] == (round(ref["requests_served"] / resolved, 3) if resolved else None)
            assert m["avg_response"] == (None if ref["avg_response_time"] != ref["avg_response_time"]
                                         else round(ref["avg_response_time"], 2))
            assert m["utilisation"] == pytest.approx(ref["vehicle_utilization"] * s.horizon / s.t, abs=1e-3)


# ------------------------------------------------------------------------ lock-step, shared trace
def test_all_policies_share_one_trace_and_start_identically(parity_sessions):
    session = next(iter(parity_sessions.values()))
    assert len({tuple(r.initial) for r in session.runs}) == 1
    assert all(r.sim._trace.counts is session.trace.counts for r in session.runs)
    assert all(type(r.sim) is Simulator for r in session.runs)
    scenario, seed = next(iter(parity_sessions))
    assert np.array_equal(session.trace.counts, make_trace(engine.scenarios()[scenario], seed).counts)
    assert len({r.sim.t for r in session.runs}) == 1


def test_policy_set_does_not_change_demand_or_other_policies():
    one = engine.Session("TUNING", 4, ("A0",), BACKEND)
    two = engine.Session("TUNING", 4, ("A1", "A1_cd"), BACKEND)
    three = engine.Session("TUNING", 4, ("A1_cd", "A1"), BACKEND)
    for s in (one, two, three):
        s.advance(25)
    assert one.state()["trace"]["sha256"] == two.state()["trace"]["sha256"]
    a, b = two.state()["policies"], three.state()["policies"]
    assert {p["id"]: p["series"] for p in a} == {p["id"]: p["series"] for p in b}   # order does not matter


def test_backend_does_not_change_demand():
    a = engine.Session("TUNING", 4, ("A0",), "networkx")
    b = engine.Session("TUNING", 4, ("A0",), BACKEND)
    assert np.array_equal(a.trace.counts, b.trace.counts)


def test_global_random_state_is_untouched_by_a_run():
    np_state, py_state = np.random.get_state(), random.getstate()
    s = engine.Session("TUNING", 2, ("A1", "A1_cd", "NominalPlanner"), BACKEND)
    s.advance(25)
    s.inject_shock(["B"], 5.0, 10)
    s.advance(25)
    assert random.getstate() == py_state
    after = np.random.get_state()
    assert all(np.array_equal(x, y) if isinstance(x, np.ndarray) else x == y for x, y in zip(np_state, after))


# ---------------------------------------------------------------------- pause, resume, snapshot
@pytest.fixture(scope="module")
def reference3():
    return finish(engine.Session("TUNING", 3, ("A0", "A1_cd", "NominalPlanner"), BACKEND))


def _comparable(state: dict) -> str:
    """Everything except the solver's measured wall-clock time (a real measurement, so it varies)."""
    keep = copy.deepcopy({k: state[k] for k in ("t", "done", "demand", "true_rate", "policies", "meta")})
    for p in keep["policies"]:
        if p["internals"]:
            p["internals"]["solver"]["ms"] = None
    return json.dumps(keep, sort_keys=True)


def test_pause_resume_and_snapshot_equal_an_uninterrupted_run(reference3):
    s = engine.Session("TUNING", 3, ("A0", "A1_cd", "NominalPlanner"), BACKEND)
    s.advance(25)
    s.advance(25)
    s.advance(25)
    snapshot = s.clone()                    # checkpoint at step 75
    time.sleep(0.3)                         # a real pause; state lives in objects, nothing runs meanwhile
    assert snapshot.run("A1_cd").sim.t == 75
    finish(s)
    assert _comparable(s.state()) == _comparable(reference3.state())
    finish(snapshot)                        # resume the checkpoint
    assert _comparable(snapshot.state()) == _comparable(reference3.state())
    assert all(r.sim._trace.counts is snapshot.trace.counts for r in snapshot.runs)   # sharing survives


def test_same_seed_reproduces_exactly_and_different_seeds_differ():
    a = engine.Session("TUNING", 6, ("A0", "A1"), BACKEND)
    b = engine.Session("TUNING", 6, ("A0", "A1"), BACKEND)
    c = engine.Session("TUNING", 7, ("A0", "A1"), BACKEND)
    for s in (a, b, c):
        for _ in range(3):
            s.advance(25)
    assert _comparable(a.state()) == _comparable(b.state())
    assert a.state()["trace"]["sha256"] == b.state()["trace"]["sha256"]
    assert a.state()["trace"]["sha256"] != c.state()["trace"]["sha256"]
    assert a.state()["demand"] != c.state()["demand"]
    assert [p["series"] for p in a.state()["policies"]] != [p["series"] for p in c.state()["policies"]]


# -------------------------------------------------------------------------------- what-if overlay
def test_overlay_changes_only_the_chosen_zone_and_future_steps():
    s = engine.Session("NO_SHOCK", 5, ("A0", "A1"), BACKEND)
    s.advance(25)
    s.advance(5)                            # paused at step 30
    before_c, before_r = s.trace.counts.copy(), s.trace.rates.copy()
    record = s.inject_shock(["C", "F"], 6.0, 20)
    dc, dr = s.trace.counts - before_c, s.trace.rates - before_r
    changed = set(zip(*np.nonzero(dc)))
    assert changed and all(30 <= t < 50 and z in (2, 5) for t, z in changed)
    assert (dc >= 0).all()
    assert np.array_equal(dr != 0, np.isin(np.arange(8), (2, 5))[None, :] & ((np.arange(200)[:, None] >= 30) & (np.arange(200)[:, None] < 50)))
    window = (slice(30, 50), [2, 5])
    assert np.allclose(s.trace.rates[window], before_r[window] * 6.0)
    assert record["start"] == 30 and record["end"] == 49 and record["what_if"] is True
    assert record["extra_requests"] == int(dc.sum())
    assert np.array_equal(s.trace.counts[:30], before_c[:30])


def test_overlay_is_identical_for_every_policy_and_all_demand_is_served_or_counted():
    s = engine.Session("NO_SHOCK", 5, ALL, BACKEND)
    s.advance(10)
    s.inject_shock(["H"], 8.0, 30)
    finish(s)
    assert all(r.sim._trace.counts is s.trace.counts for r in s.runs)
    totals = {r.name: r.snapshot()["metrics"]["requests"] for r in s.runs}
    assert set(totals.values()) == {int(s.trace.counts.sum())}


def test_overlay_is_deterministic_and_independent_of_how_it_was_built():
    def extra(duration_first: int, then: tuple | None = None):
        s = engine.Session("NO_SHOCK", 9, ("A0",), BACKEND)
        s.advance(12)
        before = s.trace.counts.copy()
        s.inject_shock(["D"], 5.0, duration_first)
        return s.trace.counts - before
    a, b, c = extra(20), extra(20), extra(8)
    assert np.array_equal(a, b)
    assert np.array_equal(a[:20], c[:20]) and a[:20].sum() >= 0
    # the first 8 steps of a 20-step overlay are the 8 steps of an 8-step overlay (per-cell streams)
    assert np.array_equal(a[12:20, 3], c[12:20, 3])


def test_overlay_does_not_depend_on_policy_or_demand_stream_state():
    base = engine.Session("NO_SHOCK", 9, ("A0",), BACKEND)
    base.advance(12)
    other = engine.Session("NO_SHOCK", 9, ("A1", "A1_cd"), BACKEND)
    other.advance(12)
    pre_a, pre_b = base.trace.counts.copy(), other.trace.counts.copy()
    base.inject_shock(["D"], 5.0, 20)
    other.inject_shock(["D"], 5.0, 20)
    assert np.array_equal(base.trace.counts - pre_a, other.trace.counts - pre_b)


def test_overlay_extra_matches_the_poisson_rate_model():
    s = engine.Session("NO_SHOCK", 1, ("A0",), BACKEND)
    before = s.trace.rates.copy()
    s.inject_shock(["E"], 7.0, 190)
    expected = 6.0 * before[0:190, 4].sum()
    added = (s.trace.counts - make_trace(engine.scenarios()["NO_SHOCK"], 1).counts)[0:190, 4].sum()
    assert abs(added - expected) < 4 * np.sqrt(expected)          # within 4 standard deviations


def test_overlay_labels_every_modified_state():
    s = engine.Session("NO_SHOCK", 5, ("A0", "A1"), BACKEND)
    plain = s.state()
    assert plain["trace"]["what_if"] is False and plain["meta"]["evaluated_scenario"] is True
    s.advance(5)
    s.inject_shock(["B"], 4.0, 10)
    st = s.state()
    assert st["trace"]["what_if"] and st["trace"]["what_if_label"] == overlay.WHATIF_LABEL
    assert "not part of the evaluated scenarios" in st["trace"]["what_if_label"]
    assert st["meta"]["evaluated_scenario"] is False and st["meta"]["modified"] is True
    assert st["recorded"] is None
    assert st["trace"]["overlays"][0]["what_if"] is True
    assert any(sh["injected"] for sh in st["meta"]["shocks"])
    recording.validate(st, "state")


def test_stacked_overlays_multiply_and_never_touch_the_past():
    s = engine.Session("NO_SHOCK", 5, ("A0",), BACKEND)
    base_rate = s.trace.rates[10, 0]
    s.advance(10)
    s.inject_shock(["A"], 2.0, 5)
    s.inject_shock(["A"], 3.0, 5)
    assert s.trace.rates[10, 0] == pytest.approx(base_rate * 6.0)
    assert np.array_equal(s.trace.counts[:10], make_trace(engine.scenarios()["NO_SHOCK"], 5).counts[:10])


@pytest.mark.parametrize("zones,multiplier,duration", [
    ([], 6, 10), (["Z"], 6, 10), ("A", 6, 10), (["A"], 1.0, 10), (["A"], 16, 10), (["A"], float("nan"), 10),
    (["A"], True, 10), (["A"], "6", 10), (["A"], 6, 0), (["A"], 6, 1000), (["A"], 6, 2.5), (["A"], 6, None),
    (["A"], None, 10)])
def test_invalid_overlays_change_nothing(zones, multiplier, duration):
    s = engine.Session("NO_SHOCK", 0, ("A0",), BACKEND)
    before = (s.trace.counts.copy(), s.trace.rates.copy())
    with pytest.raises(ValueError):
        s.inject_shock(zones, multiplier, duration)
    assert np.array_equal(before[0], s.trace.counts) and np.array_equal(before[1], s.trace.rates)
    assert s.overlays == []


def test_overlay_after_the_run_ends_is_refused():
    s = finish(engine.Session("NO_SHOCK", 0, ("A0",), BACKEND))
    with pytest.raises(ValueError):
        s.inject_shock(["A"], 3.0, 5)


# ----------------------------------------------------------------------------- internals content
@pytest.fixture(scope="module")
def mid_session():
    s = engine.Session("SHOCK_PLUS_DRIFT", 8, ALL, BACKEND)
    for _ in range(5):
        s.advance(25)                       # 125 steps: after the spike onset (90) and several refits
    return s


def test_baselines_carry_no_internals_and_say_why(mid_session):
    for p in mid_session.state()["policies"]:
        if p["kind"] in ("baseline", "planner"):
            assert p["internals"] is None and p["internals_reason"]
        else:
            assert p["internals"] is not None and p["internals_reason"] is None


def test_a1_internals_come_from_the_policy(mid_session):
    run = mid_session.run("A1")
    i = run.internals
    assert i["kind"] == "a1" and i["step"] == mid_session.t - 1 and i["quantile_model"] is True
    assert i["refits"] == run.policy.belief.n_refits
    assert i["solver"]["status"] == run.policy.last_plan.status
    assert i["move_penalty"] == run.policy.coordinator.cfg.move_cost
    assert i["interval_level_pct"] == 80 and "OUTPUT" in i["price_note"]
    if run.policy.last_plan.status == "optimal":
        assert i["prices"] == [round(float(x), 4) for x in run.policy.last_plan.prices]
    else:
        assert i["prices"] is None and "prices" in i["unavailable"]
    assert i["cusum"] is None and i["cusum_reason"]
    assert [z["zone"] for z in i["zones"]] == list("ABCDEFGH")
    for z in i["zones"]:
        assert z["change_hold"] is None
        assert z["reliability_flag"] in ("ok", "low")
        for h in z["horizons"]:
            assert h["lo"] <= h["mean"] + 1e-9 and h["lo"] <= h["hi"] and len(h["raw"]) == 5
            assert h["raw"] == sorted(h["raw"]) and h["bids"] == sorted(h["bids"], reverse=True)


def test_a1_cd_adds_cusum_state_and_holds(mid_session):
    run = mid_session.run("A1_cd")
    i = run.internals
    c = i["cusum"]
    assert i["kind"] == "a1_cd" and i["cusum_reason"] is None
    assert c["threshold"] == run.policy.belief.det.cfg.h and len(c["zones"]) == 8
    held = [z for z in c["zones"] if z["on_hold"]]
    for z, zi in zip(c["zones"], i["zones"]):
        assert zi["change_hold"] == z["on_hold"]
        if z["on_hold"]:
            assert zi["reliability"] is None and f"reliability.{zi['zone']}" in i["unavailable"]
    assert len(c["detections"]) == len(run.policy.belief.log)
    assert held or c["detections"] is not None        # held zones are listed; none is also a valid state


def test_internals_values_are_finite_and_json_safe(mid_session):
    json.dumps(mid_session.state(), allow_nan=False)


def test_no_a2_and_no_bocpd_claims_in_the_registry():
    assert set(registry.REGISTRY) == set(ALL)
    text = json.dumps([registry.describe(n) for n in registry.REGISTRY]).lower()
    assert "bocpd" not in text and "a2" not in {n.lower() for n in registry.REGISTRY}


# ---------------------------------------------------------------------------- registry / configs
def test_registry_reads_frozen_files_without_changing_them():
    expected = {"results/a1_frozen_config.json": "b50b664ccaeb4b21",
                "results/a1_frozen_config_v3.json": "2254640cec247ae9"}
    import hashlib
    for name in ("A1", "A1_cd"):
        for src, digest in registry.describe(name)["config_sha256"].items():
            assert digest[:16] == expected[src], src
    for src, digest in expected.items():             # the files on disk still have the frozen hashes
        data = (ROOT / src).read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(data).hexdigest().startswith(digest)
    assert registry.describe("A1_cd")["config_source"] == [registry.A1_CONFIG, registry.CD_CONFIG]


@pytest.mark.parametrize("bad", [[], "A1", ["A1", "A1"], ["Oracle"], ["A2"], list(ALL) + ["A0"], None, 5])
def test_invalid_policy_lists_are_rejected(bad):
    with pytest.raises(ValueError):
        engine.Session("TUNING", 0, bad, BACKEND)


# ------------------------------------------------------------------------------------- backend
def test_backend_auto_prefers_ortools_when_it_loads():
    if not ortools_available():
        pytest.skip("OR-Tools unavailable here")
    info = select_backend("auto")
    assert (info.active, info.fallback, info.reason) == ("ortools", False, None)


def test_backend_fallback_is_explicit_and_visible(monkeypatch):
    monkeypatch.setattr(registry, "ortools_available", lambda: False)
    info = select_backend("auto")
    assert info.requested == "auto" and info.active == "networkx" and info.fallback is True and info.reason
    with pytest.raises(BackendUnavailable):
        select_backend("ortools")                       # explicit request: an error, not a switch
    assert select_backend("networkx").fallback is False
    s = engine.Session("TUNING", 0, ("A0", "A1", "A1_cd"), "auto")
    state = s.state()
    assert state["backend"]["fallback"] is True and state["backend"]["active"] == "networkx"
    assert state["backend"]["reason"] and "OR-Tools" in state["backend"]["reason"]
    assert all(r.policy.coordinator.backend == "networkx" for r in s.runs if hasattr(r.policy, "coordinator"))
    s.advance(25)
    assert s.state()["backend"] == state["backend"]     # never changes during the session
    recording.validate(s.state(), "state")
    assert "FALLBACK" in Path(ROOT / "prototype" / "static" / "app.js").read_text(encoding="utf-8")


def test_backend_flag_reaches_the_server_and_options(monkeypatch):
    monkeypatch.setattr(registry, "ortools_available", lambda: False)
    httpd = make_server(0, "auto")
    try:
        assert httpd.app.backend_info.fallback is True
        assert httpd.app._options["backend"]["fallback"] is True
        assert httpd.app.current.state()["backend"]["fallback"] is True
    finally:
        httpd.server_close()
    with pytest.raises(BackendUnavailable):
        make_server(0, "ortools")


def test_policy_backend_mismatch_cannot_happen_silently():
    for backend in ("networkx", BACKEND):
        p = registry.build_policy("A1", backend)
        assert p.coordinator.backend == backend


# -------------------------------------------------------------------------- schema and recordings
def test_live_states_validate_at_every_stage(mid_session):
    s = engine.Session("TUNING", 1, ALL, BACKEND)
    recording.validate(s.state(), "state")                       # before the first step
    s.advance(25)
    recording.validate(s.state(), "state")
    recording.validate(mid_session.state(), "state")
    s2 = finish(engine.Session("TUNING", 1, ("A0", "A1"), BACKEND))
    recording.validate(s2.state(), "state")                      # finished run


def test_validator_rejects_broken_documents(mid_session):
    good = mid_session.state()
    for mutate in (lambda d: d.pop("backend"), lambda d: d.update(schema_version=1),
                   lambda d: d["policies"][0].pop("internals"), lambda d: d["policies"][3]["internals"].pop("prices"),
                   lambda d: d["backend"].update(fallback="no"), lambda d: d["policies"][0].update(kind="x"),
                   lambda d: d["policies"].clear(), lambda d: d["policies"][1]["zones"].update(idle=["a"])):
        bad = copy.deepcopy(good)
        mutate(bad)
        with pytest.raises(recording.SchemaError):
            recording.validate(bad, "state")


@pytest.fixture(scope="module")
def recorded_pair():
    """A live run with a what-if at step 20, exported at the end; live states kept at steps 10, 37 and end."""
    s = engine.Session("TUNING", 5, ("A0", "A1", "A1_cd"), BACKEND)
    live = {}
    for _ in range(10):
        s.step()
    live[10] = s.state()
    for _ in range(10):
        s.step()
    s.inject_shock(["B"], 4.0, 25)
    for _ in range(17):
        s.step()
    live[37] = s.state()
    finish(s)
    live[s.t] = s.state()
    return s, live, json.loads(json.dumps(s.export(), allow_nan=False))


def test_export_validates_and_survives_json(recorded_pair):
    s, live, doc = recorded_pair
    recording.validate(doc, "recording")
    assert doc["complete"] is True and doc["kind"] == "recording" and len(doc["frames"]) == s.t + 1
    assert "RECORDED" in doc["banner"] and doc["trace"]["what_if"] is True
    assert doc["backend"]["active"] == BACKEND


def test_export_import_round_trip_reproduces_live_states(recorded_pair):
    s, live, doc = recorded_pair
    replay = recording.RecordedSession(doc)
    for step, expected in live.items():
        replay.seek(step)
        got = replay.state()
        recording.validate(got, "state")
        assert got["kind"] == "recorded" and "RECORDED SESSION" in got["banner"]
        for key in ("t", "done", "demand", "true_rate", "policies"):
            assert got[key] == expected[key], (step, key)
        assert got["meta"] == expected["meta"], step
        assert got["trace"]["prefix_sha256"] == expected["trace"]["prefix_sha256"], step
        assert got["trace"]["what_if"] == expected["trace"]["what_if"], step
        assert got["recorded"] == expected["recorded"], step
        assert got["backend"] == expected["backend"]


def test_replay_hides_a_what_if_until_it_was_added(recorded_pair):
    _, _, doc = recorded_pair
    replay = recording.RecordedSession(doc)
    replay.seek(19)
    assert replay.state()["trace"]["what_if"] is False
    replay.seek(20)
    st = replay.state()
    assert st["trace"]["what_if"] is True and st["meta"]["evaluated_scenario"] is False


def test_replay_needs_no_policy_code():
    code = (f"import sys, json; sys.path.insert(0, {str(ROOT)!r}); import prototype.recording as r; "
            "bad = [m for m in sys.modules if m.split('.')[0] in "
            "('numpy','pandas','ortools','networkx','agents','forecasting','optimization','environment',"
            "'evaluation','review','earlywarn')]; print(json.dumps(bad))")
    out = subprocess.run([sys.executable, "-I", "-c", code], cwd=ROOT, capture_output=True, text=True,
                         timeout=60)
    assert out.returncode == 0, out.stderr
    assert json.loads(out.stdout) == []


def test_recording_validation_rejects_bad_documents(recorded_pair):
    _, _, doc = recorded_pair
    for mutate in (lambda d: d.pop("frames"), lambda d: d["frames"].pop(3), lambda d: d["frames"][2].update(t=9),
                   lambda d: d["policies"][0].update(kind="nope"), lambda d: d["trace"]["counts"].pop(),
                   lambda d: d["frames"][1]["policies"].pop("A1"), lambda d: d.update(schema_version=3)):
        bad = copy.deepcopy(doc)
        mutate(bad)
        with pytest.raises(recording.SchemaError):
            recording.RecordedSession(bad)


def test_partial_session_exports_as_incomplete():
    s = engine.Session("TUNING", 2, ("A0", "A1"), BACKEND)
    s.advance(15)
    doc = json.loads(json.dumps(s.export()))
    recording.validate(doc, "recording")
    assert doc["complete"] is False and len(doc["frames"]) == 16
    replay = recording.RecordedSession(doc)
    assert replay.n_steps == 15 and replay.state()["session"]["complete"] is False
    replay.advance(100)
    assert replay.t == 15 and replay.done


def test_fixtures_validate_and_replay():
    fx = ROOT / "prototype" / "fixtures"
    state = json.loads((fx / "state_live_a0_a1_a1cd_step100.json").read_text(encoding="utf-8"))
    recording.validate(state, "state")
    rec = recording.load_recording(fx / "recording_tuning_seed0_whatif.json")
    recording.validate(rec.state(), "state")
    assert rec.state()["kind"] == "recorded"


# ------------------------------------------------------------------------ failure and edge cases
def test_stepping_past_the_horizon_is_harmless():
    s = finish(engine.Session("TUNING", 0, ("A0", "A1"), BACKEND))
    t, state = s.t, json.dumps(s.state(), sort_keys=True)
    assert s.step() is False and s.advance(25) is True
    assert s.t == t == s.horizon and json.dumps(s.state(), sort_keys=True) == state


def test_a_failed_step_marks_the_session_and_blocks_further_steps(monkeypatch):
    s = engine.Session("TUNING", 0, ("A0", "A1"), BACKEND)
    s.advance(3)

    def boom():
        raise RuntimeError("solver exploded")
    monkeypatch.setattr(s.run("A1"), "step", boom)
    with pytest.raises(RuntimeError):
        s.step()
    assert "solver exploded" in s.failed
    with pytest.raises(engine.SessionError):
        s.step()
    with pytest.raises(engine.SessionError):
        s.inject_shock(["A"], 3.0, 5)
    st = s.state()
    assert st["failed"] and "solver exploded" in st["failed"]
    recording.validate(st, "state")


def test_advance_arguments_are_checked():
    s = engine.Session("TUNING", 0, ("A0",), BACKEND)
    for bad in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            s.advance(bad)
    with pytest.raises(ValueError):
        s.advance(1, "sideways")
    with pytest.raises(ValueError):
        s.advance(1, "a1_move")                          # no A1-family policy in this session


# ------------------------------------------------------------------------------------- server
@pytest.fixture(scope="module")
def server():
    httpd = make_server(0, BACKEND)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def call(server, method, path, body=None, raw=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=120)
    data = raw if raw is not None else None if body is None else json.dumps(body)
    conn.request(method, path, data, headers if headers is not None
                 else ({"Content-Type": "application/json"} if data is not None else {}))
    r = conn.getresponse()
    payload = r.read()
    conn.close()
    kind = r.getheader("Content-Type", "")
    return r.status, json.loads(payload) if kind.startswith("application/json") else payload.decode()


def test_server_state_validates_and_shows_the_backend(server):
    status, state = call(server, "POST", "/api/reset",
                         {"scenario": "TUNING", "seed": 2, "policies": ["A0", "A1", "A1_cd"]})
    assert status == 200
    recording.validate(state, "state")
    assert state["backend"]["active"] in ("ortools", "networkx") and "fallback" in state["backend"]
    status, opts = call(server, "GET", "/api/options")
    assert status == 200 and [p["id"] for p in opts["policies"]] == list(ALL)
    assert opts["backend"]["active"] == state["backend"]["active"] and opts["whatif_label"]


def test_concurrent_requests_do_not_corrupt_the_session(server):
    _, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 3, "policies": ["A0", "A1"]})
    run_id = state["session"]["run_id"]
    results, seen = [], []

    def stepper():
        for _ in range(3):
            results.append(call(server, "POST", "/api/step", {"run_id": run_id, "n": 1})[0])

    def reader():
        for _ in range(6):
            status, st = call(server, "GET", "/api/state")
            if status == 200:
                seen.append(st)

    threads = [threading.Thread(target=stepper) for _ in range(8)] + [threading.Thread(target=reader) for _ in range(3)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == [200] * 24
    _, final = call(server, "GET", "/api/state")
    assert final["t"] == 24 and final["failed"] is None
    assert all(len(p["series"]) == 24 for p in final["policies"])
    for st in seen:                                      # every read saw a consistent whole step
        assert len(st["demand"]) == st["t"]
        assert all(len(p["series"]) == st["t"] for p in st["policies"])
    ref = engine.Session("TUNING", 3, ("A0", "A1"), BACKEND)
    ref.advance(24) if False else [ref.step() for _ in range(24)]
    assert [p["series"] for p in final["policies"]] == [p["series"] for p in ref.state()["policies"]]


def test_concurrent_reset_and_step_never_error_out_of_band(server):
    _, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 4, "policies": ["A0"]})
    run_id = state["session"]["run_id"]
    codes = []

    def stepper():
        for _ in range(4):
            codes.append(call(server, "POST", "/api/step", {"run_id": run_id, "n": 1})[0])

    def resetter():
        codes.append(call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 4, "policies": ["A0"]})[0])

    ts = [threading.Thread(target=stepper) for _ in range(3)] + [threading.Thread(target=resetter) for _ in range(2)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert set(codes) <= {200, 409}
    status, st = call(server, "GET", "/api/state")
    assert status == 200 and len(st["demand"]) == st["t"]


def test_server_error_handling(server):
    run_id = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 1, "policies": ["A0", "A1"]})[1]["session"]["run_id"]
    assert call(server, "POST", "/api/reset", {"scenario": "NOPE"})[0] == 400
    assert call(server, "POST", "/api/reset", {"seed": -5})[0] == 400
    assert call(server, "POST", "/api/reset", {"seed": "x"})[0] == 400
    assert call(server, "POST", "/api/reset", {"seed": 2 ** 40})[0] == 400
    assert call(server, "POST", "/api/reset", {"policies": ["A9"]})[0] == 400
    assert call(server, "POST", "/api/reset", {"policies": []})[0] == 400
    assert call(server, "POST", "/api/reset", {"policies": "A1"})[0] == 400
    # a rejected reset must not have replaced the running session
    assert call(server, "GET", "/api/state")[1]["session"]["run_id"] == run_id
    assert call(server, "POST", "/api/step", {"run_id": run_id, "n": 0})[0] == 400
    assert call(server, "POST", "/api/step", {"run_id": run_id, "n": 26})[0] == 400
    assert call(server, "POST", "/api/step", {"run_id": run_id, "n": 1, "until": "later"})[0] == 400
    assert call(server, "POST", "/api/step", {"n": 1})[0] == 409
    assert call(server, "POST", "/api/shock", {"run_id": run_id, "zones": ["A"], "multiplier": 99, "duration": 5})[0] == 400
    assert call(server, "POST", "/api/shock", {"run_id": run_id, "zones": "A", "multiplier": 3, "duration": 5})[0] == 400
    assert call(server, "POST", "/api/shock", {"run_id": run_id, "zones": ["A"], "multiplier": 3, "duration": 1.5})[0] == 400
    assert call(server, "POST", "/api/seek", {"run_id": run_id, "step": 1})[0] == 400
    assert call(server, "POST", "/api/import", {"recording": {"nope": 1}})[0] == 400
    assert call(server, "POST", "/api/import", {})[0] == 400


def test_server_runs_to_the_end_and_past_it_and_reset_mid_run(server):
    _, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 1, "policies": ["A0", "A1"]})
    run_id = state["session"]["run_id"]
    for _ in range(9):
        status, state = call(server, "POST", "/api/step", {"run_id": run_id, "n": 25})
        assert status == 200
    assert state["done"] and state["t"] == state["meta"]["horizon"]
    status, again = call(server, "POST", "/api/step", {"run_id": run_id, "n": 25})
    assert status == 200 and again["t"] == state["t"]
    status, mid = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 1})        # reset mid-run
    assert status == 200 and mid["t"] == 0 and mid["policies"][0]["series"] == []
    assert mid["session"]["run_id"] != run_id
    assert call(server, "POST", "/api/step", {"run_id": run_id, "n": 1})[0] == 409


def test_server_export_import_replay_and_back_to_live(server):
    _, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 8, "policies": ["A0", "A1_cd"]})
    run_id = state["session"]["run_id"]
    call(server, "POST", "/api/step", {"run_id": run_id, "n": 20})
    status, st = call(server, "POST", "/api/shock", {"run_id": run_id, "zones": ["E"], "multiplier": 4, "duration": 15})
    assert status == 200 and st["trace"]["what_if"]
    call(server, "POST", "/api/step", {"run_id": run_id, "n": 10})
    status, doc = call(server, "GET", "/api/export")
    assert status == 200
    recording.validate(doc, "recording")
    status, rec = call(server, "POST", "/api/import", {"recording": doc})
    assert status == 200 and rec["kind"] == "recorded" and "RECORDED SESSION" in rec["banner"]
    assert rec["t"] == 0 and rec["session"]["run_id"] != run_id
    rid = rec["session"]["run_id"]
    status, rec = call(server, "POST", "/api/step", {"run_id": rid, "n": 25})
    assert status == 200 and rec["t"] == 25 and rec["kind"] == "recorded"
    status, rec = call(server, "POST", "/api/seek", {"run_id": rid, "step": 12})
    assert status == 200 and rec["t"] == 12 and rec["trace"]["what_if"] is False
    assert call(server, "POST", "/api/seek", {"run_id": rid, "step": 99})[0] == 400
    assert call(server, "POST", "/api/shock", {"run_id": rid, "zones": ["A"], "multiplier": 3, "duration": 5})[0] == 400
    status, rec = call(server, "POST", "/api/step", {"run_id": rid, "n": 25})
    assert rec["done"] is True and rec["t"] == 30
    status, live = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 8})
    assert status == 200 and live["kind"] == "live"


def test_server_failure_does_not_stop_the_server_and_asks_for_reset(server, monkeypatch):
    _, state = call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 1, "policies": ["A0", "A1"]})
    run_id = state["session"]["run_id"]
    original = engine.PolicyRun.step
    calls = {"n": 0}

    def flaky(self):
        calls["n"] += 1
        if calls["n"] == 3:
            raise RuntimeError("solver exploded")
        return original(self)
    monkeypatch.setattr(engine.PolicyRun, "step", flaky)
    status, err = call(server, "POST", "/api/step", {"run_id": run_id, "n": 3})
    assert status == 500 and "Reset" in err["error"]
    monkeypatch.undo()
    status, err = call(server, "POST", "/api/step", {"run_id": run_id, "n": 1})
    assert status == 409 and "Reset" in err["error"]
    status, st = call(server, "GET", "/api/state")
    assert status == 200 and st["failed"]
    assert call(server, "POST", "/api/reset", {"scenario": "TUNING", "seed": 1})[0] == 200
