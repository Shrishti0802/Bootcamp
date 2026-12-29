import csv
import json
import re
import sys
from pathlib import Path

mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
suffix = "" if mode == "auto" else f"_{mode}"
truth = json.load(open("ground_truth.json", encoding="utf-8"))
FIELDS = ["invoice_number", "invoice_date", "vendor_name", "vendor_gstin", "buyer_name",
          "buyer_gstin", "taxable_value", "gst_rate", "cgst", "sgst", "igst",
          "grand_total", "line_item_count"]
MONEY = {"taxable_value", "cgst", "sgst", "igst", "grand_total"}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower()) if s not in (None, "") else ""


def same(field, exp, got):
    if field in MONEY or field == "gst_rate":
        return got is not None and abs(float(got) - float(exp)) <= (0.5 if field in MONEY else 0.01)
    if field == "line_item_count":
        return got == exp
    return norm(exp) == norm(got)


detail = []
for name, exp in truth.items():
    p = Path("output", mode, Path(name).stem + ".json")
    rec = json.load(open(p, encoding="utf-8")) if p.exists() else {}
    inv = rec.get("invoice") or {}
    got_all = dict(inv)
    got_all["line_item_count"] = len(inv.get("line_items", [])) if inv else None
    for f in FIELDS:
        got = got_all.get(f)
        detail.append({"file": name, "field": f, "expected": exp[f], "got": got,
                       "correct": int(same(f, exp[f], got))})

with open(f"accuracy_detail{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=detail[0].keys())
    w.writeheader()
    w.writerows(detail)

rows, ok_all = [], 0
for f in FIELDS:
    sel = [d for d in detail if d["field"] == f]
    ok = sum(d["correct"] for d in sel)
    ok_all += ok
    rows.append({"field": f, "correct": ok, "total": len(sel), "accuracy_pct": round(100 * ok / len(sel))})
rows.append({"field": "OVERALL", "correct": ok_all, "total": len(detail),
             "accuracy_pct": round(100 * ok_all / len(detail))})
with open(f"accuracy{suffix}.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['field']:<16} {r['correct']:>3}/{r['total']:<3} {r['accuracy_pct']}%")

res_path = Path(f"results{suffix}.json")
if res_path.exists():
    res = {r["file"]: r for r in json.load(open(res_path, encoding="utf-8"))}
    hard = {"gstin_checksum", "tax_type", "tax_amount", "grand_total"}
    faulty = [n for n, t in truth.items() if t["planted_fault"] in hard]
    clean = [n for n, t in truth.items() if t["planted_fault"] is None]
    queued = lambda n: res.get(n, {}).get("decision") == "approval_queue"
    print(f"\nRouting ({mode}): planted faults caught {sum(map(queued, faulty))}/{len(faulty)}, "
          f"clean invoices sent to approval {sum(map(queued, clean))}/{len(clean)}")
    for n, t in truth.items():
        if t["planted_fault"] == "scan":
            print(f"  scan ({n}): {res.get(n, {}).get('decision')}")