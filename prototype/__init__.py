"""Interactive demonstration of MAVRYX (presentation layer only).

Nothing here implements a simulator, a policy, a forecaster or a solver: it drives
``environment.Simulator`` with the registered policies and reads their outputs.

Test switches (environment variables, read once when this package is first imported; nothing is
uninstalled or changed on disk):

* ``MAVRYX_BLOCK_ORTOOLS=1``: importing ``ortools`` raises ImportError, as when Windows blocks its DLL.
  The demo then runs on NetworkX with the visible fallback notice.
* ``MAVRYX_BLOCK_IMPORTS=numpy,pandas``: the same for any listed top-level packages (used to check that
  recorded-only mode starts when the live engine cannot).
"""
from __future__ import annotations

import os as _os
import sys as _sys


def _blocked_names() -> set[str]:
    names = {n.strip() for n in _os.environ.get("MAVRYX_BLOCK_IMPORTS", "").split(",") if n.strip()}
    if _os.environ.get("MAVRYX_BLOCK_ORTOOLS") == "1":
        names.add("ortools")
    return names


class _ImportBlock:
    """A meta-path finder that refuses the listed packages (test switch only)."""

    def __init__(self, names: set[str]) -> None:
        self.names = names

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in self.names:
            raise ImportError(f"import of {name!r} blocked by a MAVRYX test switch "
                              f"(MAVRYX_BLOCK_ORTOOLS / MAVRYX_BLOCK_IMPORTS)")
        return None


BLOCKED = frozenset(_blocked_names())
if BLOCKED and not any(isinstance(f, _ImportBlock) for f in _sys.meta_path):
    _sys.meta_path.insert(0, _ImportBlock(set(BLOCKED)))
