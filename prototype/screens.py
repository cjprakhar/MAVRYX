"""Take the screenshots with a headless browser (``python -m prototype.screens [--set 3|4|5]``).

``--set 5`` (default) takes the Step 5 screens (``<size>_p5_*.png``); ``--set 4`` the Step 4 screens
(``<size>_p4_*.png``); ``--set 3`` retakes the Step 3 set.

Every screen shows a real session from the local server.  Two screens use deliberately forced
conditions, and say so on the page: the fallback banner comes from a server started with OR-Tools
treated as unavailable (it really runs on NetworkX), and the error state comes from making one
policy's step raise an exception.  Output: ``results/prototype_screens/<width>x<height>_<name>.png``.
"""
from __future__ import annotations

import argparse
import threading
import time
from pathlib import Path

from prototype import cdp
from prototype.registry import BackendInfo, select_backend
from prototype.server import make_server

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "prototype_screens"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "recording_tuning_seed0_whatif.json"
IDLE = "window.MAVRYX && MAVRYX.state && !MAVRYX.ui.busy && !MAVRYX.ui.playing && !MAVRYX.ui.seeking"
SIZES = ((1366, 768), (1920, 1080))


def serve(backend):
    srv = make_server(0, backend)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def open_page(exe, srv, w, h):
    b = cdp.Browser(exe, w, h)
    p = b.open()
    p.viewport(w, h)
    p.navigate(f"http://127.0.0.1:{srv.server_address[1]}/")
    p.wait(IDLE, 60)
    return b, p


def idle(p, timeout=300):
    p.wait(IDLE, timeout)


def step_to(p, n):
    while p.eval("MAVRYX.state.t") < n:
        p.click("#step"); idle(p)


def scroll_to(p, selector, offset=8):
    p.eval(f"window.scrollTo(0, document.querySelector('{selector}').getBoundingClientRect().top + scrollY - {offset})")
    time.sleep(0.2)


def top(p):
    p.eval("window.scrollTo(0, 0)"); time.sleep(0.2)


def shots(exe: str, w: int, h: int, log: list) -> None:
    tag = f"{w}x{h}"

    def snap(name):
        path = OUT / f"{tag}_{name}.png"
        p.screenshot(path); log.append(path.name)

    srv = serve(select_backend("auto"))
    b, p = open_page(exe, srv, w, h)
    try:
        snap("01_initial")
        p.click("#start"); p.wait("MAVRYX.state.t >= 45", 120); p.click("#pause"); idle(p)
        snap("02_midrun")
        p.click("#shock-panel summary")
        p.type_into("#shock-mult", "6", enter=False)
        p.type_into("#shock-dur", "20", enter=False)
        p.click("#shock-go"); idle(p)
        step_to(p, p.eval("MAVRYX.state.t") + 6)
        top(p); snap("03_whatif_shock")
        p.click("#shock-panel summary")
        p.click("#reset"); idle(p)
        p.click("#to-shock"); idle(p); step_to(p, 86)
        snap("04_scheduled_spike")
        scroll_to(p, "#c-demand", 60); snap("04b_scheduled_spike_charts")
        top(p)
        for pid in ("A0", "NominalPlanner", "A1_cd"):
            p.click(f"#policies input[value={pid}]"); idle(p)
        p.click("#to-shock"); idle(p); step_to(p, 95)
        p.choose("#left", "A1_cd")
        top(p); snap("05_five_policies")
        scroll_to(p, "#cmp", 60); snap("05b_five_policies_table")
        scroll_to(p, "#c-demand", 60); snap("05c_five_policies_charts")
        scroll_to(p, "#intel", 20); snap("05d_explanation_and_placeholders")
        top(p)
        p.set_files("#import-file", str(FIXTURE))
        p.wait("MAVRYX.state.kind === 'recorded'", 60); idle(p)
        step_to(p, 26)
        snap("06_recorded_session")
        p.click("#reset"); idle(p)
        step_to(p, 3)
        run = srv.app.session.runs[0]

        def boom():
            raise RuntimeError("forced failure for the screenshot (one policy's step raised an exception)")
        run.step = boom
        p.click("#step")
        p.wait("!document.getElementById('alert').hidden", 30); idle(p)
        snap("07_error_state")
        assert p.errors == [], p.errors
    finally:
        b.close(); srv.shutdown(); srv.server_close()

    info = BackendInfo("auto", "networkx", True,
                       "OR-Tools treated as unavailable for this screenshot (forced fallback); the run really uses NetworkX")
    srv = serve(info)
    b, p = open_page(exe, srv, w, h)
    try:
        step_to(p, 20)
        snap("08_fallback_banner")
    finally:
        b.close(); srv.shutdown(); srv.server_close()


