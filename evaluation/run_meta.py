"""Day 4: environment record written next to every new results file."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_LIBS = ("numpy", "pandas", "matplotlib", "networkx", "ortools", "pytest")


def run_meta() -> dict:
    """Solver backend requested for this process, library versions, Python version, git commit."""
    from optimization.coordinator import CoordinatorConfig, ortools_available
    libs = {}
    for name in _LIBS:
        try:
            libs[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            libs[name] = None
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True, check=True).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no", "--", "*.py"],
                                    cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        commit, dirty = "unknown", False
    return {"solver_backend": CoordinatorConfig().backend, "ortools_importable": ortools_available(),
            "python_version": sys.version.split()[0], "libraries": libs, "git_commit": commit,
            "uncommitted_py_changes": dirty, "env_MAVRYX_BACKEND": os.environ.get("MAVRYX_BACKEND")}


def write_meta(result_path: Path | str, **extra) -> Path:
    """Write ``<result_path>.meta.json`` (run_meta plus ``extra``)."""
    p = Path(result_path)
    out = p.with_name(p.name + ".meta.json")
    out.write_text(json.dumps({**run_meta(), **extra}, indent=2), encoding="utf-8")
    return out
