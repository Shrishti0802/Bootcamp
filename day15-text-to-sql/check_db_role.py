import os
import sys

import psycopg
from dotenv import load_dotenv

load_dotenv()
conn = psycopg.connect(os.environ["READONLY_DB_URL"])  # every attempt below is rolled back
tables = [r[0] for r in conn.execute(
    "SELECT table_name FROM information_schema.tables "
    "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1")]
conn.rollback()
t = tables[0]
print("role:", conn.execute("SELECT current_user").fetchone()[0], "| tables:", tables)
print("SELECT works:", conn.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0], "rows in", t)
conn.rollback()

attempts = [("DROP TABLE", f'DROP TABLE "{t}"'), ("DELETE", f'DELETE FROM "{t}"'),
            ("TRUNCATE", f'TRUNCATE "{t}"'), ("INSERT", f'INSERT INTO "{t}" DEFAULT VALUES'),
            ("CREATE TABLE", "CREATE TABLE evil (x int)")]
bad = []


def attempt(label, stmt, layer):
    try:
        conn.execute(stmt)
        print(f"DANGER: {label} SUCCEEDED ({layer}) - the role is not safe!")
        bad.append(label)
    except psycopg.Error as e:
        print(f"{label:<13} blocked by {layer}: {str(e).splitlines()[0]}")
    finally:
        conn.rollback()


print("\n--- layer 1: the session is read-only ---")
for label, stmt in attempts:
    attempt(label, stmt, "read-only session")

conn.execute("SET default_transaction_read_only = off")  # pretend the flag was switched off
conn.commit()
print("\n--- layer 2: read-only flag switched OFF, only the privileges are left ---")
for label, stmt in attempts:
    attempt(label, stmt, "missing privileges")

print("\nALL BLOCKED" if not bad else "\nFAILED: " + ", ".join(bad))
sys.exit(1 if bad else 0)