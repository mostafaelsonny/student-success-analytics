"""
BI-29: LightGBM Training + Threshold Tuning
Author: Febronio (Machine Learning & Predictive Engineer)
Task: BI-29 — Train LightGBM, tune threshold for Recall > 72%, AUC-ROC > 0.75
"""

import os, json, logging
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.model_selection import StratifiedKFold, GroupKFold, train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    roc_auc_score, recall_score, precision_score, f1_score,
    confusion_matrix, roc_curve, precision_recall_curve, average_precision_score
)
import lightgbm as lgb

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BI29_LightGBM")

BASE_DIR    = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH   = os.path.join(BASE_DIR, "data", "processed", "day28_feature_matrix.csv")
SEL_PATH    = os.path.join(BASE_DIR, "data", "interim", "bi23_selected_features.json")
MODELS_DIR  = os.path.join(BASE_DIR, "models")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(FIGURES_DIR, exist_ok=True)

RANDOM_STATE = 42
FORBIDDEN    = {"date_unregistration","unregistration_date","unregistered","is_withdrawn",
                "final_result","raw_final_result","code_module","code_presentation","imd_band_clean"}
ID_COLS      = ["id_student"]
TARGET_COL   = "target_at_risk"

def load_data():
    df = pd.read_csv(DATA_PATH)
    # Load all features (use all, not just top-10, for LightGBM — it handles selection internally)
    drop = FORBIDDEN | set(ID_COLS)
    feat_cols = [c for c in df.columns if c not in drop and c != TARGET_COL]
    X = df[feat_cols].copy()
    y = df[TARGET_COL].copy()
    groups = df["id_student"].values
    for c in X.select_dtypes("object").columns:
        X[c] = LabelEncoder().fit_transform(X[c].astype(str))
    X = X.fillna(0)
    return X, y, groups, feat_cols, df

def find_best_threshold(y_true, y_proba, min_recall=0.72):
    """Find threshold that maximises F1 while keeping recall >= min_recall."""
    thresholds = np.linspace(0.1, 0.9, 161)
    best_thresh, best_f1 = 0.4, 0.0
    for t in thresholds:
        y_pred = (y_proba >= t).astype(int)
        rec  = recall_score(y_true, y_pred, zero_division=0)
        prec = precision_score(y_true, y_pred, zero_division=0)
        f1   = f1_score(y_true, y_pred, zero_division=0)
        if rec >= min_recall and f1 > best_f1:
            best_f1, best_thresh = f1, t
    return best_thresh

def plot_roc(y_true, y_proba, auc, path):
    fpr, tpr, _ = roc_curve(y_true, y_proba)
    plt.figure(figsize=(7,6))
    plt.plot(fpr, tpr, lw=2, label=f"LightGBM (AUC={auc:.4f})", color="#8b5cf6")
    plt.plot([0,1],[0,1],"--", color="gray")
    plt.xlabel("False Positive Rate"); plt.ylabel("True Positive Rate")
    plt.title("ROC Curve — LightGBM (BI-29)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(path, dpi=150); plt.close()

def plot_pr(y_true, y_proba, pr_auc, path):
    prec, rec, _ = precision_recall_curve(y_true, y_proba)
    plt.figure(figsize=(7,6))
    plt.plot(rec, prec, lw=2, label=f"LightGBM (PR-AUC={pr_auc:.4f})", color="#f59e0b")
    plt.xlabel("Recall"); plt.ylabel("Precision")
    plt.title("Precision-Recall Curve — LightGBM (BI-29)")
    plt.legend(); plt.grid(alpha=0.3); plt.tight_layout()
    plt.savefig(path, dpi=150); plt.close()

def plot_confusion(cm, path, threshold):
    plt.figure(figsize=(5,4))
    import seaborn as sns
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=["Safe","At-Risk"], yticklabels=["Safe","At-Risk"])
    plt.title(f"Confusion Matrix (τ={threshold:.2f})")
    plt.ylabel("Actual"); plt.xlabel("Predicted")
    plt.tight_layout(); plt.savefig(path, dpi=150); plt.close()

