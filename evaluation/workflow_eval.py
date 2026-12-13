"""1.a.3 / 2.d — Live, sequential evaluation of the existing two-agent workflow."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from statistics import mean
from time import perf_counter, sleep

from evaluation.rag_eval import GOLD_SET, RESULTS_PATH, GoldQuestion
from orchestration.workflow import build_workflow


def evaluate_question(graph, question: GoldQuestion, mode: str) -> dict:
    """Measure a full invocation, including any revision, against the final evidence."""
    started = perf_counter()
    state = graph.invoke({
        "question": question.question, "attempts": 0, "feedback": "",
        "max_attempts": 1 if mode == "fast" else 2,
    })
    elapsed = perf_counter() - started
    review = state["review"]
    first = state["first_review"]
    revised = state["attempts"] > 1
    abstained = review.get("abstained", False)
    return {
        "answer": state["answer"],
        "sources": " ".join(f"{e['reference']}={e['chunk_index']}" for e in state["evidence"]),
        "tool_calls": state["tool_calls"], "final_tool_success": state["tool_called"],
        "citations_valid": "" if abstained else review["citations_valid"],
        "abstained": abstained,
        "out_of_scope_abstained": abstained if question.category == "out-of-scope" else "",
        "initial_score": first["total"], "initial_passed": first["passed"],
        "attempts": state["attempts"], "revision_success": review["passed"] if revised else "",
        "source_support": review["source_support"], "relevance": review["relevance"],
        "completeness": review["completeness"], "final_score": review["total"],
        "passed": review["passed"], "feedback": review["feedback"],
        "research_s": round(state["research_seconds"], 3),
        "reflection_s": round(state["reflection_seconds"], 3),
        "retrieval_s": round(state["retrieval_seconds"], 3),
        "total_s": round(elapsed, 3),
    }


def run(questions, modes, pause=0):
    from knowledge.vector_store import open_collection

    _, collection = open_collection()
    if not collection.count():
        raise RuntimeError("Empty index. Run python main.py --index first.")
    graph = build_workflow()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = RESULTS_PATH.with_name(f"workflow_{stamp}.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"[2.d] Workflow results: {path}", flush=True)
    rows = []
    fields = (
        "qid category question mode error answer sources tool_calls final_tool_success "
        "citations_valid abstained out_of_scope_abstained initial_score initial_passed attempts "
        "revision_success source_support relevance completeness final_score passed feedback "
        "research_s reflection_s retrieval_s total_s human_correct"
    ).split()
    with path.open("x", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for index, q in enumerate(questions):
            # Alternate which mode runs first for each paired question.
            for mode in (modes if index % 2 == 0 else modes[::-1]):
                if rows and pause:
                    sleep(pause)
                print(f"[2.d] {q.qid} {mode}", flush=True)
                row = {"qid": q.qid, "category": q.category, "question": q.question, "mode": mode}
                try:
                    row.update(evaluate_question(graph, q, mode))
                except Exception as exc:
                    # Preserve completed trials without exporting provider details or secrets.
                    row["error"] = type(exc).__name__
                    print(f"[2.d] Failed {q.qid} {mode}: {row['error']}", flush=True)
                writer.writerow(row)
                fh.flush()
                rows.append(row)
                if "error" in row:
                    continue
                print(f"[1.a.3] Score {row['final_score']}/6 | passed={row['passed']} | {row['total_s']}s")
    for mode in modes:
        trials = [r for r in rows if r["mode"] == mode]
        group = [r for r in trials if "error" not in r]
        print(f"[2.d] {mode} completed {len(group)}/{len(trials)}")
        if not group:
            continue
        print(f"[1.a.3] {mode} | n={len(group)} | mean score={mean(r['final_score'] for r in group):.2f}/6")
        for key in ("citations_valid", "final_tool_success", "passed", "out_of_scope_abstained", "revision_success"):
            values = [r[key] for r in group if r[key] != ""]
            print(f"  {key}: {sum(values)}/{len(values)}" if values else f"  {key}: N/A")
        for key in ("research_s", "reflection_s", "total_s"):
            print(f"  Mean {key}: {mean(r[key] for r in group):.3f}")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("fast", "thorough", "both"), default="both")
    parser.add_argument("--ids", nargs="+", choices=[q.qid for q in GOLD_SET],
                        default=["Q01", "Q04", "Q14", "Q15", "Q16"])
    parser.add_argument("--pause", type=int, default=0, help="Seconds between requests, outside timing")
    args = parser.parse_args()
    if args.pause < 0:
        parser.error("--pause must be non-negative")
    results = run([q for q in GOLD_SET if q.qid in args.ids],
                  ["fast", "thorough"] if args.mode == "both" else [args.mode], args.pause)
    if any("error" in row for row in results):
        raise SystemExit(1)
