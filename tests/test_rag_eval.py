"""Offline tests for the retrieval metrics (no ChromaDB or API key needed)."""
import pytest
from unittest.mock import Mock

from evaluation.rag_eval import (
    GOLD_SET, relevant_passage, run, chunk_codes, hit_at_k, is_relevant, precision_at_k, recall_at_k, reciprocal_rank,
)


def test_chunk_codes_do_not_confuse_b1_4_with_b1_40():
    assert chunk_codes("B1.4 Fractions ... B2.10 divide") == {"B1.4", "B2.10"}
    assert "B1.4" not in chunk_codes("see B1.40")


def test_relevance_rule():
    assert is_relevant("B1.5 compare fractions", ("B1.4", "B1.5"))
    assert not is_relevant("C2.1 variables", ("B1.4",))


def test_metrics():
    flags = [False, True, True]
    assert precision_at_k(flags, 3) == 2 / 3
    assert recall_at_k(flags, 3, total_relevant=4) == 0.5
    assert hit_at_k(flags, 3) == 1.0
    assert reciprocal_rank(flags) == 0.5
    assert reciprocal_rank([False, False, False]) == 0.0


def test_gold_set_ids_unique_and_out_of_scope_unlabelled():
    ids = [q.qid for q in GOLD_SET]
    assert len(ids) == len(set(ids))
    assert all(not q.codes for q in GOLD_SET if q.category == "out-of-scope")


# 1.a.2.a — Topic-specific labels and passages split from their headings.
def test_rational_comparison_and_decimal_operations():
    assert relevant_passage(GOLD_SET[1], "B1.3 compare and order")
    assert not relevant_passage(GOLD_SET[1], "B1.1 whole numbers B1.2 integers")
    assert all(relevant_passage(GOLD_SET[2], c) for c in ("B2.7", "B2.8", "B2.11"))
    assert not relevant_passage(GOLD_SET[2], "B2.6 B2.9 B2.10 B2.12")


def test_reviewed_continuations_and_cross_references():
    assert relevant_passage(GOLD_SET[3], "Percents can  be  composed f rom other percents")
    assert relevant_passage(GOLD_SET[13], "Pairs of numbers (coordinates) describe the precise location")
    assert not relevant_passage(GOLD_SET[3], "see SE B2.3")
    assert not relevant_passage(GOLD_SET[13], "see Spatial Sense, SE E1.3")


@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_invalid_k_fails_before_opening_collection(k, monkeypatch):
    open_store = Mock(side_effect=AssertionError)
    monkeypatch.setattr("knowledge.vector_store.open_collection", open_store)
    with pytest.raises(ValueError, match="positive integer"):
        run(k)


def test_k_cannot_exceed_collection(monkeypatch):
    store = Mock()
    store.count.return_value = 1
    store.get.return_value = {"documents": ["B1.3"]}
    monkeypatch.setattr("knowledge.vector_store.open_collection", lambda: (None, store))
    with pytest.raises(ValueError, match="collection size"):
        run(2)
