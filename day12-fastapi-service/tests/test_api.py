import pytest
from fastapi.testclient import TestClient

from app.main import app, get_answer_fn

BODY = {"question": "What is the wash capacity of the WF-T1477TP?"}
HEADERS = {"X-API-Key": "test-key"}

GOOD = {
    "question": BODY["question"], "pii": [], "top_score": 0.91,
    "contexts": ["Wash Capacity 14.0kg (30.8 lbs)"],
    "answer": "The wash capacity is 14.0kg [77_KROWM000135645.pdf, p.37].",
    "status": "answered",
}
REFUSED = {**GOOD, "top_score": 0.6, "contexts": [],
           "answer": "I don't know based on the documents.", "status": "refused_low_score"}


def use_answer(result=None, error=None):
    def fake(question):
        if error:
            raise error
        return result

    app.dependency_overrides[get_answer_fn] = lambda: fake


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("API_KEY", "test-key")
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_health_ok(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_ask_requires_api_key(client):
    use_answer(GOOD)
    assert client.post("/ask", json=BODY).status_code == 401
    assert client.post("/ask", json=BODY, headers={"X-API-Key": "wrong"}).status_code == 401


def test_ask_success_returns_answer_and_sources(client):
    use_answer(GOOD)
    r = client.post("/ask", json=BODY, headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert "14.0kg" in data["answer"]
    assert data["status"] == "answered"
    assert data["sources"] == [{"file": "77_KROWM000135645.pdf", "page": 37}]
    assert data["request_id"] == r.headers["x-request-id"]


def test_ask_rejects_blank_or_missing_question(client):
    use_answer(GOOD)
    assert client.post("/ask", json={"question": "   "}, headers=HEADERS).status_code == 422
    assert client.post("/ask", json={}, headers=HEADERS).status_code == 422


def test_refusal_is_a_normal_200(client):
    use_answer(REFUSED)
    r = client.post("/ask", json=BODY, headers=HEADERS)
    assert r.status_code == 200
    assert r.json()["status"] == "refused_low_score"
    assert r.json()["sources"] == []


def test_backend_failure_returns_502_without_leaking_details(client):
    use_answer(error=RuntimeError("secret database password"))
    r = client.post("/ask", json=BODY, headers=HEADERS)
    assert r.status_code == 502
    assert "secret" not in r.text