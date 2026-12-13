"""Design 1.a.2.a — measure the naive RAG retriever (Member 2: RAG + Knowledge Base).

Runs a small labelled question set against the ChromaDB collection and reports
standard retrieval measures: Precision@k, Recall@k, Hit@k and MRR, plus latency.
No Groq key is needed: only retrieval is tested, not the LLM.

Most questions use literal expectation codes as a proxy for relevance. This can
count cross-references and miss continuations. Q04 and Q14 use reviewed text
anchors instead. Recheck those anchors if the PDF or chunking changes.

Usage (from the project folder, after `python main.py --index`):
    python -m evaluation.rag_eval
    python -m evaluation.rag_eval --k 5
"""
from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from time import perf_counter

RESULTS_PATH = Path(__file__).resolve().parent / "results" / "rag_eval_results.csv"


@dataclass(frozen=True)
class GoldQuestion:
    qid: str
    category: str  # "in-scope", "ambiguous" or "out-of-scope"
    question: str
    codes: tuple[str, ...]  # expectation codes that make a chunk relevant


GOLD_SET: tuple[GoldQuestion, ...] = (
    GoldQuestion("Q01", "in-scope", "What are the Grade 6 expectations for fractions, decimals and percents?", ("B1.4", "B1.5", "B1.6")),
    GoldQuestion("Q02", "in-scope", "How should Grade 6 students compare and order rational numbers?", ("B1.3",)),
    GoldQuestion("Q03", "in-scope", "What does Grade 6 say about multiplying and dividing decimal numbers?", ("B2.7", "B2.8", "B2.11")),
    GoldQuestion("Q04", "in-scope", "What mental math strategies are expected in Grade 6?", ("B2.3",)),
    GoldQuestion("Q05", "in-scope", "Summarize Grade 6 algebra expectations for variables and expressions.", ("C2.1", "C2.2")),
    GoldQuestion("Q06", "in-scope", "What coding skills do Grade 6 students learn?", ("C3.1", "C3.2")),
    GoldQuestion("Q07", "in-scope", "How do Grade 6 students solve equations and inequalities?", ("C2.3", "C2.4")),
    GoldQuestion("Q08", "in-scope", "What are the Grade 6 probability expectations?", ("D2.1", "D2.2")),
    GoldQuestion("Q09", "in-scope", "How should Grade 6 students create data displays and graphs?", ("D1.3", "D1.4")),
    GoldQuestion("Q10", "in-scope", "What do Grade 6 students learn about angles?", ("E2.2", "E2.3")),
    GoldQuestion("Q11", "in-scope", "What are the expectations for area and surface area in Grade 6?", ("E2.4", "E2.5", "E2.6")),
    GoldQuestion("Q12", "in-scope", "What financial literacy topics are taught in Grade 6?", ("F1.1", "F1.2", "F1.3", "F1.4", "F1.5")),
    GoldQuestion("Q13", "ambiguous", "What do students learn about patterns?", ("C1.1", "C1.2", "C1.3", "C1.4")),
    GoldQuestion("Q14", "ambiguous", "How is location described on a grid?", ("E1.3", "E1.4")),
    GoldQuestion("Q15", "out-of-scope", "What is the capital of Japan?", ()),
    GoldQuestion("Q16", "out-of-scope", "What are the Grade 12 physics expectations?", ()),
)


# --------------------------------------------------------------------------
# Pure metric functions (unit-tested offline in tests/test_rag_eval.py)
# --------------------------------------------------------------------------
def chunk_codes(text: str) -> set[str]:
    """Return expectation codes such as 'B1.4' found in a chunk (B1.4 is not B1.40)."""
    return {m.upper() for m in re.findall(r"\b([A-F]\d\.\d{1,2})(?!\d)", text)}


def is_relevant(text: str, codes: tuple[str, ...]) -> bool:
    return bool(chunk_codes(text) & {c.upper() for c in codes})


# 1.a.2.a — Reviewed Grade 6 passages (PDF pages 338–339 and 372–374).
# Match content rather than positional chunk IDs. Exclude incidental code mentions.
REVIEWED_PASSAGES = {
    "Q04": ("use mental math strategies to calculate percents",
            "decomposing 3% as 3", "percents can be composed"),
    "Q14": ("plot and read coordinates in all four quadrants",
            "pairs of numbers (coordinates) describe the precise location",
            "four units to the left of the origin and two units up"),
}


