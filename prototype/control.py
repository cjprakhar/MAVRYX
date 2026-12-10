"""Stop or inspect the running demo: ``python -m prototype.control stop|status`` (``demo_stop.bat``).

``stop`` asks the server started by the launcher to shut down cleanly (POST /api/shutdown with the token
from ``prototype/run/demo.json``), waits for its process to exit, and only if it has not exited after
10 seconds ends it with ``taskkill``.  It then removes the run file and checks that the port is free.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
import urllib.request

from prototype.launch import DEFAULT_PORT, clear_run, health, pid_alive, port_free, read_run


def say(msg: str) -> None:
    print(msg, flush=True)


def stop(timeout: float = 10.0) -> int:
    run = read_run()
    if run is None:
        h = health(DEFAULT_PORT)
        if h:
            say(f"A MAVRYX server is running on port {DEFAULT_PORT} (process {h.get('pid')}) but it was not started "
                "with start_demo.bat, so it cannot be stopped from here. Close its window to stop it.")
            return 1
        say("The demo is not running. Nothing to stop.")
        return 0
    pid, port = int(run.get("pid", 0)), int(run.get("port", 0))
    if not pid_alive(pid):
        clear_run()
        say("The demo is not running (removed an out-of-date record of an earlier run).")
        return 0
    say(f"Stopping the demo on port {port} (process {pid})...")
    try:
        req = urllib.request.Request(f"http://127.0.0.1:{port}/api/shutdown", b"{}", method="POST",
                                     headers={"Content-Type": "application/json", "X-Mavryx-Token": run["token"]})
        urllib.request.urlopen(req, timeout=5).read()
    except Exception as exc:
        say(f"  The server did not accept the stop request ({type(exc).__name__}); ending the process instead.")
    end = time.time() + timeout
    while time.time() < end and pid_alive(pid):
        time.sleep(0.2)
    forced = False
    if pid_alive(pid):
        forced = True
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        end = time.time() + 5
        while time.time() < end and pid_alive(pid):
            time.sleep(0.2)
    clear_run()
    if pid_alive(pid):
        say(f"Could not stop process {pid}. Close the demo window by hand, or restart the computer.")
        return 1
    free = port_free(port)
    say(("Stopped (the process had to be ended)." if forced else "Stopped cleanly.")
        + ("" if free else f" Port {port} is still in use by something else."))
    return 0


def status() -> int:
    run = read_run()
    if run and pid_alive(int(run["pid"])) and health(run["port"]):
        say(json.dumps({k: v for k, v in run.items() if k != "token"}, indent=1))
        return 0
    say("The demo is not running.")
    return 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m prototype.control")
    ap.add_argument("command", choices=("stop", "status"))
    a = ap.parse_args(argv)
    return stop() if a.command == "stop" else status()


if __name__ == "__main__":
    raise SystemExit(main())
