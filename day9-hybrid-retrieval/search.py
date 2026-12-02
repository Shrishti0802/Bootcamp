import argparse

import retrieval as r

ap = argparse.ArgumentParser()
ap.add_argument("query")
ap.add_argument("--mode", choices=["dense", "bm25", "hybrid", "rerank"], default="rerank")
args = ap.parse_args()

if args.mode == "dense":
    ids = r.dense_search(args.query, 3)
elif args.mode == "bm25":
    ids = r.bm25_search(args.query, 3)
elif args.mode == "hybrid":
    ids = r.hybrid_search(args.query, 3)
else:
    ids = r.rerank(args.query, r.hybrid_search(args.query, 20), 5)[:3]

for i in ids:
    print(f"[{r.SOURCE[i][:25]} p.{r.PAGE[i]}] {r.TEXT[i][:150]!r}")