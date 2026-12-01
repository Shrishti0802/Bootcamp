import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()


def save(chunks, strategy):
    conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
    conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(conn)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS chunks (id serial PRIMARY KEY, strategy text, "
        "source text, page int, section text, text text, embedding vector(384))"
    )
    conn.execute("DELETE FROM chunks WHERE strategy = %s", (strategy,))
    model = SentenceTransformer("all-MiniLM-L6-v2")
    vectors = model.encode([c["text"] for c in chunks], normalize_embeddings=True,
                           show_progress_bar=True)
    for c, v in zip(chunks, vectors):
        conn.execute(
            "INSERT INTO chunks (strategy, source, page, section, text, embedding) "
            "VALUES (%s, %s, %s, %s, %s, %s)",
            (strategy, c["source"], c["page"], c["section"], c["text"], v),
        )