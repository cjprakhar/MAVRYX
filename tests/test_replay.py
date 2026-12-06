"""Replay recording and rendering (Day 4B, stage 5)."""
from __future__ import annotations

import json
import re

import pytest

from evaluation.experiments import make_trace, run_episode
from evaluation.scenarios import all_scenarios
from evaluation.suite import make_policy
from replay.render import frame_steps, render_frames, render_html, render_overview
from replay.trace import build_trace, choose_card_step, load_trace, save_trace

POLICIES = ["A0_none", "NominalPlanner", "A1_cd", "Oracle"]


@pytest.fixture(scope="module")
def trace():
    return build_trace(POLICIES, "TUNING", 1000)


def test_replay_matches_the_normal_harness(trace):
    sc = all_scenarios()["TUNING"]
    demand = make_trace(sc, 1000)
    for p in POLICIES:
        rec = run_episode(make_policy(p), sc, 1000, trace=demand)
        d = trace["policies"][p]
        assert d["unmet_including_pending"] == rec.metrics["unmet_including_pending"]
        assert d["units_moved"] == rec.metrics["units_moved"]
        assert d["steps"][-1]["cum_unmet"] == rec.metrics["unmet_demand"]


def test_trace_contents(trace):
    assert list(trace["policies"]) == POLICIES
    assert trace["meta"]["seed"] == 1000 and trace["meta"]["shocks"][0]["start"] == 80
    for d in trace["policies"].values():
        assert len(d["steps"]) == 200 and d["warnings"] == []
        cum = [s["cum_unmet"] for s in d["steps"]]
        assert cum == sorted(cum)
        for s in d["steps"]:
            assert sum(s["available"]) + sum(s["travelling"]) + sum(s["serving"]) == 20
            assert s["summary"].startswith(f"Step {s['step']}.")
    assert "forecast" not in trace["policies"]["Oracle"]["steps"][100]["summary"]


def test_card_step_rule(trace):
    step = choose_card_step(trace, "A1_cd")
    rows = trace["policies"]["A1_cd"]["steps"]
    assert step >= 80 and rows[step]["moves"] and not any(r["moves"] for r in rows[80:step])
    assert step in frame_steps(trace, step) and 4 <= len(frame_steps(trace, step)) <= 6


def test_render_png_and_self_contained_html(trace, tmp_path):
    save_trace(trace, tmp_path / "t.json")
    loaded = load_trace(tmp_path / "t.json")
    assert loaded == json.loads(json.dumps(trace))
    trace_w = json.loads(json.dumps(loaded))
    trace_w["policies"]["A1_cd"]["warnings"] = [{"step": 76, "zone": "E", "text": "</script> test"}]
    step = choose_card_step(trace_w, "A1_cd")
    for f in (render_frames(trace_w, tmp_path / "f.png", step),
              render_overview(trace_w, tmp_path / "o.png", step, "A1_cd")):
        assert f.read_bytes()[:4] == b"\x89PNG" and f.stat().st_size > 20_000
    html = render_html(trace_w, tmp_path / "r.html", step, "A1_cd").read_text(encoding="utf-8")
    assert "__DATA__" not in html and html.count("</script>") == 1
    external = re.findall(r"""(?:src|href)\s*=\s*["']https?:|@import|fetch\(|XMLHttpRequest""", html)
    assert not external