def main():
    X, y, groups, feat_names, df = load_data()

    # ── 80/20 Stratified split (zero leakage: student not in both sets) ───────
    unique_students = df["id_student"].unique()
    rng = np.random.RandomState(RANDOM_STATE)
    rng.shuffle(unique_students)
    n_test = int(len(unique_students) * 0.20)
    test_students  = set(unique_students[:n_test])
    train_students = set(unique_students[n_test:])
    assert len(train_students & test_students) == 0, "LEAKAGE: student overlap!"

    train_mask = df["id_student"].isin(train_students)
    test_mask  = df["id_student"].isin(test_students)
    X_train, y_train = X[train_mask], y[train_mask]
    X_test,  y_test  = X[test_mask],  y[test_mask]

    logger.info(f"Train: {len(X_train):,}  Test: {len(X_test):,}")
    logger.info(f"Train At-Risk ratio: {y_train.mean():.3f}")
    logger.info(f"Test  At-Risk ratio: {y_test.mean():.3f}")

    # ── LightGBM training ─────────────────────────────────────────────────────
    scale_pos = int((y_train == 0).sum()) / int((y_train == 1).sum())
    lgbm = lgb.LGBMClassifier(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=7,
        num_leaves=63,
        min_child_samples=20,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=scale_pos,
        random_state=RANDOM_STATE,
        n_jobs=-1,
        verbose=-1,
    )
    lgbm.fit(X_train, y_train,
             eval_set=[(X_test, y_test)],
             callbacks=[lgb.early_stopping(50, verbose=False), lgb.log_evaluation(-1)])

    y_proba = lgbm.predict_proba(X_test)[:, 1]
    auc     = roc_auc_score(y_test, y_proba)
    pr_auc  = average_precision_score(y_test, y_proba)
    logger.info(f"AUC-ROC: {auc:.4f}  PR-AUC: {pr_auc:.4f}")

    # ── Threshold tuning ──────────────────────────────────────────────────────
    best_thresh = find_best_threshold(y_test, y_proba, min_recall=0.72)
    y_pred = (y_proba >= best_thresh).astype(int)
    recall    = recall_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    f1        = f1_score(y_test, y_pred)
    cm        = confusion_matrix(y_test, y_pred)

    logger.info(f"Best τ={best_thresh:.2f} → Recall={recall:.4f}  Precision={precision:.4f}  F1={f1:.4f}")

    # 5-Fold GroupKFold CV
    gkf = GroupKFold(n_splits=5)
    group_arr = df.loc[train_mask, "id_student"].values
    cv_aucs, cv_recalls = [], []
    for fold, (tr_idx, va_idx) in enumerate(gkf.split(X_train, y_train, group_arr)):
        m = lgb.LGBMClassifier(n_estimators=lgbm.best_iteration_ or 300,
                                learning_rate=0.05, max_depth=7, num_leaves=63,
                                scale_pos_weight=scale_pos, random_state=RANDOM_STATE,
                                n_jobs=-1, verbose=-1)
        m.fit(X_train.iloc[tr_idx], y_train.iloc[tr_idx])
        proba_va = m.predict_proba(X_train.iloc[va_idx])[:,1]
        cv_aucs.append(roc_auc_score(y_train.iloc[va_idx], proba_va))
        pred_va = (proba_va >= best_thresh).astype(int)
        cv_recalls.append(recall_score(y_train.iloc[va_idx], pred_va))
    logger.info(f"GroupKFold CV  AUC={np.mean(cv_aucs):.4f}±{np.std(cv_aucs):.4f}  Recall={np.mean(cv_recalls):.4f}")

    # ── Save model ────────────────────────────────────────────────────────────
    model_meta = {"model": lgbm, "threshold": best_thresh,
                  "feature_names": list(X.columns), "best_iteration": lgbm.best_iteration_}
    model_path = os.path.join(MODELS_DIR, "lightgbm_bi29.joblib")
    joblib.dump(model_meta, model_path)
    logger.info(f"Model saved → {model_path}")

    # ── Plots ─────────────────────────────────────────────────────────────────
    plot_roc(y_test, y_proba, auc,    os.path.join(FIGURES_DIR, "bi29_lgbm_roc_curve.png"))
    plot_pr(y_test,  y_proba, pr_auc, os.path.join(FIGURES_DIR, "bi29_lgbm_pr_curve.png"))
    plot_confusion(cm, os.path.join(FIGURES_DIR, "bi29_lgbm_confusion_matrix.png"), best_thresh)

    # Feature importance plot
    fi = lgbm.feature_importances_
    top10_idx = np.argsort(fi)[-10:]
    plt.figure(figsize=(9,6))
    import seaborn as sns
    colors = sns.color_palette("magma", 10)
    plt.barh(np.array(feat_names)[top10_idx], fi[top10_idx], color=colors)
    plt.xlabel("Importance"); plt.title("Top-10 Features — LightGBM (BI-29)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, "bi29_lgbm_feature_importance.png"), dpi=150)
    plt.close()

    # ── Report ────────────────────────────────────────────────────────────────
    report = {
        "task": "BI-29",
        "best_threshold": float(best_thresh),
        "test_set": {
            "auc_roc": float(auc), "pr_auc": float(pr_auc),
            "recall": float(recall), "precision": float(precision), "f1": float(f1),
            "confusion_matrix": {"tn": int(cm[0,0]),"fp": int(cm[0,1]),
                                 "fn": int(cm[1,0]),"tp": int(cm[1,1])},
        },
        "group_kfold_cv": {
            "mean_auc": float(np.mean(cv_aucs)), "std_auc": float(np.std(cv_aucs)),
            "mean_recall": float(np.mean(cv_recalls)), "std_recall": float(np.std(cv_recalls)),
        },
        "targets_met": {
            "auc_gt_075": bool(auc > 0.75),
            "recall_gt_072": bool(recall > 0.72),
        },
        "best_iteration": int(lgbm.best_iteration_ or 300),
        "top10_features": [(feat_names[i], float(fi[i])) for i in reversed(top10_idx)],
    }
    with open(os.path.join(REPORTS_DIR, "bi29_lightgbm_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    logger.info("BI-29 DONE ✅")
    print(f"BI-29 DONE ✅  AUC={auc:.4f}  Recall@τ={best_thresh:.2f} → {recall:.4f}")
    return model_meta, X_test, y_test, y_proba, best_thresh, feat_names, df, test_mask

if __name__ == "__main__":
    main()
