"""Small local web server for the demonstration (standard library only, no network access needed).

Serves the files under ``static/`` (page, scripts, styles; nothing from the internet) and a JSON API over one
in-memory :class:`~prototype.engine.Session`.  Bound to the loopback interface.  The only file written is the
request log (``prototype/logs/server.log`` by default, rotated at 1 MB, 3 files kept): one line per request
with time, method, route, status, duration and size, plus the traceback of any failure.

Connection handling (Phase 4 review): HTTP/1.0 with ``Connection: close`` (one request per connection, no
keep-alive state to get out of step), ``Content-Length`` on every reply, a 30 s socket timeout so a stalled
client cannot hold a thread, a listen backlog of 64 for bursts of clicks from several tabs, daemon threads,
and a client that disconnects before its reply is written is logged as such instead of raising.

Modes (Step 5): ``live`` runs the engine; ``recorded`` serves only the demo library and imported recordings,
imports no simulator, policy, solver, numpy or pandas code, and is what the launcher falls back to when the live
engine cannot start.  ``GET /api/health`` identifies the server to the launcher; ``POST /api/shutdown`` stops it
cleanly when it carries the token the launcher wrote to its run file (``demo_stop.bat``).
"""
from __future__ import annotations

import itertools
import json
import logging
import logging.handlers
import os
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from types import SimpleNamespace

from prototype import library, recording

STATIC = Path(__file__).resolve().parent / "static"
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml",
         ".txt": "text/plain"}
MAX_BATCH = 25                  # steps per request, so the page stays responsive and can pause
MAX_BODY = 10_000
MAX_IMPORT = 60_000_000          # a saved session is several MB
log = logging.getLogger("mavryx.prototype")
LOG_DIR = Path(__file__).resolve().parent / "logs"
DISCONNECTS = (ConnectionAbortedError, ConnectionResetError, BrokenPipeError)


