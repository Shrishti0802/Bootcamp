import csv
import re

from retrieval import (SOURCE, TEXT, baseline_search, bm25_search,
                       dense_search, hybrid_search, rerank)

K = 3
queries = list(csv.DictReader(open("queries.csv", encoding="utf-8")))


def norm(s):
    return re.sub(r"\s+", " ", s).lower()


def is_hit(q, ids):
    return any(
        SOURCE[i] == q["source"] and norm(q["answer_phrase"]) in norm(TEXT[i])
        for i in ids[:K]
    )


methods = {
    "baseline (MiniLM dense)": lambda q: baseline_search(q, 20),
    "multilingual dense": lambda q: dense_search(q, 20),
    "BM25 only": lambda q: bm25_search(q, 20),
    "hybrid (RRF)": lambda q: hybrid_search(q, 20),
    "hybrid + rerank": lambda q: rerank(q, hybrid_search(q, 20), 5),
}

hits = {m: [] for m in methods}
for q in queries:
    for m, fn in methods.items():
        hits[m].append(is_hit(q, fn(q["query"])))
    print("done:", q["query"][:50])

lines = ["# Retrieval benchmark (hit-rate@3)\n", "| Method | Hit-rate@3 |", "|---|---|"]
for m in methods:
    lines.append(f"| {m} | {sum(hits[m])}/{len(queries)} |")

lines += ["", "## Per query", "",
          "| # | Query | " + " | ".join(methods) + " |",
          "|---|---|" + "---|" * len(methods)]
for n, q in enumerate(queries):
    marks = " | ".join("HIT" if hits[m][n] else "miss" for m in methods)
    lines.append(f"| {n + 1} | {q['query'][:45]} | {marks} |")

lines += ["", "## Notes", "", "(write 3 lines: what improved, what still fails, why)", ""]
open("benchmark.md", "w", encoding="utf-8").write("\n".join(lines))
print("\n".join(lines[:9]))