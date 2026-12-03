"""
Unit Tests for Multi-Model Evaluation Suite (BI-22).
Component: 04_Machine_Learning/tests/test_model_evaluation.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from model_evaluation import get_candidate_models, run_model_evaluation  # noqa: E402


def _make_synthetic_matrix(n: int = 100) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    y = (np.arange(n) % 2).astype(int)
    return pd.DataFrame(
        {
            "id_student": np.arange(2000, 2000 + n),
            "code_module": ["AAA"] * n,
            "code_presentation": ["2013J"] * n,
            "raw_final_result": np.where(y == 0, "Pass", "Fail"),
            "target_at_risk": y,
            "gender": rng.choice(["M", "F"], size=n),
            "highest_education_ord": rng.integers(0, 5, size=n),
            "age_band_ord": rng.integers(0, 3, size=n),
            "disability_flag": rng.integers(0, 2, size=n),
            "date_registration": rng.integers(-60, 0, size=n),
            "total_clicks_day28": y * 50 + rng.integers(0, 200, size=n),
            "active_days_day28": rng.integers(0, 25, size=n),
        }
    )


def test_candidate_models_include_required_families():
    models = get_candidate_models(scale_pos_weight=0.9, random_state=42)
    for expected in ["LogisticRegression", "RandomForest", "GradientBoosting", "XGBoost", "LightGBM"]:
        assert expected in models


def test_run_model_evaluation_outputs_valid_metrics(tmp_path):
    matrix_path = tmp_path / "matrix.csv"
    _make_synthetic_matrix().to_csv(matrix_path, index=False)

    summary_df, payload = run_model_evaluation(
        feature_matrix_path=matrix_path,
        reports_dir=tmp_path / "reports",
        random_state=42,
    )

    assert len(summary_df) == 10  # 5 models x 2 thresholds
    assert (summary_df["tn"] + summary_df["fp"] + summary_df["fn"] + summary_df["tp"] == payload["test_rows"]).all()
    assert (tmp_path / "reports" / "model_comparison_metrics.json").exists()
    assert (tmp_path / "reports" / "figures" / "model_comparison_roc_pr.png").exists()
    assert (tmp_path / "reports" / "figures" / "model_comparison_confusion_matrices.png").exists()