def setup_logging(path: str | os.PathLike | None = None) -> Path:
    """Send the request log to ``path`` (default ``prototype/logs/server.log``, or ``MAVRYX_LOG``)."""
    target = Path(path or os.environ.get("MAVRYX_LOG") or LOG_DIR / "server.log")
    target.parent.mkdir(parents=True, exist_ok=True)
    for h in list(log.handlers):
        if getattr(h, "_mavryx", False):
            log.removeHandler(h); h.close()
    handler = logging.handlers.RotatingFileHandler(target, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    handler._mavryx = True
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    log.propagate = False
    return target


class Conflict(Exception):
    """The page refers to a run that has since been reset."""


class App:
    """Holds ONE session, live or recorded. Every access goes through ``self.lock``, so concurrent
    requests are handled one at a time and can never interleave two steps of the same session."""

    _replay_ids = itertools.count(1_000_000)            # never collides with live run ids (counted from 1)

    def __init__(self, backend="auto", mode: str = "live", reason: str | None = None) -> None:
        if mode not in ("live", "recorded"):
            raise ValueError("mode must be live or recorded")
        self.mode, self.lock = mode, threading.Lock()
        self._results = None
        self.replay: recording.RecordedSession | None = None
        self.library_id: str | None = None
        if mode == "live":
            from prototype import engine                 # imported only in live mode
            from prototype.registry import BackendInfo, select_backend
            self.engine = engine
            self.backend_info = backend if isinstance(backend, BackendInfo) else select_backend(backend)
            first = engine.UI_DEFAULT
            self.session = engine.Session(first["scenario"], first["seed"], first["policies"], self.backend_info,
                                          reference=True)
            self._options = {**engine.options(self.backend_info), "mode": "live", "mode_reason": None,
                             "library": library.public_items()}
        else:
            self.engine, self.session = None, None
            opts = library.options()
            if opts is None or not library.items():
                raise RuntimeError("the demo library in prototype/recorded/ is missing or damaged, so recorded "
                                   "mode cannot start (rebuild it with python -m prototype.make_library)")
            self.backend_info = SimpleNamespace(requested="none", active="none", fallback=False, reason=None)
            self._options = {**opts, "mode": "recorded_only",
                             "mode_reason": reason or "started in recorded mode",
                             "library": library.public_items()}
            self._load_library(library.default_id())

    # the session the page is looking at
    @property
    def current(self):
        return self.replay if self.replay is not None else self.session

    def _load_library(self, item_id) -> dict:
        if not isinstance(item_id, str):
            raise ValueError("id must be the name of a recorded session")
        try:
            doc = library.load(item_id)
            self.replay = recording.RecordedSession(doc, run_id=next(self._replay_ids))
        except (library.LibraryError, recording.SchemaError) as exc:
            raise ValueError(str(exc)) from None
        self.library_id = item_id
        return self.replay.state()

    def health(self) -> dict:
        b = self.backend_info
        return {"app": "mavryx", "mode": self.mode, "backend": b.active, "fallback": bool(b.fallback),
                "pid": os.getpid()}

    def get(self, path: str) -> dict:
        if path == "/api/health":
            return self.health()
        with self.lock:
            if path == "/api/options":
                return self._options
            if path == "/api/state":
                return self.current.state()
            if path == "/api/export":
                return self.replay.doc if self.replay is not None else self.session.export()
            if path == "/api/library":
                return {"items": library.public_items(), "current": self.library_id if self.replay else None}
            if path == "/api/results":
                if self._results is None:
                    if self.mode == "live":
                        from prototype import results_panel
                        self._results = results_panel.build()
                    else:
                        snap = library.results_snapshot()
                        if snap is None:
                            raise ValueError("no stored-results snapshot in the demo library")
                        self._results = snap
                return self._results
        raise KeyError(path)

    def post(self, path: str, body: dict) -> dict:
        with self.lock:
            if self.mode == "live":
                try:
                    return self._post(path, body)
                except self.engine.SessionError as exc:
                    raise Conflict(str(exc)) from None
            return self._post(path, body)

    def _post(self, path: str, body: dict) -> dict:
        if path == "/api/library/load":
            return self._load_library(body.get("id"))
        if path == "/api/reset":
            if self.mode != "live":
                raise ValueError("the live engine is not running (recorded sessions only): choose a session "
                                 "from the Demo library")
            return self._reset(body)
        if path == "/api/import":
            doc = body.get("recording")
            if not isinstance(doc, dict):
                raise ValueError("body must be {\"recording\": {...}}")
            try:
                self.replay = recording.RecordedSession(doc, run_id=next(self._replay_ids))
            except recording.SchemaError as exc:
                raise ValueError(f"not a valid recorded session: {exc}") from None
            self.library_id = None
            return self.replay.state()
        if path not in ("/api/step", "/api/shock", "/api/seek"):
            raise KeyError(path)
        cur = self.current
        if body.get("run_id") != cur.run_id:
            raise Conflict("this run was reset in another window; the page has reloaded it")
        if path == "/api/shock":
            if self.replay is not None:
                raise ValueError("this is a recorded session: what-if shocks can only be added live")
            zones = body.get("zones")
            if not isinstance(zones, list):
                raise ValueError("zones must be a list")
            self.session.inject_shock(zones, body.get("multiplier"), body.get("duration"), body.get("start"))
            return self.session.state()
        if path == "/api/seek":
            if self.replay is None:
                raise ValueError("seek is only available for recorded sessions")
            self.replay.seek(body.get("step"))
            return self.replay.state()
        n = body.get("n", 1)
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_BATCH:
            raise ValueError(f"n must be between 1 and {MAX_BATCH}")
        if self.replay is not None:
            self.replay.advance(n)
            return {**self.replay.state(), "reached": self.replay.done}
        reached = self.session.advance(n, body.get("until"))
        return {**self.session.state(), "reached": reached}

    def _reset(self, body: dict) -> dict:
        cur = self.session
        if "policies" in body:
            policies = body["policies"]
        elif "baseline" in body:                         # older page: one baseline + A1
            policies = [str(body["baseline"]), "A1"]
        else:
            policies = cur.names
        seed = body.get("seed", cur.seed)
        new = self.engine.Session(str(body.get("scenario", cur.scenario.name)), seed, policies, self.backend_info,
                                  reference=body.get("reference", True))
        self.session, self.replay, self.library_id = new, None, None   # only after the new session built
        return new.state()


def static_file(path: str) -> Path | None:
    """The file under ``static/`` that a URL path names, or None.  Only known file types, and never a
    path that leaves the folder."""
    rel = "index.html" if path in ("", "/") else path.lstrip("/")
    if "\\" in rel or ".." in rel.split("/"):
        return None
    target = (STATIC / rel).resolve()
    if STATIC.resolve() not in target.parents or target.suffix not in TYPES or not target.is_file():
        return None
    return target


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"                            # one request per connection
        timeout = 30                                             # a stalled client cannot hold a thread

        def log_message(self, fmt, *args):                       # quiet console; requests logged in _send
            log.debug(fmt, *args)

        def _send(self, status: int, data: bytes, content_type: str) -> None:
            started = getattr(self, "_started", time.perf_counter())
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type + "; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(data)
                self.wfile.flush()
                outcome = ""
            except DISCONNECTS as exc:
                outcome = f" client disconnected before the reply was written ({type(exc).__name__})"
            log.info("%s %s %d %.1fms %dB%s", self.command, self.path.split("?")[0], status,
                     (time.perf_counter() - started) * 1000, len(data), outcome)

        def _json(self, status: int, payload) -> None:
            self._send(status, json.dumps(payload, allow_nan=False).encode(), "application/json")

        def _local(self) -> bool:
            """Reject requests addressed to another host name (DNS rebinding)."""
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _run(self, fn) -> None:
            if not self._local():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "local requests only"})
            try:
                self._json(HTTPStatus.OK, fn())
            except KeyError:
                self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            except Conflict as exc:
                self._json(HTTPStatus.CONFLICT, {"error": str(exc)})
            except (ValueError, TypeError, OverflowError) as exc:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            except DISCONNECTS as exc:                           # the client went away mid-request
                log.info("%s %s client disconnected while sending its request (%s)", self.command,
                         self.path, type(exc).__name__)
            except Exception as exc:                              # simulation / solver failure
                log.exception("request failed: %s %s", self.command, self.path)
                self._json(HTTPStatus.INTERNAL_SERVER_ERROR,
                           {"error": f"{type(exc).__name__}: {exc}. Press Reset to start a new run."})

        def _shutdown(self):
            """Clean stop for demo_stop.bat: only with the token from the launcher's run file."""
            token = getattr(self.server, "shutdown_token", None)
            if not self._local() or not token or self.headers.get("X-Mavryx-Token") != token:
                return self._json(HTTPStatus.FORBIDDEN, {"error": "shutdown needs the launcher's token"})
            self._json(HTTPStatus.OK, {"stopping": True})
            log.info("shutdown requested by demo_stop")
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        def do_GET(self):
            self._started = time.perf_counter()
            path = self.path.split("?")[0]
            if not path.startswith("/api/") and self._local():
                found = static_file(path)
                if found is None:
                    return self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return self._send(200, found.read_bytes(), TYPES[found.suffix])
            self._run(lambda: app.get(path))

        def do_POST(self):
            self._started = time.perf_counter()
            if self.path.split("?")[0] == "/api/shutdown":
                return self._shutdown()

            def work():
                if (self.headers.get("Content-Type") or "").split(";")[0] != "application/json":
                    raise ValueError("Content-Type must be application/json")
                length = int(self.headers.get("Content-Length") or 0)
                limit = MAX_IMPORT if self.path.split("?")[0] == "/api/import" else MAX_BODY
                if not 0 <= length <= limit:
                    raise ValueError("request body too large")
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("body must be a JSON object")
                return app.post(self.path.split("?")[0], body)
            self._run(work)

    return Handler


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False        # on Windows, reuse would let two servers share a port
    request_queue_size = 64            # listen backlog: bursts of clicks from several tabs

    def handle_error(self, request, client_address):
        """Log instead of printing to the console; a client that went away is not a server error."""
        import sys
        exc = sys.exc_info()[1]
        if isinstance(exc, DISCONNECTS):
            log.info("client %s disconnected: %s", client_address[0], type(exc).__name__)
        else:
            log.exception("unhandled error while serving %s", client_address[0])


def make_server(port: int = 8765, backend="auto", log_path=None, mode: str = "live",
                reason: str | None = None, token: str | None = None) -> ThreadingHTTPServer:
    """``mode="recorded"`` serves the demo library only (no engine import). ``token`` enables /api/shutdown."""
    server_log = setup_logging(log_path)
    app = App(backend, mode, reason)
    server = Server(("127.0.0.1", port), make_handler(app))
    server.app = app
    server.log_path = server_log
    server.shutdown_token = token
    log.info("server started on port %d, mode %s, backend %s%s", server.server_address[1], app.mode,
             app.backend_info.active, " (FALLBACK)" if app.backend_info.fallback else "")
    return server
