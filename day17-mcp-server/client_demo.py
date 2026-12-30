import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import AnyUrl

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent


def text(res):
    return "\n".join(c.text for c in res.content if hasattr(c, "text"))


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "mcp_server.server"], cwd=str(ROOT))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("=== TOOLS ===")
            for t in (await session.list_tools()).tools:
                print(f"- {t.name}: {(t.description or '').strip().splitlines()[0]}")
                print("  arguments:", list(t.inputSchema.get("properties", {})))
            print("\n=== RESOURCES ===")
            for r in (await session.list_resources()).resources:
                print("-", r.uri)
            res = await session.read_resource(AnyUrl("manuals://list"))
            print(res.contents[0].text[:500])

            print("\n=== search_manuals ===")
            out = await session.call_tool("search_manuals", {"query": "wash capacity of the WF-T1477TP", "top_k": 2})
            print(text(out)[:700])

            print("\n=== create_service_ticket (valid) ===")
            args = {"equipment": "ECG machine", "urgency": "low", "hospital": "Apollo Hospital",
                    "issue": "Printout is faint, probably needs a new paper roll"}
            print(text(await session.call_tool("create_service_ticket", args)))
            print("same call again:", text(await session.call_tool("create_service_ticket", args)))

            print("\n=== create_service_ticket (invalid urgency) ===")
            try:
                bad = await session.call_tool("create_service_ticket", {**args, "urgency": "extreme"})
                print("isError:", bad.isError, "|", text(bad)[:200])
            except Exception as exc:
                print("rejected:", type(exc).__name__, str(exc)[:200])


asyncio.run(main())