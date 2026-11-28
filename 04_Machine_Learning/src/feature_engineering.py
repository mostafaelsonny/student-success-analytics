"""
Feature Engineering Pipeline enforcing Day 28 Cutoff (Strict Zero Data Leakage)
"""
import pandas as pd
import numpy as np

def extract_day28_features(
    student_info_df: pd.DataFrame,
    student_reg_df: pd.DataFrame,
    student_vle_df: pd.DataFrame,
    vle_df: pd.DataFrame,
    assessments_df: pd.DataFrame = None,
    student_assessment_df: pd.DataFrame = None,
    cutoff_day: int = 28
) -> pd.DataFrame:
    """
    Extracts strictly pre-day-28 behavioral and demographic features.
    
    CRITICAL RULE:
    Any interaction where date_relative > cutoff_day MUST BE EXCLUDED to prevent data leakage!
    """
    # 1. Filter VLE interactions strictly <= cutoff_day
    vle_filtered = student_vle_df[student_vle_df['date'] <= cutoff_day].copy()
    
    # 2. Pre-course registration engagement (date < 0)
    vle_early = vle_filtered[vle_filtered['date'] < 0]
    early_clicks = vle_early.groupby(['id_student', 'code_module', 'code_presentation'])['sum_click'].sum().rename('clicks_before_day0')
    
    # 3. Total activity up to Day 28
    day28_clicks = vle_filtered.groupby(['id_student', 'code_module', 'code_presentation'])['sum_click'].sum().rename('total_clicks_day28')
    active_days_day28 = vle_filtered.groupby(['id_student', 'code_module', 'code_presentation'])['date'].nunique().rename('active_days_day28')
    
    # 4. Join VLE metadata to calculate clicks by activity type
    vle_with_meta = vle_filtered.merge(vle_df[['id_site', 'activity_type']], on='id_site', how='left')
    activity_pivoted = vle_with_meta.pivot_table(
        index=['id_student', 'code_module', 'code_presentation'],
        columns='activity_type',
        values='sum_click',
        aggfunc='sum',
        fill_value=0
    ).add_prefix('clicks_')
    
    # 5. Base enrollment dataframe
    base_df = student_reg_df.merge(student_info_df, on=['id_student', 'code_module', 'code_presentation'], how='inner')
    
    # Target variable: 1 if At-Risk (Fail or Withdrawn), 0 if Successful (Pass or Distinction)
    if 'final_result' in base_df.columns:
        base_df['target_at_risk'] = base_df['final_result'].apply(lambda x: 1 if x in ['Fail', 'Withdrawn'] else 0)
    
    # Merge engineered features
    features_df = base_df.merge(early_clicks, on=['id_student', 'code_module', 'code_presentation'], how='left')
    features_df = features_df.merge(day28_clicks, on=['id_student', 'code_module', 'code_presentation'], how='left')
    features_df = features_df.merge(active_days_day28, on=['id_student', 'code_module', 'code_presentation'], how='left')
    features_df = features_df.merge(activity_pivoted, on=['id_student', 'code_module', 'code_presentation'], how='left')
    
    # Fill NAs for activity with 0 (students who never clicked)
    click_cols = [c for c in features_df.columns if 'click' in c or 'active_days' in c]
    features_df[click_cols] = features_df[click_cols].fillna(0)
    
    return features_df
