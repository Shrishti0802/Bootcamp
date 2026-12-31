import sys

print("python:", sys.executable)
for m in ("fastapi", "uvicorn", "pymupdf", "rank_bm25", "openai", "dotenv", "httpx"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)