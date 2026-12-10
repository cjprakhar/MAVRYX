"""Browser smoke test of the demonstration page (Step 3, extended in Step 4).

Drives a real headless Edge or Chrome over the DevTools protocol (``prototype/cdp.py``, standard library
only) against the local server running in this process, clicks every control and checks what the page
shows.  Skips with a clear message if no headless browser is installed.

The tests in ``TestPage`` share one browser tab and run in file order (each starts from the state the
previous one left).  The full run uses the first browser found (Edge on Windows); any other installed
browser gets the shorter ``test_other_browser_smoke``.
"""
from __future__ import annotations

import json
import math
import re
import tempfile
import threading
import time
from pathlib import Path

import pytest

from prototype import cdp, engine
from prototype.registry import BackendInfo, ortools_available, select_backend
from prototype.server import make_server

BROWSERS = cdp.find_browsers()
pytestmark = pytest.mark.skipif(
    not BROWSERS, reason="no headless browser found (Edge or Chrome); install one or set MAVRYX_BROWSER to its path")
FIXTURE = Path(__file__).resolve().parent.parent / "prototype" / "fixtures" / "recording_tuning_seed0_whatif.json"
IDLE = "window.MAVRYX && MAVRYX.state && !MAVRYX.ui.busy && !MAVRYX.ui.playing && !MAVRYX.ui.seeking"


def start_server(backend):
    srv = make_server(0, backend)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def url(srv) -> str:
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def state(page, expr: str):
    return page.eval(f"MAVRYX.state.{expr}")


def idle(page, timeout=60):
    page.wait(IDLE, timeout, "the page to be idle")


def step_to(page, target: int):
    while state(page, "t") < target:
        assert page.click("#step")
        idle(page)


def header_step(page) -> str:
    """Header clock: last completed step (0-based; a dash before step 0) and 'N of H done'."""
    return page.text("#h-step") + "|" + page.text("#h-done")


def f2(v) -> str:
    """The page's two-decimal format (Math.round(v * 100) / 100, then toFixed(2))."""
    return f"{math.floor(v * 100 + 0.5) / 100:.2f}"


def ci(c) -> str:
    sg = lambda v: ("+" if v > 0 else "\u2212" if v < 0 else "") + f2(abs(v))
    return f"{sg(c['diff'])} [{sg(c['lo'])}, {sg(c['hi'])}]"


def set_policies(page, ids) -> None:
    """Tick exactly these policies (adding first, then removing, so the 2-to-5 limit never blocks a click)."""
    checked = lambda: page.eval("[...document.querySelectorAll('#policies input:checked')].map(x => x.value)")
    for pid in ids:
        if pid not in checked():
            assert page.click(f"#policies input[value={pid}]"); idle(page)
    for pid in checked():
        if pid not in ids:
            assert page.click(f"#policies input[value={pid}]"); idle(page)
    assert sorted(x["id"] for x in state(page, "policies")) == sorted(ids)


def table_text(page) -> str:
    return page.text("#cmp")


@pytest.fixture(scope="module")
def env():
    srv = start_server(select_backend("auto"))
    browser = cdp.Browser(BROWSERS[0][1], 1366, 768)
    page = browser.open()
    page.viewport(1366, 768)
    downloads = tempfile.mkdtemp(prefix="mavryx-dl-")
    try:
        page.allow_downloads(downloads)
    except cdp.CDPError:
        page.call("Browser.setDownloadBehavior", behavior="allow", downloadPath=downloads)
    page.navigate(url(srv))
    page.wait("window.MAVRYX && MAVRYX.state", 30, "first state")
    yield {"srv": srv, "page": page, "browser": browser, "downloads": Path(downloads)}
    browser.close()
    try:
        srv.shutdown(); srv.server_close()
    except Exception:
        pass


