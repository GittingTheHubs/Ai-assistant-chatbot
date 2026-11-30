"""
eval/recall_at_k.py
-------------------
<<<<<<< HEAD
Recall@5 of the production retriever (vector_v2.retriever) on Thai
descriptive queries. A query counts as found when any of the top 5
titles matches its `expected` regex (one relevant group per query,
so this is hit@5).
=======
Retrieval quality of the production retriever (vector_v2.retriever) on
Thai descriptive queries. A title is relevant when it matches the
query's `expected` regex.

    hit@5        at least one relevant title in the top 5
    top-1        the first title is relevant
    precision@5  share of the top 5 that is relevant

hit@5 alone looks too good: it hid that MMR returned mostly unrelated
products. This is not true Recall@5 (that needs every relevant product
labelled), and the labels were written by the team, not by MON.
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23

Run from the repo root (needs Ollama running):
    python eval/recall_at_k.py                                # bge-m3 (default)
    EMBED_MODEL=mxbai-embed-large python eval/recall_at_k.py  # old baseline

<<<<<<< HEAD
Results 2026-11-23 (27 queries): mxbai-embed-large 26%, bge-m3 96%.
=======
Results                          hit@5   top-1   precision@5
  all 720 products, 27 queries:
    mxbai-embed-large + MMR       7/27    3/27    5%
    bge-m3 + MMR                 26/27   22/27   32%
    bge-m3 + similarity          26/27   22/27   62%
  products on the store only, 24 queries (no_match_queries.csv has the
  3 that nothing on the store answers):
    bge-m3 + similarity (now)    21/24   19/24   50%
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
"""

import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, ROOT)

from vector_v2 import EMBED_MODEL, retriever  # noqa: E402

K = 5

with open("eval/thai_queries.csv", encoding="utf-8") as f:
    cases = list(csv.DictReader(f))

<<<<<<< HEAD
hits = 0
for case in cases:
    titles = [d.metadata["title"] for d in retriever.invoke(case["query"])[:K]]
    found = any(re.search(case["expected"], t, re.I) for t in titles)
    hits += found
    if not found:
        print(f"MISS  {case['query']}\n      got: {' | '.join(titles)}")

print(f"\n{EMBED_MODEL}: Recall@{K} = {hits}/{len(cases)} = {hits / len(cases):.0%}")
=======
hits = top1 = relevant = 0
for case in cases:
    titles = [d.metadata["title"] for d in retriever.invoke(case["query"])[:K]]
    matches = [bool(re.search(case["expected"], t, re.I)) for t in titles]
    hits += any(matches)
    top1 += matches[0]
    relevant += sum(matches)
    if not any(matches):
        print(f"MISS  {case['query']}\n      got: {' | '.join(titles)}")

n = len(cases)
print(
    f"\n{EMBED_MODEL}: hit@{K} {hits}/{n}, top-1 {top1}/{n}, "
    f"precision@{K} {relevant / (K * n):.0%}"
)
>>>>>>> db77003d3f4486c5f71403203b5d6e08f44d3e23