def relevant_passage(question: GoldQuestion, text: str) -> bool:
    anchors = REVIEWED_PASSAGES.get(question.qid)
    if anchors:
        normalized = " ".join(text.casefold().split())
        return any(anchor in normalized for anchor in anchors)
    return is_relevant(text, question.codes)


def precision_at_k(flags: list[bool], k: int) -> float:
    return sum(flags[:k]) / k if k else 0.0


def recall_at_k(flags: list[bool], k: int, total_relevant: int) -> float:
    return sum(flags[:k]) / total_relevant if total_relevant else 0.0


def hit_at_k(flags: list[bool], k: int) -> float:
    return 1.0 if any(flags[:k]) else 0.0


def reciprocal_rank(flags: list[bool]) -> float:
    for rank, flag in enumerate(flags, start=1):
        if flag:
            return 1.0 / rank
    return 0.0


# --------------------------------------------------------------------------
# Live evaluation against the local ChromaDB collection
# --------------------------------------------------------------------------
def run(k: int = 3) -> list[dict]:
    from knowledge.vector_store import open_collection, retrieve

    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer.")
    _, store = open_collection()
    if not store.count():
        raise RuntimeError("Empty knowledge base. Run: python main.py --index")
    all_docs = store.get(include=["documents"])["documents"]
    if k > len(all_docs):
        raise ValueError(f"k cannot exceed the collection size ({len(all_docs)}).")
    print(f"[Design 1.a.2.a] Chunks in collection: {len(all_docs)} | k = {k}\n")

    rows: list[dict] = []
    for q in GOLD_SET:
        started = perf_counter()
        evidence = retrieve(q.question, k=k)
        seconds = perf_counter() - started
        flags = [relevant_passage(q, e.text) for e in evidence]
        total_rel = sum(relevant_passage(q, doc or "") for doc in all_docs)
        row = {
            "qid": q.qid,
            "category": q.category,
            "question": q.question,
            "codes": " ".join(q.codes),
            "label_method": "manual" if q.qid in REVIEWED_PASSAGES else ("code" if q.codes else "unscored"),
            "relevant_in_kb": total_rel,
            "retrieved_chunks": " ".join(str(e.chunk_index) for e in evidence),
            "relevant_flags": " ".join("1" if f else "0" for f in flags),
            "top1_distance": round(evidence[0].distance, 4) if evidence and evidence[0].distance is not None else "",
            "latency_s": round(seconds, 3),
        }
        if q.codes:
            row.update({
                f"precision@{k}": precision_at_k(flags, k),
                f"recall@{k}": recall_at_k(flags, k, total_rel),
                f"hit@{k}": hit_at_k(flags, k),
                "rr": reciprocal_rank(flags),
            })
        rows.append(row)
        print(f"{q.qid} [{q.category:12}] flags={row['relevant_flags']:7} "
              f"top1_dist={row['top1_distance']}  {q.question}")

    scored = [r for r in rows if r["codes"]]
    print("\n=== Retrieval summary (questions with labelled answers) ===")
    print(f"Questions:        {len(scored)}")
    print(f"Mean Precision@{k}: {mean(r[f'precision@{k}'] for r in scored):.3f}")
    print(f"Mean Recall@{k}:    {mean(r[f'recall@{k}'] for r in scored):.3f}")
    print(f"Hit rate@{k}:       {mean(r[f'hit@{k}'] for r in scored):.3f}")
    print(f"MRR:              {mean(r['rr'] for r in scored):.3f}")
    print(f"Mean latency:     {mean(r['latency_s'] for r in rows):.3f}s (retrieve only, after collection and model initialization)")

    in_d = [r["top1_distance"] for r in rows if r["category"] == "in-scope" and r["top1_distance"] != ""]
    out_d = [r["top1_distance"] for r in rows if r["category"] == "out-of-scope" and r["top1_distance"] != ""]
    if in_d and out_d:
        print(f"\nTop-1 distance  in-scope mean: {mean(in_d):.3f} | out-of-scope mean: {mean(out_d):.3f}")
        print("Distances are descriptive only. No rejection threshold was applied.")

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(key for r in rows for key in r))
    with RESULTS_PATH.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved per-question results: {RESULTS_PATH}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate the ChromaDB retriever")
    parser.add_argument("--k", type=int, default=3, help="Number of chunks retrieved (default 3)")
    try:
        run(k=parser.parse_args().k)
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
