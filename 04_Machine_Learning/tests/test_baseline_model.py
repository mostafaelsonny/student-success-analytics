"""
Automated Validation & Zero Data Leakage Test Suite for Baseline Model (Task BI-17)
Author: Febronio (Machine Learning Engineer)
Component: 04_Machine_Learning/tests/test_baseline_model.py
"""

import os
import sys
import json
import pytest
import numpy as np
import pandas as pd

# Add src to sys.path
SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.append(SRC_DIR)

from baseline_model import (
    load_and_prepare_baseline_features,
    split_features_and_target,
    perform_stratified_split,
    build_preprocessor,
    train_dummy_baselines,
    train_logistic_regression_baseline,
    evaluate_model,
    evaluate_cross_validation,
    RANDOM_STATE,
    TEST_SIZE,
    FORBIDDEN_LEAKAGE_COLUMNS,
    IDENTIFIER_COLUMNS,
    TARGET_COLUMNS
)

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
INTERIM_CSV_PATH = os.path.join(BASE_DIR, "data", "interim", "baseline_features.csv")
MODELS_DIR = os.path.join(BASE_DIR, "04_Machine_Learning", "models")
REPORTS_DIR = os.path.join(BASE_DIR, "04_Machine_Learning", "reports")
FIGURES_DIR = os.path.join(REPORTS_DIR, "figures")


@pytest.fixture(scope="module")
def baseline_df():
    """Fixture providing baseline features DataFrame."""
    assert os.path.exists(INTERIM_CSV_PATH), f"Missing interim features file: {INTERIM_CSV_PATH}"
    return pd.read_csv(INTERIM_CSV_PATH)


@pytest.fixture(scope="module")
def prepared_data(baseline_df):
    """Fixture providing X, y, meta, and train/test splits."""
    X, y, meta = split_features_and_target(baseline_df)
    X_train, X_test, y_train, y_test, meta_train, meta_test = perform_stratified_split(
        X, y, meta, test_size=TEST_SIZE, random_state=RANDOM_STATE
    )
    return {
        "X": X, "y": y, "meta": meta,
        "X_train": X_train, "X_test": X_test,
        "y_train": y_train, "y_test": y_test,
        "meta_train": meta_train, "meta_test": meta_test
    }


def test_enrollment_level_integrity(baseline_df):
    """1. Test that dataset is strictly on the enrollment level (32,593 unique enrollments)."""
    assert len(baseline_df) == 32593, f"Expected 32,593 rows, found {len(baseline_df)}"
    unique_keys = baseline_df[["id_student", "code_module", "code_presentation"]].drop_duplicates()
    assert len(unique_keys) == 32593, "Duplicate enrollment keys found in baseline dataset!"


def test_target_formulation_integrity(baseline_df):
    """2. Test binary target formulation: 0 = Successful, 1 = At-Risk."""
    assert "target_at_risk" in baseline_df.columns, "target_at_risk column missing!"
    
    unique_vals = set(baseline_df["target_at_risk"].unique())
    assert unique_vals == {0, 1}, f"Target contains non-binary values: {unique_vals}"

    counts = baseline_df["target_at_risk"].value_counts().to_dict()
    assert counts[1] == 17208, f"Expected 17,208 At-Risk (1), got {counts[1]}"
    assert counts[0] == 15385, f"Expected 15,385 Successful (0), got {counts[0]}"

    # Verify matching with raw final result
    if "raw_final_result" in baseline_df.columns:
        at_risk_raw = baseline_df[baseline_df["target_at_risk"] == 1]["raw_final_result"].unique()
        successful_raw = baseline_df[baseline_df["target_at_risk"] == 0]["raw_final_result"].unique()
        assert set(at_risk_raw).issubset({"Fail", "Withdrawn"}), f"Invalid classes in at-risk: {at_risk_raw}"
        assert set(successful_raw).issubset({"Pass", "Distinction"}), f"Invalid classes in successful: {successful_raw}"


