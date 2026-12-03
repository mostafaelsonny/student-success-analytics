"""
Reproducibility, Seed Lock & Inference Smoke Tests (BI-40 - Day 7).
Component: 04_Machine_Learning/tests/test_reproducibility.py
"""

import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from baseline_model import RANDOM_STATE as BASELINE_SEED  # noqa: E402
from inference_test import run_inference_smoke_test  # noqa: E402


def test_random_seed_locked_to_42():
    assert BASELINE_SEED == 42


def test_requirements_pinned():
    req_path = Path(__file__).resolve().parent.parent / "requirements.txt"
    lines = [ln.strip() for ln in req_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for pkg in ("scikit-learn==", "lightgbm==", "xgboost==", "pandas=="):
        assert any(ln.startswith(pkg) for ln in lines), f"Expected pinned {pkg} in requirements.txt"


def test_inference_smoke_and_key_alignment():
    ml_dir = Path(__file__).resolve().parent.parent
    result = run_inference_smoke_test(ml_dir)
    assert result["matched_rows"] == 32593
    assert result["disengaged"]["risk_probability"] > result["engaged"]["risk_probability"]
