from dataclasses import dataclass
from typing import List
import re

RULE_WEIGHT = 0.35
NLP_WEIGHT  = 0.35
ML_WEIGHT   = 0.30

SEVERITY_THRESHOLDS = [
    (0.25, "COMPLIANT"),
    (0.50, "LOW"),
    (0.72, "MEDIUM"),
    (0.88, "HIGH"),
    (1.00, "CRITICAL"),
]

ML_CLASS_SCORES = {
    "COMPLIANT": 0.0,
    "LOW":       0.30,
    "MEDIUM":    0.55,
    "HIGH":      0.80,
    "CRITICAL":  1.0,
}


@dataclass
class HybridScore:
    rule_score:     float
    nlp_score:      float
    ml_score:       float
    combined_score: float
    severity:       str
    disagreement:   bool


def compute_rule_score(policy_text: str, keywords: List[str]) -> float:
    if not keywords:
        return 0.5
    text_lower = policy_text.lower()
    matched = sum(1 for kw in keywords if kw.lower() in text_lower)

    # Negation check
    negation_patterns = [r"\bdo not\b", r"\bdoes not\b", r"\bnot\s+collect\b",
                         r"\bnever\b", r"\bwithout\s+consent\b", r"\bnot\s+required\b"]
    negation_found = False
    for pattern in negation_patterns:
        for kw in keywords:
            idx = text_lower.find(kw.lower())
            if idx != -1:
                window = text_lower[max(0, idx-60):idx+60]
                if re.search(pattern, window):
                    negation_found = True
                    break

    score = matched / len(keywords)
    if negation_found:
        score = max(0.0, score - 0.3)
    return round(score, 4)


def severity_from_score(score: float) -> str:
    for threshold, label in SEVERITY_THRESHOLDS:
        if score <= threshold:
            return label
    return "CRITICAL"


def compute_hybrid_score(
    rule_score: float,
    nlp_score: float,
    ml_predicted_class: str,
) -> HybridScore:
    ml_numeric = ML_CLASS_SCORES.get(ml_predicted_class, 0.5)

    combined = (rule_score * RULE_WEIGHT) + (nlp_score * NLP_WEIGHT) + (ml_numeric * ML_WEIGHT)
    combined = round(min(max(combined, 0.0), 1.0), 4)

    severity = severity_from_score(combined)

    # Disagreement detection
    scores = [rule_score, nlp_score, ml_numeric]
    disagreement = (max(scores) - min(scores)) > 0.35

    return HybridScore(
        rule_score=round(rule_score, 4),
        nlp_score=round(nlp_score, 4),
        ml_score=round(ml_numeric, 4),
        combined_score=combined,
        severity=severity,
        disagreement=disagreement,
    )
