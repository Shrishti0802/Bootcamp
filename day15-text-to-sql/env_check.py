import sys

print("python:", sys.executable)
for m in ("psycopg", "sqlglot", "openai", "dotenv"):
    try:
        __import__(m)
        print("ok     ", m)
    except ImportError:
        print("MISSING", m)