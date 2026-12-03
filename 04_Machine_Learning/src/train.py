"""
Student-Grouped Cross-Validation (GroupKFold) & Final Model Selection Pipeline.
Task ID: BI-28 (Day 5)
Component: 04_Machine_Learning/src/train.py
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from lightgbm import LGBMClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from baseline_model import (
    INTERVENTION_THRESHOLD,
    RANDOM_STATE,
    build_preprocessor,
    evaluate_binary_predictions,
)
from feature_engineering import (
    DAY_28_CUTOFF,
    FORBIDDEN_LEAKAGE_COLUMNS,
    METADATA_AND_TARGET_COLUMNS,
    get_feature_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("FinalModelSelection")


def assign_risk_tier(prob: float) -> str:
    """Maps risk_probability to unified project risk tiers (aligned with inference.py & Power BI)."""
    if prob >= 0.70:
        return "Critical Risk"
    if prob >= INTERVENTION_THRESHOLD:
        return "Moderate Risk"
    return "Safe / Low Risk"


def get_shortlisted_models(scale_pos_weight: float, random_state: int = RANDOM_STATE) -> Dict[str, object]:
    """Shortlisted models from BI-22 evaluated under strict student-level GroupKFold."""
    return {
        "GradientBoosting": GradientBoostingClassifier(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=4,
            random_state=random_state,
        ),
        "XGBoost": XGBClassifier(
            n_estimators=250,
            learning_rate=0.05,
            max_depth=5,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            n_jobs=-1,
            random_state=random_state,
        ),
        "LightGBM": LGBMClassifier(
            n_estimators=300,
            learning_rate=0.04,
            max_depth=6,
            num_leaves=31,
            class_weight="balanced",
            random_state=random_state,
            verbose=-1,
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=250,
            max_depth=12,
            min_samples_leaf=10,
            class_weight="balanced",
            n_jobs=-1,
            random_state=random_state,
        ),
    }


def save_final_model_figures(
    y: pd.Series,
    oof_probs: np.ndarray,
    model_name: str,
    figures_dir: Path,
    threshold: float = INTERVENTION_THRESHOLD,
) -> None:
    """Saves OOF Confusion Matrix and ROC/PR curves for the selected final model."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Confusion Matrix at 0.50 and 0.40
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, thr, label in [
        (axes[0], 0.50, f"{model_name} (thr=0.50)"),
        (axes[1], threshold, f"{model_name} Early Warning (thr={threshold:.2f})"),
    ]:
        cm = confusion_matrix(y, (oof_probs >= thr).astype(int))
        sns.heatmap(
            cm,
            annot=True,
            fmt=",d",
            cmap="Purples",
            cbar=False,
            ax=ax,
            xticklabels=["Pred Safe (0)", "Pred At-Risk (1)"],
            yticklabels=["Actual Safe (0)", "Actual At-Risk (1)"],
        )
        ax.set_title(label, fontweight="bold")
    plt.tight_layout()
    plt.savefig(figures_dir / "final_model_confusion_matrix.png", dpi=110)
    plt.close(fig)

    # 2. OOF ROC and PR Curves
    fpr, tpr, _ = roc_curve(y, oof_probs)
    prec, rec, _ = precision_recall_curve(y, oof_probs)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))

    axes[0].plot(fpr, tpr, lw=2, color="#6c3483", label=f"OOF ROC-AUC = {roc_auc_score(y, oof_probs):.4f}")
    axes[0].plot([0, 1], [0, 1], "k--", lw=1)
    axes[0].set_title(f"{model_name} — GroupKFold OOF ROC Curve", fontweight="bold")
    axes[0].set_xlabel("False Positive Rate")
    axes[0].set_ylabel("True Positive Rate (Recall)")
    axes[0].legend(loc="lower right")

    axes[1].plot(rec, prec, lw=2, color="#1f618d", label=f"OOF PR-AUC = {average_precision_score(y, oof_probs):.4f}")
    axes[1].axhline(y.mean(), linestyle="--", color="gray", label=f"Prevalence ({y.mean():.3f})")
    axes[1].set_title(f"{model_name} — GroupKFold OOF PR Curve", fontweight="bold")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].legend(loc="lower left")

    plt.tight_layout()
    plt.savefig(figures_dir / "final_model_oof_roc_pr.png", dpi=110)
    plt.close(fig)


