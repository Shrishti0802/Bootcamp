import json
import logging
import os
import threading
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger("costlog")
_lock = threading.Lock()
DDL = """CREATE TABLE IF NOT EXISTS usage_log (
    id serial PRIMARY KEY, ts timestamptz NOT NULL, request_id text, status text, model text,
    input_tokens int, output_tokens int, tokens_estimated boolean, cost_usd numeric(14,8), latency_ms int)"""


def _file():
    return Path(os.getenv("USAGE_FILE") or Path(__file__).resolve().parent / "usage.jsonl")


def _connect():
    import psycopg

    conn = psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3)
    conn.execute(DDL)
    return conn


def db_ok():
    """None when no database is configured, else True/False."""
    if not os.getenv("DATABASE_URL"):
        return None
    try:
        with _connect():
            return True
    except Exception:
        return False


def log_usage(rec):
    """Never raises: a logging problem must not break an answer."""
    try:
        if os.getenv("DATABASE_URL"):
            try:
                with _connect() as conn:
                    conn.execute(
                        "INSERT INTO usage_log (ts, request_id, status, model, input_tokens, output_tokens, "
                        "tokens_estimated, cost_usd, latency_ms) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                        (datetime.fromisoformat(rec["ts"]), rec["request_id"], rec["status"], rec["model"],
                         rec["input_tokens"], rec["output_tokens"], rec["tokens_estimated"],
                         rec["cost_usd"], rec["latency_ms"]))
                return
            except Exception as exc:
                log.warning("usage_log database write failed (%s); writing to the file instead", type(exc).__name__)
        with _lock, open(_file(), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    except Exception as exc:
        log.error("could not record usage: %s", type(exc).__name__)


def recent(n=1000):
    """Newest first."""
    if os.getenv("DATABASE_URL"):
        try:
            with _connect() as conn:
                rows = conn.execute(
                    "SELECT ts, request_id, status, input_tokens, output_tokens, tokens_estimated, cost_usd, "
                    "latency_ms FROM usage_log ORDER BY id DESC LIMIT %s", (n,)).fetchall()
            return [{"ts": r[0].isoformat(timespec="seconds"), "request_id": r[1], "status": r[2],
                     "input_tokens": r[3], "output_tokens": r[4], "tokens_estimated": r[5],
                     "cost_usd": float(r[6]), "latency_ms": r[7]} for r in rows]
        except Exception as exc:
            log.warning("could not read usage_log (%s)", type(exc).__name__)
    path = _file()
    if not path.exists():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[::-1][:n]


def spend_today():
    start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    if os.getenv("DATABASE_URL"):
        try:
            with _connect() as conn:
                return float(conn.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM usage_log WHERE ts >= %s",
                                          (start,)).fetchone()[0])
        except Exception:
            pass
    path = _file()
    if not path.exists():
        return 0.0
    total = 0.0
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if datetime.fromisoformat(r["ts"]) >= start:
                total += r["cost_usd"]
    return total


def summary():
    rows = recent()
    lat = sorted(r["latency_ms"] for r in rows if r.get("latency_ms") is not None)
    cost = sum(r["cost_usd"] for r in rows)
    return {
        "requests": len(rows),
        "input_tokens": sum(r["input_tokens"] or 0 for r in rows),
        "output_tokens": sum(r["output_tokens"] or 0 for r in rows),
        "total_cost_usd": round(cost, 6),
        "avg_cost_per_request_usd": round(cost / len(rows), 6) if rows else 0.0,
        "p95_latency_ms": lat[int(0.95 * (len(lat) - 1))] if lat else None,
        "by_status": dict(Counter(r["status"] for r in rows)),
        "spend_today_usd": round(spend_today(), 6),
        "last_requests": rows[:5],
    }