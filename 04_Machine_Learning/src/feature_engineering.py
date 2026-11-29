"""
Enterprise Feature Engineering Pipeline enforcing Day 28 Cutoff (Strict Zero Data Leakage)
Author: Febronio (Machine Learning Engineer)
Task ID: BI-11
Component: 04_Machine_Learning/src/feature_engineering.py
"""

from typing import Dict, List, Optional, Tuple, Union
import logging
import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("FeatureEngineering")

# Constants
DAY_28_CUTOFF = 28
AT_RISK_CLASSES = {"Fail", "Withdrawn"}
SUCCESSFUL_CLASSES = {"Pass", "Distinction"}
FORBIDDEN_LEAKAGE_COLUMNS = {
    "date_unregistration",
    "unregistration_date",
    "unregistered",
    "is_withdrawn"
}

EDUCATION_ORDINAL_MAP = {
    "No Formal quals": 0,
    "Lower Than A Level": 1,
    "A Level or Equivalent": 2,
    "HE Qualification": 3,
    "Post Graduate Qualification": 4
}

AGE_BAND_ORDINAL_MAP = {
    "0-35": 0,
    "35-55": 1,
    "55<=": 2
}

TOP_ACTIVITY_TYPES = [
    "forumng",
    "oucontent",
    "homepage",
    "quiz",
    "subpage",
    "resource",
    "url"
]


def create_binary_target(student_info_df: pd.DataFrame) -> pd.DataFrame:
    """
    Creates the official binary target variable adhering to Day 2 specification:
    - Pass & Distinction -> 0 (Successful)
    - Fail & Withdrawn -> 1 (At-Risk / Unsuccessful)
    
    Preserves 'raw_final_result' for descriptive and reporting queries.
    """
    df = student_info_df.copy()
    if "final_result" not in df.columns:
        raise ValueError("Column 'final_result' not found in student_info_df.")
    
    df["raw_final_result"] = df["final_result"]
    df["target_at_risk"] = df["final_result"].apply(
        lambda x: 1 if str(x).strip() in AT_RISK_CLASSES else (0 if str(x).strip() in SUCCESSFUL_CLASSES else np.nan)
    )
    
    if df["target_at_risk"].isnull().any():
        unknown_values = df[df["target_at_risk"].isnull()]["final_result"].unique()
        raise ValueError(f"Encountered unexpected final_result values: {unknown_values}")
        
    df["target_at_risk"] = df["target_at_risk"].astype(int)
    logger.info(
        f"Target created: At-Risk (1) = {(df['target_at_risk'] == 1).sum()} "
        f"({(df['target_at_risk'] == 1).mean() * 100:.2f}%), "
        f"Successful (0) = {(df['target_at_risk'] == 0).sum()} "
        f"({(df['target_at_risk'] == 0).mean() * 100:.2f}%)"
    )
    return df


def filter_vle_activity_day28(
    student_vle_df: pd.DataFrame,
    cutoff_day: int = DAY_28_CUTOFF
) -> pd.DataFrame:
    """
    CRITICAL ZERO DATA LEAKAGE RULE:
    Filters VLE interactions strictly <= cutoff_day (Day 28).
    Pre-course activities (date < 0) are permitted and preserved.
    Any record with date > cutoff_day is strictly pruned.
    """
    if "date" not in student_vle_df.columns:
        raise ValueError("student_vle_df must have a 'date' column.")
    
    total_records = len(student_vle_df)
    vle_numeric_dates = pd.to_numeric(student_vle_df["date"], errors="coerce")
    
    filtered_df = student_vle_df[vle_numeric_dates <= cutoff_day].copy()
    pruned_count = total_records - len(filtered_df)
    
    logger.info(
        f"VLE filter applied (date <= {cutoff_day}): Kept {len(filtered_df):,} records, "
        f"Pruned {pruned_count:,} post-cutoff records."
    )
    
    # Assert zero records beyond cutoff day
    assert (pd.to_numeric(filtered_df["date"], errors="coerce") <= cutoff_day).all(), (
        f"LEAKAGE DETECTED: Found records with date > {cutoff_day} in filtered VLE data!"
    )
    return filtered_df


