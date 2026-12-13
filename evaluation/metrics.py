"""Design 1.a.3.a — explicit evaluation and reflection criteria."""
from __future__ import annotations

import json
import re

CRITERIA = ("source_support", "relevance", "completeness")
MAX_SCORE = 6
PASS_SCORE = 5
ABSTENTION = "The supplied curriculum does not contain the requested information."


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


def normalize_citations(answer: str) -> str:
    """1.a.3 ? Standardize complete source groups without guessing or filtering IDs."""
    def expand(match: re.Match) -> str:
        group = match.group(0)
        if group[-1] != (")" if group[0] == "(" else "]"):
            return group
        return " ".join(f"[{ref.strip().upper()}]" for ref in group[1:-1].split(","))

    return re.sub(r"[\[(]\s*S\d+(?:\s*,\s*S\d+)*\s*[\])]", expand, answer, flags=re.I)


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
    answer = normalize_citations(answer)
    citation_matches = re.findall(
        r"\[\s*(S\d+)\s*\]|【\s*(S\d+)\s*】|［\s*(S\d+)\s*］",
        answer,
        flags=re.IGNORECASE,
    )
    cited = {part.upper() for match in citation_matches for part in match if part}
    evidence_ids = {ref.upper() for ref in evidence_ids}
    # 1.a.3 — Only the complete, claim-free response can omit citations.
    normalized = " ".join(answer.casefold().split()).removesuffix(".")
    notice = ABSTENTION.casefold().removesuffix(".")
    abstained = normalized == notice
    valid_citations = abstained or (
        bool(cited) and cited <= evidence_ids and notice not in normalized
    )
    total = sum(scores.values())
    issues = []
    if not tool_called or not evidence_ids:
        issues.append("Search the curriculum and retrieve evidence before answering.")
    if not valid_citations:
        issues.append("Use only returned [S#] IDs or give the exact abstention alone.")
    if scores["source_support"] < 2:
        issues.append("Remove unsupported claims or cite the passage supporting each one.")
    if total < PASS_SCORE:
        if scores["relevance"] < 2:
            issues.append("Address the specific question directly.")
        if scores["completeness"] < 2:
            issues.append("Cover each requested part supported by the evidence.")
    feedback = str(raw.get("feedback", "")).strip()
    return {
        **scores,
        "total": total,
        "passed": not issues,
        "citations_valid": valid_citations,
        "abstained": abstained,
        "tool_called": tool_called,
        "feedback": " ".join(issues + [feedback]).strip()[:600],
    }
