"""Build the offline demo bundle: one ZIP that runs on a Windows laptop with Python 3.12 and no internet.

    python -m prototype.make_bundle              # discover, pin, download wheels, build the ZIP
    python -m prototype.make_bundle --no-download   # reuse prototype/wheelhouse as it is

Steps
1. Discovery: a separate Python process runs the demo's workload (every scenario with all five policies and
   the Oracle, the stored-results panel, the demo library, the self-check's data checks) under an audit hook,
   and reports which research modules were imported and which data files were opened.
2. Pinned requirements: the third-party distributions that workload imported, plus their dependencies, at the
   versions installed here -> ``prototype/requirements-demo.txt``.  pytest and its dependencies ->
   ``prototype/requirements-tests.txt`` (only needed to run the tests inside the bundle).
3. Wheels: ``pip download --only-binary=:all:`` for CPython 3.12 / win_amd64 into ``prototype/wheelhouse/``
   (this step uses the internet; nothing at demo time does).
4. ZIP in ``prototype/dist/``: research packages (marked read-only), frozen configs, stored results, the whole of
   ``prototype/`` (static files, recorded sessions, wheelhouse; no logs, run files or caches), the demo .bat
   files, the prototype tests, and ``BUNDLE_MANIFEST.json`` (SHA-256 of every file, Python version, git HEAD and
   whether the working tree was clean).

Python itself is NOT in the bundle: the target machine needs Python 3.12 (64-bit, Windows) installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTO = ROOT / "prototype"
WHEELS = PROTO / "wheelhouse"
DIST = PROTO / "dist"
REQ_DEMO = PROTO / "requirements-demo.txt"
REQ_TESTS = PROTO / "requirements-tests.txt"
TOP = "MAVRYX_demo"
SUPPORTED = "Python 3.12, 64-bit, Windows 10/11 (wheels are cp312 / win_amd64)"
ROOT_BATS = ["start_demo.bat", "demo_stop.bat", "demo_restart.bat", "demo_selfcheck.bat", "demo_recorded.bat",
             "demo_install_offline.bat"]
PROTO_EXCLUDE = {"logs", "run", "dist", "__pycache__", ".pytest_cache"}

DISCOVER = r'''
import json, os, sys
ROOT = sys.argv[1]
sys.path.insert(0, ROOT)
opened = set()
def hook(event, args):
    if event == "open" and args and isinstance(args[0], (str, bytes, os.PathLike)):
        try:
            p = os.path.abspath(os.fsdecode(args[0]))
        except Exception:
            return
        if p.lower().startswith(ROOT.lower()):
            opened.add(p)
sys.addaudithook(hook)
from prototype import engine, library, recording, results_panel, selfcheck, parity
from prototype.registry import select_backend
info = select_backend("ortools")
pols = ["A0", "A0_none", "NominalPlanner", "A1", "A1_cd"]
scen = sorted({k[0] for k in parity.stored_cells()})
for i, sc in enumerate(scen):
    s = engine.Session(sc, 0, pols, info, reference=True)
    s.advance(200 if i == 0 else 30)                # one full run (forecaster refits, alarms), the rest short
    s.state()
s = engine.Session("TUNING", 0, ["A0_none", "A1", "A1_cd"], info, reference=True)
s.advance(40); s.inject_shock(["B"], 6.0, 20, 40); s.advance(30); s.state(); s.export()
s = engine.Session("TUNING", 0, ["A0_none", "A1"], select_backend("networkx"), reference=True)
s.advance(30); s.state()
engine.options(info)
results_panel.build()
library.verify(); library.options(); library.results_snapshot()
for it in library.items():
    recording.RecordedSession(library.load(it["id"])).state()
for f in selfcheck.FROZEN + selfcheck.STORED:
    open(os.path.join(ROOT, f), "rb").read()
mods = {}
for name, m in list(sys.modules.items()):
    f = getattr(m, "__file__", None)
    if f:
        mods[name] = os.path.abspath(f)
print(json.dumps({"opened": sorted(opened), "modules": mods}))
'''


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*args) -> str | None:
    try:
        r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30)
        return r.stdout.strip() if r.returncode == 0 else None
    except OSError:
        return None


def discover() -> dict:
    r = subprocess.run([sys.executable, "-I", "-c", DISCOVER, str(ROOT)], cwd=ROOT, capture_output=True, text=True,
                       timeout=900)
    if r.returncode != 0:
        raise SystemExit("discovery run failed:\n" + r.stderr[-3000:])
    raw = json.loads(r.stdout.strip().splitlines()[-1])
    root = ROOT.resolve()
    research_pkgs, research_mods, third_party = set(), set(), set()
    for name, f in raw["modules"].items():
        p = Path(f)
        if "site-packages" in p.parts:              # checked first: the venv may sit inside the project folder
            third_party.add(name.split(".")[0])
            continue
        try:
            rel = p.resolve().relative_to(root)
        except ValueError:
            continue
        top = rel.parts[0]
        if top in ("prototype", "tests") or top.startswith("."):
            continue
        (research_pkgs if len(rel.parts) > 1 else research_mods).add(top)
    data = set()
    for f in raw["opened"]:
        p = Path(f)
        try:
            rel = p.resolve().relative_to(root)
        except ValueError:
            continue
        if rel.parts[0] in ("prototype",) or rel.parts[0].startswith(".") or p.suffix in (".py", ".pyc") \
                or "__pycache__" in rel.parts or not p.is_file():
            continue
        data.add(rel.as_posix())
    return {"research_packages": sorted(research_pkgs), "research_modules": sorted(research_mods),
            "data_files": sorted(data), "third_party_imports": sorted(third_party)}


def _closure(dists: list[str]) -> dict[str, str]:
    """Distribution name -> installed version, for ``dists`` and everything they require (markers evaluated)."""
    from importlib import metadata
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    seen: dict[str, str] = {}
    todo = list(dists)
    while todo:
        name = todo.pop()
        key = canonicalize_name(name)
        if key in {canonicalize_name(k) for k in seen}:
            continue
        try:
            d = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            continue
        seen[d.metadata["Name"]] = d.version
        for req in d.requires or []:
            rq = Requirement(req)
            if rq.marker is None or rq.marker.evaluate({"extra": ""}):
                todo.append(rq.name)
    return dict(sorted(seen.items(), key=lambda kv: kv[0].lower()))


def requirements(third_party_imports: list[str]) -> tuple[dict, dict]:
    from importlib import metadata
    top_to_dist = metadata.packages_distributions()
    dists = sorted({d for t in third_party_imports for d in top_to_dist.get(t, []) if d.lower() not in ("pip",)})
    demo = _closure(dists)
    tests = {k: v for k, v in _closure(["pytest"]).items() if k not in demo}
    head = (f"# Pinned from the development environment on {time.strftime('%Y-%m-%d')} "
            f"(Python {platform.python_version()}). Supported: {SUPPORTED}.\n")
    REQ_DEMO.write_text(head + "# Packages the live demo imports, and their dependencies.\n"
                        + "".join(f"{k}=={v}\n" for k, v in demo.items()), encoding="utf-8")
    REQ_TESTS.write_text(head + "# Only for running tests/test_prototype*.py inside the bundle.\n"
                         + "".join(f"{k}=={v}\n" for k, v in tests.items()), encoding="utf-8")
    return demo, tests


def download() -> None:
    WHEELS.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "download", "--disable-pip-version-check", "--only-binary=:all:",
           "--platform", "win_amd64", "--python-version", "3.12", "--implementation", "cp",
           "-d", str(WHEELS), "-r", str(REQ_DEMO), "-r", str(REQ_TESTS)]
    print("running:", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        raise SystemExit("pip download failed (needs internet at build time only)")


def files_to_bundle(found: dict) -> list[tuple[Path, str, bool]]:
    """(source, archive path, read_only)."""
    out: list[tuple[Path, str, bool]] = []
    for pkg in found["research_packages"]:
        for p in sorted((ROOT / pkg).rglob("*.py")):
            if "__pycache__" not in p.parts:
                out.append((p, p.relative_to(ROOT).as_posix(), True))
    for mod in found["research_modules"]:
        out.append((ROOT / mod, mod, True))
    from prototype import parity, selfcheck
    data = set(found["data_files"]) | set(selfcheck.FROZEN) | set(selfcheck.STORED) | {parity.STORED}
    for rel in sorted(data):
        out.append((ROOT / rel, rel, True))
    for p in sorted(PROTO.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_file() and not (set(rel.parts) & PROTO_EXCLUDE) and p.suffix != ".pyc":
            out.append((p, rel.as_posix(), False))
    for b in ROOT_BATS:
        out.append((ROOT / b, b, False))
    for p in sorted((ROOT / "tests").glob("test_prototype*.py")):
        out.append((p, p.relative_to(ROOT).as_posix(), False))
    if (ROOT / "tests" / "__init__.py").is_file():
        out.append((ROOT / "tests" / "__init__.py", "tests/__init__.py", False))
    missing = [str(s) for s, _, _ in out if not s.is_file()]
    if missing:
        raise SystemExit(f"missing files: {missing}")
    seen, uniq = set(), []
    for item in out:
        if item[1] not in seen:
            seen.add(item[1]); uniq.append(item)
    return uniq


README = """MAVRYX demo bundle
==================