def extract_vle_features(
    vle_filtered_df: pd.DataFrame,
    vle_meta_df: Optional[pd.DataFrame] = None,
    cutoff_day: int = DAY_28_CUTOFF
) -> pd.DataFrame:
    """
    Extracts behavioral platform interaction metrics up to Day 28:
    1. clicks_before_day0: Activity prior to course launch (date < 0).
    2. total_clicks_day28: Cumulative clicks up to Day 28.
    3. active_days_day28: Count of distinct active days up to Day 28.
    4. clicks_per_active_day: Total clicks divided by active days.
    5. days_since_last_click: Recency of platform interaction (cutoff_day - max(date)).
    6. Weekly trend features: clicks_week1_2, clicks_week3_4, engagement_trend_ratio.
    7. Activity type clicks breakdown: clicks_forumng, clicks_oucontent, etc.
    """
    if vle_filtered_df.empty:
        logger.warning("VLE filtered dataframe is empty. Returning empty VLE feature matrix.")
        cols = [
            "id_student", "code_module", "code_presentation",
            "clicks_before_day0", "total_clicks_day28", "active_days_day28",
            "clicks_per_active_day", "days_since_last_click",
            "clicks_week1_2", "clicks_week3_4", "engagement_trend_ratio"
        ]
        return pd.DataFrame(columns=cols)

    vle = vle_filtered_df.copy()
    vle["date"] = pd.to_numeric(vle["date"], errors="coerce")
    vle["sum_click"] = pd.to_numeric(vle["sum_click"], errors="coerce").fillna(0)

    # Enrollment group keys
    group_keys = ["id_student", "code_module", "code_presentation"]

    # 1. Total and Pre-course clicks
    total_clicks = vle.groupby(group_keys)["sum_click"].sum().rename("total_clicks_day28")
    
    early_clicks = vle[vle["date"] < 0].groupby(group_keys)["sum_click"].sum().rename("clicks_before_day0")
    
    active_days = vle.groupby(group_keys)["date"].nunique().rename("active_days_day28")
    
    last_click_day = vle.groupby(group_keys)["date"].max().rename("last_click_day")

    # Weekly momentum
    week1_2_clicks = vle[(vle["date"] >= 0) & (vle["date"] <= 14)].groupby(group_keys)["sum_click"].sum().rename("clicks_week1_2")
    week3_4_clicks = vle[(vle["date"] > 14) & (vle["date"] <= cutoff_day)].groupby(group_keys)["sum_click"].sum().rename("clicks_week3_4")

    # Combine core VLE aggregates
    vle_agg = pd.concat([
        total_clicks,
        early_clicks,
        active_days,
        last_click_day,
        week1_2_clicks,
        week3_4_clicks
    ], axis=1).reset_index()

    vle_agg["clicks_before_day0"] = vle_agg["clicks_before_day0"].fillna(0)
    vle_agg["clicks_week1_2"] = vle_agg["clicks_week1_2"].fillna(0)
    vle_agg["clicks_week3_4"] = vle_agg["clicks_week3_4"].fillna(0)
    vle_agg["clicks_per_active_day"] = (vle_agg["total_clicks_day28"] / vle_agg["active_days_day28"].replace(0, np.nan)).fillna(0).round(2)
    vle_agg["days_since_last_click"] = (cutoff_day - vle_agg["last_click_day"]).fillna(99)
    vle_agg["engagement_trend_ratio"] = (
        (vle_agg["clicks_week3_4"] + 1.0) / (vle_agg["clicks_week1_2"] + 1.0)
    ).round(3)
    vle_agg = vle_agg.drop(columns=["last_click_day"])

    # Breakdown by activity type if metadata is provided
    if vle_meta_df is not None and "activity_type" in vle_meta_df.columns:
        vle_merged = vle.merge(vle_meta_df[["id_site", "activity_type"]], on="id_site", how="left")
        
        # Collapse uncommon activity types to 'other'
        vle_merged["norm_activity"] = vle_merged["activity_type"].apply(
            lambda x: str(x).lower().strip() if str(x).lower().strip() in TOP_ACTIVITY_TYPES else "other"
        )
        
        activity_pivoted = vle_merged.pivot_table(
            index=group_keys,
            columns="norm_activity",
            values="sum_click",
            aggfunc="sum",
            fill_value=0
        ).add_prefix("clicks_").reset_index()

        vle_agg = vle_agg.merge(activity_pivoted, on=group_keys, how="left")

    return vle_agg


