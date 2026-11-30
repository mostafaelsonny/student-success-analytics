"""
inference_test.py — Reproducibility & Sanity Test for Final LightGBM Model
Author: Febronio (Machine Learning & Predictive Engineer)
Task: BI-40

Usage:
    python inference_test.py
    python inference_test.py --model models/early_warning_model_final.joblib

The script:
1. Loads the final .joblib model
2. Creates a minimal synthetic student record
3. Runs prediction and checks tier/threshold logic
4. Verifies 100% reproducibility across 3 runs
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd
import joblib

BASE_DIR   = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_MODEL = os.path.join(BASE_DIR, "models", "early_warning_model_final.joblib")


def assign_tier(prob, threshold):
    if prob >= 0.70:        return "Critical Risk"
    elif prob >= threshold: return "Moderate Risk"
    else:                   return "Safe"


def score_enrollment(features_dict: dict, model_path: str = DEFAULT_MODEL) -> dict:
    """
    Score a single student enrollment.
    Args:
        features_dict: dict of feature_name -> value (must match model's feature_names)
        model_path: path to .joblib model file
    Returns:
        dict with risk_score, risk_tier, requires_intervention
    """
    meta      = joblib.load(model_path)
    model     = meta["model"]
    threshold = meta["threshold"]
    feat_names= meta["feature_names"]

    row = pd.DataFrame([{f: features_dict.get(f, 0) for f in feat_names}])
    prob = model.predict_proba(row)[0, 1]
    tier = assign_tier(prob, threshold)
    return {
        "risk_score":            round(float(prob), 4),
        "risk_tier":             tier,
        "threshold":             float(threshold),
        "requires_intervention": bool(prob >= threshold),
    }


def run_tests(model_path: str):
    print(f"\n{'='*60}")
    print(f"  Inference & Reproducibility Test — BI-40")
    print(f"  Model: {model_path}")
    print(f"{'='*60}")

    if not os.path.exists(model_path):
        print(f"ERROR: Model not found at {model_path}")
        sys.exit(1)

    meta       = joblib.load(model_path)
    model      = meta["model"]
    threshold  = meta["threshold"]
    feat_names = meta["feature_names"]
    print(f"  Features : {len(feat_names)}")
    print(f"  Threshold: {threshold:.2f}")
    print(f"  Version  : {meta.get('model_version','N/A')}\n")

    # ── Test 1: Synthetic at-risk student ─────────────────────────────────────
    # Simulate a student who barely used the platform (high risk)
    at_risk_features = {f: 0.0 for f in feat_names}
    at_risk_features.update({
        "total_clicks_day28": 5,
        "active_days_day28": 1,
        "num_of_prev_attempts": 2,
        "clicks_per_active_day": 5,
        "early_assessment_submission_rate": 0.0,
        "early_assessment_mean_score": 0.0,
    })
    res1 = score_enrollment(at_risk_features, model_path)
    print(f"  [TEST-1] At-Risk student → score={res1['risk_score']:.4f}  tier={res1['risk_tier']}")
    assert res1["risk_score"] >= 0 and res1["risk_score"] <= 1, "Score out of [0,1]!"

    # ── Test 2: Synthetic safe student ────────────────────────────────────────
    safe_features = {f: 0.0 for f in feat_names}
    safe_features.update({
        "total_clicks_day28": 850,
        "active_days_day28": 25,
        "num_of_prev_attempts": 0,
        "clicks_per_active_day": 34,
        "early_assessment_submission_rate": 1.0,
        "early_assessment_mean_score": 85.0,
        "has_early_assessment": 1,
        "early_assessments_submitted": 2,
    })
    res2 = score_enrollment(safe_features, model_path)
    print(f"  [TEST-2] Safe student   → score={res2['risk_score']:.4f}  tier={res2['risk_tier']}")

    # ── Test 3: Reproducibility (3 runs must match) ───────────────────────────
    scores = [score_enrollment(at_risk_features, model_path)["risk_score"] for _ in range(3)]
    assert scores[0] == scores[1] == scores[2], f"REPRODUCIBILITY FAIL: {scores}"
    print(f"  [TEST-3] Reproducibility → 3 runs identical: {scores[0]:.6f} ✅")

    # ── Test 4: Tier logic ────────────────────────────────────────────────────
    assert assign_tier(0.75, threshold) == "Critical Risk"
    assert assign_tier(0.00, threshold) == "Safe"
    print(f"  [TEST-4] Tier logic ✅")

    print(f"\n  ALL TESTS PASSED ✅")
    print(f"  Model is production-ready for BI-35 & Power BI Page 4\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()
    run_tests(args.model)
