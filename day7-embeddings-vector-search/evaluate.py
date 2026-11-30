import csv

from search import search

K = 3
tests = list(csv.DictReader(open("tests.csv", encoding="utf-8")))
hits, out = 0, []

for t in tests:
    results = search(t["query"], K)
    ids = [r[0] for r in results]
    hit = int(int(t["expected_id"]) in ids)
    hits += hit
    out.append({
        "query": t["query"],
        "expected_id": t["expected_id"],
        "top3_ids": " ".join(map(str, ids)),
        "top1_score": round(float(results[0][2]), 3),
        "hit": hit,
    })
    print("HIT " if hit else "MISS", t["query"], ids)

with open("results.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=out[0].keys())
    w.writeheader()
    w.writerows(out)

print(f"hit-rate@{K} = {hits}/{len(tests)}")