"""Prototype Step 4: Oracle reference, intelligence-panel values, stored-results panel, logging.

Every check recomputes what the page shows from an independent source (the stored result files, the
project's own bootstrap code, or the raw state) and asserts equality.  Nothing here changes a stored file.
"""
from __future__ import annotations

import json
import re
import socket
import struct
import threading
import time
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

from prototype import engine, recording, results_panel
from prototype.engine import Session
from prototype.registry import ORACLE_LABEL, select_backend
from prototype.server import make_server

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "prototype" / "static"


@pytest.fixture(scope="module")
def tuning0():
    """TUNING seed 0 with A0_none, A1 and A1_cd and the Oracle reference, run to the end (one run, shared)."""
    s = Session("TUNING", 0, ["A0_none", "A1", "A1_cd"], reference=True)
    states = {}
    while not s.done:
        s.step()
        if s.t in (1, 60, 85, 100, 140, 200):
            states[s.t] = s.state()
    return s, states


# ------------------------------------------------------------------------------------------- Oracle
def test_oracle_reference_matches_the_stored_cell(tuning0):
    s, states = tuning0
    ref = states[200]["reference"]
    per_seed = pd.read_csv(ROOT / "results" / "day2_metrics_rerun_ortools.csv")
    cell = per_seed[(per_seed.scenario == "TUNING") & (per_seed.policy == "Oracle") & (per_seed.seed == 0)]
    assert len(cell) == 1
    stored = int(cell.unmet_including_pending.iloc[0])
    assert ref["stored_unmet_incl_pending"] == stored and ref["stored_reason"] is None
    assert ref["cum_unmet"] + ref["pending"] == stored                     # live Oracle run equals the stored cell
    assert ref["label"] == ORACLE_LABEL == "clairvoyant benchmark (sees future demand), not a deployable policy"
    assert len(ref["series"]) == 200


def test_oracle_reference_shares_the_trace_and_is_not_a_policy(tuning0):
    s, states = tuning0
    assert [p["id"] for p in states[200]["policies"]] == ["A0_none", "A1", "A1_cd"]
    assert s.reference.sim._trace is s.runs[0].sim._trace


def test_oracle_stored_value_withheld_when_not_comparable():
    s = Session("TUNING", 0, ["A0_none", "A1"], reference=True)
    s.step()
    s.inject_shock(["B"], 3.0, start=s.t, duration=5)
    ref = s.state()["reference"]
    assert ref["stored_unmet_incl_pending"] is None and "what-if" in ref["stored_reason"]
    s2 = Session("TUNING", 0, ["A0_none", "A1"], backend="networkx", reference=True)
    ref2 = s2.state()["reference"]
    assert ref2["stored_unmet_incl_pending"] is None and "OR-Tools" in ref2["stored_reason"]
    s3 = Session("TUNING", 0, ["A0_none", "A1"], reference=False)
    assert s3.state()["reference"] is None


# ------------------------------------------------------------------------------- intelligence panel
def test_running_calibration_recomputed(tuning0):
    _, states = tuning0
    for t, st in states.items():
        for p in st["policies"]:
            if p["internals"] is None and p["kind"] not in ("a1", "a1_cd"):
                assert p["calibration"] is None and p["why"] == [] and p["allocation"] is None
                continue
            fh, cal = p["forecast_history"], p["calibration"]
            hit = n = 0
            for k, step in enumerate(fh["steps"]):
                if step + 1 < t:
                    for z in range(8):
                        n += 1
                        hit += fh["lo"][k][z] <= st["demand"][step + 1][z] <= fh["hi"][k][z]
            assert (cal["covered"], cal["scored"]) == (hit, n)
            assert cal["rate"] == (round(hit / n, 3) if n else None)
            assert cal["target"] == 0.8 and cal["note"].startswith("computed from this run")
            # the history's last entry is the current decision's one-step forecast
            E = p["internals"]
            if E:
                assert fh["steps"][-1] == E["step"] == t - 1
                assert fh["mean"][-1] == [z["horizons"][0]["mean"] for z in E["zones"]]


def _numbers(text: str) -> list[str]:
    return re.findall(r"(?<![A-Za-z])\d+(?:\.\d+)?", text)


