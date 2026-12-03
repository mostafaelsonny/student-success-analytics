"""
Feature Engineering Pipeline enforcing Day 28 Cutoff (Strict Zero Data Leakage).
Task ID: BI-11
Component: 04_Machine_Learning/src/feature_engineering.py
"""

import logging
from typing import List, Optional

import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("FeatureEngineering")

DAY_28_CUTOFF = 28
AT_RISK_CLASSES = {"Fail", "Withdrawn"}
SUCCESSFUL_CLASSES = {"Pass", "Distinction"}

FORBIDDEN_LEAKAGE_COLUMNS = {
    "date_unregistration",
    "unregistration_date",
    "unregistered",
    "is_withdrawn",
    "final_result",
}

METADATA_AND_TARGET_COLUMNS = {
    "id_student",
    "code_module",
    "code_presentation",
    "raw_final_result",
    "target_at_risk",
    "final_result",
}

EDUCATION_ORDINAL_MAP = {
    "No Formal quals": 0,
    "Lower Than A Level": 1,
    "A Level or Equivalent": 2,
    "HE Qualification": 3,
    "Post Graduate Qualification": 4,
}

AGE_BAND_ORDINAL_MAP = {
    "0-35": 0,
    "35-55": 1,
    "55<=": 2,
}

TOP_ACTIVITY_TYPES = [
    "forumng",
    "oucontent",
    "homepage",
    "quiz",
    "subpage",
    "resource",
    "url",
]

GROUP_KEYS = ["id_student", "code_module", "code_presentation"]


def create_binary_target(student_info_df: pd.DataFrame) -> pd.DataFrame:
    """
    Maps OULAD final_result to the official binary target:
    - Pass / Distinction -> 0 (Successful)
    - Fail / Withdrawn   -> 1 (At-Risk)
    Preserves 'raw_final_result' for descriptive reporting.
    """
    df = student_info_df.copy()
    if "final_result" not in df.columns:
        raise ValueError("Column 'final_result' not found in student_info_df.")

    df["raw_final_result"] = df["final_result"]
    df["target_at_risk"] = df["final_result"].apply(
        lambda x: 1 if str(x).strip() in AT_RISK_CLASSES else (
            0 if str(x).strip() in SUCCESSFUL_CLASSES else np.nan
        )
    )

    if df["target_at_risk"].isnull().any():
        unknown = df[df["target_at_risk"].isnull()]["final_result"].unique()
        raise ValueError(f"Unexpected final_result values: {unknown}")

    df["target_at_risk"] = df["target_at_risk"].astype(int)
    logger.info(
        "Target created: At-Risk (1) = %d (%.2f%%), Successful (0) = %d (%.2f%%)",
        (df["target_at_risk"] == 1).sum(),
        (df["target_at_risk"] == 1).mean() * 100,
        (df["target_at_risk"] == 0).sum(),
        (df["target_at_risk"] == 0).mean() * 100,
    )
    return df


def filter_vle_activity_day28(
    student_vle_df: pd.DataFrame,
    cutoff_day: int = DAY_28_CUTOFF,
) -> pd.DataFrame:
    """
    Strictly filters VLE interactions to date <= cutoff_day (Day 28).
    Pre-course interactions (date < 0) are preserved; any date > cutoff_day is dropped.
    """
    if "date" not in student_vle_df.columns:
        raise ValueError("student_vle_df must contain a 'date' column.")

    total_records = len(student_vle_df)
    dates = pd.to_numeric(student_vle_df["date"], errors="coerce")
    filtered_df = student_vle_df[dates <= cutoff_day].copy()

    logger.info(
        "VLE filter (date <= %d): kept %s / %s records.",
        cutoff_day,
        f"{len(filtered_df):,}",
        f"{total_records:,}",
    )
    if not filtered_df.empty:
        assert (pd.to_numeric(filtered_df["date"], errors="coerce") <= cutoff_day).all(), (
            f"LEAKAGE DETECTED: VLE records with date > {cutoff_day} remain!"
        )
    return filtered_df


