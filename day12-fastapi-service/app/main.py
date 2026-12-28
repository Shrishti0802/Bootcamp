from dotenv import load_dotenv

load_dotenv()

import logging
import re
import time
import uuid

from fastapi import Depends, FastAPI, HTTPException, Request

from app.schemas import AskRequest, AskResponse, Source
from app.security import require_api_key

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("api.log", encoding="utf-8")],
)
log = logging.getLogger("api")

app = FastAPI(
    title="Knowledge Bot API",
    version="1.0.0",
    description="Ask questions about the bootcamp documents. Answers carry [file, page] citations.",
)

CITATION = re.compile(r"\[([^\],]+), p\.(\d+)\]")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    request.state.request_id = request_id
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("req=%s %s %s crashed", request_id, request.method, request.url.path)
        raise
    ms = int((time.perf_counter() - start) * 1000)
    response.headers["X-Request-ID"] = request_id
    log.info("req=%s %s %s -> %s %dms", request_id, request.method, request.url.path,
             response.status_code, ms)
    return response


def get_answer_fn():
    """Dependency that returns the RAG function. The import happens on the first
    /ask call, so /health and the tests never load the models or touch the database."""

    def run(question: str):
        from rag import answer

        return answer(question)

    return run


@app.get("/health", tags=["system"])
async def health():
    return {"status": "ok", "service": "knowledge-bot", "version": app.version}


@app.post("/ask", response_model=AskResponse, tags=["rag"],
          dependencies=[Depends(require_api_key)])
def ask(body: AskRequest, request: Request, answer_fn=Depends(get_answer_fn)):
    rid = request.state.request_id
    log.info("req=%s ask question_chars=%d", rid, len(body.question))  # never log the text itself
    start = time.perf_counter()
    try:
        result = answer_fn(body.question)
    except Exception:
        log.exception("req=%s rag pipeline failed", rid)
        raise HTTPException(status_code=502,
                            detail="The answer service is unavailable. Try again later.")

    text = result["answer"]
    sources, seen = [], set()
    for file, page in CITATION.findall(text):
        if (file, page) not in seen:
            seen.add((file, page))
            sources.append(Source(file=file, page=int(page)))

    log.info("req=%s ask status=%s top_score=%.3f pii=%s", rid, result["status"],
             result["top_score"], result["pii"])
    return AskResponse(
        answer=text,
        status=result["status"],
        top_score=result["top_score"],
        pii_masked=result["pii"],
        sources=sources,
        request_id=rid,
        latency_ms=int((time.perf_counter() - start) * 1000),
    )