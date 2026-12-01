import argparse
from pathlib import Path

from .chunk import chunk_fixed, chunk_heading
from .parse import parse_pdf
from .store import save

ap = argparse.ArgumentParser()
ap.add_argument("--strategy", choices=["fixed", "heading"], required=True)
ap.add_argument("--size", type=int, default=800)
ap.add_argument("--overlap", type=int, default=100)
ap.add_argument("--data", default="data")
args = ap.parse_args()

label = f"fixed-{args.size}-{args.overlap}" if args.strategy == "fixed" else "heading"
all_chunks = []
for pdf in sorted(Path(args.data).glob("*.pdf")):
    lines, tables = parse_pdf(pdf)
    if args.strategy == "fixed":
        chunks = chunk_fixed(lines, pdf.name, args.size, args.overlap)
    else:
        chunks = chunk_heading(lines, pdf.name)
    for t in tables:
        chunks.append({"source": pdf.name, "page": t["page"],
                       "section": "TABLE", "text": t["markdown"]})
    print(f"{pdf.name}: {len(chunks)} chunks ({len(tables)} tables)")
    all_chunks += chunks

save(all_chunks, label)
print(f"Stored {len(all_chunks)} chunks as '{label}'")