"""
Enterprise Baseline Model Pipeline (Dummy Classifier & Logistic Regression)
Author: Febronio (Machine Learning Engineer)
Task ID: BI-17 (Day 3 Deliverable)
Component: 04_Machine_Learning/src/baseline_model.py

Objective:
- Construct enrollment-level training dataset with Pre-Day 28 features
- Apply rigorous 80/20 Stratified Train/Test split with zero data leakage
- Train and evaluate Dummy and Logistic Regression Baseline Classifiers
- Export baseline feature matrix, model artifacts, and evaluation report
"""

import os
import sys
import json
import logging
from typing import Dict, Any, Tuple, List, Optional

import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split, StratifiedKFold, GroupKFold
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    classification_report,
    roc_curve,
    precision_recall_curve
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("BaselineModel")

# Paths Configuration
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROCESSED_DATA_PATH = os.path.join(BASE_DIR, "04_Machine_Learning", "data", "processed", "day28_feature_matrix.csv")
INTERIM_DATA_DIR = os.path.join(BASE_DIR, "data", "interim")
ML_INTERIM_DATA_DIR = os.path.join(BASE_DIR, "04_Machine_Learning", "data", "interim")
INTERIM_CSV_PATH = os.path.join(INTERIM_DATA_DIR, "baseline_features.csv")
ML_INTERIM_CSV_PATH = os.path.join(ML_INTERIM_DATA_DIR, "baseline_features.csv")

MODELS_DIR = os.path.join(BASE_DIR, "04_Machine_Learning", "models")
REPORTS_DIR = os.path.join(BASE_DIR, "04_Machine_Learning", "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")

# Constants
RANDOM_STATE = 42
TEST_SIZE = 0.20
DEFAULT_THRESHOLD = 0.50
INTERVENTION_THRESHOLD = 0.40

# Forbidden leakage columns
FORBIDDEN_LEAKAGE_COLUMNS = {
    "date_unregistration",
    "unregistration_date",
    "unregistered",
    "is_withdrawn"
}

IDENTIFIER_COLUMNS = ["id_student", "code_module", "code_presentation"]
TARGET_COLUMNS = ["final_result", "raw_final_result", "target_at_risk"]


def load_and_prepare_baseline_features(
    source_path: str = PROCESSED_DATA_PATH,
    export_interim: bool = True
) -> pd.DataFrame:
    """
    Loads the Day 28 processed feature matrix, verifies absence of future leakage,
    and exports the baseline feature matrix to data/interim/baseline_features.csv.
    """
    logger.info(f"Loading Day 28 feature matrix from: {source_path}")
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Source file not found at: {source_path}")

    df = pd.read_csv(source_path)
    logger.info(f"Loaded dataset shape: {df.shape} ({len(df):,} enrollments)")

    # 1. Assert Target integrity
    assert "target_at_risk" in df.columns, "target_at_risk column missing!"
    target_counts = df["target_at_risk"].value_counts().to_dict()
    logger.info(f"Target distribution: At-Risk (1) = {target_counts.get(1, 0):,}, Successful (0) = {target_counts.get(0, 0):,}")
    
    # Verify binary 0/1 only
    unique_targets = set(df["target_at_risk"].unique())
    assert unique_targets.issubset({0, 1}), f"Unexpected target values: {unique_targets}"

    # 2. Assert Zero Data Leakage: No date_unregistration or variant in columns
    leakage_present = [c for c in df.columns if c in FORBIDDEN_LEAKAGE_COLUMNS or "unreg" in c.lower()]
    assert len(leakage_present) == 0, f"DATA LEAKAGE DETECTED! Forbidden columns found: {leakage_present}"

    # 3. Export to data/interim/baseline_features.csv
    if export_interim:
        os.makedirs(INTERIM_DATA_DIR, exist_ok=True)
        os.makedirs(ML_INTERIM_DATA_DIR, exist_ok=True)
        
        df.to_csv(INTERIM_CSV_PATH, index=False)
        df.to_csv(ML_INTERIM_CSV_PATH, index=False)
        logger.info(f"Exported baseline features to: {INTERIM_CSV_PATH} and {ML_INTERIM_CSV_PATH}")

    return df


