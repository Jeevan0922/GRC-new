import numpy as np
import pandas as pd
from dataclasses import dataclass
from typing import List, Optional
import xgboost as xgb
import lightgbm as lgb
from catboost import CatBoostClassifier
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from imblearn.over_sampling import SMOTE
import shap
import mlflow
import mlflow.sklearn
import mlflow.xgboost

MLFLOW_EXPERIMENT = "acga-severity-classifier"

XGB_WEIGHT = 0.30
LGB_WEIGHT = 0.30
CAT_WEIGHT = 0.25
RF_WEIGHT  = 0.15

SEVERITY_CLASSES = ["COMPLIANT", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

FRAMEWORK_MAP = {"DPDP": 0, "SOC2": 1, "GDPR": 2, "ISO27001": 3, "ISO9001": 4}
INDUSTRY_MAP  = {"FINTECH": 0, "HEALTHCARE": 1, "ECOMMERCE": 2, "IT_SERVICES": 3, "OTHER": 4}
SIZE_MAP      = {"SME": 0, "MID": 1, "ENT": 2}

FEATURE_COLS = [
    "section_encoded", "framework_encoded", "risk_weight",
    "industry_type", "company_size", "answer_score",
    "org_flag_sdf", "org_flag_cross_border", "nlp_confidence",
    "negation_detected", "evidence_count", "days_since_last_audit",
    "previous_severity"
]


@dataclass
class Counterfactual:
    evidence_count:        int
    answer_score:          float
    days_since_last_audit: int
    nlp_confidence:        float
    resulting_class:       str

@dataclass
class SeverityPrediction:
    predicted_class: str
    confidence: float
    probabilities: dict
    shap_factors: List[dict]
    ml_score: float
    counterfactuals: List[Counterfactual] = None


def _generate_sample_for_class(label: int) -> list:
    """Generate a feature row that reliably produces the given severity label."""
    rng = np.random

    if label == 0:  # COMPLIANT — high scores, no risk flags
        risk_weight      = rng.uniform(0.1, 0.4)
        nlp_confidence   = rng.uniform(0.7, 1.0)
        answer_score     = rng.uniform(0.7, 1.0)
        negation         = 0
        evidence_count   = rng.randint(4, 10)
        days_since_audit = rng.randint(0, 180)
        prev_severity    = rng.randint(0, 2)
        sdf              = 0
        cross_border     = 0

    elif label == 1:  # LOW
        risk_weight      = rng.uniform(0.1, 0.5)
        nlp_confidence   = rng.uniform(0.55, 0.85)
        answer_score     = rng.uniform(0.55, 0.85)
        negation         = 0
        evidence_count   = rng.randint(3, 8)
        days_since_audit = rng.randint(0, 270)
        prev_severity    = rng.randint(0, 2)
        sdf              = 0
        cross_border     = rng.randint(0, 2)

    elif label == 2:  # MEDIUM
        risk_weight      = rng.uniform(0.3, 0.65)
        nlp_confidence   = rng.uniform(0.35, 0.65)
        answer_score     = rng.uniform(0.35, 0.65)
        negation         = rng.randint(0, 2)
        evidence_count   = rng.randint(1, 5)
        days_since_audit = rng.randint(90, 400)
        prev_severity    = rng.randint(1, 3)
        sdf              = rng.randint(0, 2)
        cross_border     = rng.randint(0, 2)

    elif label == 3:  # HIGH
        risk_weight      = rng.uniform(0.55, 0.85)
        nlp_confidence   = rng.uniform(0.15, 0.45)
        answer_score     = rng.uniform(0.15, 0.45)
        negation         = rng.randint(0, 2)
        evidence_count   = rng.randint(0, 3)
        days_since_audit = rng.randint(200, 600)
        prev_severity    = rng.randint(2, 4)
        sdf              = rng.randint(0, 2)
        cross_border     = 1

    else:  # CRITICAL — worst case
        risk_weight      = rng.uniform(0.75, 1.0)
        nlp_confidence   = rng.uniform(0.0, 0.3)
        answer_score     = rng.uniform(0.0, 0.3)
        negation         = 1
        evidence_count   = rng.randint(0, 2)
        days_since_audit = rng.randint(365, 730)
        prev_severity    = rng.randint(3, 5)
        sdf              = 1
        cross_border     = 1

    return [
        np.random.randint(0, 52),
        np.random.randint(0, 3),
        risk_weight,
        np.random.randint(0, 5),
        np.random.randint(0, 3),
        answer_score,
        sdf, cross_border,
        nlp_confidence,
        negation,
        evidence_count,
        days_since_audit,
        prev_severity,
    ]


def _generate_training_data(n: int = 2000) -> tuple:
    np.random.seed(42)
    samples_per_class = n // 5  # 400 per class = perfectly balanced
    X, y = [], []

    for label in range(5):
        for _ in range(samples_per_class):
            X.append(_generate_sample_for_class(label))
            y.append(label)

    X, y = np.array(X), np.array(y)

    # Shuffle
    idx = np.random.permutation(len(X))
    return X[idx], y[idx]


class SeverityClassifier:
    def __init__(self):
        self.xgb_model   = None
        self.lgb_model   = None
        self.cat_model   = None
        self.rf_model    = None
        self.meta_model  = None
        self.explainer   = None
        self._trained    = False

    def train(self):
        from backend.ml.feedback_store import load_real_dataset

        X_syn, y_syn = _generate_training_data(2000)

        # Blend real feedback if enough exists (3x weight via repetition)
        real = load_real_dataset()
        if real is not None:
            X_real, y_real = real
            X_real = np.tile(X_real, (3, 1))
            y_real = np.tile(y_real, 3)
            X_all  = np.vstack([X_syn, X_real])
            y_all  = np.concatenate([y_syn, y_real])
            print(f"✅ Training on {len(X_syn)} synthetic + {len(real[1])} real samples (3x weighted)")
        else:
            X_all, y_all = X_syn, y_syn
            print("ℹ️  No real feedback yet — training on synthetic data only")

        X_train, X_test, y_train, y_test = train_test_split(
            X_all, y_all, test_size=0.2, random_state=42, stratify=y_all
        )

        self.xgb_model = xgb.XGBClassifier(
            n_estimators=500, max_depth=6, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8,
            min_child_weight=3, gamma=0.1,
            eval_metric="mlogloss", random_state=42, verbosity=0
        )
        self.lgb_model = lgb.LGBMClassifier(
            n_estimators=500, num_leaves=64, max_depth=8,
            learning_rate=0.05, min_child_samples=20,
            reg_alpha=0.1, reg_lambda=0.1,
            class_weight="balanced",
            random_state=42, verbose=-1
        )
        self.cat_model = CatBoostClassifier(
            iterations=500, depth=8, learning_rate=0.05,
            l2_leaf_reg=3, random_seed=42, verbose=0,
            auto_class_weights="Balanced"
        )
        self.rf_model = RandomForestClassifier(
            n_estimators=300, max_depth=12, min_samples_leaf=2,
            class_weight="balanced", oob_score=True,
            random_state=42, n_jobs=1
        )

        # ── SMOTE on training set only ──────────────────────────────────────
        sm = SMOTE(sampling_strategy="all", random_state=42, k_neighbors=5)
        X_train, y_train = sm.fit_resample(X_train, y_train)
        print(f"✅ SMOTE applied — training set size: {len(y_train)} samples")

        # ── StackingClassifier with cv=5 ────────────────────────────────────
        # Base estimators produce out-of-fold probabilities via 5-fold CV.
        # Final estimator (LR) learns to combine them.
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        self.meta_model = StackingClassifier(
            estimators=[
                ("xgb", self.xgb_model),
                ("lgb", self.lgb_model),
                ("cat", self.cat_model),
                ("rf",  self.rf_model),
            ],
            final_estimator=LogisticRegression(max_iter=1000, random_state=42),
            cv=cv,
            stack_method="predict_proba",
            passthrough=False,
            n_jobs=1,
        )
        self.meta_model.fit(X_train, y_train)
        print("✅ StackingClassifier (cv=5) trained")

        # Extract fitted base models from the stacking ensemble
        try:
            fitted = {name: est for name, est in self.meta_model.estimators_}
            self.xgb_model = fitted["xgb"]
            self.lgb_model = fitted["lgb"]
            self.cat_model = fitted["cat"]
            self.rf_model  = fitted["rf"]
        except Exception:
            pass  # keep the individually trained models as-is
        try:
            print(f"✅ RF OOB score: {self.rf_model.oob_score_:.3f}")
        except Exception:
            pass

        # ── Evaluate on test set ──────────────────────────────────────────
        X_test_df  = pd.DataFrame(X_test, columns=FEATURE_COLS)
        xgb_f1     = f1_score(y_test, self.xgb_model.predict(X_test),    average="weighted")
        lgb_f1     = f1_score(y_test, self.lgb_model.predict(X_test_df), average="weighted")
        cat_f1     = f1_score(y_test, self.cat_model.predict(X_test),    average="weighted")
        rf_f1      = f1_score(y_test, self.rf_model.predict(X_test),     average="weighted")
        stacked_f1 = f1_score(y_test, self.meta_model.predict(X_test),   average="weighted")
        print(f"✅ XGB:{xgb_f1:.3f} | LGB:{lgb_f1:.3f} | CAT:{cat_f1:.3f} | RF:{rf_f1:.3f} | Stacked:{stacked_f1:.3f}")

        # ── MLflow tracking ────────────────────────────────────────────────
        try:
            from backend.core.config import settings
            mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
            mlflow.set_experiment(MLFLOW_EXPERIMENT)
            with mlflow.start_run(run_name="severity_classifier"):
                mlflow.log_params({
                    "xgb_n_estimators": 500, "xgb_max_depth": 6, "xgb_lr": 0.05,
                    "lgb_n_estimators": 500, "lgb_num_leaves": 64,
                    "cat_iterations": 500,   "cat_depth": 8,
                    "rf_n_estimators": 300,  "rf_max_depth": 12,
                    "meta_learner": "StackingClassifier",
                    "stacking_cv": 5, "stack_method": "predict_proba",
                    "final_estimator": "LogisticRegression",
                    "smote": True, "train_size": len(y_train), "test_size": len(y_test),
                    "n_features": len(FEATURE_COLS), "n_classes": 5,
                })
                mlflow.log_metrics({
                    "xgb_f1_weighted":     round(xgb_f1, 4),
                    "lgb_f1_weighted":     round(lgb_f1, 4),
                    "cat_f1_weighted":     round(cat_f1, 4),
                    "rf_f1_weighted":      round(rf_f1, 4),
                    "rf_oob_score":        round(self.rf_model.oob_score_, 4),
                    "stacked_f1_weighted": round(stacked_f1, 4),
                })
                per_class = f1_score(y_test, self.meta_model.predict(X_test), average=None)
                for i, cls in enumerate(SEVERITY_CLASSES):
                    mlflow.log_metric(f"f1_{cls.lower()}", round(float(per_class[i]), 4))
                mlflow.xgboost.log_model(self.xgb_model, "xgb_model")
                mlflow.sklearn.log_model(self.meta_model, "stacking_model")
                print(f"✅ MLflow run logged — experiment: {MLFLOW_EXPERIMENT}")
        except Exception as e:
            print(f"⚠️  MLflow logging skipped: {e}")

        self.explainer = shap.TreeExplainer(self.xgb_model)

        # ── Save drift baseline ────────────────────────────────────────────────
        try:
            from backend.ml.drift_detector import save_baseline
            save_baseline(X_train)
        except Exception as e:
            print(f"⚠️  Drift baseline save failed: {e}")

        self._trained = True

    def predict(self, features: dict) -> SeverityPrediction:
        if not self._trained:
            self.train()

        row = np.array([[
            features.get("section_encoded", 0),
            FRAMEWORK_MAP.get(features.get("framework", "DPDP"), 0),
            features.get("risk_weight", 0.5),
            INDUSTRY_MAP.get(features.get("industry_type", "OTHER"), 4),
            SIZE_MAP.get(features.get("company_size", "SME"), 0),
            features.get("answer_score", 0.5),
            int(features.get("org_flag_sdf", 0)),
            int(features.get("org_flag_cross_border", 0)),
            features.get("nlp_confidence", 0.5),
            int(features.get("negation_detected", 0)),
            features.get("evidence_count", 0),
            features.get("days_since_last_audit", 90),
            features.get("previous_severity", 0),
        ]])

        # StackingClassifier takes raw features directly
        stacked_proba = self.meta_model.predict_proba(row)[0]
        pred_class    = int(np.argmax(stacked_proba))
        confidence    = float(stacked_proba[pred_class])

        # SHAP explanation
        try:
            shap_values = self.explainer.shap_values(row)
            if isinstance(shap_values, list):
                class_shap = shap_values[pred_class][0]
            elif shap_values.ndim == 3:
                class_shap = shap_values[0][pred_class]
            else:
                class_shap = shap_values[0]

            if len(class_shap) == len(FEATURE_COLS):
                shap_factors = sorted(
                    [{"feature": FEATURE_COLS[i], "value": float(row[0][i]), "shap": float(class_shap[i])}
                     for i in range(len(FEATURE_COLS))],
                    key=lambda x: abs(x["shap"]), reverse=True
                )[:3]
            else:
                raise ValueError("SHAP shape mismatch")
        except Exception:
            # Fallback: use feature importances
            importances = self.xgb_model.feature_importances_
            shap_factors = sorted(
                [{"feature": FEATURE_COLS[i], "value": float(row[0][i]), "shap": float(importances[i])}
                 for i in range(len(FEATURE_COLS))],
                key=lambda x: abs(x["shap"]), reverse=True
            )[:3]

        counterfactuals = self._generate_counterfactuals(row, pred_class)

        return SeverityPrediction(
            predicted_class=SEVERITY_CLASSES[pred_class],
            confidence=round(confidence, 3),
            probabilities={SEVERITY_CLASSES[i]: round(float(stacked_proba[i]), 3) for i in range(5)},
            shap_factors=shap_factors,
            ml_score=round(float(pred_class / 4), 3),
            counterfactuals=counterfactuals,
        )

    def _generate_counterfactuals(self, row: np.ndarray, pred_class: int) -> List[Counterfactual]:
        """Generate counterfactuals by incrementally improving the 4 actionable features."""
        if pred_class == 0:
            return []

        results = []
        base = row[0].copy()
        feature_idx = {
            "evidence_count":        FEATURE_COLS.index("evidence_count"),
            "answer_score":          FEATURE_COLS.index("answer_score"),
            "days_since_last_audit": FEATURE_COLS.index("days_since_last_audit"),
            "nlp_confidence":        FEATURE_COLS.index("nlp_confidence"),
        }

        # Three improvement scenarios
        scenarios = [
            # Scenario 1: Upload more evidence + improve policy coverage
            {"evidence_count": min(base[feature_idx["evidence_count"]] + 4, 9),
             "answer_score":   min(base[feature_idx["answer_score"]]   + 0.3, 1.0),
             "days_since_last_audit": base[feature_idx["days_since_last_audit"]],
             "nlp_confidence": min(base[feature_idx["nlp_confidence"]] + 0.2, 1.0)},
            # Scenario 2: Conduct audit soon + improve NLP match
            {"evidence_count": min(base[feature_idx["evidence_count"]] + 2, 9),
             "answer_score":   min(base[feature_idx["answer_score"]]   + 0.2, 1.0),
             "days_since_last_audit": max(base[feature_idx["days_since_last_audit"]] - 200, 30),
             "nlp_confidence": min(base[feature_idx["nlp_confidence"]] + 0.3, 1.0)},
            # Scenario 3: Maximum improvement across all features
            {"evidence_count": min(base[feature_idx["evidence_count"]] + 6, 9),
             "answer_score":   min(base[feature_idx["answer_score"]]   + 0.4, 1.0),
             "days_since_last_audit": max(base[feature_idx["days_since_last_audit"]] - 300, 30),
             "nlp_confidence": min(base[feature_idx["nlp_confidence"]] + 0.4, 1.0)},
        ]

        for scenario in scenarios:
            cf = base.copy()
            cf[feature_idx["evidence_count"]]        = scenario["evidence_count"]
            cf[feature_idx["answer_score"]]          = scenario["answer_score"]
            cf[feature_idx["days_since_last_audit"]] = scenario["days_since_last_audit"]
            cf[feature_idx["nlp_confidence"]]        = scenario["nlp_confidence"]

            cf_row   = cf.reshape(1, -1)
            cf_class = int(np.argmax(self.meta_model.predict_proba(cf_row)[0]))

            results.append(Counterfactual(
                evidence_count=int(scenario["evidence_count"]),
                answer_score=round(float(scenario["answer_score"]), 3),
                days_since_last_audit=int(scenario["days_since_last_audit"]),
                nlp_confidence=round(float(scenario["nlp_confidence"]), 3),
                resulting_class=SEVERITY_CLASSES[cf_class],
            ))

        return results


import threading
_train_lock = threading.Lock()

# Singleton
_classifier = SeverityClassifier()

def get_classifier() -> SeverityClassifier:
    if not _classifier._trained:
        with _train_lock:
            if not _classifier._trained:  # double-check after acquiring lock
                _classifier.train()
    return _classifier
