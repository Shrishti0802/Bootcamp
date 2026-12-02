import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()
STRATEGY = os.getenv("STRATEGY", "heading")
conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
register_vector(conn)

rows = conn.execute(
    "SELECT id, source, page, section, text FROM chunks WHERE strategy = %s ORDER BY id",
    (STRATEGY,),
).fetchall()
print(f"Found {len(rows)} chunks for strategy '{STRATEGY}'")
if not rows:
    raise SystemExit("No chunks found. Check STRATEGY in .env and that Day 8 ingestion ran.")

conn.execute("DROP TABLE IF EXISTS chunks_ml")
conn.execute(
    "CREATE TABLE chunks_ml (id int PRIMARY KEY, source text, page int, "
    "section text, text text, embedding vector(384))"
)
model = SentenceTransformer("intfloat/multilingual-e5-small")
vecs = model.encode([f"passage: {r[4]}" for r in rows], normalize_embeddings=True,
                    show_progress_bar=True)
for r, v in zip(rows, vecs):
    conn.execute("INSERT INTO chunks_ml VALUES (%s, %s, %s, %s, %s, %s)", (*r, v))
print(f"Stored {len(rows)} chunks in chunks_ml")