def split_features_and_target(
    df: pd.DataFrame
) -> Tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """
    Splits the enrollment DataFrame into:
    - X: Feature matrix excluding identifiers, raw final results, and target
    - y: Binary target series (0/1)
    - meta: Metadata containing id_student, code_module, code_presentation
    """
    # Exclude all identifiers, target strings, and target itself from X
    cols_to_drop = list(set(IDENTIFIER_COLUMNS + TARGET_COLUMNS))
    feature_cols = [c for c in df.columns if c not in cols_to_drop]

    # Verify no target or leakage in feature_cols
    for forbidden in ["target", "final_result", "unreg", "withdrawn"]:
        leaked = [c for c in feature_cols if forbidden in c.lower()]
        assert len(leaked) == 0, f"Feature column leakage detected: {leaked}"

    X = df[feature_cols].copy()
    y = df["target_at_risk"].astype(int).copy()
    meta = df[IDENTIFIER_COLUMNS].copy()

    logger.info(f"Feature matrix X shape: {X.shape} ({len(feature_cols)} features)")
    logger.info(f"Target series y shape: {y.shape}")
    return X, y, meta


def perform_stratified_split(
    X: pd.DataFrame,
    y: pd.Series,
    meta: pd.DataFrame,
    test_size: float = TEST_SIZE,
    random_state: int = RANDOM_STATE
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.DataFrame, pd.DataFrame]:
    """
    Performs 80/20 Stratified Train/Test split.
    Ensures identical target class distribution between train and test sets.
    Preserves metadata alignment.
    """
    logger.info(f"Performing Stratified Train/Test Split (test_size={test_size}, random_state={random_state})...")

    indices = np.arange(len(df_len := X))
    train_idx, test_idx = train_test_split(
        indices,
        test_size=test_size,
        stratify=y,
        random_state=random_state
    )

    X_train, X_test = X.iloc[train_idx].copy(), X.iloc[test_idx].copy()
    y_train, y_test = y.iloc[train_idx].copy(), y.iloc[test_idx].copy()
    meta_train, meta_test = meta.iloc[train_idx].copy(), meta.iloc[test_idx].copy()

    # Verify proportions
    train_prop = y_train.mean()
    test_prop = y_test.mean()
    logger.info(f"Train set: {len(X_train):,} samples, At-Risk class proportion = {train_prop:.4f}")
    logger.info(f"Test set:  {len(X_test):,} samples, At-Risk class proportion = {test_prop:.4f}")
    assert abs(train_prop - test_prop) < 0.005, f"Stratification mismatch: train={train_prop}, test={test_prop}"

    return X_train, X_test, y_train, y_test, meta_train, meta_test


def build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    """
    Builds Scikit-learn ColumnTransformer:
    - Numerical features: SimpleImputer(median) + StandardScaler
    - Categorical features: SimpleImputer(Missing) + OneHotEncoder(drop='first', handle_unknown='ignore')
    """
    # Detect categorical vs numerical columns
    cat_cols = X.select_dtypes(include=["object", "string", "category"]).columns.tolist()
    num_cols = X.select_dtypes(include=[np.number]).columns.tolist()

    logger.info(f"Preprocessing {len(num_cols)} numerical features and {len(cat_cols)} categorical features.")

    num_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    cat_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="constant", fill_value="Missing")),
        ("onehot", OneHotEncoder(drop="first", handle_unknown="ignore", sparse_output=False))
    ])

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_transformer, num_cols),
            ("cat", cat_transformer, cat_cols)
        ],
        remainder="drop"
    )
    return preprocessor


