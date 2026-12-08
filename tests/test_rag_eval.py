"""Offline tests for the retrieval metrics (no ChromaDB or API key needed)."""
from evaluation.rag_eval import (
    GOLD_SET, chunk_codes, hit_at_k, is_relevant, precision_at_k, recall_at_k, reciprocal_rank,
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
