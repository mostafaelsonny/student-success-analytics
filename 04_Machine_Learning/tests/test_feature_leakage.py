"""
Zero Data Leakage and Target Formulation Automated Test Suite
Author: Febronio (Machine Learning Engineer)
Task: BI-11 (Day 2 — Day 28 Cutoff and Target Formulation Verification)
File: 04_Machine_Learning/tests/test_feature_leakage.py
"""

import os
import sys
import pytest
import pandas as pd
import numpy as np
from sklearn.model_selection import GroupKFold

# Add src to path
SRC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, SRC_DIR)

from feature_engineering import (
    create_binary_target,
    filter_vle_activity_day28,
    extract_vle_features,
    extract_assessment_features,
    extract_demographic_and_registration_features,
    build_day28_feature_matrix,
    verify_zero_data_leakage,
    DAY_28_CUTOFF,
    AT_RISK_CLASSES,
    SUCCESSFUL_CLASSES,
    FORBIDDEN_LEAKAGE_COLUMNS
)

DATA_RAW_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw"))


# =========================================================================
# 1. Target Formulation Tests
# =========================================================================

def test_binary_target_mapping_synthetic():
    """Verify exact binary target formulation on synthetic data."""
    sample_data = pd.DataFrame({
        "id_student": [1, 2, 3, 4],
        "final_result": ["Pass", "Distinction", "Fail", "Withdrawn"]
    })
    result_df = create_binary_target(sample_data)
    
    assert result_df.loc[result_df["id_student"] == 1, "target_at_risk"].values[0] == 0
    assert result_df.loc[result_df["id_student"] == 2, "target_at_risk"].values[0] == 0
    assert result_df.loc[result_df["id_student"] == 3, "target_at_risk"].values[0] == 1
    assert result_df.loc[result_df["id_student"] == 4, "target_at_risk"].values[0] == 1
    assert "raw_final_result" in result_df.columns


def test_binary_target_real_oulad():
    """Verify target distribution on actual OULAD studentInfo dataset."""
    student_info_path = os.path.join(DATA_RAW_DIR, "studentInfo.csv")
    if not os.path.exists(student_info_path):
        pytest.skip("studentInfo.csv not found in data/raw.")

    info_df = pd.read_csv(student_info_path)
    result_df = create_binary_target(info_df)

    at_risk_count = (result_df["target_at_risk"] == 1).sum()
    successful_count = (result_df["target_at_risk"] == 0).sum()
    total = len(result_df)

    # Known ground truth figures
    assert total == 32593
    assert at_risk_count == 17208  # Fail (7052) + Withdrawn (10156)
    assert successful_count == 15385  # Pass (12361) + Distinction (3024)
    assert round(at_risk_count / total * 100, 2) == 52.80
    assert round(successful_count / total * 100, 2) == 47.20


# =========================================================================
# 2. VLE Temporal Cutoff & Leakage Prevention Tests
# =========================================================================

def test_vle_temporal_cutoff_strictly_enforced():
    """Verify that any VLE activity with date > 28 is completely pruned."""
    synthetic_vle = pd.DataFrame({
        "id_student": [101, 101, 101, 102, 102],
        "code_module": ["AAA"] * 5,
        "code_presentation": ["2013J"] * 5,
        "id_site": [1, 2, 3, 4, 5],
        "date": [-10, 15, 28, 29, 120],  # 29 and 120 must be pruned!
        "sum_click": [5, 10, 15, 20, 25]
    })

    filtered_vle = filter_vle_activity_day28(synthetic_vle, cutoff_day=28)

    assert len(filtered_vle) == 3
    assert (filtered_vle["date"] <= 28).all()
    assert 29 not in filtered_vle["date"].values
    assert 120 not in filtered_vle["date"].values

    # Pre-course clicks must be preserved
    assert -10 in filtered_vle["date"].values


def test_vle_feature_extraction_no_leakage():
    """Verify VLE feature extraction produces valid metrics without future leaks."""
    synthetic_vle = pd.DataFrame({
        "id_student": [101, 101, 101],
        "code_module": ["AAA", "AAA", "AAA"],
        "code_presentation": ["2013J", "2013J", "2013J"],
        "id_site": [1, 2, 3],
        "date": [-5, 10, 25],
        "sum_click": [10, 20, 30]
    })
    features = extract_vle_features(synthetic_vle, cutoff_day=28)

    row = features.iloc[0]
    assert row["total_clicks_day28"] == 60
    assert row["clicks_before_day0"] == 10
    assert row["active_days_day28"] == 3
    assert row["clicks_per_active_day"] == 20.0
    assert row["days_since_last_click"] == 3  # 28 - 25


# =========================================================================
# 3. Assessment Temporal Cutoff Tests
# =========================================================================

