import json
import os
import pandas as pd
from datetime import datetime, timezone

from backend.core.config import BASE_DIR

FEEDBACK_FILE = os.path.join(str(BASE_DIR), "ml_feedback.jsonl")

SEVERITY_LABEL_MAP = {"COMPLIANT": 0, "LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}


def log_prediction_feedback(features: dict, predicted: str, actual: str = None):
    """
    Log a prediction for future retraining.
    - actual=None       → prediction was confirmed (no override)
    - actual=<severity> → auditor overrode the prediction
    """
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "features":  features,
        "predicted": predicted,
        "actual":    actual or predicted,
        "override":  actual is not None and actual != predicted,
    }
    with open(FEEDBACK_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")


def load_real_dataset():
    """Load feedback as (X, y) arrays ready for training. Returns None if insufficient data."""
    if not os.path.exists(FEEDBACK_FILE):
        return None

    rows = []
    with open(FEEDBACK_FILE) as f:
        for line in f:
            try:
                rows.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue

    if len(rows) < 50:
        return None

    from backend.ml.severity_classifier import FRAMEWORK_MAP, INDUSTRY_MAP, SIZE_MAP, FEATURE_COLS

    X, y = [], []
    for r in rows:
        feat = r["features"]
        label = SEVERITY_LABEL_MAP.get(r["actual"])
        if label is None:
            continue
        X.append([
            feat.get("section_encoded", 0),
            FRAMEWORK_MAP.get(feat.get("framework", "DPDP"), 0),
            feat.get("risk_weight", 0.5),
            INDUSTRY_MAP.get(feat.get("industry_type", "OTHER"), 4),
            SIZE_MAP.get(feat.get("company_size", "SME"), 0),
            feat.get("answer_score", 0.5),
            int(feat.get("org_flag_sdf", 0)),
            int(feat.get("org_flag_cross_border", 0)),
            feat.get("nlp_confidence", 0.5),
            int(feat.get("negation_detected", 0)),
            feat.get("evidence_count", 0),
            feat.get("days_since_last_audit", 90),
            feat.get("previous_severity", 0),
        ])
        y.append(label)

    import numpy as np
    return np.array(X), np.array(y)


def feedback_stats():
    """Return summary stats about collected feedback."""
    if not os.path.exists(FEEDBACK_FILE):
        return {"total": 0, "overrides": 0, "confirmed": 0}
    total = overrides = 0
    with open(FEEDBACK_FILE) as f:
        for line in f:
            try:
                r = json.loads(line.strip())
                total += 1
                if r.get("override"):
                    overrides += 1
            except json.JSONDecodeError:
                continue
    return {"total": total, "overrides": overrides, "confirmed": total - overrides}


def get_uncertain_samples(min_entropy: float = 0.8, limit: int = 20) -> list:
    """
    Return feedback records where the model was uncertain (high entropy)
    and no auditor override has been provided yet — these are candidates
    for active learning annotation.
    """
    import math
    if not os.path.exists(FEEDBACK_FILE):
        return []

    candidates = []
    with open(FEEDBACK_FILE) as f:
        for line in f:
            try:
                r = json.loads(line.strip())
            except json.JSONDecodeError:
                continue
            # Only unlabelled (not yet overridden) records with stored probabilities
            if r.get("override"):
                continue
            probs = r.get("probabilities")
            if not probs:
                continue
            # Shannon entropy over class probabilities
            entropy = -sum(
                p * math.log(p + 1e-9)
                for p in probs.values()
            )
            if entropy >= min_entropy:
                candidates.append({
                    "timestamp":  r["timestamp"],
                    "features":   r["features"],
                    "predicted":  r["predicted"],
                    "entropy":    round(entropy, 4),
                    "probabilities": probs,
                })

    # Return highest-entropy samples first
    candidates.sort(key=lambda x: x["entropy"], reverse=True)
    return candidates[:limit]


def log_prediction_feedback_with_probs(features: dict, predicted: str, probabilities: dict, actual: str = None):
    """Same as log_prediction_feedback but also stores class probabilities for uncertainty sampling."""
    record = {
        "timestamp":     datetime.now(timezone.utc).isoformat(),
        "features":      features,
        "predicted":     predicted,
        "actual":        actual or predicted,
        "override":      actual is not None and actual != predicted,
        "probabilities": probabilities,
    }
    with open(FEEDBACK_FILE, "a") as f:
        f.write(json.dumps(record) + "\n")


def uncertainty_stats() -> dict:
    """Return counts of uncertain vs confident predictions."""
    import math
    if not os.path.exists(FEEDBACK_FILE):
        return {"total": 0, "uncertain": 0, "confident": 0, "pending_annotation": 0}
    total = uncertain = pending = 0
    with open(FEEDBACK_FILE) as f:
        for line in f:
            try:
                r = json.loads(line.strip())
            except json.JSONDecodeError:
                continue
            total += 1
            probs = r.get("probabilities")
            if probs:
                entropy = -sum(p * math.log(p + 1e-9) for p in probs.values())
                if entropy >= 0.8:
                    uncertain += 1
                    if not r.get("override"):
                        pending += 1
    return {
        "total":              total,
        "uncertain":          uncertain,
        "confident":          total - uncertain,
        "pending_annotation": pending,
    }
