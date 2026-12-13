"""Offline design 1.a.3 tests: these never call Groq or ChromaDB."""
from evaluation.metrics import checked_review, extract_review_json


def test_parse_json_with_code_fence():
    assert extract_review_json('```json\n{"source_support": 2}\n```')["source_support"] == 2


def test_supported_citations_and_score_pass():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 1, "feedback": "Good"},
        answer="This expectation concerns number sense [S1].",
        evidence_ids={"S1", "S2"}, tool_called=True,
    )
    assert result["passed"] is True and result["total"] == 5


def test_rejects_fabricated_source_id():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 2},
        answer="Unsupported [S9].", evidence_ids={"S1"}, tool_called=True,
    )
    assert result["passed"] is False and result["citations_valid"] is False


def test_rejects_when_tool_not_called():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 2},
        answer="Numbers [S1].", evidence_ids={"S1"}, tool_called=False,
    )
    assert result["passed"] is False


def test_supported_abstention_can_pass():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 2},
        answer="The supplied curriculum does not contain the requested information.",
        evidence_ids={"S1"}, tool_called=True,
    )
    assert result["passed"] and result["abstained"]


def test_unicode_bracketed_citations_are_valid_when_ids_match():
    """Model-produced 【S1】 citations are accepted if they match retrieved sources."""
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 2},
        answer="Grade 6 algebra uses variables【S1】 and inequalities【S2】.",
        evidence_ids={"S1", "S2", "S3"},
        tool_called=True,
    )
    assert result["passed"] is True
    assert result["citations_valid"] is True


def test_unicode_bracketed_fabricated_source_remains_invalid():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 2},
        answer="Unsupported claim 【S99】.",
        evidence_ids={"S1", "S2", "S3"},
        tool_called=True,
    )
    assert result["passed"] is False
    assert result["citations_valid"] is False


def test_mixed_unicode_ascii_citations_are_valid_when_ids_match():
    result = checked_review(
        {"source_support": 2, "relevance": 2, "completeness": 1},
        answer="One fact [S1], another fact ［S2］.",
        evidence_ids={"S1", "S2", "S3"},
        tool_called=True,
    )
    assert result["passed"] is True


def test_partial_source_support_cannot_pass_at_five():
    review = checked_review(dict(source_support=1, relevance=2, completeness=2),
                            answer="Numbers [S1].", evidence_ids={"S1"}, tool_called=True)
    assert review["total"] == 5 and not review["passed"]
    assert "unsupported" in review["feedback"]


def test_claims_cannot_borrow_an_abstention():
    from evaluation.metrics import ABSTENTION

    for answer in ("Not found. The capital is Tokyo.", ABSTENTION + " A claim [S1].",
                   "A claim. " + ABSTENTION, ABSTENTION + " [S9]"):
        review = checked_review(dict(source_support=2, relevance=2, completeness=2),
                                answer=answer, evidence_ids={"S1"}, tool_called=True)
        assert not review["passed"] and not review["abstained"]


def test_parenthesized_groups_keep_every_citation():
    from evaluation.metrics import normalize_citations

    assert normalize_citations("Fact (S1, S2). (x, y)") == "Fact [S1] [S2]. (x, y)"
    review = checked_review(dict(source_support=2, relevance=2, completeness=2),
                            answer="Fact [S1] and more (S2, S99).",
                            evidence_ids={"S1", "S2"}, tool_called=True)
    assert not review["citations_valid"] and not review["passed"]
