r"""Soak tests (Step 4).  Slow (several minutes), so they run only when MAVRYX_SOAK=1 is set:

    $env:MAVRYX_SOAK = "1"; .\.venv-ortools\Scripts\python.exe -m pytest tests/test_prototype_soak.py -q

The browser cases skip if no Edge or Chrome is installed.  ``python -m prototype.soak --repeat N`` runs the same
cases from the command line and writes a summary to prototype/logs/.
"""
from __future__ import annotations

import os
import threading

import pytest

from prototype import cdp, soak
from prototype.registry import select_backend
from prototype.server import make_server

pytestmark = pytest.mark.skipif(os.environ.get("MAVRYX_SOAK") != "1",
                                reason="soak tests are slow; set MAVRYX_SOAK=1 to run them")
BROWSERS = cdp.find_browsers()


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    srv = make_server(0, select_backend("auto"), log_path=tmp_path_factory.mktemp("soak") / "server.log")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown(); srv.server_close()
    assert "Traceback" not in srv.log_path.read_text(encoding="utf-8")


def test_fifty_full_sessions(server):
    c = soak.Client(server.server_address[1])
    r = soak.case_sessions(c, 50)
    assert r["sessions"] == 50 and r["stored_policy_cells_equal"] > 0 and r["stored_oracle_cells_equal"] > 0
    assert set(c.status) == {200}


def test_long_run_five_policies(server):
    c = soak.Client(server.server_address[1])
    r = soak.case_long(c)
    assert r["policies"] == 5 and r["steps"] > 0 and all(r["stored_equal"].values())


def test_export_import_roundtrip(server):
    r = soak.case_roundtrip(soak.Client(server.server_address[1]), 30)
    assert r["cycles"] == 30 and r["fields_compared_equal"] == 30 * 3 * 7


@pytest.mark.skipif(not BROWSERS, reason="no headless browser found")
def test_two_tabs(server):
    r = soak.case_two_tabs(BROWSERS[0][1], server.server_address[1])
    assert r["page_errors"] == 0 and r["conflicts_reported_in_tab_A"] == r["rounds"]


@pytest.mark.skipif(not BROWSERS, reason="no headless browser found")
def test_rapid_clicking(server):
    r = soak.case_clicks(BROWSERS[0][1], server.server_address[1], 400)
    assert r["page_errors"] == 0 and sum(r["acted_on"].values()) > 0
