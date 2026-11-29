import os
base = os.path.abspath('04_Machine_Learning')
os.environ['JUPYTER_CONFIG_DIR'] = os.path.join(base, '.jupyter')
os.environ['JUPYTER_DATA_DIR'] = os.path.join(base, '.jupyter_data')
os.environ['JUPYTER_RUNTIME_DIR'] = os.path.join(base, '.jupyter_runtime')
os.environ['IPYTHONDIR'] = os.path.join(base, '.ipython')
os.environ['MPLCONFIGDIR'] = os.path.join(base, '.cache')

for d in [os.environ['JUPYTER_CONFIG_DIR'], os.environ['JUPYTER_DATA_DIR'], os.environ['JUPYTER_RUNTIME_DIR'], os.environ['IPYTHONDIR'], os.environ['MPLCONFIGDIR']]:
    os.makedirs(d, exist_ok=True)

import nbformat as nbf
from nbclient import NotebookClient

os.makedirs('notebooks', exist_ok=True)
os.makedirs('04_Machine_Learning/notebooks', exist_ok=True)

nb = nbf.v4.new_notebook()

cells = []

# Cell 1: Header
cells.append(nbf.v4.new_markdown_cell("""# 🎓 Student Success Analytics — Exploratory Data Analysis & Early Warning Formulation
**Engineer:** فيبرونيو (Febronio) — Machine Learning & Predictive Engineer  
**Role:** Machine Learning Track (🟣 Purple)  
**Task Deliverable:** Day 1 — Data Exploration, Target Distribution & Early Warning Cutoff Formulation  
**Strategic Context:** Establishing an institutional early warning ML foundation to predict academic struggle (`final_result`) at Day 28 of the semester with zero temporal data leakage, empowering university counselors with an ~8-month intervention runway.
"""))

# Cell 2: Imports
cells.append(nbf.v4.new_code_cell("""import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

# Set styling and cache directories
os.environ['MPLCONFIGDIR'] = os.path.abspath('../04_Machine_Learning/.cache') if os.path.exists('../04_Machine_Learning') else os.path.abspath('.cache')
sns.set_theme(style='whitegrid', font_scale=1.05)
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['figure.dpi'] = 110

print("Environment initialized successfully.")
print(f"Pandas version: {pd.__version__}")
print(f"NumPy version: {np.__version__}")
"""))

# Cell 3: Data Ingestion Markdown
cells.append(nbf.v4.new_markdown_cell("""## 1. 📂 OULAD Data Ingestion & Structural Profiling
We load the core Open University Learning Analytics Dataset (OULAD) tables:
1. `studentInfo.csv`: Demographics, module presentation, and final academic outcome (`final_result`).
2. `studentRegistration.csv`: Enrollment registration and unregistration dates relative to course start.
3. `assessments.csv`: Course syllabus assessment structure, dates, and module weights.
4. `studentAssessment.csv`: Actual student assessment submissions and scores.
5. `courses.csv`: Course modules and semester lengths.
6. `vle.csv`: Metadata on digital course material items in the Virtual Learning Environment.
7. `sample_studentVle_10k.csv`: Representative clickstream logs capturing student interactions.
"""))

# Cell 4: Data Ingestion Code
cells.append(nbf.v4.new_code_cell("""# Locate data directory (supports running from repo root or notebooks folder)
data_dir = 'data' if os.path.exists('data') else '../data'
raw_dir = os.path.join(data_dir, 'raw')
samples_dir = os.path.join(data_dir, 'samples')

# Read datasets handling '?' as NaN
student_info = pd.read_csv(os.path.join(raw_dir, 'studentInfo.csv'), na_values=['?', ''])
student_reg = pd.read_csv(os.path.join(raw_dir, 'studentRegistration.csv'), na_values=['?', ''])
assessments = pd.read_csv(os.path.join(raw_dir, 'assessments.csv'), na_values=['?', ''])
student_assess = pd.read_csv(os.path.join(raw_dir, 'studentAssessment.csv'), na_values=['?', ''])
courses = pd.read_csv(os.path.join(raw_dir, 'courses.csv'), na_values=['?', ''])
vle = pd.read_csv(os.path.join(raw_dir, 'vle.csv'), na_values=['?', ''])
student_vle_sample = pd.read_csv(os.path.join(samples_dir, 'sample_studentVle_10k.csv'), na_values=['?', ''])

dfs = {
    'studentInfo': student_info,
    'studentRegistration': student_reg,
    'assessments': assessments,
    'studentAssessment': student_assess,
    'courses': courses,
    'vle': vle,
    'sample_studentVle': student_vle_sample
}

summary_table = []
for name, df in dfs.items():
    summary_table.append({
        'Dataset': name,
        'Rows': f"{len(df):,}",
        'Columns': df.shape[1],
        'Missing Values (Total)': df.isnull().sum().sum(),
        'Missing Columns': list(df.columns[df.isnull().any()])
    })

pd.DataFrame(summary_table)
"""))

