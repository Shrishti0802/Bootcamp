import json

import pytest
from fastapi.testclient import TestClient

import main
import manuals

CHUNKS = [
    {"source": "washer.pdf", "page": 37, "text": "Model WF-T1477TP wash capacity 14.0kg weight 50kg"},
    {"source": "washer.pdf", "page": 22, "text": "Delay start can be delayed from 3 to 48 hours"},
    {"source": "washer.pdf", "page": 8, "text": "Quick wash is for lightly soiled clothes"},
    {"source": "washer.pdf", "page": 9, "text": "Check all pockets before loading the machine"},
    {"source": "policy.pdf", "page": 5, "text": "The incremental model was proposed by Lindblom"},
    {"source": "policy.pdf", "page": 6, "text": "The systems model was put forward by Easton"},
]
H = {"X-API-Key": "test-key"}
Q = {"question": "WF-T1477TP wash capacity"}


def fake_llm(messages, usage=None, meta=None):
    usage["input"], usage["output"] = 1000, 200
    yield "The capacity is "
    yield "14.0kg [S1]."


def fake_no_usage(messages, usage=None, meta=None):
    yield "14.0kg [S1]."


def broken(messages, usage=None, meta=None):
    raise RuntimeError("429 rate limit")
    yield


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("FEEDBACK_FILE", str(tmp_path / "fb.jsonl"))
    monkeypatch.setenv("INTERACTIONS_FILE", str(tmp_path / "ix.jsonl"))
    monkeypatch.setenv("USAGE_FILE", str(tmp_path / "usage.jsonl"))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("DAILY_BUDGET_USD", raising=False)
    monkeypatch.setattr(main, "MIN_SCORE", 0.1)
    monkeypatch.setattr(main, "PRICE_IN", 1.0)   # USD per 1M input tokens
    monkeypatch.setattr(main, "PRICE_OUT", 2.0)  # USD per 1M output tokens
    manuals.set_chunks(CHUNKS)
    return TestClient(main.app)


def events(resp):
    return [json.loads(line) for line in resp.text.splitlines() if line.strip()]


def test_health_and_ready(client):
    assert client.get("/health").json()["status"] == "ok"
    r = client.get("/ready").json()
    assert r["status"] == "ready" and r["documents"] == 2 and r["database"] is None


def test_keys_are_required(client):
    assert client.post("/ask", json=Q).status_code == 401
    assert client.get("/usage").status_code == 401
    assert client.post("/ask", json=Q, headers={"X-API-Key": "wrong"}).status_code == 401


def test_answer_streams_with_tokens_and_cost(client, monkeypatch):
    monkeypatch.setattr(main, "llm_tokens", fake_llm)
    ev = events(client.post("/ask", json=Q, headers=H))
    assert ev[0]["type"] == "start"
    assert "".join(e["text"] for e in ev if e["type"] == "token") == "The capacity is 14.0kg [S1]."
    done = ev[-1]
    assert done["status"] == "answered" and done["cited"] == [1]
    assert done["input_tokens"] == 1000 and done["output_tokens"] == 200
    assert done["cost_usd"] == pytest.approx(0.0014)  # (1000 x 1.0 + 200 x 2.0) / 1,000,000


def test_usage_summary_shows_cost_per_request(client, monkeypatch):
    monkeypatch.setattr(main, "llm_tokens", fake_llm)
    client.post("/ask", json=Q, headers=H)
    s = client.get("/usage", headers=H).json()
    assert s["requests"] == 1 and s["by_status"] == {"answered": 1}
    assert s["total_cost_usd"] == pytest.approx(0.0014)
    assert s["avg_cost_per_request_usd"] == pytest.approx(0.0014)
    assert s["spend_today_usd"] == pytest.approx(0.0014)


def test_tokens_are_estimated_when_the_provider_gives_none(client, monkeypatch):
    monkeypatch.setattr(main, "llm_tokens", fake_no_usage)
    client.post("/ask", json=Q, headers=H)
    last = client.get("/usage", headers=H).json()["last_requests"][0]
    assert last["tokens_estimated"] is True and last["input_tokens"] > 0 and last["cost_usd"] > 0


def test_model_failure_falls_back_and_costs_nothing(client, monkeypatch):
    monkeypatch.setattr(main, "llm_tokens", broken)
    ev = events(client.post("/ask", json=Q, headers=H))
    assert any(e["type"] == "notice" for e in ev)
    assert "14.0kg" in "".join(e["text"] for e in ev if e["type"] == "token")
    assert ev[-1]["status"] == "fallback" and ev[-1]["cost_usd"] == 0
    assert client.get("/usage", headers=H).json()["total_cost_usd"] == 0


def test_no_evidence_is_refused(client):
    ev = events(client.post("/ask", json={"question": "zebra giraffe"}, headers=H))
    assert "I don't know" in "".join(e["text"] for e in ev if e["type"] == "token")
    assert ev[-1]["status"] == "refused_no_evidence"


def test_phone_numbers_are_not_stored(client, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "llm_tokens", fake_no_usage)
    client.post("/ask", json={"question": "My phone is 9876543210. WF-T1477TP wash capacity?"}, headers=H)
    logged = (tmp_path / "ix.jsonl").read_text(encoding="utf-8")
    assert "9876543210" not in logged and "<PHONE>" in logged


def test_feedback_is_saved(client, tmp_path):
    assert client.post("/feedback", json={"request_id": "abc12345", "rating": "up"}, headers=H).json() == {"ok": True}
    assert json.loads((tmp_path / "fb.jsonl").read_text(encoding="utf-8").splitlines()[0])["rating"] == "up"
    assert client.post("/feedback", json={"request_id": "abc12345", "rating": "meh"}, headers=H).status_code == 422


def test_files_endpoint_blocks_bad_names(client):
    assert client.get("/files/missing.pdf").status_code == 404
    assert client.get("/files/..%2Fmain.py").status_code == 404


def test_daily_budget_stops_model_calls(client, monkeypatch):
    monkeypatch.setenv("DAILY_BUDGET_USD", "0.001")
    calls = []

    def counting(messages, usage=None, meta=None):
        calls.append(1)
        usage["input"], usage["output"] = 1000, 200
        yield "14.0kg [S1]"

    monkeypatch.setattr(main, "llm_tokens", counting)
    first = events(client.post("/ask", json=Q, headers=H))
    second = events(client.post("/ask", json=Q, headers=H))
    assert first[-1]["status"] == "answered"  # 0.0014 spent, over the 0.001 budget
    assert second[-1]["status"] == "budget_fallback" and len(calls) == 1
    assert any(e["type"] == "notice" and "budget" in e["message"] for e in second)