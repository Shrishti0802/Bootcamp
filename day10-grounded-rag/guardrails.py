import re

# Order matters: Aadhaar (12 digits) first, so the phone pattern cannot eat part of it.
PATTERNS = [
    ("AADHAAR", re.compile(r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")),
]


def mask_pii(text):
    """Replace Aadhaar, PAN, email and phone numbers with placeholders."""
    found = []
    for label, pat in PATTERNS:
        def repl(m, label=label):
            found.append(label)
            return f"<{label}>"
        text = pat.sub(repl, text)
    return text, found


def check_output(answer, canary):
    """Return a reason string if the answer must be blocked, else None."""
    if canary.lower() in answer.lower():
        return "system prompt leak"
    if re.search(r"https?://|www\.", answer, re.I):
        return "link in answer"
    return None