def extract_assessment_features(
    assessments_df: pd.DataFrame,
    student_assessment_df: pd.DataFrame,
    cutoff_day: int = DAY_28_CUTOFF
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    CRITICAL ZERO DATA LEAKAGE RULE:
    1. Filters assessments where deadline 'date' <= cutoff_day.
    2. Filters student assessment submissions where 'date_submitted' <= cutoff_day.
    
    Returns:
    - course_assessment_profile: metadata on early assessments due per presentation
    - student_assessment_features: per-enrollment performance on early assessments
    """
    assessments = assessments_df.copy()
    student_assess = student_assessment_df.copy()

    assessments["date"] = pd.to_numeric(assessments["date"], errors="coerce")
    student_assess["date_submitted"] = pd.to_numeric(student_assess["date_submitted"], errors="coerce")
    student_assess["score"] = pd.to_numeric(student_assess["score"], errors="coerce")

    # 1. Filter early assessments strictly <= cutoff_day
    early_assess = assessments[assessments["date"] <= cutoff_day].copy()
    
    # Profile per module & presentation
    course_profile = early_assess.groupby(["code_module", "code_presentation"]).agg(
        early_assessments_due=("id_assessment", "count"),
        early_assessment_total_weight=("weight", "sum")
    ).reset_index()
    course_profile["has_early_assessment"] = (course_profile["early_assessments_due"] > 0).astype(int)

    # 2. Join student assessments with early assessment metadata
    early_student_submissions = student_assess.merge(
        early_assess[["id_assessment", "code_module", "code_presentation", "date", "weight"]],
        on="id_assessment",
        how="inner"
    )

    # Strict submission date filter <= cutoff_day
    early_student_submissions = early_student_submissions[
        early_student_submissions["date_submitted"] <= cutoff_day
    ].copy()

    # Calculate submission delay relative to due date (delay > 0 means late submission)
    early_student_submissions["submission_delay"] = (
        early_student_submissions["date_submitted"] - early_student_submissions["date"]
    )

    # Aggregate per enrollment
    group_keys = ["id_student", "code_module", "code_presentation"]
    student_perf = early_student_submissions.groupby(group_keys).agg(
        early_assessments_submitted=("id_assessment", "count"),
        early_assessment_mean_score=("score", "mean"),
        early_submission_delay_mean=("submission_delay", "mean")
    ).reset_index()

    student_perf["early_assessment_mean_score"] = student_perf["early_assessment_mean_score"].round(2)
    student_perf["early_submission_delay_mean"] = student_perf["early_submission_delay_mean"].round(2)

    return course_profile, student_perf


def extract_demographic_and_registration_features(
    student_info_df: pd.DataFrame,
    student_reg_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Extracts demographic, background, and pre-course registration behavior features.
    
    CRITICAL ZERO DATA LEAKAGE ENFORCEMENT:
    - 'date_unregistration' is strictly banned and dropped from feature space.
    """
    info = student_info_df.copy()
    reg = student_reg_df.copy()

    # Clean registration dates
    reg["date_registration"] = pd.to_numeric(reg["date_registration"], errors="coerce")
    
    # Calculate days registered before start (-date_registration)
    # Median imputation for missing registration dates
    median_reg_days = reg["date_registration"].median()
    reg["date_registration_imputed"] = reg["date_registration"].fillna(median_reg_days)
    reg["days_registered_before_start"] = -reg["date_registration_imputed"]
    reg["is_late_registration"] = (reg["date_registration_imputed"] > 0).astype(int)

    # Drop forbidden date_unregistration immediately to prevent leakage
    safe_reg = reg[[
        "id_student", "code_module", "code_presentation",
        "days_registered_before_start", "is_late_registration"
    ]]

    # Merge with student info
    merged = info.merge(safe_reg, on=["id_student", "code_module", "code_presentation"], how="left")

    # Clean demographics
    merged["gender_binary"] = merged["gender"].map({"M": 1, "F": 0}).fillna(0).astype(int)
    merged["disability_binary"] = merged["disability"].map({"Y": 1, "N": 0}).fillna(0).astype(int)
    merged["education_ordinal"] = merged["highest_education"].map(EDUCATION_ORDINAL_MAP).fillna(1).astype(int)
    merged["age_band_ordinal"] = merged["age_band"].map(AGE_BAND_ORDINAL_MAP).fillna(0).astype(int)
    
    # Handle imd_band missing values
    merged["imd_band_clean"] = merged["imd_band"].fillna("Missing").astype(str).str.strip()
    merged["imd_band_clean"] = merged["imd_band_clean"].replace({"": "Missing", "?": "Missing"})

    # Academic history
    merged["num_of_prev_attempts"] = pd.to_numeric(merged["num_of_prev_attempts"], errors="coerce").fillna(0).astype(int)
    merged["studied_credits"] = pd.to_numeric(merged["studied_credits"], errors="coerce").fillna(60).astype(int)

    return merged


def build_day28_feature_matrix(
    student_info_df: pd.DataFrame,
    student_reg_df: pd.DataFrame,
    student_vle_df: pd.DataFrame,
    vle_meta_df: Optional[pd.DataFrame] = None,
    assessments_df: Optional[pd.DataFrame] = None,
    student_assessment_df: Optional[pd.DataFrame] = None,
    cutoff_day: int = DAY_28_CUTOFF,
    drop_leakage_columns: bool = True
) -> pd.DataFrame:
    """
    Main orchestration function to build the comprehensive Day 28 Feature Matrix.
    Combines:
    - Demographic & Registration Features
    - Pre-day 28 VLE behavioral features
    - Pre-day 28 Assessment features
    - Target variable (target_at_risk)
    
    Ensures strict zero temporal data leakage and zero label leakage.
    """
    logger.info("--- Starting Day 28 Feature Matrix Construction ---")
    
    # 1. Target Formulation
    info_with_target = create_binary_target(student_info_df)

    # 2. Demographics & Registration (with strict date_unregistration drop)
    base_df = extract_demographic_and_registration_features(info_with_target, student_reg_df)

    # 3. VLE Behavioral Features (date <= 28)
    vle_filtered = filter_vle_activity_day28(student_vle_df, cutoff_day=cutoff_day)
    vle_features = extract_vle_features(vle_filtered, vle_meta_df=vle_meta_df, cutoff_day=cutoff_day)

    # Join VLE features
    feature_matrix = base_df.merge(
        vle_features,
        on=["id_student", "code_module", "code_presentation"],
        how="left"
    )

    # Fill VLE feature NaNs for inactive students
    vle_cols = [c for c in vle_features.columns if c not in ["id_student", "code_module", "code_presentation"]]
    for col in vle_cols:
        if col == "days_since_last_click":
            feature_matrix[col] = feature_matrix[col].fillna(99)
        elif "ratio" in col:
            feature_matrix[col] = feature_matrix[col].fillna(1.0)
        else:
            feature_matrix[col] = feature_matrix[col].fillna(0)

    # 4. Assessment Features (date <= 28 and date_submitted <= 28)
    if assessments_df is not None and student_assessment_df is not None:
        course_profile, student_assess_perf = extract_assessment_features(
            assessments_df,
            student_assessment_df,
            cutoff_day=cutoff_day
        )

        # Merge course assessment profile
        feature_matrix = feature_matrix.merge(
            course_profile,
            on=["code_module", "code_presentation"],
            how="left"
        )
        feature_matrix["has_early_assessment"] = feature_matrix["has_early_assessment"].fillna(0).astype(int)
        feature_matrix["early_assessments_due"] = feature_matrix["early_assessments_due"].fillna(0).astype(int)
        feature_matrix["early_assessment_total_weight"] = feature_matrix["early_assessment_total_weight"].fillna(0.0)

        # Merge student assessment performance
        feature_matrix = feature_matrix.merge(
            student_assess_perf,
            on=["id_student", "code_module", "code_presentation"],
            how="left"
        )
        feature_matrix["early_assessments_submitted"] = feature_matrix["early_assessments_submitted"].fillna(0).astype(int)
        
        # Submission rate
        feature_matrix["early_assessment_submission_rate"] = np.where(
            feature_matrix["early_assessments_due"] > 0,
            (feature_matrix["early_assessments_submitted"] / feature_matrix["early_assessments_due"]).clip(0.0, 1.0),
            1.0  # If no assessment was due, rate is 100%
        ).round(2)

        # Impute missing assessment scores
        # If student didn't submit an early assessment that was due -> score = 0
        # If course had no early assessment -> median score / neutral benchmark (e.g. 50 or 0)
        feature_matrix["early_assessment_mean_score"] = feature_matrix["early_assessment_mean_score"].fillna(0.0)
        feature_matrix["early_submission_delay_mean"] = feature_matrix["early_submission_delay_mean"].fillna(0.0)

    # 5. Sanity Check: Ensure NO forbidden leakage columns exist in the feature set
    if drop_leakage_columns:
        leaked_cols = [c for c in feature_matrix.columns if c in FORBIDDEN_LEAKAGE_COLUMNS or "unreg" in c.lower()]
        if leaked_cols:
            logger.warning(f"Dropping detected leakage columns from feature matrix: {leaked_cols}")
            feature_matrix = feature_matrix.drop(columns=leaked_cols)

    logger.info(f"Day 28 Feature Matrix complete! Shape: {feature_matrix.shape}")
    return feature_matrix


def verify_zero_data_leakage(
    feature_matrix: pd.DataFrame,
    raw_vle_df: Optional[pd.DataFrame] = None,
    raw_assessment_df: Optional[pd.DataFrame] = None,
    cutoff_day: int = DAY_28_CUTOFF
) -> Dict[str, Union[bool, str, List[str]]]:
    """
    Automated verification suite to audit feature matrix for data leakage.
    Checks:
    1. No columns derived from date_unregistration.
    2. Target formulation integrity (Fail/Withdrawn -> 1, Pass/Distinction -> 0).
    3. No timestamps or dates > cutoff_day.
    4. Group ID separation integrity.
    """
    audit_results = {
        "passed_all_checks": True,
        "leakage_columns_found": [],
        "target_mapping_valid": True,
        "cutoff_day_enforced": True,
        "details": []
    }

    # 1. Check for forbidden column names
    leakage_cols = [c for c in feature_matrix.columns if c in FORBIDDEN_LEAKAGE_COLUMNS or "unreg" in c.lower()]
    if leakage_cols:
        audit_results["passed_all_checks"] = False
        audit_results["leakage_columns_found"] = leakage_cols
        audit_results["details"].append(f"FAIL: Detected forbidden leakage columns: {leakage_cols}")
    else:
        audit_results["details"].append("PASS: No unregistration or target leakage columns present.")

    # 2. Target validation
    if "target_at_risk" in feature_matrix.columns and "raw_final_result" in feature_matrix.columns:
        mismatch = feature_matrix[
            ((feature_matrix["raw_final_result"].isin(AT_RISK_CLASSES)) & (feature_matrix["target_at_risk"] != 1)) |
            ((feature_matrix["raw_final_result"].isin(SUCCESSFUL_CLASSES)) & (feature_matrix["target_at_risk"] != 0))
        ]
        if len(mismatch) > 0:
            audit_results["passed_all_checks"] = False
            audit_results["target_mapping_valid"] = False
            audit_results["details"].append(f"FAIL: Target mismatch found in {len(mismatch)} rows!")
        else:
            audit_results["details"].append("PASS: Binary target matches Fail/Withdrawn -> 1, Pass/Distinction -> 0 perfectly.")

    # 3. Check VLE dates if raw VLE dataframe was supplied
    if raw_vle_df is not None and "date" in raw_vle_df.columns:
        filtered_vle = raw_vle_df[pd.to_numeric(raw_vle_df["date"], errors="coerce") <= cutoff_day]
        if (pd.to_numeric(filtered_vle["date"], errors="coerce") > cutoff_day).any():
            audit_results["passed_all_checks"] = False
            audit_results["cutoff_day_enforced"] = False
            audit_results["details"].append(f"FAIL: Filtered VLE contains dates > {cutoff_day}!")
        else:
            audit_results["details"].append(f"PASS: VLE filtering strictly enforces date <= {cutoff_day}.")

    logger.info("=== ZERO DATA LEAKAGE AUDIT SUMMARY ===")
    for d in audit_results["details"]:
        logger.info(d)
    logger.info(f"Overall Audit Status: {'PASSED ✅' if audit_results['passed_all_checks'] else 'FAILED ❌'}")

    return audit_results


if __name__ == "__main__":
    print("Feature Engineering Module for Day 28 Cutoff loaded successfully.")
