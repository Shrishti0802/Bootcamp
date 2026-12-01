from collections import Counter

import pymupdf


def parse_pdf(path):
    """Return text lines (with page and font info) and tables (as markdown)."""
    doc = pymupdf.open(path)
    lines, tables = [], []
    for pno, page in enumerate(doc, start=1):
        for block in page.get_text("dict")["blocks"]:
            if block["type"] != 0:  # 0 = text block
                continue
            for line in block["lines"]:
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue
                lines.append({
                    "page": pno,
                    "text": " ".join(s["text"].strip() for s in spans),
                    "size": round(max(s["size"] for s in spans), 1),
                    "bold": all(s["flags"] & 16 for s in spans),
                })
        try:
            for t in page.find_tables().tables:
                tables.append({"page": pno, "markdown": t.to_markdown()})
        except Exception:
            pass  # table detection can fail on odd pages; keep going
    return lines, tables


def body_size(lines):
    """Most common font size (by amount of text) = normal body text."""
    counts = Counter()
    for l in lines:
        counts[l["size"]] += len(l["text"])
    return counts.most_common(1)[0][0]


def is_heading(line, body):
    big = line["size"] >= body + 1
    bold = line["bold"] and line["size"] >= body
    return len(line["text"]) < 100 and (big or bold) and not line["text"].endswith(".")