import sys, os
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

import numpy as np
from collections import Counter
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, classification_report, confusion_matrix
from imblearn.over_sampling import SMOTE
import xgboost as xgb
import lightgbm as lgb

from backend.ml.severity_classifier import _generate_training_data, SEVERITY_CLASSES, XGB_WEIGHT, LGB_WEIGHT

# ── Data splits ───────────────────────────────────────────────────────────────
X, y = _generate_training_data(2000)
X_train, X_temp, y_train, y_temp = train_test_split(X, y, test_size=0.4, random_state=42, stratify=y)
X_val,   X_test, y_val,   y_test = train_test_split(X_temp, y_temp, test_size=0.5, random_state=42, stratify=y_temp)

# ── Class distribution before SMOTE ──────────────────────────────────────────
print("=" * 60)
print("CLASS DISTRIBUTION")
print("-" * 60)
print(f"{'Class':<12} {'Train':>8} {'Val':>8} {'Test':>8}")
print("-" * 40)
for i, cls in enumerate(SEVERITY_CLASSES):
    print(f"{cls:<12} {Counter(y_train)[i]:>8} {Counter(y_val)[i]:>8} {Counter(y_test)[i]:>8}")

# ── Apply SMOTE on train only ─────────────────────────────────────────────────
sm = SMOTE(sampling_strategy="all", random_state=42, k_neighbors=5)
X_train_res, y_train_res = sm.fit_resample(X_train, y_train)

print(f"\nAfter SMOTE — train size: {len(y_train)} → {len(y_train_res)}")
print(f"{'Class':<12} {'Before':>8} {'After':>8}")
print("-" * 30)
for i, cls in enumerate(SEVERITY_CLASSES):
    print(f"{cls:<12} {Counter(y_train)[i]:>8} {Counter(y_train_res)[i]:>8}")

# ── Train base models (without SMOTE) ────────────────────────────────────────
def make_models():
    xgb_m = xgb.XGBClassifier(n_estimators=500, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8, min_child_weight=3, gamma=0.1,
        eval_metric="mlogloss", random_state=42, verbosity=0)
    lgb_m = lgb.LGBMClassifier(n_estimators=500, num_leaves=64, max_depth=8,
        learning_rate=0.05, min_child_samples=20, reg_alpha=0.1, reg_lambda=0.1,
        class_weight="balanced", random_state=42, verbose=-1)
    return xgb_m, lgb_m

def train_and_evaluate(X_tr, y_tr, label):
    xgb_m, lgb_m = make_models()
    xgb_m.fit(X_tr, y_tr)
    lgb_m.fit(X_tr, y_tr)

    # meta-learner on val
    meta_input_val = np.hstack([xgb_m.predict_proba(X_val), lgb_m.predict_proba(X_val)])
    meta = LogisticRegression(max_iter=1000, random_state=42)
    meta.fit(meta_input_val, y_val)

    xgb_p  = xgb_m.predict_proba(X_test)
    lgb_p  = lgb_m.predict_proba(X_test)
    w_pred = np.argmax(XGB_WEIGHT * xgb_p + LGB_WEIGHT * lgb_p, axis=1)
    s_pred = meta.predict(np.hstack([xgb_p, lgb_p]))

    w_f1 = f1_score(y_test, w_pred, average="weighted")
    s_f1 = f1_score(y_test, s_pred, average="weighted")
    print(f"  {label:<25} Weighted F1={w_f1:.4f}  Stacked F1={s_f1:.4f}")
    return xgb_m, lgb_m, meta, s_pred

print("\n" + "=" * 60)
print("F1 COMPARISON — WITHOUT vs WITH SMOTE")
print("-" * 60)
_, _, _, pred_no_smote   = train_and_evaluate(X_train,     y_train,     "Without SMOTE")
xgb_m, lgb_m, meta, pred_smote = train_and_evaluate(X_train_res, y_train_res, "With SMOTE   ")

# ── Per-class F1 comparison ───────────────────────────────────────────────────
print("\n" + "=" * 60)
print("PER-CLASS F1 — WITHOUT vs WITH SMOTE (Stacked)")
print("-" * 60)
f1_no   = f1_score(y_test, pred_no_smote, average=None)
f1_smote = f1_score(y_test, pred_smote,   average=None)
print(f"{'Class':<12} {'No SMOTE':>12} {'SMOTE':>12} {'Delta':>10}")
print("-" * 48)
for i, cls in enumerate(SEVERITY_CLASSES):
    delta = f1_smote[i] - f1_no[i]
    arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "─")
    print(f"{cls:<12} {f1_no[i]:>12.4f} {f1_smote[i]:>12.4f} {arrow} {abs(delta):>7.4f}")

# ── Full report ───────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("FULL REPORT — With SMOTE + Stacked Ensemble")
print("-" * 60)
print(classification_report(y_test, pred_smote, target_names=SEVERITY_CLASSES))

# ── Confusion matrix ──────────────────────────────────────────────────────────
print("=" * 60)
print("CONFUSION MATRIX — With SMOTE + Stacked")
print("Rows = Actual | Cols = Predicted")
print("-" * 60)
cm = confusion_matrix(y_test, pred_smote)
print(f"{'':12}" + "".join(f"{c:>12}" for c in SEVERITY_CLASSES))
for i, row in enumerate(cm):
    print(f"{SEVERITY_CLASSES[i]:<12}" + "".join(f"{v:>12}" for v in row))
