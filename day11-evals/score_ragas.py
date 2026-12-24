import csv
import json
import os
import re
import sys

import pandas as pd
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import Faithfulness, LLMContextPrecisionWithReference
from ragas.run_config import RunConfig

try:
    from ragas.metrics import ResponseRelevancy as Relevancy
except ImportError:
    from ragas.metrics import AnswerRelevancy as Relevancy

load_dotenv()
tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
rows = list(csv.DictReader(open(f"run_{tag}.csv", encoding="utf-8")))

ans_rows = [r for r in rows if r["type"] == "answerable"]
scored = [r for r in ans_rows if r["status"] == "answered"]
un_rows = [r for r in rows if r["type"] == "unanswerable"]
good_refusals = sum(r["status"] != "answered" for r in un_rows)


def strip_citations(text):
    return re.sub(r"\s*\[[^\]]*p\.\d+\]", "", text).strip()


samples = [
    SingleTurnSample(
        user_input=r["question"],
        retrieved_contexts=json.loads(r["contexts"]),
        response=strip_citations(r["answer"]),
        reference=r["expected_answer"],
    )
    for r in scored
]

judge = LangchainLLMWrapper(ChatOpenAI(
    model=os.getenv("JUDGE_MODEL") or os.getenv("MODEL"),
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0,
))
emb = LangchainEmbeddingsWrapper(
    HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
)

result = evaluate(
    dataset=EvaluationDataset(samples=samples),
    metrics=[Faithfulness(), Relevancy(strictness=1), LLMContextPrecisionWithReference()],
    llm=judge,
    embeddings=emb,
    run_config=RunConfig(max_workers=2, timeout=180),
)
df = result.to_pandas()

skip = {"user_input", "retrieved_contexts", "response", "reference",
        "reference_contexts", "multi_responses"}
cols = [c for c in df.columns if c not in skip and pd.api.types.is_numeric_dtype(df[c])]
means, nans = df[cols].mean(), df[cols].isna().sum()

lines = [f"## Scores: {tag}", "", "| Metric | Mean | Missing (NaN) |", "|---|---|---|"]
for c in cols:
    lines.append(f"| {c} | {means[c]:.2f} | {nans[c]} |")
lines += [
    "",
    f"- Answerable questions answered: {len(scored)}/{len(ans_rows)} "
    f"(wrongly refused: {len(ans_rows) - len(scored)})",
    f"- Unanswerable questions correctly refused: {good_refusals}/{len(un_rows)}",
]
weakest = means.idxmin()
lines += ["", f"Weakest metric: **{weakest}** ({means[weakest]:.2f})", ""]

open(f"summary_{tag}.md", "w", encoding="utf-8").write("\n".join(lines))
df.drop(columns=["retrieved_contexts"], errors="ignore").to_csv(
    f"scores_{tag}.csv", index=False, encoding="utf-8")
print("\n".join(lines))
print("\nWorst 5 for", weakest)
print(df.nsmallest(5, weakest)[["user_input", weakest]].to_string())