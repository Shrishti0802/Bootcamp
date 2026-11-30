import csv
import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()
conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
register_vector(conn)
conn.execute("DROP TABLE IF EXISTS faqs")
conn.execute(
    "CREATE TABLE faqs (id int PRIMARY KEY, question text, answer text, embedding vector(384))"
)

rows = list(csv.DictReader(open("faqs.csv", encoding="utf-8")))
model = SentenceTransformer("all-MiniLM-L6-v2")
texts = [f"{r['question']} {r['answer']}" for r in rows]
vectors = model.encode(texts, normalize_embeddings=True)

for r, v in zip(rows, vectors):
    conn.execute(
        "INSERT INTO faqs VALUES (%s, %s, %s, %s)",
        (int(r["id"]), r["question"], r["answer"], v),
    )
print(f"Stored {len(rows)} FAQs")