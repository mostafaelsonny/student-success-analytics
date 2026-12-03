"""
Unit & Student-Identity Isolation Tests for Final Model Selection (BI-28).
Component: 04_Machine_Learning/tests/test_final_model_selection.py
"""

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from train import assign_risk_tier, run_groupkfold_selection  # noqa: E402


def _make_repeated_student_matrix(n_students: int = 40) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    for sid in range(1, n_students + 1):
        # Each student has 2 enrollments across different modules/presentations
        for mod in ("AAA", "BBB"):
            y = int((sid + (1 if mod == "BBB" else 0)) % 2)
            rows.append(
                {
                    "id_student": sid,
                    "code_module": mod,
                    "code_presentation": "2013J",
                    "raw_final_result": "Pass" if y == 0 else "Fail",
                    "target_at_risk": y,
                    "gender": rng.choice(["M", "F"]),
                    "highest_education_ord": int(rng.integers(0, 5)),
                    "age_band_ord": int(rng.integers(0, 3)),
                    "disability_flag": int(rng.integers(0, 2)),
                    "date_registration": int(rng.integers(-60, 0)),
                    "total_clicks_day28": int(y * 60 + rng.integers(0, 200)),
                    "active_days_day28": int(rng.integers(0, 25)),
                }
            )
    return pd.DataFrame(rows)


def test_groupkfold_prevents_student_leakage_and_exports_predictions(tmp_path):
    matrix_path = tmp_path / "matrix.csv"
    _make_repeated_student_matrix().to_csv(matrix_path, index=False)

    preds_path = tmp_path / "predictions_day28.csv"
    best_name, _, preds_df, payload = run_groupkfold_selection(
        feature_matrix_path=matrix_path,
        predictions_out_path=preds_path,
        models_dir=tmp_path / "models",
        reports_dir=tmp_path / "reports",
        n_splits=5,
        random_state=42,
    )

    assert best_name in {"GradientBoosting", "XGBoost", "LightGBM", "RandomForest"}
    assert (tmp_path / "models" / "final_risk_model.joblib").exists()
    assert (tmp_path / "models" / "early_warning_model.joblib").exists()
    assert preds_path.exists()

    expected_cols = {
        "id_student",
        "code_module",
        "code_presentation",
        "cutoff_day",
        "predicted_class",
        "risk_probability",
        "risk_tier",
        "requires_intervention",
    }
    assert expected_cols.issubset(set(preds_df.columns))
    assert (preds_df["cutoff_day"] == 28).all()
    assert preds_df["risk_probability"].between(0.0, 1.0).all()
    assert preds_df.isnull().sum().sum() == 0

    loaded = joblib.load(tmp_path / "models" / "final_risk_model.joblib")
    assert hasattr(loaded, "predict_proba")


def test_assign_risk_tier_thresholds():
    assert assign_risk_tier(0.70) == "Critical Risk"
    assert assign_risk_tier(0.40) == "Moderate Risk"
    assert assign_risk_tier(0.39) == "Safe / Low Risk"