def test_zero_data_leakage_in_features(prepared_data):
    """3. Test that NO leakage, future, or target columns exist in predictor matrix X."""
    X = prepared_data["X"]
    
    # 1. No unregistration columns
    for forbidden in FORBIDDEN_LEAKAGE_COLUMNS:
        assert forbidden not in X.columns, f"Forbidden leakage column '{forbidden}' found in X!"

    # 2. No target columns in X
    for col in TARGET_COLUMNS:
        assert col not in X.columns, f"Target column '{col}' found in feature matrix X!"

    # 3. No identifier columns in X
    for col in IDENTIFIER_COLUMNS:
        assert col not in X.columns, f"Identifier column '{col}' found in feature matrix X!"

    # 4. No tokens indicating target or unregistration in any column name
    for col in X.columns:
        assert "unreg" not in col.lower(), f"Suspicious column name found: {col}"
        assert "target" not in col.lower(), f"Suspicious column name found: {col}"
        assert "final_result" not in col.lower(), f"Suspicious column name found: {col}"


def test_train_test_split_stratification(prepared_data):
    """4. Test 80/20 train/test split proportion and stratification match."""
    X_train = prepared_data["X_train"]
    X_test = prepared_data["X_test"]
    y_train = prepared_data["y_train"]
    y_test = prepared_data["y_test"]

    total = len(X_train) + len(X_test)
    assert total == 32593, f"Total samples mismatch: {total}"
    assert len(X_test) == 6519, f"Expected 6,519 test samples (20%), got {len(X_test)}"
    assert len(X_train) == 26074, f"Expected 26,074 train samples (80%), got {len(X_train)}"

    train_risk_ratio = y_train.mean()
    test_risk_ratio = y_test.mean()
    assert abs(train_risk_ratio - 0.5280) < 0.001, f"Train risk ratio deviated: {train_risk_ratio}"
    assert abs(test_risk_ratio - 0.5280) < 0.001, f"Test risk ratio deviated: {test_risk_ratio}"
    assert abs(train_risk_ratio - test_risk_ratio) < 0.001, "Stratification mismatch between train and test!"


def test_reproducibility_with_random_state(baseline_df):
    """5. Test exact determinism and reproducibility of split and training using random_state."""
    X, y, meta = split_features_and_target(baseline_df)
    
    # Run split 1
    X_tr1, X_te1, y_tr1, y_te1, _, _ = perform_stratified_split(X, y, meta, test_size=0.20, random_state=42)
    # Run split 2
    X_tr2, X_te2, y_tr2, y_te2, _, _ = perform_stratified_split(X, y, meta, test_size=0.20, random_state=42)

    pd.testing.assert_frame_equal(X_tr1, X_tr2)
    pd.testing.assert_frame_equal(X_te1, X_te2)
    pd.testing.assert_series_equal(y_tr1, y_tr2)
    pd.testing.assert_series_equal(y_te1, y_te2)

    # Train two models with random_state=42
    clf1 = train_logistic_regression_baseline(X_tr1, y_tr1, build_preprocessor(X_tr1), random_state=42)
    clf2 = train_logistic_regression_baseline(X_tr2, y_tr2, build_preprocessor(X_tr2), random_state=42)

    p1 = clf1.predict_proba(X_te1)[:, 1]
    p2 = clf2.predict_proba(X_te2)[:, 1]
    np.testing.assert_array_almost_equal(p1, p2, decimal=7)


def test_dummy_classifier_floor(prepared_data):
    """6. Test Dummy Classifier baseline establishes valid floor performance."""
    X_train, y_train = prepared_data["X_train"], prepared_data["y_train"]
    X_test, y_test = prepared_data["X_test"], prepared_data["y_test"]

    dummies = train_dummy_baselines(X_train, y_train, random_state=RANDOM_STATE)
    mf_eval = evaluate_model(dummies["most_frequent"], X_test, y_test, threshold=0.5)

    assert mf_eval["roc_auc"] == 0.5000, f"Dummy ROC-AUC must be 0.50, got {mf_eval['roc_auc']}"
    assert mf_eval["accuracy"] == pytest.approx(0.5280, abs=0.001)
    assert mf_eval["recall"] == 1.0000


