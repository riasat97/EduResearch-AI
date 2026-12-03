"""Prototype 2.c — user-facing timing labels for completed research runs."""
from __future__ import annotations

import math

def format_elapsed(seconds: float) -> str:
    """Convert perf_counter elapsed seconds to a concise human-readable label."""
    seconds = max(0.0, float(seconds))
    if not math.isfinite(seconds):
        return "Unavailable"
    if seconds < 1.0:
        return f"{seconds:.1f}s"
    rounded = int(seconds + 0.5)
    minutes, sec = divmod(rounded, 60)
    hours, mins = divmod(minutes, 60)
    if hours:
        return f"{hours}h {mins}m {sec}s"
    if minutes:
        return f"{minutes}m {sec}s"
    return f"{sec}s"
