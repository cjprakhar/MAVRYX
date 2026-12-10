"""Minimal headless-browser driver for the UI test and the screenshots (standard library only).

Starts Edge or Chrome headless with a throw-away profile and talks to it over the Chrome DevTools
Protocol (one WebSocket).  Used only by ``tests/test_prototype_ui.py`` and ``prototype/screens.py``;
the demonstration itself does not need it.

The browser's own page requests are logged (``Page.requests``) so a test can confirm the page made no
request outside the local server.
"""
from __future__ import annotations

import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

CANDIDATES = [
    ("edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ("edge", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ("chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ("chrome", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ("chrome", os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    ("edge", "/usr/bin/microsoft-edge"), ("chrome", "/usr/bin/google-chrome"), ("chrome", "/usr/bin/chromium"),
]


def find_browsers() -> list[tuple[str, str]]:
    """Installed browsers as (name, path); ``MAVRYX_BROWSER`` (a path) comes first if set."""
    found, seen = [], set()
    env = os.environ.get("MAVRYX_BROWSER")
    if env and Path(env).is_file():
        found.append(("custom", env)); seen.add(env)
    for name, path in CANDIDATES:
        if path not in seen and Path(path).is_file():
            found.append((name, path)); seen.add(path)
    return found


class CDPError(RuntimeError):
    pass


class _Socket:
    """Just enough of RFC 6455 for one client connection (no extensions, no TLS)."""

    def __init__(self, url: str) -> None:
        assert url.startswith("ws://")
        hostport, _, path = url[5:].partition("/")
        host, _, port = hostport.partition(":")
        self.sock = socket.create_connection((host, int(port)), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET /{path} HTTP/1.1\r\nHost: {hostport}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(1)
            if not chunk:
                raise CDPError("websocket handshake failed")
            head += chunk
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise CDPError(f"websocket handshake refused: {head[:80]!r}")

    def _exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise CDPError("browser closed the connection")
            buf += chunk
        return bytes(buf)

    def send(self, text: str) -> None:
        self._frame(0x1, text.encode())

    def _frame(self, opcode: int, data: bytes) -> None:
        head = bytearray([0x80 | opcode])
        n = len(data)
        if n < 126:
            head.append(0x80 | n)
        elif n < 65536:
            head.append(0x80 | 126); head += struct.pack(">H", n)
        else:
            head.append(0x80 | 127); head += struct.pack(">Q", n)
        mask = os.urandom(4)
        head += mask
        self.sock.sendall(bytes(head) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self) -> str:
        parts = []
        while True:
            b1, b2 = self._exact(2)
            op, n = b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._exact(8))[0]
            mask = self._exact(4) if b2 & 0x80 else None
            data = self._exact(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8:
                raise CDPError("browser closed the connection")
            if op == 9:                                       # ping: answer with a pong (RFC 6455 5.5.3)
                self._frame(0xA, data)
                continue
            if op == 0xA:                                     # unsolicited pong: ignore
                continue
            parts.append(data)
            if b1 & 0x80:
                return b"".join(parts).decode()

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


class Page:
    """One browser tab."""

    def __init__(self, ws_url: str) -> None:
        self.ws = _Socket(ws_url)
        self.next_id = 0
        self.events: list[dict] = []
        self.requests: list[str] = []
        self.errors: list[str] = []
        for domain in ("Page", "Runtime", "Network", "DOM"):
            self.call(f"{domain}.enable")

    # ------------------------------------------------------------------------------ protocol
    def _event(self, msg: dict) -> None:
        method, p = msg.get("method"), msg.get("params", {})
        if method == "Network.requestWillBeSent":
            self.requests.append(p["request"]["url"])
        elif method == "Runtime.exceptionThrown":
            d = p["exceptionDetails"]
            self.errors.append(d.get("exception", {}).get("description") or d.get("text", "exception"))
        elif method == "Runtime.consoleAPICalled" and p.get("type") == "error":
            self.errors.append(" ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", [])))
        self.events.append(msg)
        if len(self.events) > 2000:                     # long soak runs: keep only recent events
            del self.events[:1000]

    def call(self, method: str, **params):
        self.next_id += 1
        mid = self.next_id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise CDPError(f"{method}: {msg['error'].get('message')}")
                return msg.get("result", {})
            if "method" in msg:
                self._event(msg)

    def pump(self, seconds: float) -> None:
        """Let time pass while still reading events (a no-op round trip every 50 ms)."""
        end = time.time() + seconds
        while time.time() < end:
            self.eval("1")
            time.sleep(0.05)

    # ------------------------------------------------------------------------------ helpers
    def eval(self, expr: str, await_promise: bool = False):
        r = self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=await_promise)
        if "exceptionDetails" in r:
            raise CDPError(f"page script failed: {r['exceptionDetails'].get('exception', {}).get('description') or r['exceptionDetails']}")
        return r.get("result", {}).get("value")

    def wait(self, expr: str, timeout: float = 30.0, what: str | None = None):
        end = time.time() + timeout
        while time.time() < end:
            v = self.eval(f"(() => {{ try {{ return {expr}; }} catch (e) {{ return null; }} }})()")
            if v:
                return v
            time.sleep(0.05)
        raise TimeoutError(f"timed out waiting for {what or expr}")

    def navigate(self, url: str) -> None:
        self.call("Page.navigate", url=url)
        self.wait("document.readyState === 'complete'", 30, "page load")

    def viewport(self, width: int, height: int) -> None:
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)

    def click(self, selector: str) -> bool:
        """A real mouse click at the element's centre. Returns False if the element is disabled."""
        box = self.eval(f"""(() => {{ const el = document.querySelector({json.dumps(selector)});
            if (!el) return null; el.scrollIntoView({{block: 'center', inline: 'nearest'}});
            const r = el.getBoundingClientRect();
            return {{x: r.left + r.width / 2, y: r.top + r.height / 2, disabled: !!el.disabled}}; }})()""")
        if box is None:
            raise CDPError(f"no element {selector}")
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=kind, x=box["x"], y=box["y"], button="left", clickCount=1)
        return not box["disabled"]

    def type_into(self, selector: str, text: str, enter: bool = True) -> None:
        self.eval(f"(() => {{ const el = document.querySelector({json.dumps(selector)}); el.focus(); el.select && el.select(); }})()")
        self.call("Input.insertText", text=text)
        if enter:
            for kind in ("rawKeyDown", "keyUp"):
                self.call("Input.dispatchKeyEvent", type=kind, key="Enter", code="Enter", windowsVirtualKeyCode=13)

    def key(self, key: str) -> None:
        """Press one key on the page (focus is first moved off any form field), e.g. " ", "n", "r"."""
        self.eval("document.activeElement && document.activeElement.blur && document.activeElement.blur()")
        code = "Space" if key == " " else f"Key{key.upper()}"
        vk = 32 if key == " " else ord(key.upper())
        self.call("Input.dispatchKeyEvent", type="keyDown", key=key, code=code, windowsVirtualKeyCode=vk, text=key)
        self.call("Input.dispatchKeyEvent", type="keyUp", key=key, code=code, windowsVirtualKeyCode=vk)

    def choose(self, selector: str, value: str) -> None:
        """Pick an option in a <select> the way a user change would (value + change event)."""
        ok = self.eval(f"""(() => {{ const el = document.querySelector({json.dumps(selector)});
            if (!el || el.disabled) return false; el.value = {json.dumps(value)};
            el.dispatchEvent(new Event('change', {{bubbles: true}})); return el.value === {json.dumps(value)}; }})()""")
        if not ok:
            raise CDPError(f"could not choose {value!r} in {selector}")

    def set_files(self, selector: str, path: str) -> None:
        root = self.call("DOM.getDocument", depth=1)["root"]["nodeId"]
        node = self.call("DOM.querySelector", nodeId=root, selector=selector)["nodeId"]
        self.call("DOM.setFileInputFiles", nodeId=node, files=[str(path)])

    def allow_downloads(self, folder: str) -> None:
        self.call("Page.setDownloadBehavior", behavior="allow", downloadPath=str(folder))

    def screenshot(self, path) -> None:
        data = self.call("Page.captureScreenshot", format="png")["data"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(data))

    def text(self, selector: str) -> str:
        return self.eval(f"(document.querySelector({json.dumps(selector)}) || {{}}).textContent || ''")

    def visible(self, selector: str) -> bool:
        return bool(self.eval(f"(() => {{ const el = document.querySelector({json.dumps(selector)}); return !!el && !el.hidden && el.offsetParent !== null; }})()"))

    def disabled(self, selector: str) -> bool:
        return bool(self.eval(f"document.querySelector({json.dumps(selector)}).disabled"))

    def close(self) -> None:
        self.ws.close()


