import csv
import os
import re

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()
conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
register_vector(conn)
model = SentenceTransformer("all-MiniLM-L6-v2")
questions = list(csv.DictReader(open("questions.csv", encoding="utf-8")))


def norm(s):
    return re.sub(r"\s+", " ", s).lower()


strategies = [r[0] for r in conn.execute("SELECT DISTINCT strategy FROM chunks ORDER BY 1")]
rows = ["| Strategy | Chunks | Avg chunk size (chars) | Hit-rate@3 |", "|---|---|---|---|"]

for strat in strategies:
    n, avg = conn.execute(
        "SELECT count(*), avg(length(text)) FROM chunks WHERE strategy = %s", (strat,)
    ).fetchone()
    hits = 0
    for q in questions:
        vec = model.encode(q["question"], normalize_embeddings=True)
        top = conn.execute(
            "SELECT source, text FROM chunks WHERE strategy = %s "
            "ORDER BY embedding <=> %s LIMIT 3", (strat, vec),
        ).fetchall()
        hit = any(s == q["source"] and norm(q["answer_phrase"]) in norm(t) for s, t in top)
        hits += hit
        print(("HIT " if hit else "MISS"), strat, "|", q["question"])
    rows.append(f"| {strat} | {n} | {round(float(avg))} | {hits}/{len(questions)} |")

table = "\n".join(rows)
with open("comparison.md", "w", encoding="utf-8") as f:
    f.write("# Chunking comparison\n\n" + table + "\n\n## Notes\n\n(write 2-3 lines here)\n")
print("\n" + table)