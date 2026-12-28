import ast
import json
import operator as op
from typing import Literal

from langchain_core.tools import tool

from guardrails import mask_pii

TICKETS = {
    "TCK-1001": {"equipment": "Ventilator", "hospital": "Apollo Hospital", "urgency": "critical",
                 "status": "open", "assigned_to": "Biomedical team A",
                 "notes": "Backup ventilator sent. Contact: 9876501234"},
    "TCK-1002": {"equipment": "MRI machine", "hospital": "Manipal Hospital", "urgency": "low",
                 "status": "closed", "assigned_to": "Vendor engineer",
                 "notes": "Outer panel replaced."},
    "TCK-1003": {"equipment": "Infusion pump", "hospital": "Fortis Hospital", "urgency": "high",
                 "status": "in_progress", "assigned_to": "Biomedical team B",
                 "notes": "Dose rate error on 3 pumps. Recalibration scheduled."},
    "TCK-1004": {"equipment": "ECG machine", "hospital": "Narayana Health", "urgency": "medium",
                 "status": "open", "assigned_to": "Unassigned",
                 "notes": "Loose lead on one cable."},
    "TCK-1005": {"equipment": "LG washing machine WF-T1477TP", "hospital": "Staff hostel laundry",
                 "urgency": "medium", "status": "open", "assigned_to": "Facilities",
                 "notes": "Display shows an OE error and the water does not drain."},
}

NEEDS_APPROVAL = {"create_ticket"}  # tools a human must approve before they run

_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
        ast.FloorDiv: op.floordiv, ast.Mod: op.mod, ast.Pow: op.pow,
        ast.USub: op.neg, ast.UAdd: op.pos}


def _eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval(node.operand))
    raise ValueError("only numbers and + - * / // % ** ( ) are allowed")


@tool
def calculator(expression: str) -> str:
    """Evaluate an arithmetic expression such as '(14.0 * 3) / 2'.
    Use for ALL math. Write percentages as decimals, for example 18% of 2450 is '0.18 * 2450'."""
    try:
        return str(round(_eval(ast.parse(expression.strip(), mode="eval").body), 6))
    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error: {e}"


@tool
def ticket_lookup(ticket_id: str) -> str:
    """Look up an existing support ticket by its id, for example TCK-1001.
    Returns equipment, hospital, urgency, status, assignee and notes."""
    key = ticket_id.strip().upper()
    ticket = TICKETS.get(key)
    if not ticket:
        return f"Ticket {ticket_id} not found."
    masked, _ = mask_pii(json.dumps({"id": key, **ticket}))  # no phone numbers reach the model
    return masked


@tool
def create_ticket(title: str, equipment: str,
                  urgency: Literal["low", "medium", "high", "critical"]) -> str:
    """Create a NEW support ticket. A human must approve before this runs.
    Use only when the user clearly asks to open or raise a ticket."""
    new_id = f"TCK-{1001 + len(TICKETS)}"
    TICKETS[new_id] = {"equipment": equipment, "hospital": "unknown", "urgency": urgency,
                       "status": "open", "assigned_to": "Unassigned", "notes": title}
    return f"Created {new_id}: {title} ({equipment}, {urgency})."


@tool
def rag_search(query: str) -> str:
    """Search the documents (LG WF-T1477TP washing machine manual and the IGNOU policy
    formulation unit) and return a short answer with a [file, page] citation.
    Use for any factual question about those documents."""
    from rag import answer  # imported here so the models load only when this tool is used

    r = answer(query)
    return f"{r['answer']} (status: {r['status']})"


TOOLS = [rag_search, ticket_lookup, calculator, create_ticket]