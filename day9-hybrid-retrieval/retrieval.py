import os
import re

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

load_dotenv()
STRATEGY = os.getenv("STRATEGY", "heading")
RERANKER = os.getenv("RERANKER", "BAAI/bge-reranker-v2-m3")
conn = psycopg.connect(os.getenv("DATABASE_URL"), autocommit=True)
register_vector(conn)
_models = {}


def _get(name, loader):
    if name not in _models:
        _models[name] = loader()
    return _models[name]


def tokenize(text):
    # Split on spaces and punctuation only. Do NOT use \w: Python's \w cuts Tamil
    # words apart at vowel signs. Keep "-" so model numbers like wf-t1477tp stay whole.
    return [t for t in re.split(r"[\s.,;:!?()\[\]{}\"'“”‘’/\\|*°]+", text.lower()) if t]


ROWS = conn.execute("SELECT id, source, page, text FROM chunks_ml ORDER BY id").fetchall()
IDS = [r[0] for r in ROWS]
SOURCE = {r[0]: r[1] for r in ROWS}
PAGE = {r[0]: r[2] for r in ROWS}
TEXT = {r[0]: r[3] for r in ROWS}
BM25 = BM25Okapi([tokenize(r[3]) for r in ROWS])


def baseline_search(q, k=20):
    """Day 8 style: English MiniLM dense search."""
    m = _get("mini", lambda: SentenceTransformer("all-MiniLM-L6-v2"))
    v = m.encode(q, normalize_embeddings=True)
    rows = conn.execute(
        "SELECT id FROM chunks WHERE strategy = %s ORDER BY embedding <=> %s LIMIT %s",
        (STRATEGY, v, k),
    ).fetchall()
    return [r[0] for r in rows]


def dense_search(q, k=20):
    m = _get("ml", lambda: SentenceTransformer("intfloat/multilingual-e5-small"))
    v = m.encode("query: " + q, normalize_embeddings=True)
    rows = conn.execute(
        "SELECT id FROM chunks_ml ORDER BY embedding <=> %s LIMIT %s", (v, k)
    ).fetchall()
    return [r[0] for r in rows]


def bm25_search(q, k=20):
    scores = BM25.get_scores(tokenize(q))
    top = sorted(range(len(IDS)), key=lambda i: scores[i], reverse=True)[:k]
    return [IDS[i] for i in top if scores[i] > 0]


def rrf(lists, k=60):
    """Reciprocal Rank Fusion: each list gives 1/(k+rank) points to a chunk."""
    score = {}
    for lst in lists:
        for rank, i in enumerate(lst, start=1):
            score[i] = score.get(i, 0) + 1 / (k + rank)
    return sorted(score, key=score.get, reverse=True)


def hybrid_search(q, n=20):
    return rrf([dense_search(q, 20), bm25_search(q, 20)])[:n]


def rerank(q, ids, k=5):
    if not ids:
        return []
    ce = _get("ce", lambda: CrossEncoder(RERANKER))
    scores = ce.predict([(q, TEXT[i]) for i in ids])
    order = sorted(zip(ids, scores), key=lambda x: x[1], reverse=True)
    return [i for i, _ in order[:k]]