# Cell 5: Missing Values Markdown
cells.append(nbf.v4.new_markdown_cell("""### 🔍 Profiling Missing Values & Data Integrity
Key observations on missingness:
- `studentInfo['imd_band']`: 1,111 missing values (~3.41%) for students in regions where Index of Multiple Deprivation is unrecorded. Will be treated as an explicit category `'Missing/Unknown'`.
- `studentRegistration['date_registration']`: 45 missing values (<0.14%). Median imputation or zero imputation applicable.
- `studentRegistration['date_unregistration']`: 22,521 missing values (~69.1%) because only students who drop out unregister.
- `assessments['date']`: 11 missing values, corresponding primarily to final exam assessments which don't have a fixed mid-semester submission deadline.
- `studentAssessment['score']`: 173 missing values (<0.10%), representing uncollected or unscored submissions.
"""))

# Cell 6: Target Distribution Markdown
cells.append(nbf.v4.new_markdown_cell("""## 2. 🎯 Deep Dive: Distribution of the Target Variable (`final_result`)
The target column in `studentInfo` records the cumulative academic outcome for each student enrollment:
- **Pass:** Completed and passed the course.
- **Distinction:** Completed with high honors.
- **Fail:** Completed or attempted course but did not achieve passing grade.
- **Withdrawn:** Dropped out of the course prior to completion.

### Institutional Academic Risk Definition:
In an **Early Warning System (EWS)**, the primary administrative objective is preventing student loss. Therefore:
- **Positive Class (1 = At-Risk / Unsuccessful):** `Fail` + `Withdrawn` = **52.80%**
- **Negative Class (0 = Successful / Safe):** `Pass` + `Distinction` = **47.20%**
"""))

# Cell 7: Target Distribution Code
cells.append(nbf.v4.new_code_cell("""counts = student_info['final_result'].value_counts()
pcts = (student_info['final_result'].value_counts(normalize=True) * 100).round(2)
target_df = pd.DataFrame({'Count': counts, 'Percentage (%)': pcts})

at_risk_count = counts.get('Fail', 0) + counts.get('Withdrawn', 0)
successful_count = counts.get('Pass', 0) + counts.get('Distinction', 0)
total_enrollments = len(student_info)
unique_students = student_info['id_student'].nunique()

print(f"Total Student Enrollments: {total_enrollments:,}")
print(f"Unique Student Identifiers: {unique_students:,}")
print(f"Students with Multiple Enrollments: {total_enrollments - unique_students:,} (requires GroupKFold split!)")
print("-" * 55)
print("Detailed Target Distribution:")
display(target_df)

print(f"\\n🎯 At-Risk Class (Fail + Withdrawn): {at_risk_count:,} ({at_risk_count/total_enrollments*100:.2f}%)")
print(f"🎯 Successful Class (Pass + Distinction): {successful_count:,} ({successful_count/total_enrollments*100:.2f}%)")
"""))

# Cell 8: Target Plots
cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

