"""
Multi-Model Evaluation Suite (Random Forest, Gradient Boosting, XGBoost, LightGBM).
Task ID: BI-22 (Day 4)
Component: 04_Machine_Learning/src/model_evaluation.py
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from lightgbm import LGBMClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from baseline_model import (
    INTERVENTION_THRESHOLD,
    RANDOM_STATE,
    build_preprocessor,
    evaluate_binary_predictions,
)
from feature_engineering import (
    FORBIDDEN_LEAKAGE_COLUMNS,
    METADATA_AND_TARGET_COLUMNS,
    get_feature_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ModelEvaluation")


def get_candidate_models(scale_pos_weight: float = 1.0, random_state: int = RANDOM_STATE) -> Dict[str, object]:
    """Returns configured candidate classifiers for Day 28 risk prediction."""
    return {
        "LogisticRegression": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=random_state
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=250,
            max_depth=12,
            min_samples_leaf=10,
            class_weight="balanced",
            n_jobs=-1,
            random_state=random_state,
        ),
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
    }


def save_comparison_figures(
    y_test: pd.Series,
    model_probs: Dict[str, np.ndarray],
    summary_df: pd.DataFrame,
    figures_dir: Path,
    threshold: float = INTERVENTION_THRESHOLD,
) -> None:
    """Generates ROC comparison, Confusion Matrices grid, and Metrics bar chart."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")

    # 1. Overlaid ROC Curves
    fig, ax = plt.subplots(figsize=(8, 5.5))
    for name, probs in model_probs.items():
        fpr, tpr, _ = roc_curve(y_test, probs)
        auc_val = roc_auc_score(y_test, probs)
        ax.plot(fpr, tpr, lw=2, label=f"{name} (AUC = {auc_val:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.6)
    ax.set_title("Model Comparison — ROC Curves (Day 28 Test Set)", fontweight="bold")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Recall)")
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(figures_dir / "model_comparison_roc_pr.png", dpi=110)
    plt.close(fig)

    # 2. Side-by-Side Confusion Matrices at Early Warning Threshold (0.40)
    n_models = len(model_probs)
    fig, axes = plt.subplots(1, n_models, figsize=(4.2 * n_models, 4))
    if n_models == 1:
        axes = [axes]
    for ax, (name, probs) in zip(axes, model_probs.items()):
        cm = confusion_matrix(y_test, (probs >= threshold).astype(int))
        sns.heatmap(
            cm,
            annot=True,
            fmt=",d",
            cmap="Purples",
            cbar=False,
            ax=ax,
            xticklabels=["Pred 0", "Pred 1"],
            yticklabels=["Actual 0", "Actual 1"],
        )
        ax.set_title(f"{name}\n(thr={threshold:.2f})", fontweight="bold", fontsize=10)
    plt.tight_layout()
    plt.savefig(figures_dir / "model_comparison_confusion_matrices.png", dpi=110)
    plt.close(fig)

    # 3. Bar chart of Recall, Precision, F1, ROC-AUC (thr=0.40)
    thr_df = summary_df[summary_df["threshold"] == threshold].copy()
    melted = thr_df.melt(
        id_vars="model",
        value_vars=["recall", "precision", "f1", "roc_auc"],
        var_name="metric",
        value_name="score",
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=melted, x="model", y="score", hue="metric", ax=ax, palette="Set2")
    ax.set_ylim(0.5, 1.0)
    ax.set_title(f"Model Metrics Comparison (Early Warning Threshold = {threshold:.2f})", fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("Score")
    ax.legend(title="Metric", loc="lower right")
    plt.tight_layout()
    plt.savefig(figures_dir / "model_comparison_metrics_bar.png", dpi=110)
    plt.close(fig)


def run_model_evaluation(
    feature_matrix_path: Path,
    reports_dir: Path,
    random_state: int = RANDOM_STATE,
) -> Tuple[pd.DataFrame, Dict]:
    """Trains and evaluates multiple classifiers on the isolated Day 28 Test Set."""
    df = pd.read_csv(feature_matrix_path)
    feature_cols = get_feature_columns(df)

    assert not (set(feature_cols) & FORBIDDEN_LEAKAGE_COLUMNS), "Leakage column detected!"
    assert not (set(feature_cols) & METADATA_AND_TARGET_COLUMNS), "Metadata/Target in X!"

    X = df[feature_cols].copy()
    y = df["target_at_risk"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=random_state
    )

    neg_count = int((y_train == 0).sum())
    pos_count = int((y_train == 1).sum())
    scale_pos_weight = round(neg_count / max(pos_count, 1), 4)

    models = get_candidate_models(scale_pos_weight=scale_pos_weight, random_state=random_state)
    rows: List[Dict] = []
    test_probs_map: Dict[str, np.ndarray] = {}

    for name, clf in models.items():
        pipe = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor(X_train)),
                ("classifier", clf),
            ]
        )
        pipe.fit(X_train, y_train)

        train_prob = pipe.predict_proba(X_train)[:, 1]
        test_prob = pipe.predict_proba(X_test)[:, 1]
        test_probs_map[name] = test_prob

        train_auc = round(float(roc_auc_score(y_train, train_prob)), 4)
        for thr in (0.50, INTERVENTION_THRESHOLD):
            m = evaluate_binary_predictions(y_test.values, test_prob, threshold=thr)
            cm = confusion_matrix(y_test, (test_prob >= thr).astype(int))
            tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
            rows.append(
                {
                    "model": name,
                    **m,
                    "train_roc_auc": train_auc,
                    "auc_gap": round(train_auc - m["roc_auc"], 4),
                    "tn": tn,
                    "fp": fp,
                    "fn": fn,
                    "tp": tp,
                }
            )
            logger.info(
                "%s (thr=%.2f): AUC=%.4f (Train=%.4f), Recall=%.4f, Prec=%.4f, F1=%.4f",
                name, thr, m["roc_auc"], train_auc, m["recall"], m["precision"], m["f1"],
            )

    summary_df = pd.DataFrame(rows)
    reports_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "test_rows": int(len(X_test)),
        "train_rows": int(len(X_train)),
        "n_features": int(len(feature_cols)),
        "scale_pos_weight": scale_pos_weight,
        "results": rows,
    }
    with open(reports_dir / "model_comparison_metrics.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)

    save_comparison_figures(
        y_test, test_probs_map, summary_df, reports_dir / "figures", threshold=INTERVENTION_THRESHOLD
    )
    return summary_df, payload


if __name__ == "__main__":
    ml_dir = Path(__file__).resolve().parent.parent
    run_model_evaluation(
        feature_matrix_path=ml_dir / "data" / "processed" / "day28_feature_matrix.csv",
        reports_dir=ml_dir / "reports",
    )