Needs: {supported}. Python is not included; install it first (python.org installer, tick "Add python.exe to PATH").
No internet is needed after that.

1. Extract this ZIP to a folder with a short path, e.g. C:\\MAVRYX_demo
2. Double-click demo_install_offline.bat   (creates .venv-demo from prototype\\wheelhouse; no internet)
3. Double-click demo_selfcheck.bat         (about 15 seconds; must say PASS)
4. Double-click start_demo.bat             (opens the browser)   - stop with demo_stop.bat
   If the live engine cannot start: demo_recorded.bat (saved sessions only).

Full instructions: prototype\\RUNBOOK_demo.md.  File list and hashes: BUNDLE_MANIFEST.json.
Research modules, frozen configs and stored results are marked read-only: they are copies of the evaluated
versions and must not be edited.
"""


def build(found: dict, demo: dict, tests: dict) -> Path:
    files = files_to_bundle(found)
    head, status = git("rev-parse", "HEAD"), git("status", "--porcelain")
    stamp = time.strftime("%Y%m%d_%H%M%S")
    manifest = {
        "bundle": f"{TOP}_{stamp}.zip", "built": time.strftime("%Y-%m-%d %H:%M:%S"),
        "built_with_python": platform.python_version(), "built_on": platform.platform(),
        "supported_target": SUPPORTED, "python_included": False,
        "git_head": head, "git_tree_clean": (status == "") if status is not None else None,
        "git_changed_or_untracked_files": len(status.splitlines()) if status else 0,
        "research_packages": found["research_packages"], "research_modules": found["research_modules"],
        "requirements_demo": demo, "requirements_tests": tests,
        "wheels": sorted(p.name for p in WHEELS.glob("*.whl")),
        "files": [{"path": arc, "sha256": sha256(src), "bytes": src.stat().st_size, "read_only": ro}
                  for src, arc, ro in files],
    }
    DIST.mkdir(parents=True, exist_ok=True)
    out = DIST / manifest["bundle"]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for src, arc, ro in files:
            zi = zipfile.ZipInfo.from_file(src, f"{TOP}/{arc}")
            zi.compress_type = zipfile.ZIP_STORED if src.suffix in (".whl", ".gz") else zipfile.ZIP_DEFLATED
            zi.external_attr = ((0o100444 << 16) | 0x01) if ro else (0o100644 << 16)   # 0x01 = DOS read-only
            with open(src, "rb") as f:
                z.writestr(zi, f.read())
        z.writestr(f"{TOP}/BUNDLE_MANIFEST.json", json.dumps(manifest, indent=1))
        z.writestr(f"{TOP}/README_BUNDLE.txt", README.format(supported=SUPPORTED).replace("\n", "\r\n"))
    (DIST / f"{TOP}_{stamp}.manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    zsha = sha256(out)
    (DIST / f"{TOP}_{stamp}.zip.sha256").write_text(f"{zsha}  {out.name}\n", encoding="utf-8")
    print(f"\nbundle: {out}  ({out.stat().st_size / 2**20:.1f} MiB, {len(files) + 2} files)\nsha256: {zsha}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-download", action="store_true", help="reuse prototype/wheelhouse as it is")
    a = ap.parse_args(argv)
    t0 = time.time()
    print("1/4 discovering what the demo uses ...")
    found = discover()
    print(json.dumps(found, indent=1))
    print("2/4 pinning requirements ...")
    demo, tests = requirements(found["third_party_imports"])
    print("   demo:", ", ".join(f"{k}=={v}" for k, v in demo.items()))
    print("   tests:", ", ".join(f"{k}=={v}" for k, v in tests.items()))
    if not a.no_download:
        print("3/4 downloading wheels ...")
        download()
    else:
        print("3/4 skipped (--no-download)")
    names = {re.split(r"-\d", p.name, 1)[0].lower().replace("_", "-") for p in WHEELS.glob("*.whl")}
    lacking = [k for k in {**demo, **tests} if k.lower().replace("_", "-") not in names]
    if lacking:
        raise SystemExit(f"wheelhouse lacks wheels for: {lacking}")
    print("4/4 building the ZIP ...")
    build(found, demo, tests)
    print(f"done in {time.time() - t0:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