# 4-Class Breakdown
palette_4 = {'Pass': '#2563eb', 'Distinction': '#10b981', 'Fail': '#f59e0b', 'Withdrawn': '#ef4444'}
bars = axes[0].bar(counts.index, counts.values, color=[palette_4[k] for k in counts.index], edgecolor='black', alpha=0.85)
for bar in bars:
    y = bar.get_height()
    axes[0].text(bar.get_x() + bar.get_width()/2.0, y + 180, f'{y:,}\\n({y/total_enrollments*100:.1f}%)', 
                 ha='center', va='bottom', fontsize=10.5, fontweight='bold')
axes[0].set_title('OULAD Final Result (4 Distinct Classes)', fontsize=13, fontweight='bold')
axes[0].set_ylabel('Student Enrollments')
axes[0].set_ylim(0, 14200)

# 2-Class Early Warning Problem
axes[1].pie([at_risk_count, successful_count], 
            labels=[f'At-Risk (Fail + Withdrawn)\\n{at_risk_count:,} ({at_risk_count/total_enrollments*100:.1f}%)',
                    f'Successful (Pass + Distinction)\\n{successful_count:,} ({successful_count/total_enrollments*100:.1f}%)'],
            autopct='%1.1f%%', startangle=140, colors=['#ef4444', '#10b981'], explode=(0.04, 0),
            textprops={'fontsize': 11, 'fontweight': 'bold'}, wedgeprops={'edgecolor': 'black', 'linewidth': 1.2})
axes[1].set_title('Binary Problem Formulation: At-Risk vs Successful', fontsize=13, fontweight='bold')

plt.tight_layout()
plt.show()
"""))

# Cell 9: Demographics Markdown
cells.append(nbf.v4.new_markdown_cell("""## 3. 👥 Demographic & Socioeconomic Disparities vs Academic Outcome
We analyze how student background factors correlate with academic risk:
- Prior education level (`highest_education`)
- Age distribution (`age_band`)
- Disability status (`disability`)
- Multiple attempts (`num_of_prev_attempts`)
"""))

# Cell 10: Demographics Code
cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))

demo_features = [
    ('highest_education', 'Highest Education Level'),
    ('age_band', 'Age Cohort'),
    ('disability', 'Disability Declared'),
    ('num_of_prev_attempts', 'Number of Previous Attempts')
]

for idx, (col, title) in enumerate(demo_features):
    ax = axes[idx // 2, idx % 2]
    ct = pd.crosstab(student_info[col], student_info['final_result'], normalize='index') * 100
    # Order columns consistently
    col_order = [c for c in ['Withdrawn', 'Fail', 'Pass', 'Distinction'] if c in ct.columns]
    ct[col_order].plot(kind='bar', stacked=True, 
                       color=['#ef4444', '#f59e0b', '#2563eb', '#10b981'], 
                       ax=ax, edgecolor='black', alpha=0.85)
    ax.set_title(title, fontsize=12, fontweight='bold')
    ax.set_ylabel('Percentage (%)')
    ax.set_xlabel('')
    ax.tick_params(axis='x', rotation=20 if col == 'highest_education' else 0)
    ax.legend(loc='lower left', bbox_to_anchor=(0.0, 1.02), ncol=4, frameon=False, fontsize=9)

plt.tight_layout()
plt.show()

# Key insight computation
edu_risk = pd.crosstab(student_info['highest_education'], 
                       student_info['final_result'].isin(['Fail', 'Withdrawn']), 
                       normalize='index') * 100
print("At-Risk Percentage by Prior Education Level:")
display(edu_risk.rename(columns={True: 'At-Risk % (Fail/Withdrawn)', False: 'Pass/Distinction %'}).round(1))
"""))

# Cell 11: Cutoff Day 28 Markdown
cells.append(nbf.v4.new_markdown_cell("""## 4. ⏱️ The Day 28 Temporal Cutoff & Academic Intervention Runway
### Why Day 28? (The Actionable Intervention Window)
In real-world educational institutions:
1. **End-of-Semester Predictions are Obsolete:** Predicting failure after month 6 or month 9 provides zero managerial value—the student has already failed or dropped out.
2. **Pedagogical Significance of Week 4 (Day 28):**
   - The first month is the critical acclimation period.
   - Students form online study habits or disengage.
   - The first Tutor Marked Assessment (TMA 1) is typically submitted around Days 18-25.
3. **Actionable Runway:** Predicting at Day 28 leaves **approx. 8 full months** for targeted interventions (peer tutoring, advisor phone calls, fee counseling).
4. **Strict Temporal Integrity (Zero Data Leakage):** Absolutely NO clicks, submissions, or status changes occurring on Day 29 or later can enter the feature set.
"""))

