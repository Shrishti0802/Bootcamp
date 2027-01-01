"""Optional end-to-end eval with a real model. CI runs it only on demand, with secrets."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

import manuals  # noqa: E402

manuals.MANUALS_DIR = ROOT / "sample_manuals"
import main  # noqa: E402

rows = list(csv.DictReader(open(ROOT / "eval" / "golden.csv", encoding="utf-8-sig")))[:5]
passed = 0
for r in rows:
    events = [json.loads(line) for line in main.stream_answer(r["question"], "eval") if line.strip()]
    text = "".join(e["text"] for e in events if e["type"] == "token").lower()
    status = events[-1].get("status")
    ok = status == "answered" and r["expected_phrase"].lower() in text
    passed += ok
    print("PASS" if ok else "FAIL", status, "|", r["question"])
print(f"{passed}/{len(rows)} answered correctly by the model")
sys.exit(0 if passed >= 4 else 1)