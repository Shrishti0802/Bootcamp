

import csv
import json
import sys
import time

from langfuse import get_client

from rag import answer

tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
rows = list(csv.DictReader(open("golden_set.csv", encoding="utf-8")))
out = []
for r in rows:
    res = answer(r["question"])
    out.append({
        "id": r["id"], "type": r["type"], "question": r["question"],
        "expected_answer": r["expected_answer"], "answer": res["answer"],
        "status": res["status"], "top_score": res["top_score"],
        "contexts": json.dumps(res["contexts"], ensure_ascii=False),
    })
    print(r["id"], res["status"], "|", res["answer"][:70].replace("\n", " "))
    time.sleep(2)  # free-tier rate limits

with open(f"run_{tag}.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=out[0].keys())
    w.writeheader()
    w.writerows(out)
get_client().flush()
print("saved", f"run_{tag}.csv")