def test_logistic_regression_benchmark_performance(prepared_data):
    """7. Test Logistic Regression Baseline exceeds benchmark criteria."""
    X_train, y_train = prepared_data["X_train"], prepared_data["y_train"]
    X_test, y_test = prepared_data["X_test"], prepared_data["y_test"]

    preprocessor = build_preprocessor(X_train)
    lr_pipeline = train_logistic_regression_baseline(X_train, y_train, preprocessor, random_state=RANDOM_STATE)

    # Standard cutoff (0.50)
    eval_50 = evaluate_model(lr_pipeline, X_test, y_test, threshold=0.50)
    assert eval_50["roc_auc"] >= 0.78, f"Logistic Regression AUC ({eval_50['roc_auc']}) below benchmark requirement 0.78"
    assert eval_50["accuracy"] >= 0.70, f"Accuracy ({eval_50['accuracy']}) below 0.70"

    # Intervention cutoff (0.40) - High Recall
    eval_40 = evaluate_model(lr_pipeline, X_test, y_test, threshold=0.40)
    assert eval_40["recall"] >= 0.70, f"Recall at tau=0.40 ({eval_40['recall']}) must achieve North Star target >= 0.70"
    assert eval_40["precision"] >= 0.65, f"Precision at tau=0.40 ({eval_40['precision']}) below 0.65"


def test_group_cv_identity_leakage_immunity(prepared_data):
    """8. Test 5-fold CV comparing StratifiedKFold vs GroupKFold (id_student)."""
    X, y, meta = prepared_data["X"], prepared_data["y"], prepared_data["meta"]
    lr_pipeline = train_logistic_regression_baseline(
        prepared_data["X_train"], prepared_data["y_train"],
        build_preprocessor(prepared_data["X_train"]), random_state=RANDOM_STATE
    )

    cv_results = evaluate_cross_validation(lr_pipeline, X, y, groups=meta["id_student"], n_splits=5)
    strat_auc = cv_results["stratified_cv"]["mean_auc"]
    group_auc = cv_results["group_cv"]["mean_auc"]

    # Difference between regular CV and grouped CV should be minimal (< 0.02)
    assert abs(strat_auc - group_auc) < 0.02, (
        f"Significant divergence between Stratified CV ({strat_auc:.4f}) and Group CV ({group_auc:.4f})! "
        "Potential student identity leakage detected."
    )


def test_baseline_artifacts_exist():
    """9. Test that all required deliverables exist on disk and are non-empty."""
    # 1. Interim features CSV
    assert os.path.exists(INTERIM_CSV_PATH), f"Missing {INTERIM_CSV_PATH}"
    assert os.path.getsize(INTERIM_CSV_PATH) > 1_000_000, "Interim CSV file is unexpectedly small"

    # 2. Notebooks in both root and track folders
    nb_root = os.path.join(BASE_DIR, "notebooks", "02_baseline_model.ipynb")
    nb_ml = os.path.join(BASE_DIR, "04_Machine_Learning", "notebooks", "02_baseline_model.ipynb")
    assert os.path.exists(nb_root), f"Missing notebook: {nb_root}"
    assert os.path.exists(nb_ml), f"Missing notebook: {nb_ml}"

    # 3. Serialized models
    lr_model = os.path.join(MODELS_DIR, "baseline_logistic_regression.joblib")
    dummy_model = os.path.join(MODELS_DIR, "baseline_dummy_classifier.joblib")
    assert os.path.exists(lr_model), f"Missing model: {lr_model}"
    assert os.path.exists(dummy_model), f"Missing model: {dummy_model}"

    # 4. Metrics JSON
    metrics_json = os.path.join(REPORTS_DIR, "baseline_model_metrics.json")
    assert os.path.exists(metrics_json), f"Missing metrics file: {metrics_json}"

    # 5. Diagnostic Figures
    for fig_name in [
        "baseline_roc_curve.png",
        "baseline_pr_curve.png",
        "baseline_confusion_matrix.png",
        "baseline_feature_coefficients.png"
    ]:
        fig_path = os.path.join(FIGURES_DIR, fig_name)
        assert os.path.exists(fig_path), f"Missing figure: {fig_path}"
        assert os.path.getsize(fig_path) > 10_000, f"Figure {fig_name} is corrupted/empty"
