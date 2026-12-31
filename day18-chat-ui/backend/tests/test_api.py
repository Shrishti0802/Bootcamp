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


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("FEEDBACK_FILE", str(tmp_path / "fb.jsonl"))
    monkeypatch.setenv("INTERACTIONS_FILE", str(tmp_path / "ix.jsonl"))
    monkeypatch.setattr(main, "MIN_SCORE", 0.1)
    manuals.set_chunks(CHUNKS)
    return TestClient(main.app)


def events(resp):
    return [json.loads(line) for line in resp.text.splitlines() if line.strip()]


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_ask_needs_the_api_key(client):
    assert client.post("/ask", json=Q).status_code == 401
    assert client.post("/ask", json=Q, headers={"X-API-Key": "wrong"}).status_code == 401


def test_answer_streams_sources_tokens_and_done(client, monkeypatch):
    def fake_llm(messages):
        yield "The capacity is "
        yield "14.0kg [S1]."

    monkeypatch.setattr(main, "llm_tokens", fake_llm)
    ev = events(client.post("/ask", json=Q, headers=H))
    assert ev[0]["type"] == "start"
    src = next(e for e in ev if e["type"] == "sources")["sources"][0]
    assert src["file"] == "washer.pdf" and src["page"] == 37 and src["url"].endswith("#page=37")
    assert "".join(e["text"] for e in ev if e["type"] == "token") == "The capacity is 14.0kg [S1]."
    done = ev[-1]
    assert done["type"] == "done" and done["status"] == "answered" and done["cited"] == [1]


def test_model_failure_falls_back_to_the_best_passage(client, monkeypatch):
    def broken(messages):
        raise RuntimeError("429 rate limit")
        yield

    monkeypatch.setattr(main, "llm_tokens", broken)
    ev = events(client.post("/ask", json=Q, headers=H))
    assert any(e["type"] == "notice" for e in ev)
    assert "14.0kg" in "".join(e["text"] for e in ev if e["type"] == "token")
    assert ev[-1]["status"] == "fallback"


def test_no_evidence_is_refused(client):
    ev = events(client.post("/ask", json={"question": "zebra giraffe"}, headers=H))
    assert "I don't know" in "".join(e["text"] for e in ev if e["type"] == "token")
    assert ev[-1]["status"] == "refused_no_evidence"


def test_phone_numbers_are_not_stored(client, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "llm_tokens", lambda m: iter(["14.0kg [S1]"]))
    client.post("/ask", json={"question": "My phone is 9876543210. WF-T1477TP wash capacity?"}, headers=H)
    logged = (tmp_path / "ix.jsonl").read_text(encoding="utf-8")
    assert "9876543210" not in logged and "<PHONE>" in logged


def test_feedback_is_saved(client, tmp_path):
    r = client.post("/feedback", json={"request_id": "abc12345", "rating": "up"}, headers=H)
    assert r.json() == {"ok": True}
    assert json.loads((tmp_path / "fb.jsonl").read_text(encoding="utf-8").splitlines()[0])["rating"] == "up"
    assert client.post("/feedback", json={"request_id": "abc12345", "rating": "meh"}, headers=H).status_code == 422


def test_files_endpoint_blocks_bad_names(client):
    assert client.get("/files/missing.pdf").status_code == 404
    assert client.get("/files/..%2Fmain.py").status_code == 404