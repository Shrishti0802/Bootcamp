import os

import psycopg
from dotenv import load_dotenv
from psycopg import sql

load_dotenv()
TEXT_TYPES = ("text", "character varying", "character")


def connect():
    return psycopg.connect(os.environ["READONLY_DB_URL"], autocommit=True,
                           options="-c default_transaction_read_only=on -c statement_timeout=5000")


def load_schema(conn):
    """Read tables and columns from the database itself: {table: [(column, type)]}."""
    rows = conn.execute(
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'public' ORDER BY table_name, ordinal_position").fetchall()
    schema = {}
    for t, c, d in rows:
        schema.setdefault(t, []).append((c, d))
    return schema


def schema_prompt(conn, schema):
    """Text description of the tables for the model, with example values of small text columns."""
    lines = []
    for t, cols in schema.items():
        n = conn.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(t))).fetchone()[0]
        lines.append(f'Table "{t}" ({n} rows)')
        for c, d in cols:
            note = ""
            if d in TEXT_TYPES:
                vals = [r[0] for r in conn.execute(
                    sql.SQL("SELECT DISTINCT {c} FROM {t} WHERE {c} IS NOT NULL LIMIT 12").format(
                        c=sql.Identifier(c), t=sql.Identifier(t))).fetchall()]
                if 0 < len(vals) <= 10:
                    note = " | values: " + ", ".join(repr(str(v)[:30]) for v in vals)
            lines.append(f"  - {c} ({d}){note}")
    return "\n".join(lines)