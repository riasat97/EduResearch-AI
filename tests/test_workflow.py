"""2.d — Exercise the real graph offline with controlled tool and reviewer results."""
from unittest.mock import Mock

from agents.research_worker import ToolTrace
from evaluation.metrics import checked_review
from evaluation.rag_eval import GOLD_SET
from evaluation.workflow_eval import evaluate_question
from knowledge.vector_store import Evidence
from orchestration import workflow


def passage(index):
    return Evidence("S1", f"Text {index}", "curriculum", index, 0.25)


def test_multiple_searches_keep_first_ids_and_remove_duplicates():
    trace = ToolTrace()
    first = trace.register([passage(10), passage(20), passage(10)])
    second = trace.register([passage(20), passage(30), passage(40)])
    assert [e.reference for e in first] == ["S1", "S2"]
    assert [e.reference for e in second] == ["S2", "S3", "S4"]
    assert [(e.reference, e.chunk_index) for e in trace.evidence] == [
        ("S1", 10), ("S2", 20), ("S3", 30), ("S4", 40),
    ]
    assert ToolTrace().register([passage(99)])[0].reference == "S1"


def test_revision_uses_only_current_evidence_and_counts_both_attempts(monkeypatch):
    first = ToolTrace(calls=1)
    first.register([passage(1)])
    revised = ToolTrace(calls=2)
    revised.register([passage(2), passage(3)])
    revised.register([passage(3), passage(4)])
    research = Mock(side_effect=[("Bad [S9]", first), ("Fixed [S1] [S3]", revised)])
    monkeypatch.setattr(workflow, "run_research", research)
    seen = []

    def reflect(question, answer, evidence, *, tool_called):
        seen.append([e.chunk_index for e in evidence])
        return checked_review(dict(source_support=2, relevance=2, completeness=2),
                              answer=answer, evidence_ids={e.reference for e in evidence},
                              tool_called=tool_called)

    monkeypatch.setattr(workflow, "run_reflection", reflect)
    row = evaluate_question(workflow.build_workflow(), GOLD_SET[0], "thorough")
    assert seen == [[1], [2, 3, 4]]
    assert research.call_args.kwargs["feedback"]
    assert not row["initial_passed"] and row["revision_success"]
    assert row["tool_calls"] == 3 and row["sources"] == "S1=2 S2=3 S3=4"
    assert row["attempts"] == 2 and row["citations_valid"]


def test_empty_search_cannot_approve_abstention(monkeypatch):
    from evaluation.metrics import ABSTENTION

    monkeypatch.setattr(workflow, "run_research", Mock(return_value=(ABSTENTION, ToolTrace(calls=1))))
    def reflect(question, answer, evidence, *, tool_called):
        return checked_review(dict(source_support=2, relevance=2, completeness=2),
                              answer=answer, evidence_ids=set(), tool_called=tool_called)

    monkeypatch.setattr(workflow, "run_reflection", reflect)
    row = evaluate_question(workflow.build_workflow(), GOLD_SET[-1], "fast")
    assert not row["final_tool_success"] and not row["passed"]
    assert row["attempts"] == 1 and row["revision_success"] == ""
    assert row["citations_valid"] == "" and row["out_of_scope_abstained"]


def test_workflow_csv_keeps_failed_trial_separate(tmp_path, monkeypatch):
    import csv
    from evaluation import workflow_eval

    monkeypatch.setattr(workflow_eval, "RESULTS_PATH", tmp_path / "results.csv")
    monkeypatch.setattr("knowledge.vector_store.open_collection", lambda: (None, Mock()))
    graph = Mock()
    graph.invoke.side_effect = RuntimeError("provider detail")
    monkeypatch.setattr(workflow_eval, "build_workflow", lambda: graph)
    workflow_eval.run(GOLD_SET[:2], ["fast"])
    with next(tmp_path.glob("workflow_*.csv")).open(encoding="utf8") as fh:
        rows = list(csv.DictReader(fh))
    assert [r["qid"] for r in rows] == ["Q01", "Q02"]
    for row in rows:
        assert row["error"] == "RuntimeError"
        assert not any(row[key] for key in ("final_score", "passed", "human_correct", "total_s"))
