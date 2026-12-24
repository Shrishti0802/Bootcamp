import sys

from langfuse import get_client

from rag import answer

r = answer(" ".join(sys.argv[1:]))
print(f"Top score: {r['top_score']} | Status: {r['status']}")
print(r["answer"])
get_client().flush()