def _values(obj, out: set) -> set:
    if isinstance(obj, dict):
        for v in obj.values():
            _values(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _values(v, out)
    elif isinstance(obj, bool) or obj is None:
        pass
    elif isinstance(obj, (int, float)):
        out.add(str(obj))
    return out


def test_every_number_in_the_why_text_is_in_the_state():
    checked = 0
    for scn, seed in (("TUNING", 0), ("SHOCK_PLUS_DRIFT", 18), ("TUNING", 11)):
        s = Session(scn, seed, ["A0_none", "A1", "A1_cd"], reference=False)
        while not s.done:
            s.step()
            st = s.state()
            for p in st["policies"]:
                values = _values({k: p[k] for k in ("internals", "moves", "allocation")}, set())
                for line in p["why"]:
                    for num in _numbers(line):
                        assert num in values, (scn, seed, s.t, p["id"], num, line)
                        checked += 1
    assert checked > 500


def test_why_mentions_moves_and_holds(tuning0):
    _, states = tuning0
    a1 = next(p for p in states[140]["policies"] if p["id"] == "A1")
    log = a1["move_log"]
    assert log, "A1 repositions on TUNING seed 0 by step 140"
    cd = next(p for p in states[100]["policies"] if p["id"] == "A1_cd")
    held = [z["zone"] for z in cd["internals"]["zones"] if z["change_hold"]]
    assert held and any(f"Zone {held[0]} is on change-detection hold" in x for x in cd["why"])
    for p in states[100]["policies"]:
        for line in p["why"]:
            assert " wins" not in line and "BOCPD" not in line


def test_allocation_after_moves():
    s = Session("TUNING", 0, ["A0_none", "A1"], reference=False)
    while not s.done:
        s.step()
        p = s.state()["policies"][1]
        if p["moves"]:
            break
    E, A = p["internals"], p["allocation"]
    for z, a in zip(E["zones"], A):
        sent = sum(m["units"] for m in p["moves"] if m["from"] == z["zone"])
        got = sum(m["units"] for m in p["moves"] if m["to"] == z["zone"])
        assert (a["idle"], a["sent"], a["received"], a["after"]) == (z["idle"], sent, got, z["idle"] - sent + got)
    assert sum(a["after"] for a in A) == sum(a["idle"] for a in A)


def test_prices_are_labelled_as_outputs(tuning0):
    _, states = tuning0
    E = next(p for p in states[100]["policies"] if p["id"] == "A1")["internals"]
    assert "OUTPUT" in E["price_note"] and "never a planning input" in E["price_note"]
    html = (STATIC / "app.js").read_text(encoding="utf-8")
    assert html.count("coordinator output (approximate), not an input to planning") >= 2


# ----------------------------------------------------------------------------- replay keeps it all
def test_replay_keeps_reference_and_derived_fields():
    s = Session("TUNING", 0, ["A0_none", "A1", "A1_cd"], reference=True)
    live = {}
    for _ in range(100):
        s.step()
        if s.t in (1, 50, 99, 100):
            live[s.t] = s.state()
    doc = json.loads(json.dumps(s.export()))
    rec = recording.RecordedSession(doc)
    while rec.t < 100:
        rec.advance(1)
        if rec.t in live:
            r, l = rec.state(), live[rec.t]
            assert r["reference"]["cum_unmet"] == l["reference"]["cum_unmet"]
            assert r["reference"]["series"] == json.loads(json.dumps(l["reference"]["series"]))
            for rp, lp in zip(r["policies"], l["policies"]):
                for key in ("calibration", "why", "allocation", "forecast_history"):
                    assert rp[key] == json.loads(json.dumps(lp[key])), (rec.t, rp["id"], key)


# ----------------------------------------------------------------------------- stored-results panel
@pytest.fixture(scope="module")
def panel():
    return results_panel.build()


def test_results_table_recomputed_with_the_project_bootstrap(panel):
    from evaluation.day3_report import paired_table
    from evaluation.scenarios import all_scenarios
    raw = pd.read_csv(ROOT / "results" / "day3_combined_7scen.csv")
    tbl = paired_table(raw, all_scenarios(), ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd", "Nominal_cd", "Oracle"])
    a1 = tbl[tbl.policy == "A1"].set_index("scenario")
    rows = panel["per_scenario"]["rows"]
    assert [r["scenario"] for r in rows] == list(a1.index) and len(rows) == 7
    for r in rows:
        assert r["a1_unmet"] == pytest.approx(a1.loc[r["scenario"], "unmet"], abs=1e-9)
        for ref in ("A0", "A0_none", "NominalPlanner"):
            c = r["comparisons"][ref]
            assert c["diff"] == pytest.approx(a1.loc[r["scenario"], f"vs_{ref}"], abs=1e-9)
            assert c["lo"] == pytest.approx(a1.loc[r["scenario"], f"vs_{ref}_lo"], abs=1e-9)
            assert c["hi"] == pytest.approx(a1.loc[r["scenario"], f"vs_{ref}_hi"], abs=1e-9)
            piv = raw[raw.scenario == r["scenario"]].pivot(index="seed", columns="policy", values="unmet_including_pending")
            d = piv[ref] - piv["A1"]
            assert (c["seeds_a1_fewer"], c["seeds_equal"], c["seeds_a1_more"]) == ((d > 0).sum(), (d == 0).sum(), (d < 0).sum())
            assert c["n_seeds"] == 30 and c["ref_unmet"] == pytest.approx(piv[ref].mean())
            want = "A1 fewer" if c["lo"] > 0 else "A1 more" if c["hi"] < 0 else "no clear difference"
            assert c["reading"].startswith(want)


def test_results_criterion_and_counts(panel):
    ok = pd.read_csv(ROOT / "results" / "day2_success.csv").set_index("scenario")
    P = panel["per_scenario"]
    for r in P["rows"]:
        assert r["criterion"]["met"] == bool(ok.loc[r["scenario"], "PASS"])
    assert (P["criterion"]["met"], P["criterion"]["of"]) == (int(ok.PASS.sum()), 7) == (2, 7)
    for ref in ("A0", "A0_none", "NominalPlanner"):
        readings = [r["comparisons"][ref]["reading"].split(" (")[0] for r in P["rows"]]
        assert P["counts"][ref] == {k: readings.count(k) for k in ("A1 fewer", "no clear difference", "A1 more")}


def test_oracle_headroom_recomputed_and_backends_not_mixed(panel):
    raw = pd.read_csv(ROOT / "results" / "day3_combined_7scen.csv")
    O = panel["oracle"]
    assert O["source"]["backend"] == "ortools"
    for r in O["rows"]:
        g = raw[raw.scenario == r["scenario"]]
        m = {p: g[g.policy == p].unmet_including_pending.mean() for p in ("A0", "A1", "Oracle")}
        assert (r["A0"], r["A1"], r["Oracle"]) == pytest.approx((m["A0"], m["A1"], m["Oracle"]))
        assert r["a1_minus_oracle"] == pytest.approx(m["A1"] - m["Oracle"])
        assert r["gap_closed"] == pytest.approx((m["A0"] - m["A1"]) / (m["A0"] - m["Oracle"]))
    tuning = next(r for r in O["rows"] if r["scenario"] == "TUNING")
    assert round(tuning["Oracle"], 2) == 12.50
    # the Day 4 Oracle on each backend, paired on the same seeds, in its own table
    for b in ("networkx", "ortools"):
        d = pd.read_csv(ROOT / "results" / "day4_eval" / b / "day4_eval_metrics.csv")
        d = d[d.policy == "Oracle"]
        for r in O["by_backend"]["rows"]:
            cell = d[d.scenario == r["scenario"]]
            assert r[b] == pytest.approx(cell.unmet_including_pending.mean()) and sorted(cell.seed) == list(range(30))
    t = next(r for r in O["by_backend"]["rows"] if r["scenario"] == "TUNING")
    assert (round(t["networkx"], 2), round(t["ortools"], 2)) == (12.97, 12.50)


def test_day4_verdicts_and_false_alarm_cost(panel):
    D = panel["day4"]
    labels = {r["id"]: r["label"] for r in D["rows"]}
    assert labels["H1"].startswith("inconclusive") and labels["H3"].startswith("inconclusive")
    assert labels["H2"] == "supported" and labels["H4"].startswith("supported, trivially")
    for b in ("networkx", "ortools"):
        res = pd.read_csv(ROOT / "results" / "day4_eval" / b / "day4_hypotheses_results.csv").set_index("id")
        for r in D["rows"]:
            assert r["outcome"][b] == res.loc[r["id"], "outcome"]
            for key, c in r["parts"][b].items():
                assert (c["diff"], c["lo"], c["hi"]) == pytest.approx((res.loc[key, "diff"], res.loc[key, "ci_lo"], res.loc[key, "ci_hi"]))
        fa = D["false_alarm"][b]
        assert fa["extra_moves_no_shock"]["diff"] == pytest.approx(res.loc["H2a", "diff"])
        assert fa["extra_unmet_shock"]["diff"] == pytest.approx(res.loc["H2b", "diff"])
    text = (ROOT / D["source"]["text"]).read_text(encoding="utf-8")
    assert "H1" in text and "H4" in text
    for f in D["source"]["files"] + [D["source"]["text"]]:
        assert (ROOT / f).is_file()


def test_claims_box_content(panel):
    C = panel["claims"]
    joined = " ".join(C["not_allowed"])
    for phrase in ("A1 always", "strong baselines", "A2 does better than A1", "ACI", "Early warning always helps", "Oracle"):
        assert phrase in joined
    assert "simulation" in C["scope"] and "no real data" in C["scope"]
    assert all("win" not in x.lower() for x in C["allowed"] + C["not_allowed"])


def test_no_stored_number_is_typed_into_the_page():
    """The page's static files contain no result value: they all arrive from /api/results or the state."""
    text = "\n".join((STATIC / f).read_text(encoding="utf-8") for f in ("index.html", "app.js", "js/charts.js", "js/map.js"))
    for literal in ("12.50", "12.97", "17.70", "17.7", "20.6", "2.90", "31.37", "32.47", "1.35", "1.69",
                    "0.358", "35.8", "2 of 7", "4.27", "-0.27"):
        assert literal not in text, literal


def test_results_endpoint_serves_the_panel(panel):
    srv = make_server(0, select_backend("auto"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{srv.server_address[1]}/api/results", timeout=30) as r:
            got = json.loads(r.read())
            assert r.headers["Connection"] == "close"
        assert got == json.loads(json.dumps(panel))
    finally:
        srv.shutdown(); srv.server_close()


# ----------------------------------------------------------------------------- logging and stability
def test_request_log_and_client_disconnects(tmp_path):
    log_file = tmp_path / "server.log"
    srv = make_server(0, select_backend("auto"), log_path=log_file)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=30) as r:
            assert r.status == 200
        # clients that vanish mid-request (reset before or while the reply is sent)
        for path in ("/api/export", "/api/state", "/"):
            c = socket.create_connection(("127.0.0.1", port))
            c.sendall(f"GET {path} HTTP/1.1\r\nHost: x\r\n\r\n".encode())
            c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            c.close()
        c = socket.create_connection(("127.0.0.1", port))
        c.sendall(b"POST /api/step HTTP/1.1\r\nHost: x\r\nContent-Length: 500\r\n\r\n{")   # body never completes
        c.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        c.close()
        time.sleep(0.5)
        for _ in range(20):                                                 # the server still answers
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/state", timeout=30) as r:
                assert r.status == 200 and json.loads(r.read())["t"] == 0
    finally:
        srv.shutdown(); srv.server_close()
    text = log_file.read_text(encoding="utf-8")
    assert "server started on port" in text and "GET /api/state 200" in text
    assert "Traceback" not in text


def test_errors_are_logged_with_the_route(tmp_path):
    log_file = tmp_path / "server.log"
    srv = make_server(0, select_backend("auto"), log_path=log_file)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    port = srv.server_address[1]
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/step", data=b"not json",
                                     headers={"Content-Type": "application/json"}, method="POST")
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req, timeout=30)
        assert e.value.code == 400
    finally:
        srv.shutdown(); srv.server_close()
    assert "POST /api/step 400" in log_file.read_text(encoding="utf-8")
