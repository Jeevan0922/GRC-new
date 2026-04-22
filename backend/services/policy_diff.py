from dataclasses import dataclass
from typing import List, Dict
import difflib
import re


CHANGE_TYPES = {
    "IMPROVED":  {"icon": "↑", "color": "green"},
    "REGRESSED": {"icon": "↓", "color": "red"},
    "UNCHANGED": {"icon": "→", "color": "slate"},
    "NEW":       {"icon": "+", "color": "blue"},
    "RESOLVED":  {"icon": "✓", "color": "purple"},
}

STATUS_RANK = {"COMPLIANT": 2, "PARTIAL": 1, "NON_COMPLIANT": 0}


@dataclass
class DiffResult:
    control_id: str
    title: str
    section: str
    severity_band: str
    old_status: str
    new_status: str
    old_score: float
    new_score: float
    score_delta: float
    change_type: str
    old_chunk: str
    new_chunk: str
    text_diff: List[str]
    word_diff: List[dict]   # word-level highlighted diff tokens
    remediation: List[str]


def _word_level_diff(old_text: str, new_text: str) -> List[dict]:
    """
    Produce a list of tokens with type: 'equal' | 'insert' | 'delete'
    for word-level highlighted rendering in the frontend.
    """
    old_words = re.findall(r'\S+|\s+', old_text)
    new_words = re.findall(r'\S+|\s+', new_text)
    matcher   = difflib.SequenceMatcher(None, old_words, new_words, autojunk=False)
    tokens    = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            tokens.append({"type": "equal",  "text": "".join(old_words[i1:i2])})
        elif op == "insert":
            tokens.append({"type": "insert", "text": "".join(new_words[j1:j2])})
        elif op == "delete":
            tokens.append({"type": "delete", "text": "".join(old_words[i1:i2])})
        elif op == "replace":
            tokens.append({"type": "delete", "text": "".join(old_words[i1:i2])})
            tokens.append({"type": "insert", "text": "".join(new_words[j1:j2])})
    return tokens


def _compute_text_diff(old_text: str, new_text: str) -> List[str]:
    old_lines = old_text.split('. ')
    new_lines = new_text.split('. ')
    diff = list(difflib.unified_diff(old_lines, new_lines, lineterm='', n=0))
    return [d for d in diff if d.startswith('+') or d.startswith('-')][:5]


def _determine_change(old_status: str, new_status: str) -> str:
    old_rank = STATUS_RANK.get(old_status, 0)
    new_rank = STATUS_RANK.get(new_status, 0)
    if old_rank == 0 and new_rank > 0:   return "RESOLVED"
    if new_rank > old_rank:               return "IMPROVED"
    if new_rank < old_rank:               return "REGRESSED"
    return "UNCHANGED"


def compute_diff(
    old_matches: List[dict],
    new_matches: List[dict],
    old_policy_text: str = "",
    new_policy_text: str = "",
) -> dict:
    old_map = {m["control_id"]: m for m in old_matches}
    new_map = {m["control_id"]: m for m in new_matches}

    all_controls = set(old_map.keys()) | set(new_map.keys())
    results = []

    for control_id in all_controls:
        old = old_map.get(control_id)
        new = new_map.get(control_id)

        if old and not new:
            change_type = "RESOLVED"
            old_status = old.get("status", "NON_COMPLIANT")
            new_status = "RESOLVED"
            old_score  = old.get("similarity_score", 0)
            new_score  = 0.0
        elif new and not old:
            change_type = "NEW"
            old_status = "NOT_ASSESSED"
            new_status = new.get("status", "NON_COMPLIANT")
            old_score  = 0.0
            new_score  = new.get("similarity_score", 0)
        else:
            old_status = old.get("status", "NON_COMPLIANT")
            new_status = new.get("status", "NON_COMPLIANT")
            old_score  = old.get("similarity_score", 0)
            new_score  = new.get("similarity_score", 0)
            change_type = _determine_change(old_status, new_status)

        old_chunk = (old or {}).get("matched_chunk", "")
        new_chunk = (new or {}).get("matched_chunk", "")
        text_diff = _compute_text_diff(old_chunk, new_chunk) if old_chunk and new_chunk else []
        word_diff = _word_level_diff(old_chunk, new_chunk) if old_chunk and new_chunk else []

        ref = new or old
        results.append(DiffResult(
            control_id=control_id,
            title=ref.get("title", ""),
            section=ref.get("section", ""),
            severity_band=ref.get("severity_band", ""),
            old_status=old_status,
            new_status=new_status,
            old_score=round(old_score, 3),
            new_score=round(new_score, 3),
            score_delta=round(new_score - old_score, 3),
            change_type=change_type,
            old_chunk=old_chunk[:200],
            new_chunk=new_chunk[:200],
            text_diff=text_diff,
            word_diff=word_diff,
            remediation=ref.get("remediation", []),
        ).__dict__)

    results.sort(key=lambda r: (
        r["change_type"] == "REGRESSED",
        r["change_type"] == "NEW",
        r["change_type"] == "IMPROVED",
    ), reverse=True)

    # Summary
    total     = len(results)
    improved  = sum(1 for r in results if r["change_type"] == "IMPROVED")
    regressed = sum(1 for r in results if r["change_type"] == "REGRESSED")
    unchanged = sum(1 for r in results if r["change_type"] == "UNCHANGED")
    new_ctrl  = sum(1 for r in results if r["change_type"] == "NEW")
    resolved  = sum(1 for r in results if r["change_type"] == "RESOLVED")

    old_avg = sum(m.get("similarity_score", 0) for m in old_matches) / len(old_matches) if old_matches else 0
    new_avg = sum(m.get("similarity_score", 0) for m in new_matches) / len(new_matches) if new_matches else 0
    overall_delta = round((new_avg - old_avg) * 100, 1)

    return {
        "summary": {
            "total":          total,
            "improved":       improved,
            "regressed":      regressed,
            "unchanged":      unchanged,
            "new":            new_ctrl,
            "resolved":       resolved,
            "overall_delta":  overall_delta,
            "old_score":      round(old_avg * 100, 1),
            "new_score":      round(new_avg * 100, 1),
        },
        "results": results,
    }
