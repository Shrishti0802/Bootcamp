from pathlib import Path

import pymupdf

for p in sorted(Path("data").glob("*.pdf")):
    doc = pymupdf.open(p)
    chars = sum(len(page.get_text()) for page in doc)
    tables = sum(len(page.find_tables().tables) for page in doc)
    print(f"{p.name}: {len(doc)} pages, {chars} characters, {tables} tables")