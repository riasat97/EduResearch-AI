"""Design 1.a.3.a — explicit evaluation and reflection criteria."""
from __future__ import annotations

import json
import re

CRITERIA = ("source_support", "relevance", "completeness")
MAX_SCORE = 6
PASS_SCORE = 5


def extract_review_json(text: str) -> dict:
    """Parse a small JSON review, allowing optional Markdown code fences."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end < start:
            raise ValueError("Reflection output must contain a JSON object.")
        obj = json.loads(text[start : end + 1])
    if not isinstance(obj, dict):
        raise ValueError("Reflection output must be a JSON object.")
    return obj


def checked_review(raw: dict, *, answer: str, evidence_ids: set[str], tool_called: bool) -> dict:
    """Validate reviewer scores and ensure citations refer to retrieved source IDs."""
    scores: dict[str, int] = {}
    for key in CRITERIA:
        value = raw.get(key, -1)
        if type(value) is not int or value not in (0, 1, 2):
            raise ValueError(f"{key} must be an integer between 0 and 2")
        scores[key] = value
    # LLMs sometimes use Unicode brackets (e.g., 【S1】) instead of ASCII [S1].
    # Match both styles while still checking that every referenced ID exists
    # among the actual retrieved evidence IDs.
    citation_matches = re.findall(
        r"\[\s*(S\d+)\s*\]|【\s*(S\d+)\s*】|［\s*(S\d+)\s*］",
        answer,
        flags=re.IGNORECASE,
    )
    cited = {part.upper() for match in citation_matches for part in match if part}
    evidence_ids = {ref.upper() for ref in evidence_ids}
    # A supported abstention is correct when the source cannot answer the question.
    abstained = bool(re.search(
        r"(?:cannot find|could not find|not (?:available|found|covered|included)|"
        r"does not (?:provide|contain)|insufficient information)",
        answer, flags=re.IGNORECASE,
    ))
    valid_citations = (bool(cited) and cited.issubset(evidence_ids)) or (abstained and not cited)
    total = sum(scores.values())
    return {
        **scores,
        "total": total,
        "passed": bool(tool_called and valid_citations and total >= PASS_SCORE),
        "citations_valid": valid_citations,
        "abstained": abstained,
        "tool_called": tool_called,
        "feedback": str(raw.get("feedback", "Check the answer against the source."))[:600],
    }
