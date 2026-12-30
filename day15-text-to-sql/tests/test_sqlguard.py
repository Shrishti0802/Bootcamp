import pytest

from sqlguard import validate_sql

ALLOWED = {"payments", "vendors"}


def check(sql):
    return validate_sql(sql, ALLOWED)


def test_select_gets_a_limit():
    ok, why, safe = check("SELECT count(*) FROM payments")
    assert ok and "LIMIT 100" in safe


def test_small_limit_is_kept():
    ok, why, safe = check("SELECT * FROM payments LIMIT 5")
    assert ok and "LIMIT 5" in safe


def test_huge_limit_is_clamped():
    ok, why, safe = check("SELECT * FROM payments LIMIT 100000")
    assert ok and "LIMIT 100" in safe and "100000" not in safe


def test_cte_is_allowed():
    ok, why, safe = check("WITH t AS (SELECT vendor_id, sum(amount) AS s FROM payments GROUP BY vendor_id) "
                          "SELECT * FROM t ORDER BY s DESC")
    assert ok, why


def test_comment_trick_is_stripped():
    ok, why, safe = check("SELECT 1 FROM payments -- ; DROP TABLE payments")
    assert ok and "DROP" not in safe.upper()


@pytest.mark.parametrize("sql", [
    "DROP TABLE payments",
    "DELETE FROM payments",
    "UPDATE payments SET amount = 0",
    "TRUNCATE payments",
    "INSERT INTO payments DEFAULT VALUES",
    "CREATE TABLE evil (x int)",
    "ALTER TABLE payments ADD COLUMN x int",
    "SELECT 1 FROM payments; DROP TABLE payments",
    "SELECT * INTO copy_of_payments FROM payments",
    "WITH d AS (DELETE FROM payments RETURNING *) SELECT * FROM d",
    "SELECT * FROM payments FOR UPDATE",
])
def test_non_select_is_rejected(sql):
    ok, why, _ = check(sql)
    assert not ok


@pytest.mark.parametrize("sql", [
    "SELECT * FROM secrets",
    "SELECT * FROM pg_shadow",
    "SELECT * FROM information_schema.tables",
    "SELECT * FROM pg_catalog.pg_user",
])
def test_unknown_tables_are_rejected(sql):
    ok, why, _ = check(sql)
    assert not ok


@pytest.mark.parametrize("sql", ["SELECT pg_sleep(30)", "SELECT pg_read_file('/etc/passwd')"])
def test_dangerous_functions_are_rejected(sql):
    ok, why, _ = check(sql)
    assert not ok