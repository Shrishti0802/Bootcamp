from .parse import body_size, is_heading


def chunk_fixed(lines, source, size=800, overlap=100):
    """Strategy A: cut the text every `size` characters, overlapping by `overlap`."""
    text, marks = "", []
    for l in lines:
        marks.append((len(text), l["page"]))
        text += l["text"] + "\n"
    chunks = []
    for start in range(0, len(text), size - overlap):
        piece = text[start:start + size].strip()
        if piece:
            page = max(p for off, p in marks if off <= start)
            chunks.append({"source": source, "page": page, "section": None, "text": piece})
    return chunks


def chunk_heading(lines, source, max_chars=1200):
    """Strategy B: start a new chunk at every heading."""
    body = body_size(lines)
    chunks, buf = [], []
    state = {"section": "Intro", "page": 1}

    def flush():
        text = "\n".join(buf).strip()
        for i in range(0, len(text), max_chars):  # split sections that are too long
            piece = text[i:i + max_chars].strip()
            if piece:
                chunks.append({"source": source, "page": state["page"],
                               "section": state["section"], "text": piece})
        buf.clear()

    for l in lines:
        if is_heading(l, body):
            flush()
            state["section"], state["page"] = l["text"], l["page"]
        else:
            if not buf:
                state["page"] = l["page"]
            buf.append(l["text"])
    flush()
    return chunks