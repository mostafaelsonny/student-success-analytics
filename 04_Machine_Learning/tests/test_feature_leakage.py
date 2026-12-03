"""
Zero Data Leakage & Binary Target Verification Suite (BI-11).
Component: 04_Machine_Learning/tests/test_feature_leakage.py
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from feature_engineering import (  # noqa: E402
    DAY_28_CUTOFF,
    FORBIDDEN_LEAKAGE_COLUMNS,
    create_binary_target,
    extract_day28_features,
    extract_early_assessment_features,
    filter_vle_activity_day28,
    get_feature_columns,
)


def _sample_data():
    student_info = pd.DataFrame(
        [
            {
                "code_module": "AAA",
                "code_presentation": "2013J",
                "id_student": 101,
                "gender": "M",
                "region": "London",
                "highest_education": "HE Qualification",
                "imd_band": "50-60%",
                "age_band": "0-35",
                "num_of_prev_attempts": 0,
                "studied_credits": 60,
                "disability": "N",
                "final_result": "Pass",
            },
            {
                "code_module": "AAA",
                "code_presentation": "2013J",
                "id_student": 102,
                "gender": "F",
                "region": "North",
                "highest_education": "A Level or Equivalent",
                "imd_band": "20-30%",
                "age_band": "35-55",
                "num_of_prev_attempts": 1,
                "studied_credits": 120,
                "disability": "Y",
                "final_result": "Withdrawn",
            },
        ]
    )
    student_reg = pd.DataFrame(
        [
            {
                "code_module": "AAA",
                "code_presentation": "2013J",
                "id_student": 101,
                "date_registration": -15,
                "date_unregistration": np.nan,
            },
            {
                "code_module": "AAA",
                "code_presentation": "2013J",
                "id_student": 102,
                "date_registration": -10,
                "date_unregistration": 45,
            },
        ]
    )
    student_vle = pd.DataFrame(
        [
            {"code_module": "AAA", "code_presentation": "2013J", "id_student": 101, "id_site": 1, "date": -2, "sum_click": 5},
            {"code_module": "AAA", "code_presentation": "2013J", "id_student": 101, "id_site": 1, "date": 28, "sum_click": 10},
            {"code_module": "AAA", "code_presentation": "2013J", "id_student": 101, "id_site": 1, "date": 29, "sum_click": 999},
            {"code_module": "AAA", "code_presentation": "2013J", "id_student": 102, "id_site": 2, "date": 100, "sum_click": 500},
        ]
    )
    vle_meta = pd.DataFrame(
        [
            {"id_site": 1, "activity_type": "forumng"},
            {"id_site": 2, "activity_type": "quiz"},
        ]
    )
    assessments = pd.DataFrame(
        [
            {"code_module": "AAA", "code_presentation": "2013J", "id_assessment": 10, "date": 20},
            {"code_module": "AAA", "code_presentation": "2013J", "id_assessment": 11, "date": 60},
        ]
    )
    student_assess = pd.DataFrame(
        [
            {"id_assessment": 10, "id_student": 101, "date_submitted": 19, "score": 85},
            {"id_assessment": 10, "id_student": 102, "date_submitted": 35, "score": 90},
            {"id_assessment": 11, "id_student": 101, "date_submitted": 58, "score": 95},
        ]
    )
    return student_info, student_reg, student_vle, vle_meta, assessments, student_assess


def test_binary_target_mapping():
    df = pd.DataFrame({"final_result": ["Pass", "Distinction", "Fail", "Withdrawn"]})
    out = create_binary_target(df)
    assert out["target_at_risk"].tolist() == [0, 0, 1, 1]
    assert out["raw_final_result"].tolist() == ["Pass", "Distinction", "Fail", "Withdrawn"]


def test_vle_day28_cutoff_excludes_post_cutoff_clicks():
    _, _, student_vle, _, _, _ = _sample_data()
    filtered = filter_vle_activity_day28(student_vle, cutoff_day=DAY_28_CUTOFF)
    assert len(filtered) == 2
    assert (filtered["date"] <= DAY_28_CUTOFF).all()
    assert filtered["sum_click"].sum() == 15


def test_early_assessment_cutoff_excludes_late_due_and_late_submissions():
    _, _, _, _, assessments, student_assess = _sample_data()
    agg, counts = extract_early_assessment_features(assessments, student_assess, cutoff_day=DAY_28_CUTOFF)
    assert counts["early_assessments_available"].iloc[0] == 1
    assert len(agg) == 1
    assert agg["id_student"].iloc[0] == 101
    assert agg["avg_early_score"].iloc[0] == 85.0


def test_end_to_end_zero_leakage_pipeline():
    info, reg, vle, vle_meta, assess, sa = _sample_data()
    matrix = extract_day28_features(info, reg, vle, vle_meta, assess, sa, cutoff_day=DAY_28_CUTOFF)
    feature_cols = get_feature_columns(matrix)

    for forbidden in FORBIDDEN_LEAKAGE_COLUMNS:
        assert forbidden not in matrix.columns, f"Forbidden column {forbidden} leaked!"
        assert forbidden not in feature_cols, f"Forbidden column {forbidden} in feature_cols!"

    row_101 = matrix[matrix["id_student"] == 101].iloc[0]
    row_102 = matrix[matrix["id_student"] == 102].iloc[0]
    assert row_101["total_clicks_day28"] == 15
    assert row_101["clicks_before_day0"] == 5
    assert row_102["total_clicks_day28"] == 0
    assert row_102["target_at_risk"] == 1