class Browser:
    """A headless browser process with a temporary profile, removed on close."""

    def __init__(self, exe: str, width: int = 1366, height: int = 768) -> None:
        self.exe = exe
        self.profile = tempfile.mkdtemp(prefix="mavryx-ui-")
        args = [exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}",
                "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync",
                "--disable-background-networking", "--disable-component-update", "--disable-default-apps",
                "--disable-features=Translate,OptimizationHints,MediaRouter,EdgeCollections",
                f"--window-size={width},{height}", "about:blank"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = Path(self.profile) / "DevToolsActivePort"
        end = time.time() + 30
        while not port_file.is_file() or len(port_file.read_text().split()) < 2:
            if time.time() > end or self.proc.poll() is not None:
                self.close()
                raise CDPError(f"browser did not start: {exe}")
            time.sleep(0.1)
        self.port = int(port_file.read_text().split()[0])
        self.version = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=10).read())["Browser"]
        self.page: Page | None = None

    def open(self) -> Page:
        targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list", timeout=10).read())
        tab = next(t for t in targets if t["type"] == "page")
        self.page = Page(tab["webSocketDebuggerUrl"])
        return self.page

    def new_tab(self) -> Page:
        """A second (third, ...) tab in the same browser."""
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/json/new?about:blank", method="PUT")
        tab = json.loads(urllib.request.urlopen(req, timeout=10).read())
        page = Page(tab["webSocketDebuggerUrl"])
        self.extra = getattr(self, "extra", []) + [page]
        return page

    def close(self) -> None:
        for page in getattr(self, "extra", []):
            try:
                page.close()
            except OSError:
                pass
        if self.page:
            self.page.close()
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        for _ in range(20):                                  # the profile folder unlocks shortly after exit
            try:
                shutil.rmtree(self.profile)
                break
            except OSError:
                time.sleep(0.25)
