"""COMP 248 Team 7 — numbered prototype tasks (CLI and index entry point)."""
from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="EduResearch AI: Team 7 prototype")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--index", action="store_true", help="Build official curriculum vector index")
    group.add_argument("--ask", type=str, help="Ask a curriculum research question")
    args = parser.parse_args()

    if args.index:
        # ====================================================================
        # PROTOTYPE 2.b — CREATE THE SHARED CHROMADB RAG KNOWLEDGE BASE
        # ====================================================================
        from knowledge.vector_store import rebuild_index
        rebuild_index()
        return

    # ========================================================================
    # PROTOTYPE 2.a / 2.d — RESEARCH TOOL + REFLECTIVE AGENT (LANGGRAPH)
    # ========================================================================
    from orchestration.workflow import build_workflow
    state = build_workflow().invoke({"question": args.ask, "attempts": 0, "feedback": ""})
    print("\n[Prototype 2.d] Answer:\n", state.get("answer", ""))
    print("\n[Design 1.a.3] Reflection metrics:", state.get("review", {}))
    print("[Prototype 2.d] Research tool called:", state.get("tool_called", False))
    print("[Prototype 2.d] Attempts:", state.get("attempts", 0))
    for item in state.get("evidence", []):
        print(f"[{item['reference']}] {item['source_url']} | chunk {item['chunk_index']}")


if __name__ == "__main__":
    main()
