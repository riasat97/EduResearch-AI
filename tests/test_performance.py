"""Offline tests for accurate display of completed processing duration."""
from utils.performance import format_elapsed


def test_elapsed_under_second():
    assert format_elapsed(0.4) == "0.4s"


def test_elapsed_seconds():
    assert format_elapsed(13.2) == "13s"


def test_elapsed_minutes():
    assert format_elapsed(109.2) == "1m 49s"


def test_elapsed_hours():
    assert format_elapsed(3670) == "1h 1m 10s"
