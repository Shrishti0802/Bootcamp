import json
import os
import re
import threading
from datetime import datetime, timezone
from pathlib import Path

URGENCIES = ("low", "medium", "high", "critical")
_lock = threading.Lock()
PHONE = re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


def _path():
    default = Path(__file__).resolve().parent.parent / "tickets.json"
    return Path(os.getenv("TICKETS_FILE") or default)


def _load():
    p = _path()
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def mask_pii(text):
    return EMAIL.sub("<EMAIL>", PHONE.sub("<PHONE>", text))


def create_ticket(equipment, issue, urgency, hospital=""):
    equipment, issue, hospital = equipment.strip(), issue.strip(), (hospital or "").strip()
    if not 2 <= len(equipment) <= 80:
        raise ValueError("equipment must be 2 to 80 characters")
    if not 10 <= len(issue) <= 1000:
        raise ValueError("issue must be 10 to 1000 characters: describe what is wrong")
    if urgency not in URGENCIES:
        raise ValueError(f"urgency must be one of: {', '.join(URGENCIES)}")
    if len(hospital) > 80:
        raise ValueError("hospital must be at most 80 characters")
    issue, hospital = mask_pii(issue), mask_pii(hospital)  # no phone numbers or emails are stored
    key = (equipment.lower(), hospital.lower(), issue.lower())
    with _lock:
        data = _load()
        for t in data:  # agents retry: the same open ticket is returned, not created twice
            if t["status"] == "open" and (t["equipment"].lower(), t["hospital"].lower(), t["issue"].lower()) == key:
                return {**t, "duplicate": True}
        record = {"ticket_id": f"TCK-{1001 + len(data)}", "equipment": equipment, "hospital": hospital,
                  "issue": issue, "urgency": urgency, "status": "open",
                  "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        data.append(record)
        tmp = _path().with_suffix(".tmp")  # write to a temp file, then swap, so a crash cannot corrupt the data
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(_path())
    return {**record, "duplicate": False}