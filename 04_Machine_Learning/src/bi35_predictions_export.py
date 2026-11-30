"""
BI-35: Export Predictions Table + SHAP Summary Plots
Author: Febronio (Machine Learning & Predictive Engineer)
Task: BI-35 — Export student_id, risk_score, risk_tier, top_reasons + SHAP plots
"""

import os, json, logging
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shap

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BI35_Predictions")

BASE_DIR    = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_PATH   = os.path.join(BASE_DIR, "data", "processed", "day28_feature_matrix.csv")
MODEL_PATH  = os.path.join(BASE_DIR, "models", "lightgbm_bi29.joblib")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
os.makedirs(FIGURES_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)

FORBIDDEN = {"date_unregistration","unregistration_date","unregistered","is_withdrawn",
             "final_result","raw_final_result","code_module","code_presentation","imd_band_clean"}
ID_COLS   = ["id_student"]
TARGET    = "target_at_risk"

def assign_tier(prob):
    if prob >= 0.70:   return "Critical Risk"
    elif prob >= 0.40: return "Moderate Risk"
    else:              return "Safe"

def main():
    # ── Load model ────────────────────────────────────────────────────────────
    meta      = joblib.load(MODEL_PATH)
    model     = meta["model"]
    threshold = meta["threshold"]
    feat_names= meta["feature_names"]

    # ── Load data ─────────────────────────────────────────────────────────────
    df = pd.read_csv(DATA_PATH)
    from sklearn.preprocessing import LabelEncoder
    drop = FORBIDDEN | set(ID_COLS)
    feat_cols = [c for c in df.columns if c not in drop and c != TARGET]
    X = df[feat_cols].copy()
    for c in X.select_dtypes("object").columns:
        X[c] = LabelEncoder().fit_transform(X[c].astype(str))
    X = X.fillna(0)

    # ── Predict ───────────────────────────────────────────────────────────────
    y_proba = model.predict_proba(X)[:, 1]
    logger.info(f"Scored {len(df):,} enrollments")

    # ── SHAP values (use TreeExplainer for speed) ─────────────────────────────
    logger.info("Computing SHAP values...")
    explainer   = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X)
    # shap_values[1] = at-risk class
    if isinstance(shap_values, list):
        sv = shap_values[1]
    else:
        sv = shap_values

    # Top-3 reasons per student (feature with highest |SHAP| contributing to at-risk)
    top_reasons_list = []
    for i in range(len(X)):
        shap_row = sv[i]
        top3_idx = np.argsort(np.abs(shap_row))[-3:][::-1]
        reasons  = [{"feature": feat_cols[j], "shap_value": float(shap_row[j])} for j in top3_idx]
        top_reasons_list.append(json.dumps(reasons))

    # ── Build predictions table ───────────────────────────────────────────────
    pred_df = pd.DataFrame({
        "id_student":       df["id_student"],
        "code_module":      df["code_module"],
        "code_presentation":df["code_presentation"],
        "risk_score":       np.round(y_proba, 4),
        "risk_tier":        [assign_tier(p) for p in y_proba],
        "requires_intervention": (y_proba >= threshold).astype(int),
        "top_reasons":      top_reasons_list,
        "actual_target":    df[TARGET] if TARGET in df.columns else np.nan,
    })

    pred_path = os.path.join(PROCESSED_DIR, "student_risk_predictions.csv")
    pred_df.to_csv(pred_path, index=False)
    logger.info(f"Predictions saved → {pred_path}  ({len(pred_df):,} rows)")

    # Tier summary
    tier_counts = pred_df["risk_tier"].value_counts()
    logger.info(f"Tier distribution:\n{tier_counts}")

    # ── SHAP Summary Plot (beeswarm) ──────────────────────────────────────────
    logger.info("Generating SHAP summary plot...")
    plt.figure()
    shap.summary_plot(sv, X, feature_names=feat_cols, show=False, max_display=15)
    plt.title("SHAP Summary — LightGBM At-Risk Prediction (BI-35)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, "bi35_shap_summary_beeswarm.png"), dpi=150, bbox_inches="tight")
    plt.close()

    # ── SHAP Bar Plot (mean |SHAP|) ───────────────────────────────────────────
    plt.figure()
    shap.summary_plot(sv, X, feature_names=feat_cols, plot_type="bar", show=False, max_display=15)
    plt.title("SHAP Feature Importance — Mean |SHAP| (BI-35)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, "bi35_shap_feature_importance_bar.png"), dpi=150, bbox_inches="tight")
    plt.close()
    logger.info("SHAP plots saved ✅")

    # ── Tier distribution pie ─────────────────────────────────────────────────
    colors = {"Critical Risk": "#ef4444", "Moderate Risk": "#f59e0b", "Safe": "#22c55e"}
    fig, ax = plt.subplots(figsize=(6, 6))
    tc = pred_df["risk_tier"].value_counts()
    ax.pie(tc.values, labels=tc.index, autopct="%1.1f%%",
           colors=[colors[k] for k in tc.index], startangle=90)
    ax.set_title("Student Risk Tier Distribution (BI-35)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES_DIR, "bi35_risk_tier_distribution.png"), dpi=150)
    plt.close()

    # ── Report ────────────────────────────────────────────────────────────────
    report = {
        "task": "BI-35",
        "total_scored": len(pred_df),
        "threshold_used": float(threshold),
        "tier_distribution": tier_counts.to_dict(),
        "intervention_required": int((pred_df["risk_score"] >= threshold).sum()),
        "predictions_csv": pred_path,
        "shap_plots": [
            os.path.join(FIGURES_DIR, "bi35_shap_summary_beeswarm.png"),
            os.path.join(FIGURES_DIR, "bi35_shap_feature_importance_bar.png"),
        ]
    }
    with open(os.path.join(REPORTS_DIR, "bi35_predictions_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("BI-35 DONE ✅")

if __name__ == "__main__":
    main()
