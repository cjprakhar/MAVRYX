"""The demo library: pre-recorded real sessions in ``prototype/recorded/`` (standard library only).

Each session is a recording exported by the live engine (``python -m prototype.make_library``), stored as
gzip-compressed JSON and listed in ``recorded/manifest.json`` with its scenario, seed, policies, backend,
git commit, whether the working tree was clean, and the SHA-256 of the file.  Loading checks the hash and
the schema, then plays the recording with :class:`prototype.recording.RecordedSession`: no simulator, policy,
solver, numpy or pandas code is imported.

``recorded/options.json`` (the page's control options) and ``recorded/results.json`` (a snapshot of the
stored-results panel) are saved alongside, so recorded-only mode works even when the live engine cannot start.
"""
from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path

LIB = Path(__file__).resolve().parent / "recorded"
MANIFEST = LIB / "manifest.json"
PUBLIC = ("id", "label", "description", "scenario", "seed", "policies", "what_if", "backend", "steps")


class LibraryError(ValueError):
    pass


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def manifest() -> dict | None:
    if not MANIFEST.is_file():
        return None
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def items() -> list[dict]:
    m = manifest()
    return list(m["items"]) if m else []


def public_items() -> list[dict]:
    """What the page needs for the Demo library menu."""
    return [{k: it.get(k) for k in PUBLIC} for it in items()]


def default_id() -> str | None:
    m = manifest()
    return (m or {}).get("default") or (items()[0]["id"] if items() else None)


def item(item_id: str) -> dict:
    for it in items():
        if it["id"] == item_id:
            return it
    raise LibraryError(f"no recorded session {item_id!r} in the demo library")


def load(item_id: str) -> dict:
    """The recording document, after checking the file against the manifest hash."""
    it = item(item_id)
    path = LIB / it["file"]
    if not path.is_file():
        raise LibraryError(f"recorded session file missing: prototype/recorded/{it['file']}")
    if sha256(path) != it["sha256"]:
        raise LibraryError(f"prototype/recorded/{it['file']} does not match its manifest hash (changed or damaged)")
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def _side(name: str) -> dict | None:
    m = manifest()
    entry = (m or {}).get(name)
    if not entry:
        return None
    path = LIB / entry["file"]
    if not path.is_file() or sha256(path) != entry["sha256"]:
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def options() -> dict | None:
    """The page options captured when the library was built."""
    return _side("options")


def results_snapshot() -> dict | None:
    """The stored-results panel captured when the library was built (read from results/ at that time)."""
    return _side("results")


def verify() -> list[dict]:
    """One row per library file: present and hash OK?"""
    rows = []
    m = manifest() or {}
    entries = [(it["id"], it["file"], it["sha256"]) for it in m.get("items", [])]
    entries += [(k, m[k]["file"], m[k]["sha256"]) for k in ("options", "results") if m.get(k)]
    for key, file, digest in entries:
        path = LIB / file
        ok = path.is_file() and sha256(path) == digest
        rows.append({"id": key, "file": f"prototype/recorded/{file}", "ok": ok,
                     "bytes": path.stat().st_size if path.is_file() else None})
    return rows