class TestPage:
    def test_default_session_header_and_controls(self, env):
        p = env["page"]
        idle(p)
        assert p.text("#h-scenario") == "TUNING"
        assert p.text("#h-seed").startswith("0 ")
        assert header_step(p) == "\u2013|0 of 200 done"
        assert "numbered from 0" in p.text("#step-help")
        backend = p.eval("MAVRYX.state.backend")
        assert p.text("#h-backend").startswith(backend["solver_version"] or backend["active"])
        assert p.eval("[...document.querySelectorAll('#policies input:checked')].map(x => x.value)") == ["A0_none", "A1"]
        assert p.eval("document.getElementById('left').value") == "A0_none"
        assert p.eval("document.getElementById('right').value") == "A1"
        assert not p.disabled("#start") and p.disabled("#pause") and p.disabled("#resume")
        assert not p.visible("#b-recorded") and not p.visible("#b-whatif") and not p.visible("#alert")
        assert p.visible("#b-fallback") == backend["fallback"]
        # the two checked boxes cannot be unticked (minimum two policies)
        assert p.eval("[...document.querySelectorAll('#policies input:checked')].every(x => x.disabled)")
        assert "Single run, not an evaluation: see stored 30-seed results" in p.text("#diff")
        assert p.errors == []

    def test_step_and_tick_limits(self, env):
        p = env["page"]
        assert p.click("#step"); idle(p)
        assert header_step(p) == "0|1 of 200 done" and state(p, "t") == 1
        # one numbering everywhere: the step just processed is step 0
        assert "step 0" in p.text("#map-left") and "1 of 200 done" in p.text("#map-right")
        assert "Paused after step 0" in p.text("#status")
        assert p.text("#cmp").startswith("After step 0 (1 of 200 steps)")
        assert state(p, "policies[1].internals.step") == 0
        # 2 policies on OR-Tools: nothing below 200 ms; on NetworkX: nothing below 350 ms
        floor = 350 if state(p, "backend.active") == "networkx" else 200
        offered = p.eval("[...document.querySelectorAll('#speed option')].filter(o => !o.disabled).map(o => +o.value)")
        assert min(offered) == floor and all(v >= floor for v in offered)

    def test_start_pause_resume_never_lose_state(self, env):
        p = env["page"]
        assert p.disabled("#start") and not p.disabled("#resume")    # after a step, Start gives way to Resume
        assert p.click("#reset"); idle(p)
        assert state(p, "t") == 0 and not p.disabled("#start")
        assert p.click("#start")
        p.wait("MAVRYX.ui.playing && MAVRYX.state.t >= 4", 30, "running")
        assert p.disabled("#shock-go") and p.disabled("#step") and not p.disabled("#pause")
        assert not p.click("#shock-go")                              # disabled while running
        assert p.click("#pause"); idle(p)
        t, served = state(p, "t"), p.text("#m-left")
        p.pump(1.0)                                                   # paused: nothing moves
        assert state(p, "t") == t and p.text("#m-left") == served and header_step(p) == f"{t - 1}|{t} of 200 done"
        assert "Paused after step" in p.text("#status")
        assert not p.disabled("#resume") and p.disabled("#start")
        assert p.click("#resume")
        p.wait(f"MAVRYX.state.t >= {t + 2}", 30, "resumed")
        assert p.click("#pause"); idle(p)
        assert state(p, "t") >= t + 2

    def test_whatif_shock_only_while_paused_and_labelled(self, env):
        p = env["page"]
        p.click("#shock-panel summary")
        assert not p.disabled("#shock-go")
        t = state(p, "t")
        p.type_into("#shock-mult", "20", enter=False)
        assert p.click("#shock-go")
        assert "Multiplier must be above 1" in p.text("#shock-msg")
        assert not state(p, "trace.what_if")                          # nothing sent
        p.type_into("#shock-mult", "4", enter=False)
        p.type_into("#shock-start", str(t + 2), enter=False)
        p.type_into("#shock-dur", "10", enter=False)
        assert p.click("#shock-go"); idle(p)
        assert p.visible("#b-whatif")
        assert p.text("#b-whatif").startswith("WHAT-IF SHOCK, not an evaluated scenario")
        o = state(p, "trace.overlays")[0]
        assert o["start"] == t + 2 and o["zones"] == ["B"] and o["multiplier"] == 4
        assert p.text("#h-scenario") == "TUNING + what-if"
        assert "no stored counterpart" in table_text(p)
        step_to(p, t + 4)
        assert p.visible("#b-whatif")                                 # persistent

    def test_scenario_change(self, env):
        p = env["page"]
        p.choose("#scenario", "LARGER_SPIKE"); idle(p)
        assert p.text("#h-scenario") == "LARGER_SPIKE" and p.text("#h-step") == "\u2013"
        assert not p.visible("#b-whatif")

    def test_seed_validation_and_change(self, env):
        p = env["page"]
        p.type_into("#seed", "12x"); time.sleep(0.2); idle(p)
        assert "whole number" in p.text("#seed-msg")
        assert p.eval("document.getElementById('seed').getAttribute('aria-invalid')") == "true"
        assert state(p, "meta.seed") == 0
        p.type_into("#seed", "7"); idle(p)
        p.wait("MAVRYX.state.meta.seed === 7", 30, "seed 7")
        assert p.text("#h-seed").startswith("7 ") and p.text("#seed-msg") == ""

    def test_five_policies_and_panel_choice(self, env):
        p = env["page"]
        for pid in ("A0", "NominalPlanner", "A1_cd"):
            assert p.click(f"#policies input[value={pid}]"); idle(p)
        assert [x["id"] for x in state(p, "policies")] == ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]
        header = p.eval("[...document.querySelectorAll('#cmp th')].map(x => x.textContent.trim())")
        assert header[1:] == ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]
        offered = p.eval("[...document.querySelectorAll('#speed option')].filter(o => !o.disabled).map(o => +o.value)")
        assert min(offered) == (350 if state(p, "backend.active") == "networkx" else 300)
        assert p.eval("[...document.querySelectorAll('#policies input:not(:checked)')].length") == 0
        step_to(p, 3)
        legend = p.text("#c-unmet")
        assert all(pid in legend for pid in ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd"))
        assert all(pid in p.text("#c-moves") for pid in ("A0", "A0_none", "NominalPlanner", "A1", "A1_cd"))
        p.choose("#left", "A1_cd")
        assert "A1_cd" in p.text("#label-left") or p.eval("document.getElementById('left').value") == "A1_cd"
        assert p.eval("document.getElementById('right').value") == "A1"
        p.choose("#right", "A1_cd")                                   # same as left: the two swap
        assert p.eval("[document.getElementById('left').value, document.getElementById('right').value]") == ["A1", "A1_cd"]
        assert "A1_cd" in p.text("#diff") and "A1" in p.text("#diff")
        p.choose("#focus", "NominalPlanner")
        assert p.text("#cap-fleet").endswith("NominalPlanner")
        assert p.eval("document.documentElement.scrollWidth <= window.innerWidth")
        # back to two policies
        for pid in ("A0", "NominalPlanner", "A1_cd"):
            assert p.click(f"#policies input[value={pid}]"); idle(p)
        assert [x["id"] for x in state(p, "policies")] == ["A0_none", "A1"]

    def test_export_then_import_replay(self, env):
        p, folder = env["page"], env["downloads"]
        step_to(p, 6)
        assert p.click("#export"); idle(p)
        end = time.time() + 30
        files = []
        while time.time() < end and not files:
            files = [f for f in folder.glob("*.json")]
            time.sleep(0.2)
        assert files, "the export did not produce a file"
        doc = json.loads(files[0].read_text(encoding="utf-8"))
        assert doc["kind"] == "recording" and len(doc["frames"]) == 7
        live_table = table_text(p)
        p.set_files("#import-file", str(files[0])); idle(p)
        p.wait("MAVRYX.state.kind === 'recorded'", 30, "replay")
        assert p.visible("#b-recorded") and p.text("#b-recorded").startswith("RECORDED SESSION")
        assert p.disabled("#shock-go") and p.disabled("#to-shock")
        assert p.text("#h-step") == "\u2013"
        step_to(p, 6)
        assert p.disabled("#step") and "End of the recorded session" in p.text("#status")
        assert table_text(p) == live_table                            # same numbers as the live run
        assert p.click("#reset"); idle(p)
        assert state(p, "kind") == "live" and not p.visible("#b-recorded")

    def test_import_fixture_shows_whatif_in_replay(self, env):
        p = env["page"]
        p.set_files("#import-file", str(FIXTURE)); idle(p)
        p.wait("MAVRYX.state.kind === 'recorded'", 30, "replay")
        assert not p.visible("#b-whatif")
        step_to(p, 21)
        assert p.visible("#b-whatif") and p.visible("#b-recorded")
        assert p.click("#reset"); idle(p)

    def test_import_rejects_a_bad_file(self, env):
        p = env["page"]
        bad = Path(tempfile.mkdtemp(prefix="mavryx-bad-")) / "not_a_session.json"
        bad.write_text('{"schema_version": 2, "kind": "recording"}', encoding="utf-8")
        p.set_files("#import-file", str(bad))
        p.wait("!document.getElementById('alert').hidden", 30, "the import error"); idle(p)
        assert p.visible("#alert") and "not a valid recorded session" in p.text("#alert-text")
        assert state(p, "kind") == "live"

    def test_determinism_through_the_ui(self, env):
        p = env["page"]
        p.choose("#scenario", "TUNING"); idle(p)
        p.type_into("#seed", "3"); p.wait("MAVRYX.state.meta.seed === 3", 30); idle(p)
        assert p.click("#start"); p.wait("MAVRYX.state.t >= 15", 60)
        assert p.click("#pause"); idle(p)
        p.pump(0.5)
        assert p.click("#resume"); p.wait("MAVRYX.state.t >= 30", 60)
        assert p.click("#pause"); idle(p)
        assert p.click("#to-end"); idle(p, 300)
        first = (table_text(p), p.text("#m-left"), p.text("#m-right"), state(p, "policies.map(x => x.metrics)"))
        # exhausted horizon
        assert "Run complete" in p.text("#status")
        assert p.disabled("#step") and p.disabled("#start") and p.disabled("#resume") and p.disabled("#to-end")
        assert p.click("#reset"); idle(p)
        assert p.click("#to-end"); idle(p, 300)
        second = (table_text(p), p.text("#m-left"), p.text("#m-right"), state(p, "policies.map(x => x.metrics)"))
        assert first == second

    def test_run_to_shock_to_move_and_preset(self, env):
        p = env["page"]
        assert p.click("#reset"); idle(p)
        assert p.click("#to-shock"); idle(p, 120)
        assert state(p, "t") == 80                                   # TUNING spike onset, not yet processed
        assert p.click("#to-move"); idle(p, 300)
        a1 = p.eval("MAVRYX.state.policies.find(x => x.id === 'A1')")
        assert state(p, "done") or a1["moves"], "stopped without an A1 move before the end"
        p.choose("#preset", "main"); idle(p)
        assert p.text("#h-scenario") == "SHOCK_PLUS_DRIFT" and p.text("#h-seed").startswith("8 ")
        p.choose("#scenario", "TUNING"); idle(p)
        p.type_into("#seed", "0"); p.wait("MAVRYX.state.meta.seed === 0", 30); idle(p)

    # ------------------------------------------------------------------ Step 4
    def test_intelligence_panel_a1_and_oracle_line(self, env):
        p = env["page"]
        set_policies(p, ["A0_none", "A1"])                              # an import earlier changed the ticked set
        assert p.click("#reset"); idle(p)
        assert state(p, "meta.scenario") == "TUNING" and state(p, "meta.seed") == 0
        assert p.click("#to-shock"); idle(p, 120)
        step_to(p, 86)
        p.choose("#intel-policy", "A1"); idle(p)
        a1 = p.eval("MAVRYX.state.policies.find(x => x.id === 'A1')")
        assert p.visible("#intel-body") and not p.visible("#intel-none")
        assert p.text("#intel-title") == "Intelligence panel: A1"
        why = p.eval("[...document.querySelectorAll('#why li')].map(x => x.textContent)")
        assert why and why == a1["why"]                               # generated server-side, shown verbatim
        cal = a1["calibration"]
        assert "computed from this run" in p.text("#calib")
        assert f"of {cal['scored']} scored one-step forecasts ({cal['covered']} covered)" in p.text("#calib")
        zt = p.text("#intel-zones")
        assert "coordinator output (approximate), not an input to planning" in zt
        assert p.eval("document.querySelectorAll('#intel-zones tr').length") == 9
        E = a1["internals"]
        for z, row in zip(E["zones"], p.eval("[...document.querySelectorAll('#intel-zones tr')].slice(1).map(r => [...r.cells].map(c => c.textContent))")):
            h = z["horizons"][0]
            assert row[0] == z["zone"] and row[1] == str(z["pending"]) and row[2] == str(z["idle"])
            assert row[4].startswith(f"{h['mean']} ({h['lo']}\u2013{h['hi']})")
        assert p.eval("!!document.querySelector('#c-fc-history svg')")
        assert not p.visible("#cusum-block")                          # A1 has no detector
        # Oracle reference line on the cumulative-unmet chart
        ref = state(p, "reference")
        assert ref["id"] == "Oracle"
        assert "clairvoyant benchmark (sees future demand), not a deployable policy" in p.text("#c-unmet")
        note = p.text("#oracle-note")
        assert f"So far: {ref['cum_unmet']} unmet" in note
        assert f"unmet including waiting: {ref['stored_unmet_incl_pending']}" in note
        assert "not a guaranteed lower bound" in note
        # a policy without internals: one line plus dashes with the reason
        p.choose("#intel-policy", "A0_none"); idle(p)
        assert p.visible("#intel-none") and not p.visible("#intel-body")
        assert p.eval("document.querySelectorAll('#intel-none tr').length") == 6
        assert p.text("#intel-none").count("\u2013") >= 6
        p.choose("#intel-policy", "A1"); idle(p)

    def test_intelligence_panel_a1_cd_with_alarm(self, env):
        p = env["page"]
        set_policies(p, ["A0_none", "A1", "A1_cd"])
        assert p.click("#to-shock"); idle(p, 120)
        step_to(p, 96)
        p.choose("#intel-policy", "A1_cd"); idle(p)
        cd = p.eval("MAVRYX.state.policies.find(x => x.id === 'A1_cd')")
        C = cd["internals"]["cusum"]
        assert C["detections"], "expected a CUSUM alarm by step 95 on TUNING seed 0"
        assert p.visible("#cusum-block")
        al = p.text("#alarms")
        for d in C["detections"]:
            assert f"step {d['step']}: zone {d['zone']}" in al
        tips = p.eval("[...document.querySelectorAll('#c-demand [data-tip]')].map(x => x.getAttribute('data-tip')).filter(t => t.includes('CUSUM alarm'))")
        assert len(tips) == len(C["detections"])                      # one marker per alarm on the demand chart
        held = [z["zone"] for z in cd["internals"]["zones"] if z["change_hold"]]
        assert held
        rows = p.eval("[...document.querySelectorAll('#intel-zones tr')].slice(1).map(r => [...r.cells].map(c => c.textContent))")
        for r in rows:
            if r[0] in held:
                assert r[5] == "fast-adapting belief (CUSUM hold)"    # no reliability score for held zones
            else:
                assert "CUSUM hold" not in r[5]
        set_policies(p, ["A0_none", "A1"])

    def test_results_panel_and_claims_box(self, env):
        from prototype import results_panel
        p = env["page"]
        p.wait("document.querySelectorAll('#r-scen tr').length > 1", 30, "stored results")
        R = results_panel.build()
        rows = p.eval("[...document.querySelectorAll('#r-scen tr')].map(r => [...r.cells].map(c => c.textContent))")
        assert len(rows) == len(R["per_scenario"]["rows"]) + 2         # header, 7 scenarios, summary
        for r, row in zip(R["per_scenario"]["rows"], rows[1:]):
            assert row[0].startswith(r["scenario"]) and row[1] == f2(r["a1_unmet"])
            for k, ref in enumerate(("A0", "A0_none", "NominalPlanner")):
                c = r["comparisons"][ref]
                assert row[2 + k].startswith(ci(c)) and c["reading"] in row[2 + k]
                assert f"A1 fewer {c['seeds_a1_fewer']} \u00b7 equal {c['seeds_equal']} \u00b7 A1 more {c['seeds_a1_more']}" in row[2 + k]
        crit = R["per_scenario"]["criterion"]
        assert f"met in {crit['met']} of {crit['of']}" in rows[-1][-1]
        src = p.text("#r-scen-src")
        assert all(f in src for f in R["per_scenario"]["source"]["files"]) and "backend ortools" in src
        orows = p.eval("[...document.querySelectorAll('#r-oracle tr')].slice(1).map(r => [...r.cells].map(c => c.textContent))")
        for r, row in zip(R["oracle"]["rows"], orows):
            assert row[:5] == [r["scenario"], f2(r["A0"]), f2(r["A1"]), f2(r["Oracle"]), f2(r["a1_minus_oracle"])]
        brows = p.eval("[...document.querySelectorAll('#r-oracle-b tr')].slice(1).map(r => [...r.cells].map(c => c.textContent))")
        assert [b[0] for b in brows] == [r["scenario"] for r in R["oracle"]["by_backend"]["rows"]]
        tuning = next(b for b in brows if b[0] == "TUNING")
        assert tuning[1:] == [f2(next(r for r in R["oracle"]["by_backend"]["rows"] if r["scenario"] == "TUNING")[k]) for k in ("networkx", "ortools")]
        d4 = p.text("#r-day4")
        for r in R["day4"]["rows"]:
            assert r["label"] in d4
        assert all(f in p.text("#r-day4-src") for f in R["day4"]["source"]["files"])
        # the collapsible box starts closed and lists the claims that are not allowed
        assert p.eval("document.getElementById('claims').open") is False
        assert p.eval("document.getElementById('claims-no').checkVisibility()") is False
        assert p.click("#claims summary")
        assert p.eval("document.getElementById('claims').open") is True
        assert p.eval("document.getElementById('claims-no').checkVisibility()") is True
        assert p.eval("[...document.querySelectorAll('#claims-no li')].map(x => x.textContent)") == R["claims"]["not_allowed"]
        assert R["claims"]["scope"] == p.text("#claims-scope")
        assert p.click("#claims summary")
        body = p.text("body").lower()
        assert " wins" not in body and "bocpd" in body                # BOCPD only appears as "not implemented"
        assert "bocpd was not implemented" in body

    def test_layout_fixes(self, env):
        p = env["page"]
        p.viewport(1366, 768); time.sleep(0.4)
        p.eval("window.scrollTo(0, 0)"); time.sleep(0.2)
        # key metrics for both panels are visible on the first screen at 1366x768
        assert p.eval("Math.max(document.getElementById('m-left').getBoundingClientRect().bottom, document.getElementById('m-right').getBoundingClientRect().bottom)") <= 768
        assert p.eval("document.getElementById('h-step').getBoundingClientRect().bottom") <= 768
        # grouped transit labels: "\u00d7n \u2192F in k"; no old "2\u00d7 " form and no overlapping labels
        assert p.click("#reset"); idle(p)
        step_to(p, 30)
        for side in ("map-left", "map-right"):
            labels = p.eval(f"[...document.querySelectorAll('#{side} g.tl text')].map(t => t.textContent)")
            assert all(re.fullmatch(r"(\u00d7\d+ )?\u2192[A-H] in -?\d+", x) for x in labels), labels
            boxes = p.eval(f"[...document.querySelectorAll('#{side} g.tl text')].map(t => {{ const b = t.getBBox(); return [b.x, b.y, b.width, b.height]; }})")
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    a, b = boxes[i], boxes[j]
                    assert not (a[0] < b[0] + b[2] - 1 and b[0] < a[0] + a[2] - 1 and a[1] < b[1] + b[3] - 1 and b[1] < a[1] + a[3] - 1), (side, labels[i], labels[j])

    def test_error_state_after_forced_failure(self, env):
        p, srv = env["page"], env["srv"]
        assert p.click("#reset"); idle(p)
        step_to(p, 2)
        run = srv.app.session.runs[0]

        def boom():
            raise RuntimeError("forced failure for the UI test")
        run.step = boom
        assert p.click("#step"); idle(p)
        assert p.visible("#alert") and "forced failure for the UI test" in p.text("#alert-text")
        assert "Press Reset" in p.text("#alert-text")
        assert p.disabled("#step") and p.disabled("#start") and p.disabled("#resume") and p.disabled("#shock-go")
        assert "Run stopped after an error" in p.text("#status")
        assert p.text("#h-scenario") == "TUNING"                       # never a blank page
        assert p.click("#alert-reset"); idle(p)
        assert not p.visible("#alert") and state(p, "t") == 0 and not p.disabled("#step")

    def test_layout_without_horizontal_scroll(self, env):
        p = env["page"]
        for w, h in ((1366, 768), (1920, 1080)):
            p.viewport(w, h); time.sleep(0.4)
            assert p.eval("document.documentElement.scrollWidth <= window.innerWidth"), (w, h)
            assert p.eval("parseFloat(getComputedStyle(document.body).fontSize)") >= 16
        p.viewport(1366, 768)

    def test_no_request_leaves_the_local_server(self, env):
        p, srv = env["page"], env["srv"]
        local = f"http://127.0.0.1:{srv.server_address[1]}/"
        outside = [u for u in p.requests if not (u.startswith(local) or u.startswith(("data:", "blob:")))]
        assert p.requests and outside == []
        assert p.errors == []

    def test_lost_connection_is_reported(self, env):
        p, srv = env["page"], env["srv"]
        srv.shutdown(); srv.server_close()
        assert p.click("#step"); idle(p)
        assert p.visible("#alert") and "Lost connection" in p.text("#alert-text")
        assert p.disabled("#step") and p.text("#h-scenario") == "TUNING"


def test_fallback_banner():
    """A forced fallback (OR-Tools treated as unavailable) shows the banner and the 350 ms floor."""
    info = BackendInfo("auto", "networkx", True, "OR-Tools import disabled for this test (forced fallback)")
    srv = start_server(info)
    browser = cdp.Browser(BROWSERS[0][1], 1366, 768)
    try:
        p = browser.open(); p.viewport(1366, 768)
        p.navigate(url(srv)); p.wait("window.MAVRYX && MAVRYX.state", 30); idle(p)
        assert p.visible("#b-fallback") and p.text("#b-fallback").startswith("SOLVER FALLBACK")
        assert "forced fallback" in p.text("#b-fallback") and "(FALLBACK)" in p.text("#h-backend")
        offered = p.eval("[...document.querySelectorAll('#speed option')].filter(o => !o.disabled).map(o => +o.value)")
        assert min(offered) == 350
        assert p.click("#step"); idle(p)
        assert state(p, "t") == 1 and p.visible("#b-fallback") and p.errors == []
    finally:
        browser.close(); srv.shutdown(); srv.server_close()


@pytest.mark.parametrize("name,exe", BROWSERS[1:] or [pytest.param("none", "", marks=pytest.mark.skip(reason="only one browser installed"))])
def test_other_browser_smoke(name, exe):
    srv = start_server(select_backend("auto"))
    browser = cdp.Browser(exe, 1366, 768)
    try:
        p = browser.open(); p.viewport(1366, 768)
        p.navigate(url(srv)); p.wait("window.MAVRYX && MAVRYX.state", 30); idle(p)
        assert p.click("#start"); p.wait("MAVRYX.state.t >= 3", 30)
        assert p.click("#pause"); idle(p)
        assert p.click("#step"); idle(p)
        for pid in ("A0", "NominalPlanner", "A1_cd"):
            assert p.click(f"#policies input[value={pid}]"); idle(p)
        assert len(state(p, "policies")) == 5
        assert p.click("#step"); idle(p)
        assert p.eval("document.documentElement.scrollWidth <= window.innerWidth")
        local = url(srv)
        assert [u for u in p.requests if not u.startswith((local, "data:", "blob:"))] == []
        assert p.errors == []
    finally:
        browser.close(); srv.shutdown(); srv.server_close()
