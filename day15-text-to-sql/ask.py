import sys

from sqlbot import STOP_ON, SqlBot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if len(sys.argv) < 2:
    raise SystemExit('Usage: python ask.py "your question"')
bot = SqlBot()
try:
    r = bot.answer(" ".join(sys.argv[1:]))
except Exception as exc:
    name = type(exc).__name__
    raise SystemExit(f"{name}: {str(exc)[:200]}" + ("\n(Quota or setup problem, not a SQL problem.)" if name in STOP_ON else ""))
print("Outcome:", r["outcome"], ("| stopped by: " + r["layer"]) if r["layer"] else "")
print("SQL:", r["safe_sql"] or r["sql"])
print("What it does:", r["explanation"])
print("Result:", r["detail"])
for row in r["rows"][:10]:
    print("  ", row)