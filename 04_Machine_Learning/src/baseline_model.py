"""
Baseline Model Training & Evaluation Pipeline (Dummy vs Logistic Regression).
Task ID: BI-16 (Day 3)
Component: 04_Machine_Learning/src/baseline_model.py
"""

import json
import logging
from pathlib import Path
from typing import Dict, Tuple

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from feature_engineering import (
    FORBIDDEN_LEAKAGE_COLUMNS,
    METADATA_AND_TARGET_COLUMNS,
    get_feature_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BaselineModel")

RANDOM_STATE = 42
INTERVENTION_THRESHOLD = 0.40


def build_preprocessor(X_train: pd.DataFrame) -> ColumnTransformer:
    """Builds a leak-free ColumnTransformer fitted only on training data."""
    numeric_cols = X_train.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = [c for c in X_train.columns if c not in numeric_cols]

    numeric_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, numeric_cols),
            ("cat", categorical_pipe, categorical_cols),
        ],
        remainder="drop",
    )


def evaluate_binary_predictions(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.50,
) -> Dict[str, float]:
    """Computes standard classification metrics at a given probability threshold."""
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "threshold": float(threshold),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
        "pr_auc": round(float(average_precision_score(y_true, y_prob)), 4),
    }


def save_baseline_figures(
    y_test: pd.Series,
    dummy_prob: np.ndarray,
    lr_prob: np.ndarray,
    lr_pipeline: Pipeline,
    figures_dir: Path,
) -> None:
    """Generates ROC, PR, Confusion Matrix, and Feature Coefficient charts."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. ROC Curve
    fpr_lr, tpr_lr, _ = roc_curve(y_test, lr_prob)
    fpr_dum, tpr_dum, _ = roc_curve(y_test, dummy_prob)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(fpr_lr, tpr_lr, label=f"Logistic Regression (AUC = {roc_auc_score(y_test, lr_prob):.3f})", lw=2)
    ax.plot(fpr_dum, tpr_dum, linestyle="--", label=f"Dummy Classifier (AUC = {roc_auc_score(y_test, dummy_prob):.3f})")
    ax.set_title("Baseline ROC Curve (Day 28 Features)", fontweight="bold")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(figures_dir / "baseline_roc_curve.png", dpi=110)
    plt.close(fig)

    # 2. Precision-Recall Curve
    prec, rec, _ = precision_recall_curve(y_test, lr_prob)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.plot(rec, prec, lw=2, color="#8e44ad", label=f"Logistic Regression (PR-AUC = {average_precision_score(y_test, lr_prob):.3f})")
    ax.axhline(y_test.mean(), linestyle="--", color="gray", label=f"Baseline Prevalence ({y_test.mean():.3f})")
    ax.set_title("Baseline Precision-Recall Curve", fontweight="bold")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.legend(loc="lower left")
    plt.tight_layout()
    plt.savefig(figures_dir / "baseline_pr_curve.png", dpi=110)
    plt.close(fig)

    # 3. Confusion Matrices (0.50 vs 0.40)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, thr, title in [
        (axes[0], 0.50, "Standard Threshold (0.50)"),
        (axes[1], INTERVENTION_THRESHOLD, f"Early Warning Threshold ({INTERVENTION_THRESHOLD:.2f})"),
    ]:
        cm = confusion_matrix(y_test, (lr_prob >= thr).astype(int))
        sns.heatmap(cm, annot=True, fmt=",d", cmap="Purples", cbar=False, ax=ax,
                    xticklabels=["Pred Safe (0)", "Pred At-Risk (1)"],
                    yticklabels=["Actual Safe (0)", "Actual At-Risk (1)"])
        ax.set_title(title, fontweight="bold")
    plt.tight_layout()
    plt.savefig(figures_dir / "baseline_confusion_matrix.png", dpi=110)
    plt.close(fig)

    # 4. Top Logistic Regression Coefficients
    preprocessor = lr_pipeline.named_steps["preprocessor"]
    clf = lr_pipeline.named_steps["classifier"]
    feature_names = preprocessor.get_feature_names_out()
    coefs = clf.coef_[0]
    coef_df = pd.DataFrame({"feature": feature_names, "coef": coefs})
    coef_df["abs_coef"] = coef_df["coef"].abs()
    top_coef = coef_df.sort_values("abs_coef", ascending=False).head(15).sort_values("coef")

    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = ["#27ae60" if c < 0 else "#c0392b" for c in top_coef["coef"]]
    ax.barh(top_coef["feature"], top_coef["coef"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_title("Top 15 Logistic Regression Coefficients (Log-Odds)", fontweight="bold")
    ax.set_xlabel("Coefficient (+ Increases Risk, - Reduces Risk)")
    plt.tight_layout()
    plt.savefig(figures_dir / "baseline_feature_coefficients.png", dpi=110)
    plt.close(fig)


def run_baseline_pipeline(
    feature_matrix_path: Path,
    interim_path: Path,
    models_dir: Path,
    reports_dir: Path,
    random_state: int = RANDOM_STATE,
) -> Tuple[Pipeline, Pipeline, Dict]:
    """Trains Dummy and Logistic Regression baselines on Day 28 features."""
    df = pd.read_csv(feature_matrix_path)

    # Save interim enrollment-level baseline features snapshot
    interim_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(interim_path, index=False)

    feature_cols = get_feature_columns(df)
    assert not (set(feature_cols) & FORBIDDEN_LEAKAGE_COLUMNS), "Leakage columns detected in X!"
    assert not (set(feature_cols) & METADATA_AND_TARGET_COLUMNS), "Metadata/Target columns in X!"

    X = df[feature_cols].copy()
    y = df["target_at_risk"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=random_state
    )

    # Dummy Classifier (most_frequent)
    dummy_pipe = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(X_train)),
            ("classifier", DummyClassifier(strategy="most_frequent", random_state=random_state)),
        ]
    )
    dummy_pipe.fit(X_train, y_train)
    dummy_prob = dummy_pipe.predict_proba(X_test)[:, 1]

    # Logistic Regression Baseline
    lr_pipe = Pipeline(
        steps=[
            ("preprocessor", build_preprocessor(X_train)),
            ("classifier", LogisticRegression(max_iter=1000, random_state=random_state)),
        ]
    )
    lr_pipe.fit(X_train, y_train)
    lr_prob = lr_pipe.predict_proba(X_test)[:, 1]

    metrics = {
        "dataset": {
            "total_rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "n_features": int(len(feature_cols)),
            "at_risk_rate": round(float(y.mean()), 4),
            "random_state": random_state,
        },
        "dummy_most_frequent": evaluate_binary_predictions(y_test.values, dummy_prob, threshold=0.50),
        "logistic_regression_thr_0_50": evaluate_binary_predictions(y_test.values, lr_prob, threshold=0.50),
        "logistic_regression_thr_0_40": evaluate_binary_predictions(y_test.values, lr_prob, threshold=INTERVENTION_THRESHOLD),
    }

    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(dummy_pipe, models_dir / "baseline_dummy_classifier.joblib")
    joblib.dump(lr_pipe, models_dir / "baseline_logistic_regression.joblib")

    reports_dir.mkdir(parents=True, exist_ok=True)
    with open(reports_dir / "baseline_model_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    save_baseline_figures(y_test, dummy_prob, lr_prob, lr_pipe, reports_dir / "figures")
    logger.info("Baseline metrics: %s", json.dumps(metrics["logistic_regression_thr_0_50"]))
    logger.info("Baseline (thr=0.40): %s", json.dumps(metrics["logistic_regression_thr_0_40"]))
    return dummy_pipe, lr_pipe, metrics


if __name__ == "__main__":
    ml_dir = Path(__file__).resolve().parent.parent
    run_baseline_pipeline(
        feature_matrix_path=ml_dir / "data" / "processed" / "day28_feature_matrix.csv",
        interim_path=ml_dir / "data" / "interim" / "baseline_features.csv",
        models_dir=ml_dir / "models",
        reports_dir=ml_dir / "reports",
    )