def extract_vle_features(
    vle_filtered_df: pd.DataFrame,
    vle_meta_df: Optional[pd.DataFrame] = None,
    cutoff_day: int = DAY_28_CUTOFF,
) -> pd.DataFrame:
    """
    Extracts Day 28 behavioral VLE engagement features at the enrollment grain.
    """
    expected_activity_cols = [f"clicks_{act}" for act in TOP_ACTIVITY_TYPES] + ["clicks_other"]
    if vle_filtered_df.empty:
        cols = GROUP_KEYS + [
            "clicks_before_day0",
            "total_clicks_day28",
            "active_days_day28",
            "clicks_per_active_day",
            "days_since_last_click",
            "clicks_week1_2",
            "clicks_week3_4",
            "engagement_trend_ratio",
        ] + expected_activity_cols
        return pd.DataFrame(columns=cols)

    vle = vle_filtered_df.copy()
    vle["date"] = pd.to_numeric(vle["date"], errors="coerce")
    vle["sum_click"] = pd.to_numeric(vle["sum_click"], errors="coerce").fillna(0)

    total_clicks = vle.groupby(GROUP_KEYS)["sum_click"].sum().rename("total_clicks_day28")
    early_clicks = (
        vle[vle["date"] < 0].groupby(GROUP_KEYS)["sum_click"].sum().rename("clicks_before_day0")
    )
    active_days = vle.groupby(GROUP_KEYS)["date"].nunique().rename("active_days_day28")
    last_click_day = vle.groupby(GROUP_KEYS)["date"].max().rename("last_click_day")
    week1_2 = (
        vle[(vle["date"] >= 0) & (vle["date"] <= 14)]
        .groupby(GROUP_KEYS)["sum_click"]
        .sum()
        .rename("clicks_week1_2")
    )
    week3_4 = (
        vle[(vle["date"] > 14) & (vle["date"] <= cutoff_day)]
        .groupby(GROUP_KEYS)["sum_click"]
        .sum()
        .rename("clicks_week3_4")
    )

    vle_agg = pd.concat(
        [total_clicks, early_clicks, active_days, last_click_day, week1_2, week3_4],
        axis=1,
    ).reset_index()

    vle_agg["clicks_before_day0"] = vle_agg["clicks_before_day0"].fillna(0)
    vle_agg["clicks_week1_2"] = vle_agg["clicks_week1_2"].fillna(0)
    vle_agg["clicks_week3_4"] = vle_agg["clicks_week3_4"].fillna(0)
    vle_agg["clicks_per_active_day"] = (
        vle_agg["total_clicks_day28"] / vle_agg["active_days_day28"].replace(0, np.nan)
    ).fillna(0).round(2)
    vle_agg["days_since_last_click"] = (cutoff_day - vle_agg["last_click_day"]).fillna(99)
    vle_agg["engagement_trend_ratio"] = (
        (vle_agg["clicks_week3_4"] + 1.0) / (vle_agg["clicks_week1_2"] + 1.0)
    ).round(3)
    vle_agg = vle_agg.drop(columns=["last_click_day"])

    if vle_meta_df is not None and "activity_type" in vle_meta_df.columns:
        vle_merged = vle.merge(
            vle_meta_df[["id_site", "activity_type"]].drop_duplicates("id_site"),
            on="id_site",
            how="left",
        )
        vle_merged["norm_activity"] = vle_merged["activity_type"].apply(
            lambda x: str(x).lower().strip()
            if str(x).lower().strip() in TOP_ACTIVITY_TYPES
            else "other"
        )
        activity_pivoted = (
            vle_merged.pivot_table(
                index=GROUP_KEYS,
                columns="norm_activity",
                values="sum_click",
                aggfunc="sum",
                fill_value=0,
            )
            .add_prefix("clicks_")
            .reset_index()
        )
        vle_agg = vle_agg.merge(activity_pivoted, on=GROUP_KEYS, how="left")

    for col in expected_activity_cols:
        if col not in vle_agg.columns:
            vle_agg[col] = 0

    return vle_agg


def extract_early_assessment_features(
    assessments_df: Optional[pd.DataFrame],
    student_assessment_df: Optional[pd.DataFrame],
    cutoff_day: int = DAY_28_CUTOFF,
) -> tuple:
    """
    Extracts early assessment submission counts and scores strictly <= cutoff_day.
    Both assessment due date (assessments.date) and submission date (date_submitted)
    must be <= cutoff_day. Missing '?' scores are preserved as NaN, not 0.
    Returns (student_early_assess_df, module_early_counts_df).
    """
    if assessments_df is None or student_assessment_df is None:
        return None, None

    assess = assessments_df.copy()
    assess["date"] = pd.to_numeric(assess["date"], errors="coerce")
    early_assess = assess[assess["date"] <= cutoff_day].copy()

    module_counts = (
        early_assess.groupby(["code_module", "code_presentation"])["id_assessment"]
        .nunique()
        .rename("early_assessments_available")
        .reset_index()
    )

    sa = student_assessment_df.copy()
    sa["date_submitted"] = pd.to_numeric(sa["date_submitted"], errors="coerce")
    sa["score"] = pd.to_numeric(sa["score"], errors="coerce")

    merged = sa.merge(
        early_assess[["id_assessment", "code_module", "code_presentation", "date"]],
        on="id_assessment",
        how="inner",
    )
    merged = merged[merged["date_submitted"] <= cutoff_day].copy()

    if merged.empty:
        empty_df = pd.DataFrame(
            columns=GROUP_KEYS + [
                "early_assessments_submitted",
                "avg_early_score",
                "early_score_missing_count",
            ]
        )
        return empty_df, module_counts

    assert (merged["date"] <= cutoff_day).all(), "LEAKAGE: Assessment due date > cutoff_day!"
    assert (merged["date_submitted"] <= cutoff_day).all(), (
        "LEAKAGE: Assessment submission date > cutoff_day!"
    )

    merged["is_missing_score"] = merged["score"].isnull().astype(int)
    agg = (
        merged.groupby(GROUP_KEYS)
        .agg(
            early_assessments_submitted=("id_assessment", "nunique"),
            avg_early_score=("score", "mean"),
            early_score_missing_count=("is_missing_score", "sum"),
        )
        .reset_index()
    )
    agg["avg_early_score"] = agg["avg_early_score"].round(2)
    return agg, module_counts


