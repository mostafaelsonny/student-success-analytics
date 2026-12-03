"""
Standalone & Automated Inference Verification Script.
Task ID: BI-40 (Day 7 - Feature Freeze & Reproducibility)
Component: 04_Machine_Learning/src/inference_test.py
"""

import logging
from pathlib import Path
from typing import Dict

import pandas as pd

from feature_engineering import get_feature_columns
from inference import score_student

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("InferenceTest")


def run_inference_smoke_test(ml_dir: Path) -> Dict:
    """
    Loads early_warning_model.joblib, scores representative sample student profiles
    plus a real row from day28_feature_matrix.csv, and verifies key alignment
    between day28_feature_matrix.csv and ml_predictions_sql_ready.csv.
    """
    model_path = ml_dir / "models" / "early_warning_model.joblib"
    matrix_path = ml_dir / "data" / "processed" / "day28_feature_matrix.csv"
    sql_preds_path = ml_dir / "data" / "processed" / "ml_predictions_sql_ready.csv"

    assert model_path.exists(), f"Missing model artifact: {model_path}"
    assert matrix_path.exists(), f"Missing feature matrix: {matrix_path}"
    assert sql_preds_path.exists(), f"Missing SQL predictions CSV: {sql_preds_path}"

    matrix_df = pd.read_csv(matrix_path)
    preds_df = pd.read_csv(sql_preds_path)

    # 1. Key alignment check (id_student, code_module, code_presentation)
    key_cols = ["id_student", "code_module", "code_presentation"]
    assert len(matrix_df) == len(preds_df), "Row count mismatch between matrix and predictions!"
    merged_keys = matrix_df[key_cols].merge(preds_df[key_cols], on=key_cols, how="inner")
    assert len(merged_keys) == len(matrix_df), "Composite key mismatch detected!"

    # 2. Score a real enrollment row from Day 28 feature matrix
    feature_cols = get_feature_columns(matrix_df)
    sample_row = matrix_df[feature_cols].iloc[0].to_dict()
    real_result = score_student(sample_row, model_path=str(model_path))

    assert 0.0 <= real_result["risk_probability"] <= 1.0
    assert real_result["predicted_class"] in {"At-Risk", "Successful"}

    # 3. Score synthetic high-risk (0 clicks) vs low-risk (high clicks & high score) profiles
    low_engagement_sample = dict(sample_row)
    low_engagement_sample.update({
        "total_clicks_day28": 0.0,
        "active_days_day28": 0.0,
        "clicks_week1_2": 0.0,
        "clicks_week3_4": 0.0,
        "early_assessments_submitted": 0,
        "early_submission_rate": 0.0,
        "days_since_last_click": 99.0,
    })
    high_engagement_sample = dict(sample_row)
    high_engagement_sample.update({
        "total_clicks_day28": 450.0,
        "active_days_day28": 20.0,
        "clicks_week1_2": 200.0,
        "clicks_week3_4": 250.0,
        "early_assessments_submitted": 2,
        "early_submission_rate": 1.0,
        "avg_early_score": 88.0,
        "days_since_last_click": 1.0,
    })

    high_risk_res = score_student(low_engagement_sample, model_path=str(model_path))
    low_risk_res = score_student(high_engagement_sample, model_path=str(model_path))
    assert high_risk_res["risk_probability"] > low_risk_res["risk_probability"], (
        "Expected disengaged student to have higher risk probability than engaged student!"
    )

    logger.info("Sample 1 (Real Row 0): %s", real_result)
    logger.info("Sample 2 (Disengaged): %s", high_risk_res)
    logger.info("Sample 3 (Engaged):    %s", low_risk_res)
    logger.info("Key alignment verified: %d / %d rows.", len(merged_keys), len(matrix_df))

    return {
        "real_row": real_result,
        "disengaged": high_risk_res,
        "engaged": low_risk_res,
        "matched_rows": int(len(merged_keys)),
    }


if __name__ == "__main__":
    ml_root = Path(__file__).resolve().parent.parent
    run_inference_smoke_test(ml_root)
