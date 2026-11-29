import pandas as pd
import numpy as np

files = {
    'studentInfo': 'data/raw/studentInfo.csv',
    'studentRegistration': 'data/raw/studentRegistration.csv',
    'studentAssessment': 'data/raw/studentAssessment.csv',
    'assessments': 'data/raw/assessments.csv',
    'courses': 'data/raw/courses.csv',
    'vle': 'data/raw/vle.csv',
    'sample_studentVle': 'data/samples/sample_studentVle_10k.csv'
}

info_df = pd.read_csv(files['studentInfo'], na_values=['?', ''])
reg_df = pd.read_csv(files['studentRegistration'], na_values=['?', ''])
assessments_df = pd.read_csv(files['assessments'], na_values=['?', ''])
student_assess_df = pd.read_csv(files['studentAssessment'], na_values=['?', ''])

print("=== ACTUAL MISSING VALUES (treating '?' and '' as NaN) ===")
print("--- studentInfo ---")
print(info_df.isnull().sum())

print("\n--- studentRegistration ---")
print(reg_df.isnull().sum())

print("\n--- studentAssessment ---")
print(student_assess_df.isnull().sum())

print("\n--- assessments ---")
print(assessments_df.isnull().sum())

print("\n=== TARGET DISTRIBUTION (studentInfo.final_result) ===")
counts = info_df['final_result'].value_counts()
pcts = info_df['final_result'].value_counts(normalize=True) * 100
target_summary = pd.DataFrame({'Count': counts, 'Percentage (%)': pcts.round(2)})
print(target_summary)
print(f"Total enrollments: {len(info_df)}")
print(f"Unique students: {info_df['id_student'].nunique()}")

unsuccessful = counts.get('Fail', 0) + counts.get('Withdrawn', 0)
successful = counts.get('Pass', 0) + counts.get('Distinction', 0)
print(f"\nAt-Risk (Fail + Withdrawn): {unsuccessful} ({unsuccessful / len(info_df) * 100:.2f}%)")
print(f"Successful (Pass + Distinction): {successful} ({successful / len(info_df) * 100:.2f}%)")

print("\n=== STUDENT REGISTRATION & WITHDRAWAL TIMING ANALYSIS ===")
merged_reg = info_df.merge(reg_df, on=['id_student', 'code_module', 'code_presentation'], how='left')

# Convert date columns to numeric
merged_reg['date_registration'] = pd.to_numeric(merged_reg['date_registration'], errors='coerce')
merged_reg['date_unregistration'] = pd.to_numeric(merged_reg['date_unregistration'], errors='coerce')

withdrawn = merged_reg[merged_reg['final_result'] == 'Withdrawn']
print(f"Withdrawn count in studentInfo: {len(withdrawn)}")
print(f"Withdrawn with recorded date_unregistration: {withdrawn['date_unregistration'].notnull().sum()}")
print(f"Withdrawn with NaN date_unregistration: {withdrawn['date_unregistration'].isnull().sum()}")

# Unregistration before day 0 (pre-course withdrawal)
pre_course_unreg = withdrawn[withdrawn['date_unregistration'] < 0]
print(f"Withdrawn BEFORE course start (date_unregistration < 0): {len(pre_course_unreg)} ({len(pre_course_unreg)/len(withdrawn)*100:.2f}%)")

# Unregistration between day 0 and day 28
early_unreg = withdrawn[(withdrawn['date_unregistration'] >= 0) & (withdrawn['date_unregistration'] <= 28)]
print(f"Withdrawn between Day 0 and Day 28: {len(early_unreg)} ({len(early_unreg)/len(withdrawn)*100:.2f}%)")

# Unregistration after Day 28
late_unreg = withdrawn[withdrawn['date_unregistration'] > 28]
print(f"Withdrawn AFTER Day 28: {len(late_unreg)} ({len(late_unreg)/len(withdrawn)*100:.2f}%)")

# Breakdown by final_result for non-withdrawn students
non_withdrawn_unreg = merged_reg[merged_reg['final_result'] != 'Withdrawn']
print(f"Non-withdrawn students with date_unregistration: {non_withdrawn_unreg['date_unregistration'].notnull().sum()}")

print("\n=== ASSESSMENTS UP TO DAY 28 ===")
assessments_df['date'] = pd.to_numeric(assessments_df['date'], errors='coerce')
early_assessments = assessments_df[assessments_df['date'] <= 28]
print(f"Total assessments defined: {len(assessments_df)}")
print(f"Assessments due <= Day 28: {len(early_assessments)}")
if len(early_assessments) > 0:
    print(early_assessments[['code_module', 'code_presentation', 'id_assessment', 'assessment_type', 'date', 'weight']])

print("\n=== STUDENT ASSESSMENT SUBMISSIONS UP TO DAY 28 ===")
student_assess_df['date_submitted'] = pd.to_numeric(student_assess_df['date_submitted'], errors='coerce')
early_submissions = student_assess_df[student_assess_df['date_submitted'] <= 28]
print(f"Total student assessment records: {len(student_assess_df)}")
print(f"Submissions with date_submitted <= Day 28: {len(early_submissions)} ({len(early_submissions)/len(student_assess_df)*100:.2f}%)")

print("\n=== DEMOGRAPHICS VS TARGET SUMMARY ===")
for col in ['gender', 'highest_education', 'age_band', 'disability']:
    ct = pd.crosstab(info_df[col], info_df['final_result'], normalize='index') * 100
    print(f"\nDistribution by {col} (%):")
    print(ct.round(2))