def shots_step4(exe: str, w: int, h: int, log: list) -> None:
    tag = f"{w}x{h}"

    def snap(name):
        path = OUT / f"{tag}_p4_{name}.png"
        p.screenshot(path); log.append(path.name)

    srv = serve(select_backend("auto"))
    b, p = open_page(exe, srv, w, h)
    try:
        snap("01_first_screen")                                   # key metrics without scrolling
        # A1 intelligence panel just after A1's first repositioning on TUNING seed 0 (step 134)
        p.click("#to-move"); idle(p)
        p.choose("#intel-policy", "A1"); idle(p)
        top(p); snap("02_a1_move_maps")
        scroll_to(p, "#intel", 4); snap("03_intel_a1")
        scroll_to(p, "#intel-zones", 4); snap("04_intel_a1_zones_history")
        # Oracle reference line, end of the run
        p.click("#to-end"); idle(p)
        scroll_to(p, "#c-demand", 40); snap("05_oracle_line_end_of_run")
        # A1_cd with a CUSUM alarm (zone E alarms at step 80 on this seed)
        p.click("#policies input[value=A1_cd]"); idle(p)
        p.click("#to-shock"); idle(p); step_to(p, 96)
        p.choose("#intel-policy", "A1_cd"); idle(p)
        scroll_to(p, "#c-demand", 40); snap("06_a1_cd_alarm_charts")
        scroll_to(p, "#intel", 4); snap("07_intel_a1_cd_alarm")
        scroll_to(p, "#intel-zones", 4); snap("08_intel_a1_cd_zones_history")
        scroll_to(p, "#cusum-block", 4); snap("09_intel_a1_cd_cusum")
        # a baseline in the panel: one line and dashes
        p.choose("#intel-policy", "A0_none"); idle(p)
        scroll_to(p, "#intel", 4); snap("10_intel_baseline")
        # stored results panel and the claims box
        scroll_to(p, "#results", 4); snap("11_results_per_scenario")
        scroll_to(p, "#r-oracle", 4); snap("12_results_oracle")
        p.click("#claims summary"); time.sleep(0.3)
        scroll_to(p, "#r-day4", 4); snap("13_results_day4_and_claims")
        p.click("#claims summary")
        # what-if shock
        top(p)
        p.click("#policies input[value=A1_cd]"); idle(p)
        p.click("#start"); p.wait("MAVRYX.state.t >= 40", 120); p.click("#pause"); idle(p)
        p.click("#shock-panel summary")
        p.type_into("#shock-mult", "6", enter=False)
        p.type_into("#shock-dur", "20", enter=False)
        p.click("#shock-go"); idle(p)
        p.click("#shock-panel summary")
        step_to(p, p.eval("MAVRYX.state.t") + 8)
        top(p); snap("14_whatif_shock")
        scroll_to(p, "#c-demand", 40); snap("15_whatif_shock_charts")
        assert p.errors == [], p.errors
    finally:
        b.close(); srv.shutdown(); srv.server_close()


def shots_step5(exe: str, w: int, h: int, log: list) -> None:
    """Step 5: demo library, presenter mode, recorded-only mode, NetworkX fallback (forced; says so)."""
    tag = f"{w}x{h}"
    browsers = []

    def snap(p, name):
        path = OUT / f"{tag}_p5_{name}.png"
        p.screenshot(path); log.append(path.name)

    def page(srv, query=""):
        b = cdp.Browser(exe, w, h); browsers.append(b)
        p = b.open(); p.viewport(w, h)
        p.navigate(f"http://127.0.0.1:{srv.server_address[1]}/{query}")
        p.wait(IDLE + " && document.querySelectorAll('#library option').length", 60)
        return p

    live = serve(select_backend("auto"))
    rec = make_server(0, mode="recorded", reason="screenshot: started with demo_recorded.bat")
    threading.Thread(target=rec.serve_forever, daemon=True).start()
    nx = serve(BackendInfo("ortools", "networkx", True, "screenshot: OR-Tools import blocked by MAVRYX_BLOCK_ORTOOLS=1"))
    try:
        p = page(live)
        snap(p, "01_live_with_demo_library_menu")
        p.choose("#library", "five_policies"); p.click("#lib-load"); idle(p)
        p.click("#to-end"); idle(p); top(p)
        snap(p, "02_library_five_policies_replay")
        q = page(live, "?present=1")
        q.key("r"); q.wait(IDLE + " && MAVRYX.state.kind !== 'recorded' && MAVRYX.state.t === 0", 60)  # live run again
        step_to(q, 30); top(q)
        snap(q, "03_present_mode")
        r = page(rec)
        snap(r, "04_recorded_only_mode")
        scroll_to(r, "#results", 4); snap(r, "05_recorded_only_results_snapshot")
        n = page(nx)
        step_to(n, 3); top(n)
        snap(n, "06_networkx_fallback_banner")
        scroll_to(n, "#recorded-note", 60); snap(n, "07_networkx_oracle_note")
        scroll_to(n, "#results", 4); snap(n, "08_networkx_results_note")
        for x in (p, q, r, n):
            assert x.errors == [], x.errors
    finally:
        for b in browsers:
            b.close()
        for srv in (live, rec, nx):
            srv.shutdown(); srv.server_close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--browser", help="path to Edge or Chrome (default: first one found)")
    ap.add_argument("--set", type=int, choices=(3, 4, 5), default=5, help="which step's screenshots to take")
    args = ap.parse_args()
    found = cdp.find_browsers()
    exe = args.browser or (found[0][1] if found else None)
    if not exe:
        raise SystemExit("no headless browser found; pass --browser PATH")
    OUT.mkdir(parents=True, exist_ok=True)
    log: list[str] = []
    for w, h in SIZES:
        {3: shots, 4: shots_step4, 5: shots_step5}[args.set](exe, w, h, log)
    print(f"{len(log)} screenshots in {OUT}:")
    for name in log:
        print("  " + name)


if __name__ == "__main__":
    main()
