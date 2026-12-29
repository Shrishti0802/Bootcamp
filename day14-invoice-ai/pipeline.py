import json
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv

from gst import validate_invoice
from schema import Invoice

load_dotenv()
THRESHOLD = float(os.getenv("CONF_THRESHOLD", "0.80"))
mode = sys.argv[1] if len(sys.argv) > 1 else "auto"
suffix = "" if mode == "auto" else f"_{mode}"


def grounding(inv, raw):
    """Share of key values that really appear in the source text."""
    norm = re.sub(r"[,\s]", "", raw.upper())
    found = []
    for s in (inv.invoice_number, inv.vendor_gstin, inv.buyer_gstin):
        if s:
            found.append(re.sub(r"\s", "", s.upper()) in norm)
    for x in (inv.taxable_value, inv.grand_total):
        if x is not None:
            found.append(f"{x:.2f}" in norm or (float(x).is_integer() and f"{int(x)}" in norm))
    return sum(found) / len(found) if found else 0.0


def confidence(inv, checks, raw, text_quality):
    validation = sum(c["ok"] for c in checks) / len(checks) if checks else 0.0
    return round(0.4 * validation + 0.3 * grounding(inv, raw)
                 + 0.2 * text_quality + 0.1 * inv.model_confidence, 3)


results = []
for f in sorted(Path("output", mode).glob("*.json")):
    d = json.load(open(f, encoding="utf-8"))
    if d["invoice"] is None:
        conf, reasons, extracted = 0.0, [f"extraction failed: {d['error']}"], None
    else:
        inv = Invoice.model_validate(d["invoice"])
        checks = validate_invoice(inv)
        failed = [c for c in checks if not c["ok"]]
        conf = confidence(inv, checks, d["raw_text"], d["text_quality"])
        reasons = [f"{c['name']}: {c['msg']}" for c in failed]
        if conf < THRESHOLD:
            reasons.append(f"low confidence {conf}")
        extracted = d["invoice"]
    decision = "approval_queue" if reasons else "auto_approved"
    results.append({"file": d["file"], "how": d["how"], "confidence": conf,
                    "decision": decision, "reasons": reasons, "invoice": extracted})
    print(f"{d['file']:<18} {d['how']:<11} conf {conf:.2f}  {decision}")
    for r in reasons:
        print("      -", r[:110])

queue = [{"file": r["file"], "confidence": r["confidence"], "reasons": r["reasons"],
          "extracted": r["invoice"], "status": "pending"}
         for r in results if r["decision"] == "approval_queue"]
json.dump(results, open(f"results{suffix}.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
json.dump(queue, open(f"approval_queue{suffix}.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print(f"\n{len(results) - len(queue)} auto-approved, {len(queue)} sent to the approval queue")