def train_dummy_baselines(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    random_state: int = RANDOM_STATE
) -> Dict[str, DummyClassifier]:
    """
    Trains standard Dummy Classifiers:
    1. most_frequent: Predicts the majority class (1) for all samples
    2. stratified: Predicts classes proportionally to empirical distribution
    3. uniform: Predicts classes uniformly at random
    """
    dummies = {
        "most_frequent": DummyClassifier(strategy="most_frequent"),
        "stratified": DummyClassifier(strategy="stratified", random_state=random_state),
        "uniform": DummyClassifier(strategy="uniform", random_state=random_state)
    }

    for name, clf in dummies.items():
        clf.fit(X_train, y_train)
        logger.info(f"Dummy Classifier ({name}) fitted successfully.")

    return dummies


def train_logistic_regression_baseline(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    preprocessor: ColumnTransformer,
    class_weight: Optional[str] = "balanced",
    C: float = 1.0,
    random_state: int = RANDOM_STATE
) -> Pipeline:
    """
    Builds and fits an enterprise Logistic Regression baseline pipeline:
    - Preprocessing strictly fit on X_train (Zero Data Leakage)
    - Standard L2-penalized Logistic Regression with balanced class weights
    """
    logger.info(f"Fitting Logistic Regression Baseline (C={C}, class_weight={class_weight}, random_state={random_state})...")

    lr_pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(
            C=C,
            solver="lbfgs",
            max_iter=1000,
            class_weight=class_weight,
            random_state=random_state
        ))
    ])

    lr_pipeline.fit(X_train, y_train)
    logger.info("Logistic Regression Pipeline fitted successfully.")
    return lr_pipeline


def evaluate_model(
    model: Any,
    X: pd.DataFrame,
    y: pd.Series,
    threshold: float = DEFAULT_THRESHOLD,
    model_name: str = "Model"
) -> Dict[str, Any]:
    """
    Calculates comprehensive classification metrics for a given model and threshold.
    """
    # Check if model has predict_proba
    if hasattr(model, "predict_proba"):
        probs = model.predict_proba(X)[:, 1]
        preds = (probs >= threshold).astype(int)
        auc_roc = float(roc_auc_score(y, probs))
        pr_auc = float(average_precision_score(y, probs))
    else:
        preds = model.predict(X)
        probs = preds.astype(float)
        auc_roc = 0.50
        pr_auc = float(y.mean())

    cm = confusion_matrix(y, preds)
    tn, fp, fn, tp = cm.ravel()

    metrics = {
        "model_name": model_name,
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y, preds)),
        "balanced_accuracy": float(balanced_accuracy_score(y, preds)),
        "precision": float(precision_score(y, preds, zero_division=0)),
        "recall": float(recall_score(y, preds, zero_division=0)),
        "specificity": float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0,
        "f1_score": float(f1_score(y, preds, zero_division=0)),
        "roc_auc": float(auc_roc),
        "pr_auc": float(pr_auc),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp)
        },
        "total_samples": int(len(y))
    }
    return metrics