def run_groupkfold_selection(
    feature_matrix_path: Path,
    predictions_out_path: Path,
    models_dir: Path,
    reports_dir: Path,
    n_splits: int = 5,
    random_state: int = RANDOM_STATE,
) -> Tuple[str, Pipeline, pd.DataFrame, Dict]:
    """
    Evaluates shortlisted models using GroupKFold grouped by id_student,
    selects the best balanced Early Warning model, saves the production pipeline,
    and generates predictions_day28.csv.
    """
    df = pd.read_csv(feature_matrix_path)
    feature_cols = get_feature_columns(df)

    assert not (set(feature_cols) & FORBIDDEN_LEAKAGE_COLUMNS), "Leakage column detected!"
    assert not (set(feature_cols) & METADATA_AND_TARGET_COLUMNS), "Metadata/Target in X!"

    X = df[feature_cols].copy()
    y = df["target_at_risk"].astype(int)
    groups = df["id_student"]

    gkf = GroupKFold(n_splits=n_splits)
    scale_pos_weight = round(float((y == 0).sum()) / max(float((y == 1).sum()), 1.0), 4)
    candidates = get_shortlisted_models(scale_pos_weight=scale_pos_weight, random_state=random_state)

    cv_results: List[Dict] = []
    oof_store: Dict[str, np.ndarray] = {}

    for name, clf_proto in candidates.items():
        oof_probs = np.zeros(len(df))
        for fold, (tr_idx, va_idx) in enumerate(gkf.split(X, y, groups=groups)):
            train_students = set(groups.iloc[tr_idx])
            val_students = set(groups.iloc[va_idx])
            assert len(train_students.intersection(val_students)) == 0, (
                f"Student identity leakage detected in fold {fold}!"
            )

            pipe = Pipeline(
                steps=[
                    ("preprocessor", build_preprocessor(X.iloc[tr_idx])),
                    ("classifier", clf_proto),
                ]
            )
            pipe.fit(X.iloc[tr_idx], y.iloc[tr_idx])
            oof_probs[va_idx] = pipe.predict_proba(X.iloc[va_idx])[:, 1]

        oof_store[name] = oof_probs
        m_050 = evaluate_binary_predictions(y.values, oof_probs, threshold=0.50)
        m_040 = evaluate_binary_predictions(y.values, oof_probs, threshold=INTERVENTION_THRESHOLD)
        cm_040 = confusion_matrix(y, (oof_probs >= INTERVENTION_THRESHOLD).astype(int))
        cv_results.append(
            {
                "model": name,
                "oof_roc_auc": m_040["roc_auc"],
                "oof_pr_auc": m_040["pr_auc"],
                "recall_at_0_40": m_040["recall"],
                "precision_at_0_40": m_040["precision"],
                "f1_at_0_40": m_040["f1"],
                "accuracy_at_0_40": m_040["accuracy"],
                "f1_at_0_50": m_050["f1"],
                "accuracy_at_0_50": m_050["accuracy"],
                "tn_0_40": int(cm_040[0, 0]),
                "fp_0_40": int(cm_040[0, 1]),
                "fn_0_40": int(cm_040[1, 0]),
                "tp_0_40": int(cm_040[1, 1]),
            }
        )
        logger.info(
            "[GroupKFold %s] OOF AUC=%.4f | PR-AUC=%.4f | Recall@0.40=%.4f | Prec@0.40=%.4f | F1@0.40=%.4f",
            name, m_040["roc_auc"], m_040["pr_auc"], m_040["recall"], m_040["precision"], m_040["f1"],
        )

    cv_df = pd.DataFrame(cv_results).sort_values(
        by=["f1_at_0_40", "oof_roc_auc"], ascending=False
    ).reset_index(drop=True)
    best_name = str(cv_df.iloc[0]["model"])
    best_oof = oof_store[best_name]

    # Fit final production pipeline on full Day 28 matrix for deployment scoring
    final_clf = get_shortlisted_models(scale_pos_weight=scale_pos_weight, random_state=random_state)[best_name]
    final_pipeline = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(X)),
            ("classifier", final_clf),
        ]
    )
    final_pipeline.fit(X, y)

    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_pipeline, models_dir / "final_risk_model.joblib")
    joblib.dump(final_pipeline, models_dir / "early_warning_model.joblib")

    # Generate predictions_day28.csv using OOF probabilities (leak-free historical scoring)
    predictions_df = pd.DataFrame(
        {
            "id_student": df["id_student"].astype(int),
            "code_module": df["code_module"].astype(str),
            "code_presentation": df["code_presentation"].astype(str),
            "cutoff_day": DAY_28_CUTOFF,
            "predicted_class": (best_oof >= INTERVENTION_THRESHOLD).astype(int),
            "risk_probability": np.round(best_oof, 4),
            "risk_tier": [assign_risk_tier(p) for p in best_oof],
            "requires_intervention": (best_oof >= INTERVENTION_THRESHOLD).astype(int),
        }
    )
    assert predictions_df["risk_probability"].between(0.0, 1.0).all()
    assert predictions_df["risk_probability"].notnull().all()

    predictions_out_path.parent.mkdir(parents=True, exist_ok=True)
    predictions_df.to_csv(predictions_out_path, index=False)

    reports_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "n_splits": n_splits,
        "group_key": "id_student",
        "unique_students": int(groups.nunique()),
        "total_enrollments": int(len(df)),
        "selected_model": best_name,
        "intervention_threshold": INTERVENTION_THRESHOLD,
        "cv_comparison": cv_results,
    }
    with open(reports_dir / "final_model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    save_final_model_figures(y, best_oof, best_name, reports_dir / "figures", threshold=INTERVENTION_THRESHOLD)
    logger.info("Selected Final Model: %s | Saved predictions to %s", best_name, predictions_out_path)
    return best_name, final_pipeline, predictions_df, payload


if __name__ == "__main__":
    ml_dir = Path(__file__).resolve().parent.parent
    run_groupkfold_selection(
        feature_matrix_path=ml_dir / "data" / "processed" / "day28_feature_matrix.csv",
        predictions_out_path=ml_dir / "data" / "processed" / "predictions_day28.csv",
        models_dir=ml_dir / "models",
        reports_dir=ml_dir / "reports",
    )
