"""Puts the project root on sys.path so `import environment` works under pytest.

Day 3: the default solver backend is OR-Tools and the library has no silent fallback.  On the development
machine OR-Tools is intermittently blocked by a Windows Application Control policy; in that case the TEST
SUITE (only) explicitly selects the networkx backend and prints a notice.
"""
import os


def pytest_configure(config):
    from optimization.coordinator import ortools_available
    if "MAVRYX_BACKEND" not in os.environ and not ortools_available():
        os.environ["MAVRYX_BACKEND"] = "networkx"
        print("MAVRYX: OR-Tools not importable here -> tests use MAVRYX_BACKEND=networkx (explicit)")