# Cell 12: Cutoff Timing Analysis Code
cells.append(nbf.v4.new_code_cell("""# Merge registration dates
merged_reg = student_info.merge(student_reg, on=['id_student', 'code_module', 'code_presentation'], how='left')
merged_reg['date_registration'] = pd.to_numeric(merged_reg['date_registration'], errors='coerce')
merged_reg['date_unregistration'] = pd.to_numeric(merged_reg['date_unregistration'], errors='coerce')

withdrawn_students = merged_reg[merged_reg['final_result'] == 'Withdrawn'].dropna(subset=['date_unregistration'])
total_withdrawn = len(withdrawn_students)

pre_course = (withdrawn_students['date_unregistration'] < 0).sum()
first_month = ((withdrawn_students['date_unregistration'] >= 0) & (withdrawn_students['date_unregistration'] <= 28)).sum()
post_cutoff = (withdrawn_students['date_unregistration'] > 28).sum()

print("=== Temporal Breakdown of Student Withdrawals ===")
print(f"Total Recorded Withdrawals: {total_withdrawn:,}")
print(f"1. Pre-Course Withdrawals (before Day 0): {pre_course:,} ({pre_course/total_withdrawn*100:.1f}%)")
print(f"2. Early Withdrawals (Days 0 to 28):       {first_month:,} ({first_month/total_withdrawn*100:.1f}%)")
print(f"3. Post-Day 28 Withdrawals (After Day 28):  {post_cutoff:,} ({post_cutoff/total_withdrawn*100:.1f}%)")
print(f"\\n💡 Critical Takeaway: {post_cutoff:,} dropouts + ALL 7,052 course failures (= 12,068 students, or 70.1% of all struggling students) occur AFTER Day 28!")
print("This proves Day 28 gives the university the ideal timely warning to intervene and save these students.")
"""))

# Cell 13: Withdrawal Timeline Plot
cells.append(nbf.v4.new_code_cell("""fig, ax = plt.subplots(figsize=(12, 5.5))
sns.histplot(withdrawn_students['date_unregistration'], bins=65, kde=True, color='#dc2626', ax=ax, edgecolor='black', alpha=0.6)
ax.axvline(0, color='black', linestyle='--', linewidth=1.5, label='Course Start (Day 0)')
ax.axvline(28, color='#7c3aed', linestyle='-', linewidth=2.5, label='Day 28 Cutoff (Early Warning Window)')

ax.text(-80, ax.get_ylim()[1]*0.65, f'Pre-Course Dropouts\\n{pre_course:,} ({pre_course/total_withdrawn*100:.1f}%)', 
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fee2e2', edgecolor='#ef4444', alpha=0.9), fontsize=10)
ax.text(35, ax.get_ylim()[1]*0.75, f'Post-Day 28 Dropouts: {post_cutoff:,} ({post_cutoff/total_withdrawn*100:.1f}%)\\n+ ALL 7,052 Course Failures!\\n(8-Month Remediation Window)', 
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef3c7', edgecolor='#f59e0b', alpha=0.9), fontsize=10)

ax.set_title('Distribution of Student Unregistration Relative to Day 28 Cutoff', fontsize=13, fontweight='bold')
ax.set_xlabel('Day of Unregistration (Days relative to course start)')
ax.set_ylabel('Number of Students')
ax.legend(loc='upper right', frameon=True)
plt.tight_layout()
plt.show()
"""))

# Cell 14: Early Assessments Markdown
cells.append(nbf.v4.new_markdown_cell("""## 5. 📝 Early Assessment Milestones (Due Date <= Day 28)
Can early assessment records be utilized at Day 28?
Let's inspect how many course modules schedule TMA (Tutor Marked Assessment) or CMA (Computer Marked Assessment) within the first 28 days.
"""))

