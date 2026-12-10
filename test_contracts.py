"""Contracts between code and docs/UI, state separation, /compare and the typed agent signal.
Runs offline. Ledger and inputs are copied to temp folders, so the project tree is never written."""
import asyncio
import hashlib
import os
import json
import re
import shutil
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

import httpx
from pydantic import ValidationError

import app
from portfolio import Limits
from signals import AgentSignal

ROOT = Path(app.ROOT)


def client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app.app), base_url="http://test")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_ui_defaults_equal_limits():
    html = (ROOT / "frontend/index.html").read_text(encoding="utf8")
    shown = dict(re.findall(r'id="risk_(\w+)" value="([\d.]+)"', html))
    defaults = Limits()
    assert float(shown["capital"]) == defaults.capital
    for key in ("company", "sector", "cash", "drawdown"):
        assert abs(float(shown[key]) / 100 - getattr(defaults, key)) < 1e-9, (key, shown[key])


def test_docs_state_the_same_limits_and_no_missing_setting():
    readme = (ROOT / "README.md").read_text(encoding="utf8")
    build = (ROOT / "BUILD.md").read_text(encoding="utf8")
    assert "10% / 25% / 20%" in readme
    assert "position cap 10%, sector cap 25%, minimum cash 20%" in build
    assert "DATA_DIR" not in readme and "DATA_DIR" not in build, "DATA_DIR does not exist; STATE_DIR is the setting"
    assert "STATE_DIR" in readme


def test_ledger_lives_in_state_and_inputs_are_not_written():
    with tempfile.TemporaryDirectory() as tmp:
        data, state = Path(tmp) / "data", Path(tmp) / "state"
        data.mkdir()
        for name in ("prices.csv", "documents.json"):
            shutil.copy(app.DATA / name, data / name)
        before = {n: sha(data / n) for n in ("prices.csv", "documents.json")}

        async def go():
            with patch.object(app, "DATA", data), patch.object(app, "STATE", state):
                async with client() as c:
                    body = (await c.post("/run", json={"company": "A17", "item": ""})).json()
                    assert (await c.get("/runs/verify/chain")).json()["valid"] is True
                    return body
        body = asyncio.run(go())
        assert not (data / "runs.sqlite").exists()
        assert (state / "runs.sqlite").exists()
        assert before == {n: sha(data / n) for n in before}, "inputs must stay immutable"
        assert "agent_signal" in body and "portfolio_signal" not in body["judge"]


def _insert(state, run_id, body):
    with sqlite3.connect(state / "runs.sqlite") as db:
        db.execute("CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, body TEXT, prev_hash TEXT, this_hash TEXT)")
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?,?,?)", (run_id, json.dumps(body), "x", "y"))


def _run(company, prob, abstain, admitted, scale=1.0):
    return {"company": company, "verdict": "ok", "abstain": abstain,
            "forecasts": {company: {"probability": prob, "abstain": abstain}},
            "claims_ledger": {"admitted": admitted}, "weights": {company: 0.1},
            "agent_signal": {"scale": scale}}


def test_compare_never_treats_an_abstention_as_a_probability():
    with tempfile.TemporaryDirectory() as tmp:
        state = Path(tmp)
        _insert(state, "a", _run("A17", 0.7, False, ["e1", "e2"]))
        _insert(state, "b", _run("A17", 0.5, True, ["e2", "e3"], scale=0.75))
        _insert(state, "c", _run("B08", 0.6, False, []))

        async def go(x, y):
            with patch.object(app, "STATE", state):
                async with client() as c:
                    return (await c.get(f"/compare/{x}/{y}"))
        r = asyncio.run(go("a", "b")).json()
        assert r["probability_diff"] is None and r["abstain_b"] is True, r
        assert "abstained" in r["explanation"]
        assert r["evidence_added"] == ["e3"] and r["evidence_removed"] == ["e1"]
        assert r["agent_scale_b"] == 0.75
        assert asyncio.run(go("a", "c")).status_code == 400  # different companies
        assert asyncio.run(go("a", "zzz")).status_code == 404


def test_agent_signal_is_bounded_and_only_reduces_the_researched_company():
    for bad in (0.2, 1.5):
        try:
            AgentSignal(company="A17", scale=bad)
        except ValidationError:
            continue
        raise AssertionError(f"scale {bad} must be rejected")
    s = AgentSignal.from_judge("A17", {"retained_count": 0}, "high")
    assert s.scale == 0.5 and len(s.reasons) == 2
    assert AgentSignal.from_judge("A17", {"retained_count": 3}, "low").scale == 1.0
    weights = {"A17": 0.10, "B08": 0.10}
    out = s.apply("A17", weights)
    assert out == {"A17": 0.05, "B08": 0.10}
    assert all(out[c] <= weights[c] for c in weights)


def test_rebuttals_are_rendered_once_and_reviews_separately():
    html = (ROOT / "frontend/index.html").read_text(encoding="utf8")
    assert html.count("d.rebuttals") == 1
    assert "d.reviews" in html and "First rebuttals" not in html


def test_token_usage_is_recorded_per_run():
    import test_debate as td
    log = []
    with tempfile.TemporaryDirectory() as tmp:
        async def go():
            # The test client is created before patching: debate.httpx is the global httpx module.
            async with client() as c:
                with patch.dict(os.environ, {"LLM_MODEL": "t", "LLM_API_KEY": "t"}), \
                     patch("debate.httpx.AsyncClient", return_value=td.provider("supported", log=log)), \
                     patch.object(app, "STATE", Path(tmp)):
                    return (await c.post("/run", json={"company": "A17", "item": ""})).json()
        body = asyncio.run(go())
    assert log, "the hosted path must call the provider"
    assert body["token_usage"]["calls"] == len(log)
    assert body["token_usage"]["prompt_tokens"] == 10 * len(log)


def test_persisted_events_and_features_come_from_this_run_only():
    admitted = [{"id": "news-1", "company": "MARKET", "date": "2024-01-02", "event": "rate_hike"},
                {"id": "injected-policy", "company": "MARKET", "date": "2024-01-03", "event": "rate_cut"}]
    with tempfile.TemporaryDirectory() as tmp, patch.object(app, "STATE", Path(tmp)):
        app.persist_events("run-1", admitted)
        async def go():
            async with client() as c:
                return (await c.get("/events")).json()
        rows = asyncio.run(go())
    assert [r["id"] for r in rows] == ["news-1", "injected-policy"]
    assert rows[0]["verified"] == 1 and rows[1]["verified"] == 0
    assert app.event_features(admitted) == {"verified_events": 1, "net_direction": 1, "event_ids": ["news-1"]}


def test_poisoned_evidence_audit_has_no_false_accepts_or_rejects():
    import audit_poison
    report = audit_poison.run()
    assert report["false_accepts"] == 0 and report["false_rejects"] == 0, report


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("ok", name)
