"""
Automated QA, Zero-Leakage & Audit Report Verification Tests (BI-46 - Day 8).
Component: 04_Machine_Learning/tests/test_model_audit.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from audit_model import run_leakage_and_group_audit  # noqa: E402


def test_day28_matrix_passes_leakage_and_group_audit():
    ml_dir = Path(__file__).resolve().parent.parent
    matrix_df = pd.read_csv(ml_dir / "data" / "processed" / "day28_feature_matrix.csv")
    res = run_leakage_and_group_audit(matrix_df, n_splits=5)
    assert res["leakage_audit_passed"] is True
    assert res["max_student_overlap"] == 0
    assert res["max_implied_vle_day"] <= 28
    assert res["forbidden_columns_in_X"] == []


def test_audit_reports_and_thresholds_meet_acceptance_criteria():
    ml_dir = Path(__file__).resolve().parent.parent
    reports_dir = ml_dir / "reports"

    pdf_path = reports_dir / "ML_Model_Audit_Report.pdf"
    md_path = reports_dir / "ML_Model_Audit_Report.md"
    json_path = reports_dir / "ml_model_audit_metrics.json"

    assert pdf_path.exists() and pdf_path.stat().st_size > 10_000
    assert md_path.exists() and md_path.stat().st_size > 500
    assert json_path.exists()

    data = json.loads(json_path.read_text(encoding="utf-8"))
    perf = data["performance_at_0_40"]
    assert perf["roc_auc"] > 0.75
    assert perf["recall"] > 0.70
    assert perf["brier_score"] < 0.25