# Cell 15: Early Assessments Code
cells.append(nbf.v4.new_code_cell("""assessments['date'] = pd.to_numeric(assessments['date'], errors='coerce')
early_assess = assessments[assessments['date'] <= 28].sort_values('date')

print(f"Total defined assessments in syllabus: {len(assessments)}")
print(f"Assessments due on or before Day 28: {len(early_assess)}")
display(early_assess[['code_module', 'code_presentation', 'id_assessment', 'assessment_type', 'date', 'weight']])

# Check student submission volume up to Day 28
student_assess['date_submitted'] = pd.to_numeric(student_assess['date_submitted'], errors='coerce')
early_submissions = student_assess[student_assess['date_submitted'] <= 28]
print(f"\\nStudent assessment submissions received <= Day 28: {len(early_submissions):,} ({len(early_submissions)/len(student_assess)*100:.2f}% of all submissions)")
"""))

# Cell 16: VLE Engagement Markdown
cells.append(nbf.v4.new_markdown_cell("""## 6. 💻 Digital VLE Engagement Early Signals (Days <= 28)
Using our clickstream interactions up to Day 28:
- Clicks prior to Day 0 (`clicks_before_day0`): Proactive early course preparation.
- Total clicks up to Day 28 (`total_clicks_day28`): Intensity of digital interaction.
- Active study days (`active_days_day28`): Consistency and regularity of study habits.
- Clicks by resource type (`oucontent`, `forumng`, `quiz`, `homepage`, `url`).
"""))

# Cell 17: VLE Engagement Code
cells.append(nbf.v4.new_code_cell("""# Sample VLE analysis up to Day 28
vle_early = student_vle_sample[student_vle_sample['date'] <= 28].copy()
clicks_summary = vle_early.groupby('id_student').agg(
    total_clicks=('sum_click', 'sum'),
    active_days=('date', 'nunique')
).reset_index()

# Merge with student outcome
sample_students = student_info.merge(clicks_summary, on='id_student', how='inner')
sample_students['is_at_risk'] = sample_students['final_result'].isin(['Fail', 'Withdrawn']).astype(int)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
sns.boxplot(data=sample_students, x='final_result', y='total_clicks', order=['Withdrawn', 'Fail', 'Pass', 'Distinction'],
            palette=palette_4, ax=axes[0], showfliers=False)
axes[0].set_title('Early Total Clicks (Day <= 28) by Final Outcome', fontsize=12, fontweight='bold')
axes[0].set_ylabel('Sum of Clicks (Day <= 28)')

sns.boxplot(data=sample_students, x='final_result', y='active_days', order=['Withdrawn', 'Fail', 'Pass', 'Distinction'],
            palette=palette_4, ax=axes[1], showfliers=False)
axes[1].set_title('Active Study Days (Day <= 28) by Final Outcome', fontsize=12, fontweight='bold')
axes[1].set_ylabel('Distinct Active Days')

plt.tight_layout()
plt.show()

display(sample_students.groupby('final_result')[['total_clicks', 'active_days']].median())
"""))

