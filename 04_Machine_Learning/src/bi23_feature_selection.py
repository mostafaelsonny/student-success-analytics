"""
BI-23: Feature Selection & Model Comparison (Random Forest vs XGBoost)
Author: Febronio (Machine Learning & Predictive Engineer)
Task: BI-23 — Feature Selection, top-10 influential features, RF vs XGBoost benchmark
"""

import os, json, logging
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import roc_auc_score, recall_score, precision_score, f1_score
from sklearn.inspection import permutation_importance
import xgboost as xgb

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BI23_FeatureSelection")

# ── Paths ──────────────────────────────────────────────────────────────────────
BASE_DIR    = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH   = os.path.join(BASE_DIR, "data", "processed", "day28_feature_matrix.csv")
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
    logger.info(f"Loaded {len(df):,} rows × {df.shape[1]} cols")
    drop = FORBIDDEN | set(ID_COLS)
    feat_cols = [c for c in df.columns if c not in drop and c != TARGET_COL]
    X = df[feat_cols].copy()
    y = df[TARGET_COL].copy()
    groups = df["id_student"].values
    # encode any remaining object cols
    for c in X.select_dtypes("object").columns:
        X[c] = LabelEncoder().fit_transform(X[c].astype(str))
    X = X.fillna(0)
    logger.info(f"Feature matrix: {X.shape}")
    return X, y, groups, feat_cols

def run_cv(model, X, y, label):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    res = cross_validate(model, X, y, cv=cv,
                         scoring=["roc_auc","recall","precision","f1"],
                         return_train_score=False, n_jobs=-1)
    out = {
        "model": label,
        "mean_auc":       float(np.mean(res["test_roc_auc"])),
        "std_auc":        float(np.std(res["test_roc_auc"])),
        "mean_recall":    float(np.mean(res["test_recall"])),
        "std_recall":     float(np.std(res["test_recall"])),
        "mean_precision": float(np.mean(res["test_precision"])),
        "std_precision":  float(np.std(res["test_precision"])),
        "mean_f1":        float(np.mean(res["test_f1"])),
        "std_f1":         float(np.std(res["test_f1"])),
    }
    logger.info(f"{label}: AUC={out['mean_auc']:.4f}±{out['std_auc']:.4f}  Recall={out['mean_recall']:.4f}")
    return out

def plot_top10(importances, feat_names, model_name, fname):
    idx = np.argsort(importances)[-10:]
    plt.figure(figsize=(9, 6))
    colors = sns.color_palette("viridis", 10)
    plt.barh(np.array(feat_names)[idx], importances[idx], color=colors)
    plt.xlabel("Feature Importance")
    plt.title(f"Top-10 Features — {model_name}")
    plt.tight_layout()
    plt.savefig(fname, dpi=150)
    plt.close()
    logger.info(f"Saved {fname}")

def main():
    X, y, groups, feat_names = load_data()

    # ── 1. Random Forest ──────────────────────────────────────────────────────
    rf = RandomForestClassifier(n_estimators=200, max_depth=10, class_weight="balanced",
                                random_state=RANDOM_STATE, n_jobs=-1)
    rf_metrics = run_cv(rf, X, y, "RandomForest")

    # Fit once for importance
    rf.fit(X, y)
    rf_imp = rf.feature_importances_
    joblib.dump(rf, os.path.join(MODELS_DIR, "random_forest_bi23.joblib"))

    top10_rf_idx = np.argsort(rf_imp)[-10:]
    top10_rf = [(feat_names[i], float(rf_imp[i])) for i in reversed(top10_rf_idx)]
    logger.info("Top-10 RF features: " + str([t[0] for t in top10_rf]))

    plot_top10(rf_imp, feat_names, "Random Forest",
               os.path.join(FIGURES_DIR, "bi23_rf_feature_importance.png"))

    # ── 2. XGBoost ────────────────────────────────────────────────────────────
    scale_pos = int((y == 0).sum()) / int((y == 1).sum())
    xgb_model = xgb.XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.05,
        scale_pos_weight=scale_pos, eval_metric="auc",
        random_state=RANDOM_STATE, n_jobs=-1, verbosity=0
    )
    xgb_metrics = run_cv(xgb_model, X, y, "XGBoost")

    xgb_model.fit(X, y)
    xgb_imp = xgb_model.feature_importances_
    joblib.dump(xgb_model, os.path.join(MODELS_DIR, "xgboost_bi23.joblib"))

    top10_xgb_idx = np.argsort(xgb_imp)[-10:]
    top10_xgb = [(feat_names[i], float(xgb_imp[i])) for i in reversed(top10_xgb_idx)]
    logger.info("Top-10 XGB features: " + str([t[0] for t in top10_xgb]))

    plot_top10(xgb_imp, feat_names, "XGBoost",
               os.path.join(FIGURES_DIR, "bi23_xgb_feature_importance.png"))

    # ── 3. Comparison bar chart ────────────────────────────────────────────────
    labels = ["Random Forest", "XGBoost"]
    aucs   = [rf_metrics["mean_auc"],   xgb_metrics["mean_auc"]]
    recalls= [rf_metrics["mean_recall"],xgb_metrics["mean_recall"]]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(8,5))
    ax.bar(x-0.2, aucs,    0.35, label="AUC-ROC", color="#3b82f6")
    ax.bar(x+0.2, recalls, 0.35, label="Recall",  color="#f59e0b")
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylim(0, 1); ax.set_ylabel("Score")
    ax.set_title("RF vs XGBoost — 5-Fold CV (BI-23)")
    ax.legend(); ax.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, "bi23_rf_vs_xgb_comparison.png"), dpi=150)
    plt.close()

    # ── 4. Union top-10 features (selected for LightGBM) ─────────────────────
    top10_union = list(dict.fromkeys([t[0] for t in top10_rf] + [t[0] for t in top10_xgb]))[:15]

    # ── 5. Save report ────────────────────────────────────────────────────────
    report = {
        "task": "BI-23",
        "random_forest": {**rf_metrics, "top10_features": top10_rf},
        "xgboost":       {**xgb_metrics, "top10_features": top10_xgb},
        "selected_features_for_lgbm": top10_union,
        "winner":        "XGBoost" if xgb_metrics["mean_auc"] > rf_metrics["mean_auc"] else "RandomForest",
    }
    report_path = os.path.join(REPORTS_DIR, "bi23_feature_selection_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    logger.info(f"BI-23 report saved → {report_path}")

    # Save selected features list for downstream scripts
    sel_path = os.path.join(BASE_DIR, "data", "interim", "bi23_selected_features.json")
    os.makedirs(os.path.dirname(sel_path), exist_ok=True)
    with open(sel_path, "w") as f:
        json.dump({"selected_features": top10_union, "all_features": feat_names}, f, indent=2)
    logger.info(f"Selected features saved → {sel_path}")
    print("BI-23 DONE ✅")
    return top10_union

if __name__ == "__main__":
    main()
