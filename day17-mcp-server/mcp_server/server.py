import json
import logging
import sys
from typing import Literal

from mcp.server.fastmcp import FastMCP

from mcp_server import manuals, tickets

# stdout carries the MCP protocol, so logs go to stderr and nothing is ever printed
logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("manuals-mcp")

mcp = FastMCP("Manuals and Tickets")


@mcp.tool()
def search_manuals(query: str, top_k: int = 3) -> str:
    """Search the equipment manuals and policy documents and return the best matching passages, each with its file name and page number.

    Use this for questions about how equipment works, settings, error codes, specifications, maintenance, warranty terms or policy rules.
    Do NOT use it to look up or create support tickets.

    Args:
        query: What to look for, as keywords or a short question, for example "WF-T1477TP wash capacity" or "drain hose error".
        top_k: How many passages to return, from 1 to 5 (default 3).

    Returns passages formatted as [file, p.N] followed by the text, or a message saying nothing matched.
    """
    query = (query or "").strip()
    if not query:
        return "Please give a search query."
    if len(query) > 300:
        return "The query is too long. Use at most 300 characters."
    top_k = max(1, min(int(top_k), 5))
    hits = manuals.search(query, top_k)
    log.info("search_manuals query_chars=%d hits=%d", len(query), len(hits))  # the query text is not logged
    if not hits:
        return "No matching passage found in the manuals. Try different keywords."
    return "\n\n".join(f"[{h['source']}, p.{h['page']}] {h['text']}" for h in hits)


@mcp.tool()
def create_service_ticket(equipment: str, issue: str, urgency: Literal["low", "medium", "high", "critical"],
                          hospital: str = "") -> str:
    """Create a NEW service ticket for faulty equipment. This CHANGES data.

    Call it only when the user clearly asks to open, raise or log a ticket, and only after you know the equipment, what is wrong and how urgent it is. Never use it to look something up.

    Args:
        equipment: The faulty equipment, for example "ECG machine" or "ventilator".
        issue: What is wrong, in one or two sentences (10 to 1000 characters). Do not include phone numbers or emails.
        urgency: low = cosmetic or consumable; medium = working but faulty; high = important equipment down, no immediate patient danger; critical = patient at immediate risk.
        hospital: The hospital or site name (optional).

    Returns the new ticket id. Asking for the same open ticket twice returns the existing ticket instead of creating a second one.
    """
    t = tickets.create_ticket(equipment, issue, urgency, hospital)
    log.info("create_service_ticket id=%s urgency=%s duplicate=%s", t["ticket_id"], t["urgency"], t["duplicate"])
    note = " (an identical open ticket already existed, so no new ticket was created)" if t["duplicate"] else ""
    return f"Ticket {t['ticket_id']} ({t['urgency']}) for {t['equipment']}{note}. Status: {t['status']}."


@mcp.resource("manuals://list")
def list_manuals() -> str:
    """The manuals and policy documents that search_manuals can search, with page and chunk counts."""
    return json.dumps(manuals.catalog(), indent=2)


def main():
    log.info("starting MCP server on stdio")
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()