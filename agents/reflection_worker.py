"""Design 1.a.3 — Reflection Worker reviews relevance, coverage and source support."""
from __future__ import annotations

from config import crewai_model_name, require_api_key
from evaluation.metrics import checked_review, extract_review_json
from knowledge.vector_store import Evidence


def run_reflection(question: str, answer: str, evidence: list[Evidence], *, tool_called: bool) -> dict:
    """Prototype 2.d — CrewAI reflection agent scores an answer and requests revision."""
    require_api_key()
    from crewai import Agent, Crew, LLM, Process, Task

    context = "\n\n".join(f"[{e.reference}] {e.text[:1500]}" for e in evidence)
    reviewer = Agent(
        role="Curriculum Reflection Worker",
        goal="Assess accuracy to sources, relevance and completeness before publishing",
        backstory="You are a strict reviewer, not a source of additional facts.",
        llm=LLM(model=crewai_model_name()),
        allow_delegation=False,
        verbose=False,
    )
    task = Task(
        description=(
            "Evaluate the question and candidate answer using ONLY the retrieved context. "
            "For each criterion give an integer from 0 to 2: source_support, relevance, completeness. "
            "Do not assume unstated facts. Respond with one JSON object, no Markdown: "
            '{{"source_support": 0, "relevance": 0, "completeness": 0, "feedback": "one sentence"}}.\n'
            "Question: {question}\nAnswer: {answer}\nEvidence: {context}"
        ),
        expected_output="Only valid JSON with three integer scores and feedback.",
        agent=reviewer,
    )
    result = Crew(agents=[reviewer], tasks=[task], process=Process.sequential, verbose=False).kickoff(
        inputs={"question": question, "answer": answer, "context": context}
    )
    try:
        raw = extract_review_json(str(getattr(result, "raw", result)))
        return checked_review(
            raw, answer=answer, evidence_ids={e.reference for e in evidence}, tool_called=tool_called
        )
    except (ValueError, TypeError) as exc:
        return {
            "source_support": 0, "relevance": 0, "completeness": 0,
            "total": 0, "passed": False, "citations_valid": False,
            "tool_called": tool_called,
            "feedback": f"Reviewer output could not be validated: {type(exc).__name__}",
        }