def test_assessment_temporal_cutoff():
    """Verify that assessments due after Day 28 or submissions after Day 28 are excluded."""
    synthetic_assessments = pd.DataFrame({
        "id_assessment": [1, 2, 3],
        "code_module": ["AAA", "AAA", "AAA"],
        "code_presentation": ["2013J", "2013J", "2013J"],
        "assessment_type": ["TMA", "TMA", "TMA"],
        "date": [19, 28, 50],  # 50 is beyond Day 28
        "weight": [10.0, 10.0, 20.0]
    })

    synthetic_student_assessments = pd.DataFrame({
        "id_assessment": [1, 2, 3, 1],
        "id_student": [101, 101, 101, 102],
        "date_submitted": [18, 35, 48, 20],  # id 2 submitted at day 35 (leakage!)
        "score": [85.0, 90.0, 95.0, 70.0]
    })

    course_profile, student_perf = extract_assessment_features(
        synthetic_assessments,
        synthetic_student_assessments,
        cutoff_day=28
    )

    # Assessments due <= 28 should be exactly 2 (ids 1 and 2)
    assert course_profile["early_assessments_due"].values[0] == 2

    # Student 101: only assessment 1 was submitted on/before day 28 (day 18).
    # Assessment 2 was submitted on day 35 (after day 28), so it must be EXCLUDED!
    s101 = student_perf[student_perf["id_student"] == 101]
    assert len(s101) == 1
    assert s101["early_assessments_submitted"].values[0] == 1
    assert s101["early_assessment_mean_score"].values[0] == 85.0


# =========================================================================
# 4. Target & Unregistration Leakage Prevention Tests
# =========================================================================

def test_unregistration_column_strictly_banned():
    """Verify that date_unregistration is completely absent from feature matrix."""
    dummy_info = pd.DataFrame({
        "id_student": [101, 102],
        "code_module": ["AAA", "AAA"],
        "code_presentation": ["2013J", "2013J"],
        "gender": ["M", "F"],
        "region": ["East Anglian Region", "Scotland"],
        "highest_education": ["A Level or Equivalent", "HE Qualification"],
        "imd_band": ["90-100%", "20-30%"],
        "age_band": ["0-35", "35-55"],
        "num_of_prev_attempts": [0, 1],
        "studied_credits": [60, 120],
        "disability": ["N", "Y"],
        "final_result": ["Pass", "Withdrawn"]
    })

    dummy_reg = pd.DataFrame({
        "id_student": [101, 102],
        "code_module": ["AAA", "AAA"],
        "code_presentation": ["2013J", "2013J"],
        "date_registration": [-30, -10],
        "date_unregistration": [np.nan, 25]  # Critical leakage vector!
    })

    dummy_vle = pd.DataFrame({
        "id_student": [101, 102],
        "code_module": ["AAA", "AAA"],
        "code_presentation": ["2013J", "2013J"],
        "id_site": [1, 2],
        "date": [5, 10],
        "sum_click": [10, 5]
    })

    feature_matrix = build_day28_feature_matrix(
        student_info_df=dummy_info,
        student_reg_df=dummy_reg,
        student_vle_df=dummy_vle,
        cutoff_day=28,
        drop_leakage_columns=True
    )

    for forbidden in FORBIDDEN_LEAKAGE_COLUMNS:
        assert forbidden not in feature_matrix.columns, f"LEAKAGE: Found {forbidden} in columns!"
    assert not any("unreg" in c.lower() for c in feature_matrix.columns)


# =========================================================================
# 5. GroupKFold Cross-Validation Identity Leakage Prevention
# =========================================================================

def test_group_kfold_no_student_overlap():
    """Verify that GroupKFold ensures ZERO student overlap between train and val folds."""
    # Simulate a dataset where some students enroll in multiple modules
    data = pd.DataFrame({
        "id_student": [101, 101, 102, 103, 103, 104, 105, 106, 107, 108],
        "code_module": ["AAA", "BBB", "AAA", "AAA", "BBB", "CCC", "DDD", "EEE", "FFF", "GGG"],
        "feature_1": np.random.randn(10),
        "target": [0, 0, 1, 1, 1, 0, 1, 0, 1, 0]
    })

    gkf = GroupKFold(n_splits=3)
    for fold, (train_idx, val_idx) in enumerate(gkf.split(data, data["target"], groups=data["id_student"])):
        train_students = set(data.iloc[train_idx]["id_student"])
        val_students = set(data.iloc[val_idx]["id_student"])

        intersection = train_students.intersection(val_students)
        assert len(intersection) == 0, (
            f"Fold {fold} identity leakage: Students {intersection} present in both train and val splits!"
        )


# =========================================================================
# 6. Automated Audit Function Test
# =========================================================================

def test_verify_zero_data_leakage_audit_function():
    """Verify that verify_zero_data_leakage catches simulated violations."""
    clean_df = pd.DataFrame({
        "id_student": [1, 2],
        "raw_final_result": ["Pass", "Fail"],
        "target_at_risk": [0, 1],
        "total_clicks_day28": [50, 10]
    })
    audit_clean = verify_zero_data_leakage(clean_df, cutoff_day=28)
    assert audit_clean["passed_all_checks"] is True

    # Leaked df
    dirty_df = pd.DataFrame({
        "id_student": [1, 2],
        "raw_final_result": ["Pass", "Fail"],
        "target_at_risk": [0, 1],
        "date_unregistration": [np.nan, 20]
    })
    audit_dirty = verify_zero_data_leakage(dirty_df, cutoff_day=28)
    assert audit_dirty["passed_all_checks"] is False
    assert "date_unregistration" in audit_dirty["leakage_columns_found"]