def extract_day28_features(
    student_info_df: pd.DataFrame,
    student_reg_df: pd.DataFrame,
    student_vle_df: pd.DataFrame,
    vle_df: Optional[pd.DataFrame] = None,
    assessments_df: Optional[pd.DataFrame] = None,
    student_assessment_df: Optional[pd.DataFrame] = None,
    cutoff_day: int = DAY_28_CUTOFF,
) -> pd.DataFrame:
    """
    End-to-end Day 28 feature engineering pipeline at enrollment grain
    (id_student, code_module, code_presentation) with strict Zero Data Leakage.
    """
    # 1. Target formulation
    info_df = (
        create_binary_target(student_info_df)
        if "final_result" in student_info_df.columns
        else student_info_df.copy()
    )

    # 2. Drop forbidden leakage columns from registration & info before merging
    reg_clean = student_reg_df.drop(
        columns=[c for c in FORBIDDEN_LEAKAGE_COLUMNS if c in student_reg_df.columns],
        errors="ignore",
    ).copy()
    info_clean = info_df.drop(
        columns=[c for c in FORBIDDEN_LEAKAGE_COLUMNS if c in info_df.columns],
        errors="ignore",
    ).copy()

    base_df = info_clean.merge(reg_clean, on=GROUP_KEYS, how="left")

    # 3. Ordinal & binary demographic encodings
    if "highest_education" in base_df.columns:
        base_df["highest_education_ord"] = base_df["highest_education"].map(EDUCATION_ORDINAL_MAP)
    if "age_band" in base_df.columns:
        base_df["age_band_ord"] = base_df["age_band"].map(AGE_BAND_ORDINAL_MAP)
    if "disability" in base_df.columns:
        base_df["disability_flag"] = (base_df["disability"].astype(str).str.strip() == "Y").astype(int)
    if "date_registration" in base_df.columns:
        base_df["date_registration"] = pd.to_numeric(base_df["date_registration"], errors="coerce")

    # 4. Day 28 VLE features
    vle_filtered = filter_vle_activity_day28(student_vle_df, cutoff_day=cutoff_day)
    vle_features = extract_vle_features(vle_filtered, vle_meta_df=vle_df, cutoff_day=cutoff_day)
    features_df = base_df.merge(vle_features, on=GROUP_KEYS, how="left")

    # Fill inactivity with 0 (students with no clicks <= Day 28)
    zero_fill_cols = [
        c for c in features_df.columns
        if c.startswith("clicks_") or c in {
            "total_clicks_day28",
            "active_days_day28",
            "clicks_per_active_day",
        }
    ]
    features_df[zero_fill_cols] = features_df[zero_fill_cols].fillna(0)
    if "days_since_last_click" in features_df.columns:
        features_df["days_since_last_click"] = features_df["days_since_last_click"].fillna(99)
    if "engagement_trend_ratio" in features_df.columns:
        features_df["engagement_trend_ratio"] = features_df["engagement_trend_ratio"].fillna(1.0)

    # 5. Early assessment features (<= Day 28)
    early_assess_df, module_counts_df = extract_early_assessment_features(
        assessments_df, student_assessment_df, cutoff_day=cutoff_day
    )
    if module_counts_df is not None:
        features_df = features_df.merge(
            module_counts_df, on=["code_module", "code_presentation"], how="left"
        )
        features_df["early_assessments_available"] = (
            features_df["early_assessments_available"].fillna(0).astype(int)
        )
    if early_assess_df is not None:
        features_df = features_df.merge(early_assess_df, on=GROUP_KEYS, how="left")
        features_df["early_assessments_submitted"] = (
            features_df["early_assessments_submitted"].fillna(0).astype(int)
        )
        features_df["early_score_missing_count"] = (
            features_df["early_score_missing_count"].fillna(0).astype(int)
        )
        avail = features_df["early_assessments_available"].replace(0, np.nan)
        features_df["early_submission_rate"] = (
            (features_df["early_assessments_submitted"] / avail).fillna(0.0).round(3)
        )

    # 6. Final strict zero-leakage verification
    leaked = [c for c in FORBIDDEN_LEAKAGE_COLUMNS if c in features_df.columns]
    assert not leaked, f"LEAKAGE DETECTED: Forbidden columns present: {leaked}"

    return features_df


def get_feature_columns(df: pd.DataFrame) -> List[str]:
    """Returns model input feature columns excluding IDs, target, and forbidden columns."""
    excluded = METADATA_AND_TARGET_COLUMNS | FORBIDDEN_LEAKAGE_COLUMNS
    return [c for c in df.columns if c not in excluded]
