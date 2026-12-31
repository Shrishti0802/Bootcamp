import re
import unicodedata
from statistics import median as _median

VOICES = {"en": "en-IN-NeerjaNeural", "ta": "ta-IN-PallaviNeural"}
FALLBACK_VOICES = {"en": "en-US-AriaNeural", "ta": "ta-IN-ValluvarNeural"}
PII = [("AADHAAR", re.compile(r"(?<!\d)[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")),
       ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
       ("PHONE", re.compile(r"(?<!\d)(?:\+91[\s-]?|0)?[6-9]\d{4}[\s-]?\d{5}(?!\d)"))]


def mask_pii(text):
    found = []
    for label, pat in PII:
        text, n = pat.subn(f"<{label}>", text)
        if n:
            found.append(label)
    return text, found


def pick_voice(lang):
    return VOICES.get(lang, VOICES["en"])


def norm(text):
    """Lowercase, drop punctuation, but KEEP letters, digits and combining marks (Tamil vowel signs)."""
    text = unicodedata.normalize("NFC", text.lower())
    kept = "".join(c for c in text if c.isspace() or unicodedata.category(c)[0] in "LNM")
    return " ".join(kept.split())


def _edit(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def wer(ref, hyp):
    """Word error rate. None when there is no reference text."""
    r, h = norm(ref).split(), norm(hyp).split()
    return None if not r else round(_edit(r, h) / len(r), 3)


def cer(ref, hyp):
    """Character error rate (fairer for Tamil, where one long word carries a lot of grammar)."""
    r, h = norm(ref).replace(" ", ""), norm(hyp).replace(" ", "")
    return None if not r else round(_edit(r, h) / len(r), 3)


def median(values):
    vals = [v for v in values if v is not None]
    return _median(vals) if vals else None