import sys

print("python:", sys.executable)
for m in ("mcp", "pymupdf", "rank_bm25", "openai", "dotenv"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)
from mcp.server.fastmcp import FastMCP  # noqa: F401
print("ok      FastMCP")