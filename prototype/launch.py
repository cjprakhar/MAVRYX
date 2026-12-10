"""One-command start that fails safely: ``python -m prototype.launch`` (what ``start_demo.bat`` runs).

1. Prints the Python version and checks that numpy, pandas, networkx and ortools import.
2. If a demo started by this launcher is already running, opens it instead of starting a second one.
3. Chooses the live engine, or recorded mode (demo library only) when asked (``--recorded``) or when the live
   engine cannot start (a required package missing, or the engine failing to build its first session).
   OR-Tools alone missing is not fatal: the live engine runs on NetworkX with the visible fallback notice.
4. Uses port 8765, or the next free port if it is busy.
5. Starts the server, waits until it answers over HTTP, then writes the run file
   (``prototype/run/demo.json``: pid, port, token for ``demo_stop.bat``) and opens the browser.
6. Prints the page address, mode, solver, log file and how to stop.  On any failure it stops what it
   started and removes the run file, so no half-running server is left behind.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import platform
import secrets
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

RUN_DIR = Path(os.environ.get("MAVRYX_RUN_DIR") or Path(__file__).resolve().parent / "run")
RUN_FILE = RUN_DIR / "demo.json"
DEFAULT_PORT = 8765
SUPPORTED = "Python 3.12 (tested with 3.12.10, 64-bit Windows)"
PACKAGES = (("numpy", "numpy", True), ("pandas", "pandas", True), ("networkx", "networkx", True),
            ("ortools", "ortools.graph.python.min_cost_flow", False))


def say(msg: str = "") -> None:
    print(msg, flush=True)


# ---------------------------------------------------------------------------------------------- checks
def check_packages() -> dict[str, dict]:
    from importlib import metadata
    out = {}
    for name, module, required in PACKAGES:
        try:
            importlib.import_module(module)
            try:
                version = metadata.version(name)
            except metadata.PackageNotFoundError:
                version = "?"
            out[name] = {"ok": True, "version": version, "required": required, "error": None}
        except Exception as exc:                          # ImportError, or OSError for a blocked DLL
            out[name] = {"ok": False, "version": None, "required": required,
                         "error": f"{type(exc).__name__}: {exc}".splitlines()[0][:160]}
    return out


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def find_port(start: int, tries: int = 20) -> int | None:
    for p in range(start, start + tries):
        if port_free(p):
            return p
    return None


def health(port: int, timeout: float = 2.0) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=timeout) as r:
            data = json.loads(r.read())
            return data if data.get("app") == "mavryx" else None
    except Exception:
        return None


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(0x1000, False, pid)           # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        k32.GetExitCodeProcess(h, ctypes.byref(code))
        k32.CloseHandle(h)
        return code.value == 259                          # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


# -------------------------------------------------------------------------------------------- run file
def read_run() -> dict | None:
    try:
        return json.loads(RUN_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_run(info: dict) -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RUN_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(info, indent=1), encoding="utf-8")
    os.replace(tmp, RUN_FILE)


def clear_run(pid: int | None = None) -> None:
    """Remove the run file (only ours, when ``pid`` is given)."""
    run = read_run()
    if run is None or pid is None or run.get("pid") == pid:
        try:
            RUN_FILE.unlink()
        except OSError:
            pass


def running_demo() -> dict | None:
    """The run file of a demo that is really running (stale files are removed)."""
    run = read_run()
    if run is None:
        return None
    h = health(run.get("port", 0))
    if pid_alive(int(run.get("pid", 0))) and h and h.get("pid") == run.get("pid"):
        return run
    clear_run()
    return None


# ---------------------------------------------------------------------------------------------- start
def start_server(port, backend, mode, reason, token):
    from prototype.server import make_server
    return make_server(port, backend, mode=mode, reason=reason, token=token)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m prototype.launch", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--backend", choices=("auto", "ortools", "networkx"), default="auto")
    ap.add_argument("--recorded", action="store_true", help="start in recorded mode (demo library only)")
    ap.add_argument("--live-only", action="store_true", help="fail instead of falling back to recorded mode")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--present", action="store_true", help="open the page in presenter mode (?present=1)")
    ap.add_argument("--wait", type=float, default=30.0, help="seconds to wait for the server to answer")
    a = ap.parse_args(argv)

    say("MAVRYX demo launcher")
    say(f"  Python:   {platform.python_version()} ({sys.executable})")
    if sys.version_info[:2] != (3, 12):
        say(f"  NOTE: this Python is not the supported version ({SUPPORTED}). It may still work.")
    pk = check_packages()
    for name, r in pk.items():
        say(f"  {name + ':':9} {'OK ' + r['version'] if r['ok'] else 'NOT AVAILABLE (' + r['error'] + ')'}")

    existing = running_demo()
    if existing:
        url = existing["url"] + ("?present=1" if a.present else "")
        say(f"\nThe demo is already running at {existing['url']} (started {existing.get('started')}). "
            "Opening it; nothing new was started.\nTo stop it, run demo_stop.bat.")
        if not a.no_browser:
            webbrowser.open(url)
        return 0

    missing = [n for n, r in pk.items() if r["required"] and not r["ok"]]
    if a.recorded:
        mode, reason = "recorded", "started in recorded mode on request (demo_recorded.bat or --recorded)"
    elif missing:
        if a.live_only:
            say(f"\nCannot start the live engine: {', '.join(missing)} could not be imported. "
                "Run demo_install_offline.bat, or start demo_recorded.bat to show the saved sessions.")
            return 1
        mode, reason = "recorded", f"the live engine cannot start here: {', '.join(missing)} could not be imported"
        say(f"\nWARNING: {reason}. Starting in RECORDED mode (saved sessions only).")
    else:
        mode, reason = "live", None
    if mode == "live" and not pk["ortools"]["ok"] and a.backend != "networkx":
        say("\nWARNING: OR-Tools could not be loaded, so the live engine will use NetworkX. The page shows a "
            "fallback notice; stored figures are OR-Tools runs and a live run can differ slightly from them.")

    port = a.port
    if port and not port_free(port):
        other = health(port)
        port = find_port(a.port + 1)
        if port is None:
            say(f"\nCannot start: port {a.port} and the next 19 ports are all busy. Close other programs or "
                "restart the computer, then try again.")
            return 1
        who = "another MAVRYX server not started by this launcher" if other else "another program"
        say(f"\nPort {a.port} is busy ({who}); using port {port} instead.")

    token = secrets.token_hex(16)
    try:
        server = start_server(port, a.backend, mode, reason, token)
    except Exception as exc:
        if mode == "live" and not a.live_only:
            reason = f"the live engine failed to start ({type(exc).__name__}: {str(exc).splitlines()[0][:160]})"
            say(f"\nWARNING: {reason}. Starting in RECORDED mode (saved sessions only).")
            mode = "recorded"
            try:
                server = start_server(port, a.backend, mode, reason, token)
            except Exception as exc2:
                say(f"\nCannot start the demo at all: {type(exc2).__name__}: {exc2}")
                return 1
        else:
            say(f"\nCannot start: {type(exc).__name__}: {exc}")
            return 1

    thread = threading.Thread(target=server.serve_forever, name="mavryx-server", daemon=True)
    thread.start()
    port = server.server_address[1]
    url = f"http://127.0.0.1:{port}/"
    deadline, h = time.time() + a.wait, None
    while time.time() < deadline and h is None:
        h = health(port, timeout=2.0)
        if h is None:
            time.sleep(0.2)
    if h is None:
        server.shutdown(); server.server_close()
        say(f"\nCannot start: the server did not answer within {a.wait:.0f} seconds. Nothing is left running. "
            "Try again; if it repeats, run demo_selfcheck.bat and send its output.")
        return 1

    info = server.app.backend_info
    write_run({"pid": os.getpid(), "port": port, "url": url, "token": token, "mode": mode,
               "backend": info.active, "fallback": bool(info.fallback), "log": str(server.log_path),
               "started": time.strftime("%Y-%m-%d %H:%M:%S")})
    if not a.no_browser:
        webbrowser.open(url + ("?present=1" if a.present else ""))
    solver = f"ortools {pk['ortools']['version']}" if info.active == "ortools" else info.active
    say("\n" + "=" * 72)
    say(f"  MAVRYX demo is running:  {url}")
    if mode == "live":
        say(f"  Mode:     live engine")
        say(f"  Solver:   {solver}" + (" - FALLBACK (OR-Tools not usable; page shows a notice)"
                                                       if info.fallback else " (no fallback)"))
    else:
        say(f"  Mode:     RECORDED SESSIONS ONLY - {reason}")
        say("  Solver:   none (recorded sessions replay saved results; no solver runs)")
    say(f"  Log file: {server.log_path}")
    say("  To stop:  close this window, press Ctrl+C here, or run demo_stop.bat")
    say("=" * 72, )
    try:
        while thread.is_alive():
            thread.join(0.5)
    except KeyboardInterrupt:
        say("\nStopping...")
        server.shutdown()
    finally:
        server.server_close()
        clear_run(os.getpid())
    say("Stopped. The demo server has shut down.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
