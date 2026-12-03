"""
Inference & SHAP Explainability Script for Real-Time / Batch Student Risk Scoring.
Task ID: BI-31 (Day 6)
Component: 04_Machine_Learning/src/inference.py
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from baseline_model import INTERVENTION_THRESHOLD
from feature_engineering import DAY_28_CUTOFF, get_feature_columns

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("Inference")

MODEL_VERSION = "lightgbm_day28_v1"


def assign_risk_tier(prob: float) -> str:
    """Maps risk_probability to unified project risk tiers."""
    if prob >= 0.70:
        return "Critical Risk"
    if prob >= INTERVENTION_THRESHOLD:
        return "Moderate Risk"
    return "Safe / Low Risk"


def score_student(
    features_dict: dict,
    model_path: str = "04_Machine_Learning/models/final_risk_model.joblib",
) -> dict:
    """
    Scores a single student enrollment, returning probability, predicted_class,
    risk_tier, and requires_intervention.
    """
    model = joblib.load(model_path)
    df = pd.DataFrame([features_dict])

    prob = float(model.predict_proba(df)[0, 1])
    tier = assign_risk_tier(prob)
    requires_intervention = bool(prob >= INTERVENTION_THRESHOLD)

    return {
        "predicted_class": "At-Risk" if requires_intervention else "Successful",
        "risk_probability": round(prob, 4),
        "risk_tier": tier,
        "requires_intervention": requires_intervention,
    }


def _clean_feature_name(raw_name: str) -> str:
    return raw_name.replace("num__", "").replace("cat__", "")


def compute_shap_top_reasons(
    pipeline,
    X: pd.DataFrame,
    top_k: int = 3,
    figure_out_path: Optional[Path] = None,
) -> List[str]:
    """
    Computes per-enrollment top-K SHAP drivers using TreeExplainer on the
    fitted classifier inside the sklearn Pipeline.
    """
    preprocessor = pipeline.named_steps["preprocessor"]
    clf = pipeline.named_steps["classifier"]

    X_trans = preprocessor.transform(X)
    feature_names = [_clean_feature_name(n) for n in preprocessor.get_feature_names_out()]

    explainer = shap.TreeExplainer(clf)
    shap_vals = explainer.shap_values(X_trans)

    # LightGBM binary TreeExplainer may return list [class0, class1] or 2D array for class 1
    if isinstance(shap_vals, list):
        shap_matrix = np.asarray(shap_vals[1])
    elif np.asarray(shap_vals).ndim == 3:
        shap_matrix = np.asarray(shap_vals)[:, :, 1]
    else:
        shap_matrix = np.asarray(shap_vals)

    if figure_out_path is not None:
        figure_out_path.parent.mkdir(parents=True, exist_ok=True)
        mean_abs = np.abs(shap_matrix).mean(axis=0)
        top_idx = np.argsort(mean_abs)[-15:]
        fig, ax = plt.subplots(figsize=(9, 5.5))
        ax.barh([feature_names[i] for i in top_idx], mean_abs[top_idx], color="#6c3483")
        ax.set_title("Global SHAP Feature Importance (Day 28 Final Model)", fontweight="bold")
        ax.set_xlabel("Mean |SHAP Value| (Impact on At-Risk Prediction)")
        plt.tight_layout()
        plt.savefig(figure_out_path, dpi=110)
        plt.close(fig)

    reasons_list: List[str] = []
    for row_vals in shap_matrix:
        top_indices = np.argsort(np.abs(row_vals))[::-1][:top_k]
        parts = [f"{feature_names[idx]} ({row_vals[idx]:+.2f})" for idx in top_indices]
        reasons_list.append("; ".join(parts)[:300])
    return reasons_list


def build_sql_predictions_dataframe(
    feature_matrix_df: pd.DataFrame,
    predictions_df: pd.DataFrame,
    pipeline,
    model_version: str = MODEL_VERSION,
    shap_figure_path: Optional[Path] = None,
) -> pd.DataFrame:
    """
    Constructs the validated ML_Predictions DataFrame ready for SQL Server export.
    """
    feature_cols = get_feature_columns(feature_matrix_df)
    X = feature_matrix_df[feature_cols].copy()

    reasons = compute_shap_top_reasons(pipeline, X, top_k=3, figure_out_path=shap_figure_path)

    probs = predictions_df["risk_probability"].astype(float).round(4)
    assert probs.notnull().all(), "NULL detected in risk_probability!"
    assert probs.between(0.0, 1.0).all(), "risk_probability out of [0, 1] bounds!"

    created_at = pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M:%S")

    sql_df = pd.DataFrame(
        {
            "id_student": predictions_df["id_student"].astype(int),
            "code_module": predictions_df["code_module"].astype(str),
            "code_presentation": predictions_df["code_presentation"].astype(str),
            "cutoff_day": DAY_28_CUTOFF,
            "predicted_class": np.where(probs >= INTERVENTION_THRESHOLD, "At-Risk", "Successful"),
            "risk_probability": probs,
            "risk_tier": [assign_risk_tier(p) for p in probs],
            "requires_intervention": (probs >= INTERVENTION_THRESHOLD).astype(int),
            "top_reasons": reasons,
            "model_version": model_version,
            "created_at": created_at,
        }
    )

    assert len(sql_df) == len(feature_matrix_df), "Row count mismatch with feature matrix!"
    assert sql_df.duplicated(subset=["id_student", "code_module", "code_presentation"]).sum() == 0, (
        "Duplicate primary key detected in ML_Predictions!"
    )
    return sql_df
