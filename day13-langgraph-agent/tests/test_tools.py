from tools import TICKETS, calculator, create_ticket, ticket_lookup


def test_calculator_basic():
    assert calculator.invoke({"expression": "(14.0 * 3) / 2"}) == "21.0"
    assert calculator.invoke({"expression": "0.18 * 2450"}) == "441.0"


def test_calculator_blocks_code():
    out = calculator.invoke({"expression": "__import__('os').system('dir')"})
    assert out.startswith("Error")


def test_calculator_division_by_zero():
    assert "division by zero" in calculator.invoke({"expression": "5 / 0"})


def test_ticket_lookup_masks_phone():
    out = ticket_lookup.invoke({"ticket_id": "tck-1001"})
    assert "Apollo Hospital" in out
    assert "9876501234" not in out
    assert "<PHONE>" in out


def test_ticket_lookup_unknown():
    assert "not found" in ticket_lookup.invoke({"ticket_id": "TCK-9999"})


def test_create_ticket_adds_a_ticket():
    before = len(TICKETS)
    out = create_ticket.invoke({"title": "Test", "equipment": "ECG", "urgency": "low"})
    assert out.startswith("Created TCK-")
    assert len(TICKETS) == before + 1
    TICKETS.pop(f"TCK-{1001 + before}")