def evaluate_cross_validation(
    pipeline: Pipeline,
    X: pd.DataFrame,
    y: pd.Series,
    groups: Optional[pd.Series] = None,
    n_splits: int = 5,
    random_state: int = RANDOM_STATE
) -> Dict[str, Any]:
    """
    Runs 5-Fold Cross Validation comparing:
    1. StratifiedKFold (Enrolment level)
    2. GroupKFold (Student-ID level to test for student identity leakage)
    """
    logger.info(f"Running {n_splits}-Fold StratifiedKFold & GroupKFold Cross-Validation...")

    # 1. StratifiedKFold
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    skf_aucs, skf_recalls, skf_precisions = [], [], []

    for train_idx, val_idx in skf.split(X, y):
        X_tr, y_tr = X.iloc[train_idx], y.iloc[train_idx]
        X_va, y_va = X.iloc[val_idx], y.iloc[val_idx]
        
        # Clone and fit
        clf = Pipeline(steps=[
            ("preprocessor", build_preprocessor(X_tr)),
            ("classifier", LogisticRegression(
                C=1.0, max_iter=1000, class_weight="balanced", random_state=random_state
            ))
        ])
        clf.fit(X_tr, y_tr)
        probs = clf.predict_proba(X_va)[:, 1]
        preds = (probs >= DEFAULT_THRESHOLD).astype(int)
        
        skf_aucs.append(roc_auc_score(y_va, probs))
        skf_recalls.append(recall_score(y_va, preds))
        skf_precisions.append(precision_score(y_va, preds))

    results = {
        "stratified_cv": {
            "mean_auc": float(np.mean(skf_aucs)),
            "std_auc": float(np.std(skf_aucs)),
            "mean_recall": float(np.mean(skf_recalls)),
            "std_recall": float(np.std(skf_recalls)),
            "mean_precision": float(np.mean(skf_precisions)),
            "std_precision": float(np.std(skf_precisions))
        }
    }

    # 2. GroupKFold (on id_student)
    if groups is not None:
        gkf = GroupKFold(n_splits=n_splits)
        gkf_aucs, gkf_recalls, gkf_precisions = [], [], []

        for train_idx, val_idx in gkf.split(X, y, groups=groups):
            X_tr, y_tr = X.iloc[train_idx], y.iloc[train_idx]
            X_va, y_va = X.iloc[val_idx], y.iloc[val_idx]
            
            clf = Pipeline(steps=[
                ("preprocessor", build_preprocessor(X_tr)),
                ("classifier", LogisticRegression(
                    C=1.0, max_iter=1000, class_weight="balanced", random_state=random_state
                ))
            ])
            clf.fit(X_tr, y_tr)
            probs = clf.predict_proba(X_va)[:, 1]
            preds = (probs >= DEFAULT_THRESHOLD).astype(int)
            
            gkf_aucs.append(roc_auc_score(y_va, probs))
            gkf_recalls.append(recall_score(y_va, preds))
            gkf_precisions.append(precision_score(y_va, preds))

        results["group_cv"] = {
            "mean_auc": float(np.mean(gkf_aucs)),
            "std_auc": float(np.std(gkf_aucs)),
            "mean_recall": float(np.mean(gkf_recalls)),
            "std_recall": float(np.std(gkf_recalls)),
            "mean_precision": float(np.mean(gkf_precisions)),
            "std_precision": float(np.std(gkf_precisions))
        }
        logger.info(f"GroupKFold AUC: {results['group_cv']['mean_auc']:.4f} (+/- {results['group_cv']['std_auc']:.4f})")

    logger.info(f"StratifiedKFold AUC: {results['stratified_cv']['mean_auc']:.4f} (+/- {results['stratified_cv']['std_auc']:.4f})")
    return results


def extract_top_coefficients(
    lr_pipeline: Pipeline,
    top_n: int = 15
) -> pd.DataFrame:
    """
    Extracts and maps Logistic Regression coefficients back to feature names.
    Calculates Odds Ratios (exp(coef)) for business interpretability.
    """
    preprocessor = lr_pipeline.named_steps["preprocessor"]
    classifier = lr_pipeline.named_steps["classifier"]

    # Extract feature names from column transformer
    feature_names = []
    for name, trans, cols in preprocessor.transformers_:
        if name == "num":
            feature_names.extend(cols)
        elif name == "cat":
            ohe = trans.named_steps["onehot"]
            ohe_features = ohe.get_feature_names_out(cols)
            feature_names.extend(ohe_features)

    coefs = classifier.coef_[0]
    df_coef = pd.DataFrame({
        "feature": feature_names,
        "coefficient": coefs,
        "odds_ratio": np.exp(coefs),
        "abs_coefficient": np.abs(coefs)
    }).sort_values(by="abs_coefficient", ascending=False).reset_index(drop=True)

    logger.info(f"Extracted {len(df_coef)} feature coefficients.")
    return df_coef


