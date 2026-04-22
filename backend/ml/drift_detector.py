"""
Evidently AI drift detection for the severity classifier.
Compares training baseline distribution against live prediction data.
Alerts if PSI > 0.20 on any feature (significant distribution shift).
"""
import os
import json
import numpy as np
import pandas as pd
from datetime import datetime, timezone
from typing import Optional

from backend.core.config import BASE_DIR
from backend.ml.severity_classifier import FEATURE_COLS

BASELINE_FILE  = os.path.join(str(BASE_DIR), "ml_baseline.parquet")
DRIFT_LOG_FILE = os.path.join(str(BASE_DIR), "ml_drift_log.jsonl")

PSI_THRESHOLD = 0.20  # significant drift


def save_baseline(X_train: np.ndarray):
    """Save training data as the reference baseline for drift detection."""
    df = pd.DataFrame(X_train, columns=FEATURE_COLS)
    df.to_parquet(BASELINE_FILE, index=False)
    print(f"✅ Drift baseline saved — {len(df)} samples → {BASELINE_FILE}")


def load_baseline() -> Optional[pd.DataFrame]:
    if not os.path.exists(BASELINE_FILE):
        return None
    return pd.read_parquet(BASELINE_FILE)


def _load_live_predictions() -> Optional[pd.DataFrame]:
    """Load recent predictions from feedback store as current distribution."""
    feedback_file = os.path.join(str(BASE_DIR), "ml_feedback.jsonl")
    if not os.path.exists(feedback_file):
        return None

    rows = []
    with open(feedback_file) as f:
        for line in f:
            try:
                r = json.loads(line.strip())
                feat = r.get("features", {})
                rows.append({col: feat.get(col, 0) for col in FEATURE_COLS})
            except json.JSONDecodeError:
                continue

    if len(rows) < 30:
        return None
    return pd.DataFrame(rows)


def _compute_psi(baseline: pd.Series, current: pd.Series, bins: int = 10) -> float:
    """Population Stability Index — measures distribution shift."""
    # Use baseline to define bin edges
    min_val = min(baseline.min(), current.min())
    max_val = max(baseline.max(), current.max())
    if min_val == max_val:
        return 0.0

    bin_edges = np.linspace(min_val, max_val, bins + 1)

    base_counts, _ = np.histogram(baseline, bins=bin_edges)
    curr_counts, _ = np.histogram(current, bins=bin_edges)

    # Avoid division by zero
    base_pct = (base_counts + 1e-6) / len(baseline)
    curr_pct = (curr_counts + 1e-6) / len(current)

    psi = np.sum((curr_pct - base_pct) * np.log(curr_pct / base_pct))
    return round(float(psi), 4)


def run_drift_report() -> dict:
    """
    Run drift detection using Evidently if available, fallback to PSI.
    Returns drift report with per-feature PSI scores and alert flags.
    """
    baseline_df = load_baseline()
    current_df  = _load_live_predictions()

    if baseline_df is None:
        return {"status": "no_baseline", "message": "Run retrain first to establish baseline."}
    if current_df is None:
        return {"status": "insufficient_data", "message": "Need at least 30 predictions to detect drift."}

    # Try Evidently first
    try:
        from evidently.report import Report
        from evidently.metric_preset import DataDriftPreset
        from evidently.metrics import DatasetDriftMetric

        report = Report(metrics=[DataDriftPreset(), DatasetDriftMetric()])
        report.run(reference_data=baseline_df, current_data=current_df)
        result = report.as_dict()

        drift_detected = result["metrics"][1]["result"]["dataset_drift"]
        drifted_features = [
            m["result"]["column_name"]
            for m in result["metrics"]
            if m.get("metric") == "ColumnDriftMetric" and m["result"].get("drift_detected")
        ]

        report_entry = {
            "timestamp":       datetime.now(timezone.utc).isoformat(),
            "method":          "evidently",
            "drift_detected":  drift_detected,
            "drifted_features": drifted_features,
            "baseline_size":   len(baseline_df),
            "current_size":    len(current_df),
        }

    except Exception:
        # Fallback to manual PSI
        feature_psi = {}
        drifted = []

        for col in FEATURE_COLS:
            if col in baseline_df.columns and col in current_df.columns:
                psi = _compute_psi(baseline_df[col], current_df[col])
                feature_psi[col] = psi
                if psi > PSI_THRESHOLD:
                    drifted.append(col)

        report_entry = {
            "timestamp":        datetime.now(timezone.utc).isoformat(),
            "method":           "psi",
            "drift_detected":   len(drifted) > 0,
            "drifted_features": drifted,
            "feature_psi":      feature_psi,
            "baseline_size":    len(baseline_df),
            "current_size":     len(current_df),
            "psi_threshold":    PSI_THRESHOLD,
        }

    # Log to drift log
    with open(DRIFT_LOG_FILE, "a") as f:
        f.write(json.dumps(report_entry) + "\n")

    return report_entry


def get_drift_history(last_n: int = 10) -> list:
    """Return last N drift reports."""
    if not os.path.exists(DRIFT_LOG_FILE):
        return []
    rows = []
    with open(DRIFT_LOG_FILE) as f:
        for line in f:
            try:
                rows.append(json.loads(line.strip()))
            except json.JSONDecodeError:
                continue
    return rows[-last_n:]
