import logging
import re
from pathlib import Path

import pymupdf
from rank_bm25 import BM25Okapi

log = logging.getLogger("manuals")
MANUALS_DIR = Path(__file__).resolve().parent.parent / "manuals"
SPLIT = re.compile(r"[\s.,;:!?()\[\]{}\"'“”‘’/\\|*°]+")  # keeps model numbers like WF-T1477TP in one piece
_state = {"bm25": None, "chunks": None}


def tokenize(text):
    return [t for t in SPLIT.split(text.lower()) if t]


def _read_pdf(path):
    doc = pymupdf.open(path)
    out = []
    for pno, page in enumerate(doc, start=1):
        buf = ""
        for line in re.sub(r"[ \t]+", " ", page.get_text()).splitlines():
            line = line.strip()
            if not line:
                continue
            if buf and len(buf) + len(line) > 700:
                out.append({"source": path.name, "page": pno, "text": buf.strip()})
                buf = ""
            buf += line + " "
        if buf.strip():
            out.append({"source": path.name, "page": pno, "text": buf.strip()})
    doc.close()
    return out


def set_chunks(chunks):
    _state["chunks"] = chunks
    _state["bm25"] = BM25Okapi([tokenize(c["text"]) for c in chunks]) if chunks else None


def _load():
    if _state["chunks"] is None:  # built on the first search, so the server starts instantly
        chunks = []
        for pdf in sorted(MANUALS_DIR.glob("*.pdf")):
            try:
                chunks += _read_pdf(pdf)
            except Exception as exc:  # skip an unreadable file, keep serving the others
                log.warning("could not read %s: %s", pdf.name, exc)
        set_chunks(chunks)
    return _state["bm25"], _state["chunks"]


def search(query, top_k=3):
    bm25, chunks = _load()
    if not chunks:
        return []
    scores = bm25.get_scores(tokenize(query))
    order = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)[:top_k]
    return [{"source": chunks[i]["source"], "page": chunks[i]["page"],
             "score": round(float(scores[i]), 2), "text": chunks[i]["text"][:600]}
            for i in order if scores[i] > 0]


def catalog():
    _, chunks = _load()
    files = {}
    for c in chunks:
        f = files.setdefault(c["source"], {"file": c["source"], "pages": 0, "chunks": 0})
        f["pages"] = max(f["pages"], c["page"])
        f["chunks"] += 1
    return sorted(files.values(), key=lambda f: f["file"])