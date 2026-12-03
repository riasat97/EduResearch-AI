"""Design 1.a.3 — no-API tests for review loop depth in both modes."""

import pytest
from orchestration.workflow import should_retry


def test_fast_mode_does_not_rerun_after_failed_review():
    assert not should_retry({"passed": False}, attempts=1, max_attempts=1)


def test_thorough_mode_retries_once_when_review_fails():
    assert should_retry({"passed": False}, attempts=1, max_attempts=2)
    assert not should_retry({"passed": False}, attempts=2, max_attempts=2)


def test_passed_review_never_retries():
    for limit in (1, 2):
        assert not should_retry({"passed": True}, attempts=1, max_attempts=limit)


def test_invalid_review_mode_limit_is_rejected():
    with pytest.raises(ValueError):
        should_retry({"passed": False}, attempts=1, max_attempts=3)
