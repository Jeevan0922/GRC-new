"""
Active Learning Loop
────────────────────
Strategy: uncertainty sampling via Shannon entropy.

Flow:
  1. Every prediction is logged with class probabilities.
  2. High-entropy predictions (uncertain) surface via GET /uncertain-samples
     for auditor annotation (override via POST /feedback).
  3. When enough new overrides accumulate (>= RETRAIN_THRESHOLD), the loop
     auto-triggers a retrain so the model learns from auditor corrections.
  4. GET /active-learning/status shows loop health at a glance.
"""

import os
import json
from datetime import datetime, timezone
from backend.core.config import BASE_DIR

RETRAIN_THRESHOLD  = 20   # new overrides needed to trigger auto-retrain
ENTROPY_THRESHOLD  = 0.8  # min Shannon entropy to flag as uncertain
AL_STATE_FILE      = os.path.join(str(BASE_DIR), "al_state.json")


def _load_state() -> dict:
    if os.path.exists(AL_STATE_FILE):
        try:
            with open(AL_STATE_FILE) as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "overrides_since_last_retrain": 0,
        "total_retrains":               0,
        "last_retrain_at":              None,
        "last_retrain_f1":              None,
    }


def _save_state(state: dict):
    with open(AL_STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)


def record_override():
    """Call this whenever an auditor submits a correction — increments the override counter."""
    state = _load_state()
    state["overrides_since_last_retrain"] += 1
    _save_state(state)


def should_retrain() -> bool:
    """Returns True when accumulated overrides hit the retrain threshold."""
    state = _load_state()
    return state["overrides_since_last_retrain"] >= RETRAIN_THRESHOLD


def run_active_learning_retrain() -> dict:
    """
    Trigger a retrain if the threshold is met.
    Returns a result dict with status and metrics.
    """
    state = _load_state()

    if state["overrides_since_last_retrain"] < RETRAIN_THRESHOLD:
        return {
            "status":    "skipped",
            "reason":    f"Only {state['overrides_since_last_retrain']} overrides — need {RETRAIN_THRESHOLD}",
            "threshold": RETRAIN_THRESHOLD,
        }

    from backend.ml.severity_classifier import get_classifier
    from backend.ml.feedback_store import feedback_stats

    classifier = get_classifier()
    classifier._trained = False
    classifier.train()

    stats = feedback_stats()

    state["overrides_since_last_retrain"] = 0
    state["total_retrains"]              += 1
    state["last_retrain_at"]              = datetime.now(timezone.utc).isoformat()
    _save_state(state)

    return {
        "status":         "retrained",
        "total_retrains": state["total_retrains"],
        "retrained_at":   state["last_retrain_at"],
        "feedback_stats": stats,
    }


def get_status() -> dict:
    """Return full active learning loop status."""
    from backend.ml.feedback_store import uncertainty_stats

    state  = _load_state()
    ustats = uncertainty_stats()

    overrides = state["overrides_since_last_retrain"]
    return {
        "strategy":                    "uncertainty_sampling",
        "entropy_threshold":           ENTROPY_THRESHOLD,
        "retrain_threshold":           RETRAIN_THRESHOLD,
        "overrides_since_last_retrain": overrides,
        "retrain_ready":               overrides >= RETRAIN_THRESHOLD,
        "progress_to_retrain":         f"{overrides}/{RETRAIN_THRESHOLD}",
        "total_retrains":              state["total_retrains"],
        "last_retrain_at":             state["last_retrain_at"],
        "uncertainty_stats":           ustats,
    }
