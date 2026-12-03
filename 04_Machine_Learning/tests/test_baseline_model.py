"""
Unit & Leakage Verification Tests for the Baseline Model Pipeline (BI-16).
Component: 04_Machine_Learning/tests/test_baseline_model.py
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from baseline_model import evaluate_binary_predictions, run_baseline_pipeline  # noqa: E402
from feature_engineering import FORBIDDEN_LEAKAGE_COLUMNS, get_feature_columns  # noqa: E402


def _make_synthetic_matrix(n: int = 80) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    return pd.DataFrame(
        {
            "id_student": np.arange(1000, 1000 + n),
            "code_module": ["AAA"] * n,
            "code_presentation": ["2013J"] * n,
            "raw_final_result": np.where(np.arange(n) % 2 == 0, "Pass", "Fail"),
            "target_at_risk": (np.arange(n) % 2).astype(int),
            "gender": rng.choice(["M", "F"], size=n),
            "region": rng.choice(["London", "North"], size=n),
            "highest_education_ord": rng.integers(0, 5, size=n),
            "age_band_ord": rng.integers(0, 3, size=n),
            "disability_flag": rng.integers(0, 2, size=n),
            "date_registration": rng.integers(-60, 0, size=n),
            "total_clicks_day28": rng.integers(0, 500, size=n),
            "active_days_day28": rng.integers(0, 25, size=n),
        }
    )


def test_baseline_pipeline_reproducibility_and_zero_leakage(tmp_path):
    df = _make_synthetic_matrix()
    matrix_path = tmp_path / "matrix.csv"
    df.to_csv(matrix_path, index=False)

    feature_cols = get_feature_columns(df)
    for col in FORBIDDEN_LEAKAGE_COLUMNS | {"target_at_risk", "id_student"}:
        assert col not in feature_cols

    _, lr1, m1 = run_baseline_pipeline(
        feature_matrix_path=matrix_path,
        interim_path=tmp_path / "interim.csv",
        models_dir=tmp_path / "models1",
        reports_dir=tmp_path / "reports1",
        random_state=42,
    )
    _, lr2, m2 = run_baseline_pipeline(
        feature_matrix_path=matrix_path,
        interim_path=tmp_path / "interim2.csv",
        models_dir=tmp_path / "models2",
        reports_dir=tmp_path / "reports2",
        random_state=42,
    )

    assert m1["logistic_regression_thr_0_50"] == m2["logistic_regression_thr_0_50"]
    assert (tmp_path / "models1" / "baseline_logistic_regression.joblib").exists()
    loaded = joblib.load(tmp_path / "models1" / "baseline_logistic_regression.joblib")
    assert hasattr(loaded, "predict_proba")


def test_evaluate_binary_predictions_metrics_range():
    y_true = np.array([0, 0, 1, 1])
    y_prob = np.array([0.1, 0.3, 0.6, 0.9])
    res = evaluate_binary_predictions(y_true, y_prob, threshold=0.50)
    assert res["roc_auc"] == 1.0
    assert res["recall"] == 1.0
    assert res["precision"] == 1.0
