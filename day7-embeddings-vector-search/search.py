import os
import sys

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()
conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
register_vector(conn)
model = SentenceTransformer("all-MiniLM-L6-v2")


def search(query: str, k: int = 3):
    vec = model.encode(query, normalize_embeddings=True)
    sql = (
        "SELECT id, question, 1 - (embedding <=> %s) AS score "
        "FROM faqs ORDER BY embedding <=> %s LIMIT %s"
    )
    return conn.execute(sql, (vec, vec, k)).fetchall()


if __name__ == "__main__":
    for id_, question, score in search(" ".join(sys.argv[1:])):
        print(f"{score:.3f}  #{id_}  {question}")