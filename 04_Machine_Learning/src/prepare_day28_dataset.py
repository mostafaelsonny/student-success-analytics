"""
Executable script to prepare and validate the Day 28 Zero-Leakage Feature Matrix.
Task ID: BI-11
Component: 04_Machine_Learning/src/prepare_day28_dataset.py
"""

import logging
from pathlib import Path

import pandas as pd

from feature_engineering import (
    DAY_28_CUTOFF,
    FORBIDDEN_LEAKAGE_COLUMNS,
    extract_day28_features,
    get_feature_columns,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("PrepareDay28Dataset")


def resolve_student_vle_path(project_root: Path) -> Path:
    """Finds studentVle.csv in data/raw/ or project root."""
    candidates = [
        project_root / "data" / "raw" / "studentVle.csv",
        project_root / "studentVle.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "studentVle.csv not found in data/raw/ or project root."
    )


def load_vle_up_to_day28(vle_path: Path, cutoff_day: int = DAY_28_CUTOFF) -> pd.DataFrame:
    """
    Streams studentVle.csv in chunks and keeps only rows with date <= cutoff_day
    to maintain low memory footprint.
    """
    chunks = []
    total_rows = 0
    for chunk in pd.read_csv(vle_path, chunksize=500_000):
        total_rows += len(chunk)
        filtered = chunk[pd.to_numeric(chunk["date"], errors="coerce") <= cutoff_day]
        chunks.append(filtered)

    df = pd.concat(chunks, ignore_index=True) if chunks else pd.DataFrame()
    logger.info(
        "Streamed %s raw studentVle rows -> retained %s rows (date <= %d).",
        f"{total_rows:,}",
        f"{len(df):,}",
        cutoff_day,
    )
    return df


def main() -> Path:
    ml_dir = Path(__file__).resolve().parent.parent
    project_root = ml_dir.parent
    raw_dir = project_root / "data" / "raw"
    out_dir = ml_dir / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Loading core OULAD tables from %s", raw_dir)
    student_info = pd.read_csv(raw_dir / "studentInfo.csv", na_values=["?"])
    student_reg = pd.read_csv(raw_dir / "studentRegistration.csv", na_values=["?"])
    vle_meta = pd.read_csv(raw_dir / "vle.csv", na_values=["?"])
    assessments = pd.read_csv(raw_dir / "assessments.csv", na_values=["?"])
    student_assess = pd.read_csv(raw_dir / "studentAssessment.csv", na_values=["?"])

    vle_path = resolve_student_vle_path(project_root)
    student_vle_day28 = load_vle_up_to_day28(vle_path, cutoff_day=DAY_28_CUTOFF)

    feature_matrix = extract_day28_features(
        student_info_df=student_info,
        student_reg_df=student_reg,
        student_vle_df=student_vle_day28,
        vle_df=vle_meta,
        assessments_df=assessments,
        student_assessment_df=student_assess,
        cutoff_day=DAY_28_CUTOFF,
    )

    feature_cols = get_feature_columns(feature_matrix)
    leaked = [c for c in FORBIDDEN_LEAKAGE_COLUMNS if c in feature_cols]
    assert not leaked, f"Leakage columns found in feature list: {leaked}"

    out_path = out_dir / "day28_feature_matrix.csv"
    feature_matrix.to_csv(out_path, index=False)
    logger.info(
        "Saved Day 28 feature matrix to %s (%d rows x %d cols, %d model features).",
        out_path,
        len(feature_matrix),
        feature_matrix.shape[1],
        len(feature_cols),
    )
    return out_path


if __name__ == "__main__":
    main()
