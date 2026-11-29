"""
Executable Script: Prepare & Clean Day 28 Feature Matrix with Zero Data Leakage
Author: Febronio (Machine Learning Engineer)
Sprint: Day 2 — Task BI-11
Component: 04_Machine_Learning/src/prepare_day28_dataset.py
"""

import os
import sys
import logging
import pandas as pd
import numpy as np

# Add src to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from feature_engineering import (
    build_day28_feature_matrix,
    verify_zero_data_leakage,
    DAY_28_CUTOFF
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("PrepareDay28Dataset")

# Data File Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RAW_DATA_DIR = os.path.join(BASE_DIR, "data", "raw")
SAMPLES_DIR = os.path.join(BASE_DIR, "data", "samples")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "processed")


def load_raw_datasets():
    """Loads all OULAD raw CSV files, handling large VLE fallback gracefully."""
    logger.info("Loading OULAD raw datasets...")

    files = {
        "studentInfo": os.path.join(RAW_DATA_DIR, "studentInfo.csv"),
        "studentRegistration": os.path.join(RAW_DATA_DIR, "studentRegistration.csv"),
        "assessments": os.path.join(RAW_DATA_DIR, "assessments.csv"),
        "studentAssessment": os.path.join(RAW_DATA_DIR, "studentAssessment.csv"),
        "vle": os.path.join(RAW_DATA_DIR, "vle.csv"),
        "studentVle": os.path.join(RAW_DATA_DIR, "studentVle.csv"),
        "sampleVle": os.path.join(SAMPLES_DIR, "sample_studentVle_10k.csv")
    }

    info_df = pd.read_csv(files["studentInfo"], na_values=["?", ""])
    reg_df = pd.read_csv(files["studentRegistration"], na_values=["?", ""])
    assessments_df = pd.read_csv(files["assessments"], na_values=["?", ""])
    student_assess_df = pd.read_csv(files["studentAssessment"], na_values=["?", ""])
    vle_df = pd.read_csv(files["vle"], na_values=["?", ""])

    # Check for full studentVle or sample
    if os.path.exists(files["studentVle"]):
        logger.info(f"Using full studentVle.csv from: {files['studentVle']}")
        vle_data_df = pd.read_csv(files["studentVle"])
    elif os.path.exists(files["sampleVle"]):
        logger.info(f"Full studentVle.csv not present in repo. Using sample dataset: {files['sampleVle']}")
        vle_data_df = pd.read_csv(files["sampleVle"])
    else:
        raise FileNotFoundError("Neither studentVle.csv nor sample_studentVle_10k.csv found.")

    logger.info("Raw datasets loaded successfully.")
    return info_df, reg_df, vle_data_df, vle_df, assessments_df, student_assess_df


def main():
    logger.info("=== STARTING DAY 28 FEATURE PREPARATION PIPELINE ===")
    
    # 1. Load data
    info_df, reg_df, vle_data_df, vle_df, assessments_df, student_assess_df = load_raw_datasets()

    # 2. Build feature matrix with Day 28 cutoff
    features_df = build_day28_feature_matrix(
        student_info_df=info_df,
        student_reg_df=reg_df,
        student_vle_df=vle_data_df,
        vle_meta_df=vle_df,
        assessments_df=assessments_df,
        student_assessment_df=student_assess_df,
        cutoff_day=DAY_28_CUTOFF,
        drop_leakage_columns=True
    )

    # 3. Run automated zero data leakage verification
    audit = verify_zero_data_leakage(
        feature_matrix=features_df,
        raw_vle_df=vle_data_df,
        cutoff_day=DAY_28_CUTOFF
    )

    if not audit["passed_all_checks"]:
        logger.error("DATA LEAKAGE AUDIT FAILED! Halting export.")
        sys.exit(1)

    # 4. Save processed dataset
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, "day28_feature_matrix.csv")
    features_df.to_csv(output_path, index=False)
    logger.info(f"Processed Day 28 Feature Matrix saved to: {output_path}")

    # 5. Output Summary Statistics
    print("\n" + "=" * 60)
    print("🎯 DAY 28 FEATURE MATRIX SUMMARY REPORT")
    print("=" * 60)
    print(f"Total Enrollments: {len(features_df):,}")
    print(f"Total Columns: {len(features_df.columns)}")
    print("\nTarget Breakdown:")
    target_counts = features_df["target_at_risk"].value_counts()
    target_pcts = features_df["target_at_risk"].value_counts(normalize=True) * 100
    for val, name in [(1, "At-Risk (Fail + Withdrawn)"), (0, "Successful (Pass + Distinction)")]:
        print(f"  Class {val} [{name}]: {target_counts.get(val, 0):,} ({target_pcts.get(val, 0.0):.2f}%)")

    print("\nFeature Columns Generated:")
    for col in features_df.columns:
        print(f"  - {col} ({features_df[col].dtype})")

    print("\nZero Data Leakage Status: VERIFIED & CONFIRMED ✅")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
