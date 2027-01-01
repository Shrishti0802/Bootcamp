"""Retrieval eval used as a CI gate: does the right passage appear in the top 3 results?"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import manuals  # noqa: E402

MIN_HIT_RATE = 0.7  # the build fails below this
manuals.MANUALS_DIR = ROOT / "sample_manuals"
bm25, chunks = manuals._load()
rows = list(csv.DictReader(open(ROOT / "eval" / "golden.csv", encoding="utf-8-sig")))

hits = 0
for i, r in enumerate(rows, 1):
    scores = bm25.get_scores(manuals.tokenize(r["question"]))
    top = sorted(range(len(chunks)), key=lambda k: scores[k], reverse=True)[:3]
    ok = any(r["expected_phrase"].lower() in chunks[k]["text"].lower() for k in top)
    hits += ok
    print(f"{i:>2} {'HIT ' if ok else 'MISS'} {r['question']}")
rate = hits / len(rows)
print(f"\n{len(chunks)} chunks. Retrieval hit-rate@3 = {hits}/{len(rows)} = {rate:.2f} (gate: {MIN_HIT_RATE})")
sys.exit(0 if rate >= MIN_HIT_RATE else 1)