def generate_baseline_diagnostic_plots(
    lr_pipeline: Pipeline,
    dummy_model: DummyClassifier,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    output_dir: str = FIGURES_DIR
) -> Dict[str, str]:
    """
    Generates and saves publication-quality evaluation figures:
    1. ROC Curves (Dummy vs Logistic Regression)
    2. Precision-Recall Curves
    3. Confusion Matrix (at tau=0.50 and tau=0.40)
    4. Top Feature Coefficients & Odds Ratios
    """
    os.makedirs(output_dir, exist_ok=True)
    plot_paths = {}

    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
    colors = {"primary": "#1f77b4", "secondary": "#ff7f0e", "danger": "#d62728", "success": "#2ca02c"}

    lr_probs = lr_pipeline.predict_proba(X_test)[:, 1]

    # --- 1. ROC Curves ---
    fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
    fpr_lr, tpr_lr, _ = roc_curve(y_test, lr_probs)
    auc_lr = roc_auc_score(y_test, lr_probs)

    ax.plot(fpr_lr, tpr_lr, color=colors["primary"], lw=2.5, label=f"Logistic Regression (AUC = {auc_lr:.4f})")
    ax.plot([0, 1], [0, 1], color="gray", lw=1.5, linestyle="--", label="Random Chance / Dummy (AUC = 0.5000)")
    
    # Mark threshold 0.40 and 0.50 points
    idx_50 = np.argmin(np.abs(_ - 0.50))
    idx_40 = np.argmin(np.abs(_ - 0.40))
    ax.scatter(fpr_lr[idx_50], tpr_lr[idx_50], color=colors["secondary"], s=100, zorder=5, label=f"Threshold = 0.50 (Recall={tpr_lr[idx_50]:.2f})")
    ax.scatter(fpr_lr[idx_40], tpr_lr[idx_40], color=colors["danger"], s=100, marker="^", zorder=5, label=f"Intervention Threshold = 0.40 (Recall={tpr_lr[idx_40]:.2f})")

    ax.set_title("ROC Curve — Baseline Model vs Dummy Classifier\nDay 28 Cutoff (Strict Zero Data Leakage)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("False Positive Rate (1 - Specificity)", fontsize=11)
    ax.set_ylabel("True Positive Rate (Recall / Sensitivity)", fontsize=11)
    ax.legend(loc="lower right", frameon=True)
    ax.set_xlim([-0.02, 1.02])
    ax.set_ylim([-0.02, 1.02])
    plt.tight_layout()

    roc_path = os.path.join(output_dir, "baseline_roc_curve.png")
    fig.savefig(roc_path)
    plt.close(fig)
    plot_paths["roc_curve"] = roc_path

    # --- 2. Precision-Recall Curve ---
    fig, ax = plt.subplots(figsize=(8, 6), dpi=150)
    prec_lr, rec_lr, pr_thresh = precision_recall_curve(y_test, lr_probs)
    pr_auc_lr = average_precision_score(y_test, lr_probs)
    no_skill = y_test.mean()

    ax.plot(rec_lr, prec_lr, color="#2ca02c", lw=2.5, label=f"Logistic Regression (PR-AUC = {pr_auc_lr:.4f})")
    ax.axhline(no_skill, color="gray", linestyle="--", lw=1.5, label=f"No Skill / Baseline ({no_skill:.4f})")
    ax.set_title("Precision-Recall Curve — Baseline Model\nPrioritizing High Recall for At-Risk Students", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Recall (Coverage of At-Risk Students)", fontsize=11)
    ax.set_ylabel("Precision (Accuracy of At-Risk Flags)", fontsize=11)
    ax.legend(loc="lower left", frameon=True)
    ax.set_xlim([-0.02, 1.02])
    ax.set_ylim([-0.02, 1.02])
    plt.tight_layout()

    pr_path = os.path.join(output_dir, "baseline_pr_curve.png")
    fig.savefig(pr_path)
    plt.close(fig)
    plot_paths["pr_curve"] = pr_path

    # --- 3. Confusion Matrix at Threshold 0.50 & 0.40 ---
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), dpi=150)
    for idx, (thresh, title) in enumerate([
        (0.50, "Standard Cutoff (τ = 0.50)"),
        (0.40, "Academic Intervention Cutoff (τ = 0.40 — High Recall)")
    ]):
        preds = (lr_probs >= thresh).astype(int)
        cm = confusion_matrix(y_test, preds)
        rec = recall_score(y_test, preds)
        prec = precision_score(y_test, preds)

        sns.heatmap(
            cm, annot=True, fmt=",d", cmap="Blues" if idx == 0 else "Oranges",
            cbar=False, ax=axes[idx],
            xticklabels=["Successful (0)", "At-Risk (1)"],
            yticklabels=["Successful (0)", "At-Risk (1)"],
            annot_kws={"size": 13, "fontweight": "bold"}
        )
        axes[idx].set_title(f"{title}\nRecall: {rec*100:.1f}% | Precision: {prec*100:.1f}%", fontsize=12, fontweight="bold", pad=10)
        axes[idx].set_xlabel("Predicted Class", fontsize=11)
        axes[idx].set_ylabel("Actual Class", fontsize=11)

    plt.suptitle("Baseline Confusion Matrix Comparison on 20% Test Set (N = 6,519)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    cm_path = os.path.join(output_dir, "baseline_confusion_matrix.png")
    fig.savefig(cm_path, bbox_inches="tight")
    plt.close(fig)
    plot_paths["confusion_matrix"] = cm_path

    # --- 4. Top Feature Coefficients & Odds Ratios ---
    df_coef = extract_top_coefficients(lr_pipeline, top_n=15)
    top15 = df_coef.head(15).iloc[::-1]

    fig, ax = plt.subplots(figsize=(10, 7), dpi=150)
    bar_colors = [colors["danger"] if c > 0 else colors["success"] for c in top15["coefficient"]]
    bars = ax.barh(top15["feature"], top15["coefficient"], color=bar_colors, alpha=0.85, edgecolor="black")

    ax.axvline(0, color="black", linestyle="-", lw=1)
    ax.set_title("Top 15 Predictive Features by Logistic Regression Coefficient\n(Red: Increases At-Risk Likelihood | Green: Protective / Success Factor)", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Standardized Logistic Regression Coefficient (Log-Odds)", fontsize=11)
    ax.set_ylabel("Feature", fontsize=11)

    # Annotate with Odds Ratio
    for bar, odds in zip(bars, top15["odds_ratio"]):
        x_pos = bar.get_width()
        ha = "left" if x_pos >= 0 else "right"
        offset = 0.03 if x_pos >= 0 else -0.03
        ax.text(x_pos + offset, bar.get_y() + bar.get_height()/2, f"OR={odds:.2f}",
                va="center", ha=ha, fontsize=9, fontweight="bold", color="#333333")

    plt.tight_layout()
    coef_path = os.path.join(output_dir, "baseline_feature_coefficients.png")
    fig.savefig(coef_path)
    plt.close(fig)
    plot_paths["feature_coefficients"] = coef_path

    logger.info(f"Generated and saved all diagnostic plots to: {output_dir}")
    return plot_paths


def run_baseline_pipeline() -> Dict[str, Any]:
    """
    Main execution pipeline for Task BI-17:
    1. Loads features and target
    2. Exports baseline_features.csv to data/interim/
    3. Splits data into 80% train and 20% test
    4. Fits Dummy Classifier and Logistic Regression Baselines
    5. Evaluates metrics across thresholds and 5-fold CV
    6. Saves artifacts and figures
    """
    logger.info("=== STARTING BASELINE MODEL PIPELINE (TASK BI-17) ===")

    # 1. Load data and export to data/interim/
    df = load_and_prepare_baseline_features(export_interim=True)

    # 2. Extract X, y, meta
    X, y, meta = split_features_and_target(df)

    # 3. Stratified Train/Test Split (80/20)
    X_train, X_test, y_train, y_test, meta_train, meta_test = perform_stratified_split(
        X, y, meta, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )

    # 4. Preprocessor
    preprocessor = build_preprocessor(X_train)

    # 5. Train Dummy Classifiers
    dummy_models = train_dummy_baselines(X_train, y_train, random_state=RANDOM_STATE)

    # 6. Train Logistic Regression Baseline
    lr_pipeline = train_logistic_regression_baseline(
        X_train, y_train, preprocessor, class_weight="balanced", C=1.0, random_state=RANDOM_STATE
    )

    # 7. Evaluate on Test Set
    eval_results = {}
    
    # Dummy evaluations
    for d_name, d_model in dummy_models.items():
        eval_results[f"dummy_{d_name}"] = evaluate_model(
            d_model, X_test, y_test, threshold=DEFAULT_THRESHOLD, model_name=f"Dummy ({d_name})"
        )

    # Logistic Regression at tau = 0.50
    eval_results["logistic_regression_tau_50"] = evaluate_model(
        lr_pipeline, X_test, y_test, threshold=DEFAULT_THRESHOLD, model_name="Logistic Regression (τ=0.50)"
    )

    # Logistic Regression at tau = 0.40 (Intervention threshold)
    eval_results["logistic_regression_tau_40"] = evaluate_model(
        lr_pipeline, X_test, y_test, threshold=INTERVENTION_THRESHOLD, model_name="Logistic Regression (τ=0.40)"
    )

    # 8. Cross-Validation
    cv_results = evaluate_cross_validation(
        lr_pipeline, X, y, groups=meta["id_student"], n_splits=5, random_state=RANDOM_STATE
    )
    eval_results["cross_validation"] = cv_results

    # 9. Diagnostic Plots
    plot_paths = generate_baseline_diagnostic_plots(
        lr_pipeline, dummy_models["most_frequent"], X_test, y_test, output_dir=FIGURES_DIR
    )

    # 10. Save Model Artifacts
    os.makedirs(MODELS_DIR, exist_ok=True)
    lr_model_path = os.path.join(MODELS_DIR, "baseline_logistic_regression.joblib")
    dummy_model_path = os.path.join(MODELS_DIR, "baseline_dummy_classifier.joblib")
    joblib.dump(lr_pipeline, lr_model_path)
    joblib.dump(dummy_models["most_frequent"], dummy_model_path)
    logger.info(f"Saved model artifacts to: {lr_model_path} and {dummy_model_path}")

    # Save metrics JSON
    metrics_path = os.path.join(REPORTS_DIR, "baseline_model_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(eval_results, f, indent=4)
    logger.info(f"Saved baseline metrics JSON to: {metrics_path}")

    # Log summary
    lr_50 = eval_results["logistic_regression_tau_50"]
    lr_40 = eval_results["logistic_regression_tau_40"]
    dummy_mf = eval_results["dummy_most_frequent"]

    print("\n" + "=" * 70)
    print("🎯 BASELINE MODEL EVALUATION SUMMARY (BI-17)")
    print("=" * 70)
    print(f"{'Metric':<25} | {'Dummy (Floor)':<15} | {'Logistic Reg (0.50)':<20} | {'Logistic Reg (0.40)'}")
    print("-" * 70)
    print(f"{'Accuracy':<25} | {dummy_mf['accuracy']:<15.4f} | {lr_50['accuracy']:<20.4f} | {lr_40['accuracy']:.4f}")
    print(f"{'ROC-AUC':<25} | {dummy_mf['roc_auc']:<15.4f} | {lr_50['roc_auc']:<20.4f} | {lr_40['roc_auc']:.4f}")
    print(f"{'PR-AUC':<25} | {dummy_mf['pr_auc']:<15.4f} | {lr_50['pr_auc']:<20.4f} | {lr_40['pr_auc']:.4f}")
    print(f"{'Recall (At-Risk)':<25} | {dummy_mf['recall']:<15.4f} | {lr_50['recall']:<20.4f} | {lr_40['recall']:.4f}")
    print(f"{'Precision (At-Risk)':<25} | {dummy_mf['precision']:<15.4f} | {lr_50['precision']:<20.4f} | {lr_40['precision']:.4f}")
    print(f"{'F1-Score':<25} | {dummy_mf['f1_score']:<15.4f} | {lr_50['f1_score']:<20.4f} | {lr_40['f1_score']:.4f}")
    print("=" * 70 + "\n")

    return eval_results


if __name__ == "__main__":
    run_baseline_pipeline()
