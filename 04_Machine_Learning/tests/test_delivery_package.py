"""
Final ML Delivery Package Verification Tests (BI-52 - Day 9).
Component: 04_Machine_Learning/tests/test_delivery_package.py
"""

from pathlib import Path
import zipfile

import joblib


def test_final_delivery_artifacts_exist_and_are_valid():
    ml_dir = Path(__file__).resolve().parent.parent

    required_files = [
        ml_dir / "notebooks" / "Student_Early_Warning_ML.ipynb",
        ml_dir / "models" / "early_warning_model.joblib",
        ml_dir / "models" / "final_risk_model.joblib",
        ml_dir / "models" / "feature_scaler.joblib",
        ml_dir / "requirements.txt",
        ml_dir / "src" / "inference_test.py",
        ml_dir / "reports" / "ML_Model_Audit_Report.pdf",
        ml_dir / "04_Machine_Learning.zip",
    ]
    for path in required_files:
        assert path.exists(), f"Missing delivery artifact: {path}"
        assert path.stat().st_size > 0, f"Empty delivery artifact: {path}"

    # Ensure zip is under GitHub 50MB limit and contains key deliverables
    zip_path = ml_dir / "04_Machine_Learning.zip"
    assert zip_path.stat().st_size < 50 * 1024 * 1024

    with zipfile.ZipFile(zip_path, "r") as zf:
        names = set(zf.namelist())
        assert "notebooks/Student_Early_Warning_ML.ipynb" in names
        assert "models/early_warning_model.joblib" in names
        assert "models/feature_scaler.joblib" in names
        assert "src/inference_test.py" in names
        assert "requirements.txt" in names

    scaler = joblib.load(ml_dir / "models" / "feature_scaler.joblib")
    assert hasattr(scaler, "transform")