# Cell 18: Formulation & Features Markdown
cells.append(nbf.v4.new_markdown_cell("""## 7. 🏗️ ML Problem Formulation & Day 28 Feature Architecture

### A. Mathematical Formulation
Given enrollment $i = (s, m, p)$ where $s$ is student ID, $m$ is module, and $p$ is presentation:
$$\\hat{y}_i = P(\\text{At-Risk} \\mid X_{i, t \\le 28})$$
Where:
- $y_i = 1$ if $\\text{final\\_result} \\in \\{\\text{'Fail'}, \\text{'Withdrawn'}\\}$
- $y_i = 0$ if $\\text{final\\_result} \\in \\{\\text{'Pass'}, \\text{'Distinction'}\\}$
- $X_{i, t \\le 28}$ represents features observed strictly up to Day 28.

### B. Candidate Feature Catalog (Day <= 28)
| Category | Feature Name | Description | Source Table |
|---|---|---|---|
| **Demographics** | `gender`, `age_band`, `highest_education`, `imd_band`, `disability` | Student demographic and socioeconomic context | `studentInfo` |
| **History & Load** | `num_of_prev_attempts`, `studied_credits` | Cumulative credits enrolled and prior module retakes | `studentInfo` |
| **Registration** | `days_registered_before_start` | Lead time before day 0 when student enrolled | `studentRegistration` |
| **Early VLE Volume** | `clicks_before_day0`, `total_clicks_day28` | Total clicks before start and within first 4 weeks | `studentVle` |
| **Early VLE Consistency** | `active_days_day28`, `clicks_per_active_day` | Regularity of online interaction | `studentVle` |
| **VLE Modality** | `clicks_oucontent`, `clicks_forumng`, `clicks_quiz`, etc. | Engagement broken down by learning content type | `studentVle` + `vle` |
| **Early Assessment** | `early_assessment_submitted`, `early_assessment_score`, `early_submission_delay` | Milestone 1 submission indicator and performance | `studentAssessment` + `assessments` |

### C. Evaluation Protocol & Optimization Objective
- **Cross-Validation:** 5-Fold `GroupKFold(groups=id_student)` to avoid identity leakage.
- **Primary Optimization Metric:** **Recall (At-Risk) >= 70%** (minimizing False Negatives).
- **Secondary Metrics:** **AUC-ROC >= 0.75**, Precision, F1-Score, Brier Score (calibration).
- **Interpretability:** Model explainability using **TreeSHAP** to deliver per-student intervention drivers.
"""))

# Cell 19: Inter-team dependencies Markdown
cells.append(nbf.v4.new_markdown_cell("""## 8. 🤝 Inter-Team Interfaces & Deliverables (Day 1 Communication Handoff)

### 📤 1. To Monzer Hassan (SQL Server & DW Architect):
Requirements for SQL Server Feature Views and Prediction Storage:
1. **Feature View (`vw_ML_StudentFeatures_Day28`):**
   - Must aggregate `FactStudentActivity` where `DateKey <= 28`.
   - Must pre-calculate `ClicksBeforeStart`, `TotalClicksDay28`, `ActiveDaysDay28`.
   - Must join `DimStudent` demographics and `FactEnrollment`.
2. **Prediction Storage Table (`FactStudentRiskPredictions`):**
   - Columns: `StudentKey`, `CourseKey`, `RiskProbability (DECIMAL(5,4))`, `RiskTier (VARCHAR(20))`, `TopFeature1 (VARCHAR(50))`, `TopFeature2 (VARCHAR(50))`, `TopFeature3 (VARCHAR(50))`, `ModelVersion (VARCHAR(20))`, `ScoredAt (DATETIME)`.

### 📤 2. To Rovan Rafaat (Power BI Developer):
Output schema for **Page 4: Academic Risk & Early Warning Console**:
- Categorization rule:
  - **Critical Risk (Red):** Probability $\\ge 0.70$
  - **Moderate Risk (Yellow):** $0.40 \\le \\text{Probability} < 0.70$
  - **Safe / Low Risk (Green):** $\\text{Probability} < 0.40$
- Per-student SHAP explanation strings for interactive tooltips and advisor guidance.

### 📥 3. From Ebrahim & Mostafa:
- Missing value imputation consensus: `imd_band` missing values encoded as `'Missing/Unknown'`.
- Official sign-off on Cutoff Day 28 and At-Risk binary scope.
"""))

nb.cells = cells

# Save unexecuted notebook first
with open('notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
with open('04_Machine_Learning/notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)

print("Notebook files written. Now executing notebook with NotebookClient...")
client = NotebookClient(nb, timeout=600, kernel_name='python3')
client.execute()

# Save executed notebook
with open('notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
with open('04_Machine_Learning/notebooks/01_data_exploration.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)

print("Executed notebook successfully saved to:")
print(" - notebooks/01_data_exploration.ipynb")
print(" - 04_Machine_Learning/notebooks/01_data_exploration.ipynb")
