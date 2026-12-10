"""Prototype Step 5: launcher, stop/restart, recorded-only mode, demo library, NetworkX fallback, self-check,
batch files.  Servers are started as separate processes (as on demo day) with their own run folder, so a
demo running on this machine is not touched.
"""
from __future__ import annotations

import gzip
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from prototype import library, recording

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
FORBIDDEN = ("numpy", "pandas", "ortools", "networkx", "agents", "forecasting", "optimization", "environment",
             "evaluation", "review", "earlywarn")
BATS = ["start_demo.bat", "demo_stop.bat", "demo_restart.bat", "demo_selfcheck.bat", "demo_recorded.bat",
        "demo_install_offline.bat"]


# ------------------------------------------------------------------------------------------- helpers
def env_for(run_dir: Path, **extra) -> dict:
    e = {**os.environ, "MAVRYX_RUN_DIR": str(run_dir), "MAVRYX_LOG": str(run_dir / "server.log"),
         "MAVRYX_NOPAUSE": "1", "PYTHONIOENCODING": "utf-8"}
    for k in ("MAVRYX_BLOCK_ORTOOLS", "MAVRYX_BLOCK_IMPORTS"):
        e.pop(k, None)
    e.update(extra)
    return e


def http(port, path, body=None, expect=200, headers=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", None if body is None else json.dumps(body).encode(),
                                 {"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            code, data = r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        code, data = e.code, json.loads(e.read() or b"{}")
    assert code == expect, (path, code, data)
    return data


class Launched:
    def __init__(self, run_dir: Path, args=(), **env):
        self.run_dir, self.env = run_dir, env_for(run_dir, **env)
        self.out = run_dir / f"launch_{time.time_ns()}.txt"
        self.t0 = time.time()
        self.proc = subprocess.Popen([PY, "-m", "prototype.launch", "--no-browser", *args], cwd=ROOT, env=self.env,
                                     stdout=open(self.out, "w", encoding="utf-8"), stderr=subprocess.STDOUT)
        self.run = None
        end = time.time() + 90
        while time.time() < end:
            f = run_dir / "demo.json"
            # a venv python.exe is a redirector that starts the real interpreter as a child, so the PID in the
            # run file is not Popen.pid: recognise our run by the file being written after this launch began
            if f.is_file() and f.stat().st_mtime >= self.t0 - 0.5:
                try:
                    run = json.loads(f.read_text(encoding="utf-8"))
                    if run.get("pid"):
                        self.run = run
                        break
                except ValueError:
                    pass
            if self.proc.poll() is not None:
                break
            time.sleep(0.2)
        self.ready_after = time.time() - self.t0
        while self.run and time.time() < end and "To stop:" not in self.text:      # summary printed after run file
            time.sleep(0.1)

    @property
    def text(self) -> str:
        return self.out.read_text(encoding="utf-8")

    def stop(self) -> subprocess.CompletedProcess:
        r = subprocess.run([PY, "-m", "prototype.control", "stop"], cwd=ROOT, env=self.env, capture_output=True,
                           text=True, timeout=60)
        try:
            self.proc.wait(30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        return r


@pytest.fixture
def run_dir(tmp_path):
    return tmp_path


# ------------------------------------------------------------------------------------------- library
def test_library_manifest_and_files():
    m = library.manifest()
    ids = [it["id"] for it in m["items"]]
    assert ids == ["tuning_default", "larger_spike", "shock_plus_drift", "five_policies", "whatif_shock"]
    assert m["default"] == "tuning_default" and m["schema_version"] == recording.SCHEMA_VERSION
    for it in m["items"]:
        for k in ("scenario", "seed", "policies", "backend", "commit", "tree_clean", "sha256", "file", "steps"):
            assert k in it, (it["id"], k)
        assert it["backend"]["active"] == "ortools" and it["steps"] == 200
        assert it["what_if"] == (it["id"] == "whatif_shock")
        if not it["what_if"]:                       # every recorded end value equals the stored evaluation cell
            for pid, v in it["end_unmet_incl_pending"].items():
                assert it["stored_unmet_incl_pending"][pid] == v, (it["id"], pid)
    assert len(m["items"][3]["policies"]) == 5
    assert all(r["ok"] for r in library.verify()) and len(library.verify()) == 7


def test_library_loads_without_policy_code():
    code = (f"import sys, json; sys.path.insert(0, {str(ROOT)!r})\n"
            "import prototype.library as L, prototype.recording as R\n"
            "out = []\n"
            "for it in L.items():\n"
            "    s = R.RecordedSession(L.load(it['id'])); s.seek(it['steps']); st = s.state()\n"
            "    out.append([it['id'], st['t'], st['banner'][:16], st['trace']['what_if'], len(st['policies'])])\n"
            f"bad = [m for m in sys.modules if m.split('.')[0] in {FORBIDDEN!r}]\n"
            "print(json.dumps({'items': out, 'bad': bad}))")
    r = subprocess.run([PY, "-I", "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    res = json.loads(r.stdout)
    assert res["bad"] == []
    assert [x[1] for x in res["items"]] == [200] * 5
    assert all(x[2] == "RECORDED SESSION" for x in res["items"])
    assert [x[3] for x in res["items"]] == [False, False, False, False, True]


def test_library_rejects_a_changed_file(tmp_path, monkeypatch):
    src = library.LIB
    for f in src.iterdir():
        (tmp_path / f.name).write_bytes(f.read_bytes())
    monkeypatch.setattr(library, "LIB", tmp_path)
    monkeypatch.setattr(library, "MANIFEST", tmp_path / "manifest.json")
    p = tmp_path / "larger_spike.json.gz"
    doc = json.loads(gzip.decompress(p.read_bytes()))
    doc["frames"][5]["policies"]["A1"]["metrics"]["unmet"] += 1        # tamper
    p.write_bytes(gzip.compress(json.dumps(doc).encode()))
    with pytest.raises(library.LibraryError, match="does not match its manifest hash"):
        library.load("larger_spike")
    assert library.load("tuning_default")["kind"] == "recording"


# ----------------------------------------------------------------------------- launcher and control
def test_recorded_mode_when_the_live_engine_cannot_start(run_dir):
    L = Launched(run_dir, ("--port", "0"), MAVRYX_BLOCK_IMPORTS="numpy,pandas,ortools,networkx")
    try:
        assert L.run is not None, L.text
        assert "RECORDED mode" in L.text and "numpy" in L.text and "RECORDED SESSIONS ONLY" in L.text
        port = L.run["port"]
        assert http(port, "/api/health")["mode"] == "recorded" and L.run["mode"] == "recorded"
        o = http(port, "/api/options")
        assert o["mode"] == "recorded_only" and "numpy" in o["mode_reason"] and len(o["library"]) == 5
        S = http(port, "/api/state")
        assert S["kind"] == "recorded" and S["meta"]["scenario"] == "TUNING"
        for it in o["library"]:
            S = http(port, "/api/library/load", {"id": it["id"]})
            S = http(port, "/api/step", {"run_id": S["session"]["run_id"], "n": 25})
            assert S["t"] == 25 and S["kind"] == "recorded"
        assert "live engine is not running" in http(port, "/api/reset", {}, expect=400)["error"]
        assert http(port, "/api/results")["snapshot"]["taken"]
    finally:
        r = L.stop()
    assert r.returncode == 0 and "Stopped cleanly" in r.stdout
    assert L.proc.returncode == 0 and not (run_dir / "demo.json").exists()


def test_recorded_switch_and_live_only(run_dir):
    L = Launched(run_dir, ("--recorded", "--port", "0"))
    try:
        assert L.run["mode"] == "recorded" and "on request" in L.text
    finally:
        L.stop()
    r = subprocess.run([PY, "-m", "prototype.launch", "--no-browser", "--live-only", "--port", "0"], cwd=ROOT, capture_output=True,
                       text=True, timeout=120, env=env_for(run_dir, MAVRYX_BLOCK_IMPORTS="numpy"))
    assert r.returncode == 1 and "Cannot start the live engine" in r.stdout
    assert not (run_dir / "demo.json").exists()


def test_busy_port_already_running_and_stop(run_dir):
    blocker = socket.socket()
    blocker.bind(("127.0.0.1", 0)); blocker.listen(1)
    busy = blocker.getsockname()[1]
    L = Launched(run_dir, ("--port", str(busy)))
    try:
        assert L.run is not None, L.text
        assert L.run["port"] != busy and f"Port {busy} is busy" in L.text
        assert http(L.run["port"], "/api/health")["mode"] == "live"
        # a second start finds the running demo and starts nothing
        r = subprocess.run([PY, "-m", "prototype.launch", "--no-browser"], cwd=ROOT, capture_output=True, text=True,
                           timeout=60, env=L.env)
        assert r.returncode == 0 and "already running" in r.stdout
        assert json.loads((run_dir / "demo.json").read_text())["pid"] == L.run["pid"]
        # shutdown without the token is refused
        http(L.run["port"], "/api/shutdown", {}, expect=403)
        http(L.run["port"], "/api/shutdown", {}, expect=403, headers={"X-Mavryx-Token": "wrong"})
    finally:
        r = L.stop()
        blocker.close()
    assert "Stopped cleanly" in r.stdout and L.proc.returncode == 0
    assert "Stopped. The demo server has shut down." in L.text
    r = subprocess.run([PY, "-m", "prototype.control", "stop"], cwd=ROOT, capture_output=True, text=True, timeout=60,
                       env=L.env)
    assert r.returncode == 0 and "not running" in r.stdout


def test_stale_run_file_is_cleared(run_dir):
    (run_dir / "demo.json").write_text(json.dumps({"pid": 4_000_000, "port": 1, "token": "x", "url": "x"}))
    r = subprocess.run([PY, "-m", "prototype.control", "stop"], cwd=ROOT, capture_output=True, text=True, timeout=60,
                       env=env_for(run_dir))
    assert r.returncode == 0 and "out-of-date" in r.stdout and not (run_dir / "demo.json").exists()


def test_restart_within_30_seconds(run_dir):
    L = Launched(run_dir, ("--port", "0"))
    try:
        assert L.run is not None, L.text
    finally:
        t0 = time.time()
        L.stop()
    L2 = Launched(run_dir, ("--port", "0"))
    try:
        assert L2.run is not None, L2.text
        took = time.time() - t0
        assert took < 30, took
        assert http(L2.run["port"], "/api/health")["pid"] == L2.run["pid"]
    finally:
        L2.stop()


def test_forced_networkx_fallback(run_dir):
    L = Launched(run_dir, ("--port", "0"), MAVRYX_BLOCK_ORTOOLS="1")
    try:
        assert L.run is not None, L.text
        assert "ortools:  NOT AVAILABLE" in L.text and "FALLBACK" in L.text
        port = L.run["port"]
        h = http(port, "/api/health")
        assert h["backend"] == "networkx" and h["fallback"] is True
        o = http(port, "/api/options")
        assert o["tick_ms"]["networkx"] == 350 and o["backend"]["fallback"] is True
        S = http(port, "/api/state")
        assert S["backend"]["active"] == "networkx" and S["backend"]["fallback"] is True
        while not S["done"]:
            S = http(port, "/api/step", {"run_id": S["session"]["run_id"], "n": 25})
        ref = S["reference"]
        assert ref["backend"] == "networkx" and len(ref["series"]) == 200
        assert ref["stored_unmet_incl_pending"] is None and "OR-Tools" in ref["stored_reason"]
    finally:
        L.stop()


# ------------------------------------------------------------------------------------------- self-check
def test_selfcheck_passes(tmp_path):
    out = tmp_path / "sc.md"
    t0 = time.time()
    r = subprocess.run([PY, "-m", "prototype.selfcheck", "--out", str(out)], cwd=ROOT, capture_output=True,
                       text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    text = out.read_text(encoding="utf-8")
    assert text.startswith("# MAVRYX self-check: PASS") and time.time() - t0 < 180
    assert text.count("| yes |") == 9                     # 9 parity cells, all equal
    for name in ("Frozen configs", "Stored result files", "Offline assets", "Schema validation", "Step latency", "Port"):
        assert f"| {name} |" in text


# ------------------------------------------------------------------------------------------- batch files
def test_batch_files_are_crlf_ascii_and_reference_real_paths():
    for name in BATS + ["prototype/bin/find_python.bat", "prototype/bin/find_base_python.bat"]:
        raw = (ROOT / name).read_bytes()
        raw.decode("ascii")
        assert b"\n" in raw and raw.count(b"\n") == raw.count(b"\r\n"), name
        assert b"powershell" not in raw.lower(), name
    assert (ROOT / "prototype" / "requirements-demo.txt").is_file()


@pytest.mark.skipif(os.name != "nt", reason="Windows batch files")
def test_start_demo_bat_and_demo_stop_bat(run_dir):
    env = env_for(run_dir)
    out = run_dir / "bat.txt"
    p = subprocess.Popen(["cmd", "/c", str(ROOT / "start_demo.bat"), "--no-browser", "--port", "0"], cwd=ROOT, env=env,
                         stdout=open(out, "w"), stderr=subprocess.STDOUT)
    try:
        end = time.time() + 90
        while time.time() < end and not (run_dir / "demo.json").is_file() and p.poll() is None:
            time.sleep(0.2)
        run = json.loads((run_dir / "demo.json").read_text())
        assert http(run["port"], "/api/health")["app"] == "mavryx"
    finally:
        r = subprocess.run(["cmd", "/c", str(ROOT / "demo_stop.bat")], cwd=ROOT, env=env, capture_output=True,
                           text=True, timeout=60)
        p.wait(30)
    assert r.returncode == 0 and "Stopped cleanly" in r.stdout
    assert p.returncode == 0 and "MAVRYX demo is running" in out.read_text()
    assert not (run_dir / "demo.json").exists()


# ------------------------------------------------------------------------------------------- browser
from prototype import cdp  # noqa: E402

BROWSERS = cdp.find_browsers()
needs_browser = pytest.mark.skipif(not BROWSERS, reason="no headless browser found (Edge or Chrome)")
IDLE = "window.MAVRYX && MAVRYX.state && !MAVRYX.ui.busy && !MAVRYX.ui.playing && !MAVRYX.ui.seeking"


def _serve(**kw):
    import threading
    from prototype.server import make_server
    srv = make_server(0, **kw)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture(scope="module")
def browser():
    if not BROWSERS:
        pytest.skip("no headless browser")
    b = cdp.Browser(BROWSERS[0][1], 1366, 768)
    yield b
    b.close()


def _open(browser, srv, query=""):
    page = browser.new_tab()                      # one tab per page (open() returns the same first tab)
    page.call("Page.bringToFront")
    page.viewport(1366, 768)
    page.navigate(f"http://127.0.0.1:{srv.server_address[1]}/{query}")
    page.wait("window.MAVRYX && MAVRYX.state && document.querySelectorAll('#library option').length", 60, "first state")
    page.wait(IDLE, 60, "idle")
    return page


@needs_browser
def test_keyboard_shortcuts_and_help_line(browser):
    srv = _serve(backend="auto")
    try:
        page = _open(browser, srv)
        assert page.text("#step-help").startswith("Keys: Space = start / pause, N = one step, R = reset.")
        run0 = page.eval("MAVRYX.state.session.run_id")
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t === 1", 30, "N steps once")
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t === 2", 30, "N steps again")
        page.key(" "); page.wait("MAVRYX.ui.playing", 10, "Space starts")
        page.wait("MAVRYX.state.t >= 5", 30, "playing advances")
        page.key(" "); page.wait(IDLE, 30, "Space pauses")
        t = page.eval("MAVRYX.state.t"); time.sleep(1.0)
        assert page.eval("MAVRYX.state.t") == t and not page.eval("MAVRYX.ui.playing")
        # keys typed into a field are not shortcuts
        page.eval("document.getElementById('seed').focus()")
        page.call("Input.dispatchKeyEvent", type="keyDown", key="n", code="KeyN", windowsVirtualKeyCode=78, text="n")
        page.call("Input.dispatchKeyEvent", type="keyUp", key="n", code="KeyN", windowsVirtualKeyCode=78)
        time.sleep(0.5)
        assert page.eval("MAVRYX.state.t") == t
        assert page.eval("document.getElementById('seed').value") == "0n"     # the key went into the field
        page.key("r"); time.sleep(0.5)                       # an invalid seed blocks Reset (message shown)
        assert page.eval("MAVRYX.state.t") == t and page.eval("MAVRYX.ui.seedError")
        page.eval("const s = document.getElementById('seed'); s.value = '0';"
                  "s.dispatchEvent(new Event('input', {bubbles: true})); s.dispatchEvent(new Event('change', {bubbles: true}))")
        page.wait(IDLE, 60, "seed restored")
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t >= 1", 30, "N steps")
        run1 = page.eval("MAVRYX.state.session.run_id")
        page.key("r"); page.wait(IDLE + f" && MAVRYX.state.t === 0 && MAVRYX.state.session.run_id !== {run1}", 60, "R resets")
        assert run1 != run0 or page.eval("MAVRYX.state.session.run_id") != run0
    finally:
        srv.shutdown(); srv.server_close()


@needs_browser
def test_present_mode(browser):
    srv = _serve(backend="auto")
    try:
        normal, present = _open(browser, srv), _open(browser, srv, "?present=1")
        assert not normal.eval("document.body.classList.contains('present')")
        assert present.eval("document.body.classList.contains('present')")
        fs = "parseFloat(getComputedStyle(document.body).fontSize)"
        assert present.eval(fs) > normal.eval(fs) * 1.1
        dbg = "[...document.querySelectorAll('.debug')].filter(e => e.checkVisibility()).length"
        assert normal.eval("document.querySelectorAll('.debug').length") >= 6 and normal.eval(dbg) >= 4
        assert present.eval(dbg) == 0
        for sel in ("#start", "#step", "#reset", "#library", "#lib-load"):
            assert present.visible(sel), sel
        present.call("Page.bringToFront")
        present.key("n"); present.wait(IDLE + " && MAVRYX.state.t === 1", 30, "shortcuts work in present mode")
    finally:
        srv.shutdown(); srv.server_close()


@needs_browser
def test_demo_library_in_live_mode(browser):
    srv = _serve(backend="auto")
    try:
        page = _open(browser, srv)
        opts = page.eval("[...document.querySelectorAll('#library option')].map(o => o.value).filter(Boolean)")
        assert opts == [it["id"] for it in library.items()]
        assert page.eval("document.getElementById('b-recorded').hidden") and page.eval("document.getElementById('b-mode').hidden")
        page.choose("#library", "larger_spike"); assert page.click("#lib-load")
        page.wait(IDLE + " && MAVRYX.state.kind === 'recorded'", 60, "library session loaded")
        assert page.visible("#b-recorded") and "RECORDED SESSION" in page.text("#b-recorded")
        assert page.eval("MAVRYX.state.meta.scenario") == "LARGER_SPIKE" and page.eval("MAVRYX.ui.libId") == "larger_spike"
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t === 1", 30, "replay steps")
        # Reset returns to a live run with the page's settings
        page.key("r"); page.wait(IDLE + " && MAVRYX.state.kind !== 'recorded'", 60, "live again")
        assert page.eval("document.getElementById('b-recorded').hidden")
    finally:
        srv.shutdown(); srv.server_close()


@needs_browser
def test_recorded_only_mode_page(browser):
    srv = _serve(mode="recorded", reason="test: numpy could not be imported")
    try:
        page = _open(browser, srv)
        assert page.visible("#b-mode") and "RECORDED SESSIONS ONLY" in page.text("#b-mode")
        assert "numpy could not be imported" in page.text("#b-mode")
        assert page.visible("#b-recorded") and page.eval("MAVRYX.state.meta.scenario") == "TUNING"
        for sel in ("#scenario", "#seed", "#preset"):
            assert page.eval(f"document.querySelector('{sel}').disabled"), sel
        assert page.eval("[...document.querySelectorAll('#policies input')].every(x => x.disabled)")
        assert not page.eval("document.getElementById('lib-load').disabled")
        page.choose("#library", "five_policies"); assert page.click("#lib-load")
        page.wait(IDLE + " && MAVRYX.state.policies.length === 5", 60, "five-policy session")
        page.wait("!document.getElementById('r-snapshot').hidden", 30, "results snapshot note")
        assert "snapshot" in page.text("#r-snapshot").lower()
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t === 1", 30, "step 1")
        page.key("n"); page.wait(IDLE + " && MAVRYX.state.t === 2", 30, "step 2")
        page.key("r"); page.wait(IDLE + " && MAVRYX.state.t === 0 && MAVRYX.ui.libId === 'five_policies'", 60,
                                 "R replays the same library session")
        assert page.eval("MAVRYX.state.kind") == "recorded"
        assert not page.eval("document.querySelector('.alert:not([hidden])')")
    finally:
        srv.shutdown(); srv.server_close()


@needs_browser
def test_networkx_fallback_page(browser):
    from prototype.registry import BackendInfo
    info = BackendInfo("auto", "networkx", True, "test: OR-Tools import blocked")
    srv = _serve(backend=info)
    try:
        page = _open(browser, srv)
        assert page.visible("#b-fallback") and "SOLVER FALLBACK" in page.text("#b-fallback")
        assert page.eval("minTick()") == 350
        page.eval("document.getElementById('speed').value = document.getElementById('speed').options[0].value")
        assert page.eval("interval()") >= 350
        t0 = page.eval("MAVRYX.state.t"); started = time.time()
        page.key(" "); page.wait("MAVRYX.ui.playing", 10, "playing")
        time.sleep(3.5)
        page.key(" "); page.wait(IDLE, 30, "paused")
        rate = (page.eval("MAVRYX.state.t") - t0) / (time.time() - started)
        assert 0 < rate <= 1 / 0.35 + 0.3, rate                  # never faster than the 350 ms floor
        page.wait("!document.getElementById('r-backend-note').hidden", 30, "results-panel NetworkX note")
        note = page.text("#r-backend-note")
        assert "OR-Tools" in note and "NetworkX" in note
        assert "uses NetworkX" in page.text("#recorded-note") or "NetworkX" in page.text("#recorded-note")
    finally:
        srv.shutdown(); srv.server_close()


@needs_browser
def test_browser_crash_reopen_continues_the_same_run():
    """The run lives in the server: killing the whole browser and opening the address again shows the same run."""
    srv = _serve(backend="auto")
    try:
        b1 = cdp.Browser(BROWSERS[0][1], 1366, 768)
        p = b1.new_tab(); p.call("Page.bringToFront")
        p.navigate(f"http://127.0.0.1:{srv.server_address[1]}/")
        p.wait(IDLE, 60, "idle")
        for i in range(1, 13):
            p.key("n"); p.wait(IDLE + f" && MAVRYX.state.t === {i}", 30, f"step {i}")
        run = p.eval("MAVRYX.state.session.run_id")
        b1.close()                                           # ends the browser process, as a crash would
        b2 = cdp.Browser(BROWSERS[0][1], 1366, 768)
        try:
            q = b2.new_tab(); q.call("Page.bringToFront")
            q.navigate(f"http://127.0.0.1:{srv.server_address[1]}/")
            q.wait(IDLE, 60, "idle after reopening")
            assert q.eval("MAVRYX.state.t") == 12 and q.eval("MAVRYX.state.session.run_id") == run
            q.key("n"); q.wait(IDLE + " && MAVRYX.state.t === 13", 30, "continues")
        finally:
            b2.close()
    finally:
        srv.shutdown(); srv.server_close()


def _wait_run(run_dir: Path, after: float, proc, timeout=90, not_pid=None):
    f = run_dir / "demo.json"
    end = time.time() + timeout
    while time.time() < end and proc.poll() is None:
        if f.is_file() and f.stat().st_mtime >= after - 0.5:
            try:
                run = json.loads(f.read_text())
                if run.get("pid") != not_pid:
                    return run
            except ValueError:
                pass
        time.sleep(0.2)
    raise AssertionError("no run file")


@pytest.mark.skipif(os.name != "nt", reason="Windows batch files")
def test_demo_restart_bat_and_demo_recorded_bat(run_dir):
    env = env_for(run_dir)
    cmd = lambda name, *a, **kw: subprocess.Popen(["cmd", "/c", str(ROOT / name), *a], cwd=ROOT, env=env,
                                                   stdout=open(run_dir / f"{name}.{time.time_ns()}.txt", "w"),
                                                   stderr=subprocess.STDOUT)
    stop = lambda: subprocess.run(["cmd", "/c", str(ROOT / "demo_stop.bat")], cwd=ROOT, env=env,
                                  capture_output=True, text=True, timeout=60)
    t0 = time.time()
    p1 = cmd("start_demo.bat", "--no-browser", "--port", "0")
    procs = [p1]
    try:
        run1 = _wait_run(run_dir, t0, p1)
        t1 = time.time()
        p2 = cmd("demo_restart.bat", "--no-browser", "--port", "0"); procs.append(p2)
        run2 = _wait_run(run_dir, t1, p2, not_pid=run1["pid"])
        took = time.time() - t1
        assert took < 30 and run2["pid"] != run1["pid"], took
        p1.wait(30)
        assert p1.returncode == 0                                  # the first launcher ended cleanly
        assert http(run2["port"], "/api/health")["mode"] == "live"
        r = stop(); p2.wait(30)
        assert "Stopped cleanly" in r.stdout and p2.returncode == 0
        t3 = time.time()
        p3 = cmd("demo_recorded.bat", "--no-browser", "--port", "0"); procs.append(p3)
        run3 = _wait_run(run_dir, t3, p3, not_pid=run2["pid"])
        assert run3["mode"] == "recorded" and http(run3["port"], "/api/health")["mode"] == "recorded"
        r = stop(); p3.wait(30)
        assert "Stopped cleanly" in r.stdout and p3.returncode == 0
        print(f"restart took {took:.1f} s")
    finally:
        if (run_dir / "demo.json").exists():
            stop()
        for p in procs:
            if p.poll() is None:
                p.kill()
    assert not (run_dir / "demo.json").exists()
