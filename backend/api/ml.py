from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.core.security import require_auditor
from backend.models.users import User
from backend.ml.severity_classifier import get_classifier
from backend.ml.feedback_store import (
    log_prediction_feedback, log_prediction_feedback_with_probs,
    feedback_stats, get_uncertain_samples, uncertainty_stats
)
from backend.ml.active_learning import run_active_learning_retrain, get_status as al_status, record_override

router = APIRouter(prefix="/api/v1/ml", tags=["ML Severity"])


class PredictRequest(BaseModel):
    control_id: str
    framework: str = "DPDP"
    risk_weight: float = 0.5
    industry_type: str = "IT_SERVICES"
    company_size: str = "SME"
    answer_score: float = 0.5
    org_flag_sdf: bool = False
    org_flag_cross_border: bool = False
    nlp_confidence: float = 0.5
    negation_detected: bool = False
    evidence_count: int = 0
    days_since_last_audit: int = 90
    previous_severity: int = 0
    section_encoded: int = 0


class FeedbackRequest(BaseModel):
    control_id: str
    features: dict
    predicted: str
    actual: Optional[str] = None  # None = confirmed, value = auditor override


@router.post("/predict")
def predict_severity(request: PredictRequest, current_user: User = Depends(require_auditor)):
    classifier = get_classifier()
    result = classifier.predict(request.model_dump())
    log_prediction_feedback_with_probs(request.model_dump(), result.predicted_class, result.probabilities)
    return {
        "control_id":        request.control_id,
        "predicted_class":   result.predicted_class,
        "confidence":        result.confidence,
        "probabilities":     result.probabilities,
        "shap_factors":      result.shap_factors,
        "ml_score":          result.ml_score,
        "counterfactuals":   [
            {
                "evidence_count":        cf.evidence_count,
                "answer_score":          cf.answer_score,
                "days_since_last_audit": cf.days_since_last_audit,
                "nlp_confidence":        cf.nlp_confidence,
                "resulting_class":       cf.resulting_class,
            }
            for cf in (result.counterfactuals or [])
        ],
    }


@router.post("/feedback")
def submit_feedback(request: FeedbackRequest, current_user: User = Depends(require_auditor)):
    """Auditor overrides a prediction — logs actual severity for retraining."""
    is_override = request.actual is not None and request.actual != request.predicted
    log_prediction_feedback(request.features, request.predicted, request.actual)
    if is_override:
        record_override()
    return {"status": "logged", "control_id": request.control_id, "override": is_override}


@router.post("/retrain")
def retrain_model(current_user: User = Depends(require_auditor)):
    """Force retrain the classifier with latest feedback data."""
    classifier = get_classifier()
    classifier._trained = False
    classifier.train()
    stats = feedback_stats()
    return {"status": "retrained", "feedback_stats": stats}


@router.get("/active-learning/status")
def active_learning_status(current_user: User = Depends(require_auditor)):
    """Return active learning loop health — overrides accumulated, retrain readiness, uncertainty stats."""
    return al_status()


@router.get("/active-learning/uncertain-samples")
def uncertain_samples(
    min_entropy: float = 0.8,
    limit: int = 20,
    current_user: User = Depends(require_auditor)
):
    """Return high-entropy predictions that need auditor annotation."""
    samples = get_uncertain_samples(min_entropy=min_entropy, limit=limit)
    return {"count": len(samples), "samples": samples}


@router.post("/active-learning/trigger")
def trigger_active_learning(current_user: User = Depends(require_auditor)):
    """Manually trigger active learning retrain if threshold is met."""
    return run_active_learning_retrain()


@router.get("/drift/report")
def get_drift_report(current_user: User = Depends(require_auditor)):
    """Run drift detection — compares training baseline vs live predictions."""
    from backend.ml.drift_detector import run_drift_report
    return run_drift_report()


@router.get("/drift/history")
def get_drift_history(current_user: User = Depends(require_auditor)):
    """Return last 10 drift reports."""
    from backend.ml.drift_detector import get_drift_history
    return {"history": get_drift_history(10)}


@router.get("/mlflow/runs")
def get_mlflow_runs(current_user: User = Depends(require_auditor)):
    """Return last 10 MLflow runs for the severity classifier experiment."""
    try:
        import mlflow
        from backend.ml.severity_classifier import MLFLOW_EXPERIMENT
        mlflow.set_experiment(MLFLOW_EXPERIMENT)
        runs = mlflow.search_runs(order_by=["start_time DESC"], max_results=10)
        if runs.empty:
            return {"runs": []}
        cols = [c for c in runs.columns if c.startswith("metrics.") or c.startswith("params.") or c in ["run_id", "start_time", "status"]]
        return {"runs": runs[cols].to_dict(orient="records")}
    except Exception as e:
        return {"runs": [], "error": str(e)}


@router.get("/feedback/stats")
def get_feedback_stats(current_user: User = Depends(require_auditor)):
    return feedback_stats()


@router.get("/status")
def ml_status(current_user: User = Depends(require_auditor)):
    from backend.services.faiss_index import get_index_stats
    classifier = get_classifier()
    stats = feedback_stats()
    return {
        "trained":          classifier._trained,
        "models":           ["XGBoost", "LightGBM", "CatBoost", "RandomForest", "StackingClassifier (cv=5, LR final)"],
        "features":         13,
        "classes":          ["COMPLIANT", "LOW", "MEDIUM", "HIGH", "CRITICAL"],
        "feedback_stats":   stats,
        "faiss_indexes":    get_index_stats(),
    }


@router.post("/faiss/rebuild")
def rebuild_faiss(framework: str = None, db: Session = Depends(get_db), current_user: User = Depends(require_auditor)):
    """Force rebuild FAISS index — use after adding new controls."""
    from backend.services.faiss_index import invalidate_index, build_control_index, get_index_stats
    invalidate_index(framework)
    frameworks = [framework.upper()] if framework else ["DPDP", "SOC2", "GDPR"]
    for fw in frameworks:
        try:
            build_control_index(db, fw)
        except Exception as e:
            return {"status": "error", "framework": fw, "detail": str(e)}
    return {"status": "rebuilt", "frameworks": frameworks, "indexes": get_index_stats()}
