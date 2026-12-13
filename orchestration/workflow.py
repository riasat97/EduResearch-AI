"""Design 1.a.1.c + Prototype 2.a: LangGraph state and timed review loop."""
from __future__ import annotations

from time import perf_counter
from typing import TypedDict

from agents.reflection_worker import run_reflection
from agents.research_worker import run_research

MAX_ATTEMPTS = 2  # Existing CLI behavior: initial answer + at most one revision


def should_retry(review: dict, *, attempts: int, max_attempts: int) -> bool:
    """Design 1.a.3 — decide whether another research/review cycle is justified.

    Fast mode: max_attempts=1, so the review is still performed but no
    automatic revision occurs. Thorough mode: max_attempts=2 and the
    reviewer can request one additional cycle, as in the original design.
    """
    if max_attempts not in (1, 2):
        raise ValueError("max_attempts must be 1 (fast) or 2 (thorough)")
    return not bool(review.get("passed", False)) and attempts < max_attempts


class ResearchState(TypedDict, total=False):
    question: str
    answer: str
    feedback: str
    review: dict
    evidence: list[dict]
    tool_called: bool
    first_review: dict
    attempts: int
    research_seconds: float
    reflection_seconds: float
    retrieval_seconds: float
    tool_calls: int
    max_attempts: int


def build_workflow():
    """Week 9 Lab 3: graph state, nodes, review routing and duration tracking."""
    from langgraph.graph import END, START, StateGraph
    from knowledge.vector_store import Evidence

    def research_node(state: ResearchState) -> dict:
        started = perf_counter()
        try:
            answer, trace = run_research(state["question"], feedback=state.get("feedback", ""))
        finally:
            elapsed = perf_counter() - started
            print(f"[Performance] Research Worker: {elapsed:.1f}s", flush=True)
        return {
            "answer": answer,
            "evidence": [vars(e) for e in trace.evidence],
            "tool_called": trace.calls > 0 and bool(trace.evidence),
            "attempts": state.get("attempts", 0) + 1,
            "research_seconds": state.get("research_seconds", 0.0) + elapsed,
            "retrieval_seconds": state.get("retrieval_seconds", 0.0) + trace.retrieval_seconds,
            "tool_calls": state.get("tool_calls", 0) + trace.calls,
        }

    def reflection_node(state: ResearchState) -> dict:
        evidence = [Evidence(**item) for item in state.get("evidence", [])]
        started = perf_counter()
        try:
            review = run_reflection(
                state["question"], state.get("answer", ""), evidence,
                tool_called=state.get("tool_called", False),
            )
        finally:
            elapsed = perf_counter() - started
            print(f"[Performance] Reflection Worker: {elapsed:.1f}s", flush=True)
        return {
            "review": review,
            "first_review": state.get("first_review", review),
            "feedback": review["feedback"],
            "reflection_seconds": state.get("reflection_seconds", 0.0) + elapsed,
        }

    def after_review(state: ResearchState) -> str:
        limit = state.get("max_attempts", MAX_ATTEMPTS)
        if should_retry(state.get("review", {}), attempts=state.get("attempts", 0), max_attempts=limit):
            print("[Performance] Reflection requested one additional research/review cycle.", flush=True)
            return "research"
        if not state.get("review", {}).get("passed", False) and limit == 1:
            print("[Performance] Fast mode: review completed; no automatic revision requested.", flush=True)
        return "finish"

    graph = StateGraph(ResearchState)
    graph.add_node("research", research_node)
    graph.add_node("reflect", reflection_node)
    graph.add_edge(START, "research")
    graph.add_edge("research", "reflect")
    graph.add_conditional_edges("reflect", after_review, {"research": "research", "finish": END})
    return graph.compile()
