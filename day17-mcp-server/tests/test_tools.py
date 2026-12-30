import pytest

from mcp_server import manuals, tickets

CHUNKS = [
    {"source": "washer.pdf", "page": 37, "text": "Model WF-T1477TP Wash Capacity 14.0kg weight 50kg"},
    {"source": "washer.pdf", "page": 22, "text": "Delay start can be delayed from 3 to 48 hours"},
    {"source": "policy.pdf", "page": 5, "text": "The incremental model was proposed by Lindblom"},
]
OK = dict(equipment="ECG machine", issue="Printout is faint and the paper roll is new", urgency="low")


@pytest.fixture(autouse=True)
def tickets_file(tmp_path, monkeypatch):
    monkeypatch.setenv("TICKETS_FILE", str(tmp_path / "t.json"))


def test_search_finds_a_model_number():
    manuals.set_chunks(CHUNKS)
    hits = manuals.search("WF-T1477TP capacity")
    assert hits[0]["page"] == 37 and hits[0]["source"] == "washer.pdf"


def test_search_with_no_match_is_empty():
    manuals.set_chunks(CHUNKS)
    assert manuals.search("zebra") == []


def test_search_with_no_documents_is_empty():
    manuals.set_chunks([])
    assert manuals.search("anything") == []


def test_ticket_ids_count_up():
    a = tickets.create_ticket(**OK)
    b = tickets.create_ticket("Ventilator", "Stopped working during use in the ICU", "critical")
    assert a["ticket_id"] == "TCK-1001" and a["duplicate"] is False
    assert b["ticket_id"] == "TCK-1002"


def test_same_open_ticket_is_not_created_twice():
    a = tickets.create_ticket(**OK)
    b = tickets.create_ticket(**OK)
    assert b["duplicate"] is True and b["ticket_id"] == a["ticket_id"]


@pytest.mark.parametrize("bad", [
    dict(equipment="x", issue="Stopped working during use", urgency="low"),
    dict(equipment="ECG machine", issue="short", urgency="low"),
    dict(equipment="ECG machine", issue="Stopped working during use", urgency="extreme"),
])
def test_invalid_input_is_rejected(bad):
    with pytest.raises(ValueError):
        tickets.create_ticket(**bad)


def test_phone_numbers_are_masked():
    t = tickets.create_ticket("ECG machine", "Call Ravi on 9876543210 about the faint printout", "low")
    assert "9876543210" not in t["issue"] and "<PHONE>" in t["issue"]