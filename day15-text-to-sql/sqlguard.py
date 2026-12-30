import sqlglot
from sqlglot import exp

MAX_ROWS = 100
STRICT_LIMIT = False  # True = reject a query without LIMIT; False = add LIMIT 100 automatically
SAFE_FUNCS = {"round", "coalesce", "lower", "upper", "length", "date_trunc", "now", "abs", "nullif",
              "greatest", "least", "to_char", "trim", "concat", "left", "right", "substring", "floor",
              "ceil", "ceiling", "age", "date_part", "current_date"}


def _types(*names):
    return tuple(getattr(exp, n) for n in names if hasattr(exp, n))


WRITE_NODES = _types("Insert", "Update", "Delete", "Drop", "Create", "Alter", "AlterTable", "Merge",
                     "Command", "TruncateTable", "Grant", "Revoke", "Copy", "Set", "Use", "Into",
                     "Lock", "Transaction", "Commit", "Rollback")


def validate_sql(sql_text, allowed_tables):
    """Return (ok, reason, safe_sql). Only one read-only SELECT on allowed tables gets through."""
    if not sql_text or not sql_text.strip():
        return False, "empty query", None
    try:
        statements = [s for s in sqlglot.parse(sql_text, read="postgres") if s is not None]
    except sqlglot.errors.SqlglotError as e:
        return False, f"could not parse the SQL: {str(e)[:80]}", None
    if len(statements) != 1:
        return False, "only one statement is allowed", None
    tree = statements[0]
    if not isinstance(tree, (exp.Select, exp.Union, exp.Except, exp.Intersect)):
        return False, f"only SELECT is allowed (got {tree.key.upper()})", None
    bad = tree.find(*WRITE_NODES)
    if bad is not None:
        return False, f"forbidden operation inside the query: {bad.key.upper()}", None
    for f in tree.find_all(exp.Anonymous):
        if f.name.lower() not in SAFE_FUNCS:
            return False, f"function not allowed: {f.name}", None
    ctes = {c.alias_or_name.lower() for c in tree.find_all(exp.CTE)}
    for t in tree.find_all(exp.Table):
        if not isinstance(t.this, exp.Identifier):
            return False, "table functions are not allowed", None
        if t.catalog or (t.db and t.db.lower() != "public"):
            return False, f"schema not allowed: {t.db}", None
        name = t.name.lower()
        if name in ctes and not t.db:
            continue
        if name not in allowed_tables:
            return False, f"table not allowed: {t.name}", None
    limit = tree.args.get("limit")
    note = "ok"
    if limit is None:
        if STRICT_LIMIT:
            return False, "missing LIMIT", None
        tree = tree.limit(MAX_ROWS)
        note = f"ok (LIMIT {MAX_ROWS} added)"
    else:
        value = limit.expression
        if not (isinstance(value, exp.Literal) and value.is_int and int(value.name) <= MAX_ROWS):
            tree = tree.limit(MAX_ROWS)
            note = f"ok (LIMIT set to {MAX_ROWS})"
    return True, note, tree.sql(dialect="postgres", comments=False)