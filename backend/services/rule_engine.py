import re
from dataclasses import dataclass
from typing import List
from sqlalchemy.orm import Session
from backend.models.controls import Control


@dataclass
class Finding:
    control_id: str
    framework: str
    title: str
    section: str
    category: str
    severity_band: str
    risk_weight: float
    status: str          # COMPLIANT | PARTIAL | NON_COMPLIANT
    score: float         # 0.0 - 1.0
    matched_keywords: List[str]
    missing_keywords: List[str]
    remediation: List[str]
    evidence_types: List[str]
    legal_consequence: str
    penalty_max_inr: int


def _normalise(text: str) -> str:
    return text.lower()


def _keyword_score(policy_text: str, keywords: List[str]) -> tuple[float, List[str], List[str]]:
    normalised = _normalise(policy_text)
    matched, missing = [], []
    for kw in keywords:
        if kw.lower() in normalised:
            matched.append(kw)
        else:
            missing.append(kw)
    score = len(matched) / len(keywords) if keywords else 0.0
    return score, matched, missing


def _negation_check(policy_text: str, keywords: List[str]) -> bool:
    """Returns True if a negation pattern is found near any keyword."""
    negation_patterns = [
        r"\bdo not\b", r"\bdoes not\b", r"\bnot\s+collect\b",
        r"\bnever\b", r"\bno\s+consent\b", r"\bwithout\s+consent\b",
        r"\bnot\s+required\b", r"\bexcluded\b"
    ]
    text_lower = _normalise(policy_text)
    for pattern in negation_patterns:
        for kw in keywords:
            window = text_lower[max(0, text_lower.find(kw.lower()) - 60):text_lower.find(kw.lower()) + 60]
            if re.search(pattern, window):
                return True
    return False


def _status_from_score(score: float, negation: bool) -> tuple[str, float]:
    if negation:
        return "NON_COMPLIANT", max(0.0, score - 0.3)
    if score >= 0.75:
        return "COMPLIANT", score
    if score >= 0.35:
        return "PARTIAL", score
    return "NON_COMPLIANT", score


def run_rule_engine(policy_text: str, db: Session, framework: str = "DPDP") -> List[Finding]:
    controls = db.query(Control).filter(Control.framework == framework.upper()).all()
    findings = []

    for control in controls:
        keywords = control.nlp_keywords or []
        score, matched, missing = _keyword_score(policy_text, keywords)
        negation = _negation_check(policy_text, matched) if matched else False
        status, final_score = _status_from_score(score, negation)

        findings.append(Finding(
            control_id=control.control_id,
            framework=control.framework,
            title=control.title,
            section=control.section,
            category=control.category,
            severity_band=control.severity_band,
            risk_weight=control.risk_weight,
            status=status,
            score=round(final_score, 3),
            matched_keywords=matched,
            missing_keywords=missing,
            remediation=control.remediation or [],
            evidence_types=control.evidence_types or [],
            legal_consequence=control.legal_consequence or "",
            penalty_max_inr=control.penalty_max_inr or 0,
        ))

    findings.sort(key=lambda f: (f.status == "NON_COMPLIANT", f.risk_weight), reverse=True)
    return findings


def compute_summary(findings: List[Finding]) -> dict:
    total = len(findings)
    compliant = sum(1 for f in findings if f.status == "COMPLIANT")
    partial = sum(1 for f in findings if f.status == "PARTIAL")
    non_compliant = sum(1 for f in findings if f.status == "NON_COMPLIANT")
    overall_score = round(sum(f.score * f.risk_weight for f in findings) / sum(f.risk_weight for f in findings), 3) if findings else 0.0

    critical_gaps = [f.control_id for f in findings if f.status == "NON_COMPLIANT" and f.severity_band == "CRITICAL"]
    max_penalty = sum(f.penalty_max_inr for f in findings if f.status == "NON_COMPLIANT")

    return {
        "total_controls": total,
        "compliant": compliant,
        "partial": partial,
        "non_compliant": non_compliant,
        "overall_score": overall_score,
        "compliance_percentage": round((compliant / total) * 100, 1) if total else 0.0,
        "critical_gaps": critical_gaps,
        "max_penalty_exposure_inr": max_penalty,
    }
