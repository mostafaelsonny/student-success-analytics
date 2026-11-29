import os
os.environ['MPLCONFIGDIR'] = os.path.abspath('04_Machine_Learning/.cache')
os.makedirs('04_Machine_Learning/.cache', exist_ok=True)
os.makedirs('04_Machine_Learning/reports/figures', exist_ok=True)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np

sns.set_theme(style='whitegrid', font_scale=1.05)
palette_classes = {'Pass': '#2563eb', 'Distinction': '#10b981', 'Fail': '#f59e0b', 'Withdrawn': '#ef4444'}

# Load data
info_df = pd.read_csv('data/raw/studentInfo.csv', na_values=['?', ''])
reg_df = pd.read_csv('data/raw/studentRegistration.csv', na_values=['?', ''])
assess_df = pd.read_csv('data/raw/assessments.csv', na_values=['?', ''])
student_assess_df = pd.read_csv('data/raw/studentAssessment.csv', na_values=['?', ''])

# 1. Target Distribution
fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
counts = info_df['final_result'].value_counts()
colors = [palette_classes[c] for c in counts.index]
bars = axes[0].bar(counts.index, counts.values, color=colors, edgecolor='black', alpha=0.85)
for bar in bars:
    y = bar.get_height()
    axes[0].text(bar.get_x() + bar.get_width()/2.0, y + 150, f'{y:,}\n({y/len(info_df)*100:.1f}%)', 
                 ha='center', va='bottom', fontsize=11, fontweight='bold')
axes[0].set_title('Target Distribution: Final Result (4 Classes)', fontsize=13, fontweight='bold')
axes[0].set_ylabel('Number of Enrollments')
axes[0].set_ylim(0, 14000)

at_risk = counts.get('Fail', 0) + counts.get('Withdrawn', 0)
successful = counts.get('Pass', 0) + counts.get('Distinction', 0)
axes[1].pie([at_risk, successful], 
            labels=[f'At-Risk (Fail + Withdrawn)\n{at_risk:,} ({at_risk/len(info_df)*100:.1f}%)',
                    f'Successful (Pass + Distinction)\n{successful:,} ({successful/len(info_df)*100:.1f}%)'],
            autopct='%1.1f%%', startangle=140, colors=['#ef4444', '#10b981'], explode=(0.04, 0),
            textprops={'fontsize': 11, 'fontweight': 'bold'}, wedgeprops={'edgecolor': 'black', 'linewidth': 1.2})
axes[1].set_title('Binary Problem Formulation (Early Warning Scope)', fontsize=13, fontweight='bold')
plt.tight_layout()
plt.savefig('04_Machine_Learning/reports/figures/target_distribution.png', dpi=300)
plt.close()

# 2. Withdrawal Timing & Day 28 Cutoff
merged_reg = info_df.merge(reg_df, on=['id_student', 'code_module', 'code_presentation'], how='left')
merged_reg['date_unregistration'] = pd.to_numeric(merged_reg['date_unregistration'], errors='coerce')
withdrawn = merged_reg[merged_reg['final_result'] == 'Withdrawn'].dropna(subset=['date_unregistration'])

fig, ax = plt.subplots(figsize=(12, 6))
sns.histplot(withdrawn['date_unregistration'], bins=60, kde=True, color='#dc2626', ax=ax, edgecolor='black', alpha=0.6)
ax.axvline(0, color='black', linestyle='--', linewidth=1.5, label='Course Start (Day 0)')
ax.axvline(28, color='#7c3aed', linestyle='-', linewidth=2.5, label='Day 28 Cutoff (Prediction Point)')

pre_day0 = (withdrawn['date_unregistration'] < 0).sum()
day0_to_28 = ((withdrawn['date_unregistration'] >= 0) & (withdrawn['date_unregistration'] <= 28)).sum()
post_day28 = (withdrawn['date_unregistration'] > 28).sum()

ax.text(-80, 250, f'Pre-Course Dropouts\n{pre_day0:,} ({pre_day0/len(withdrawn)*100:.1f}%)', 
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fee2e2', edgecolor='#ef4444', alpha=0.9), fontsize=10)
ax.text(35, 300, f'Post-Day 28 Dropouts\n{post_day28:,} ({post_day28/len(withdrawn)*100:.1f}%)\n+ ALL 7,052 Failures!\n(8-month intervention window)', 
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef3c7', edgecolor='#f59e0b', alpha=0.9), fontsize=10)

ax.set_title('Temporal Distribution of Student Withdrawals & Rationale for Day 28 Cutoff', fontsize=13, fontweight='bold')
ax.set_xlabel('Day of Unregistration (Relative to Course Start)')
ax.set_ylabel('Number of Students Withdrawn')
ax.legend(loc='upper right', frameon=True)
plt.tight_layout()
plt.savefig('04_Machine_Learning/reports/figures/withdrawal_timing_day28.png', dpi=300)
plt.close()

# 3. Demographic & Education Disparities
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

for idx, col in enumerate(['highest_education', 'age_band', 'disability', 'gender']):
    ax = axes[idx // 2, idx % 2]
    ct = pd.crosstab(info_df[col], info_df['final_result'], normalize='index') * 100
    ct[['Withdrawn', 'Fail', 'Pass', 'Distinction']].plot(kind='bar', stacked=True, 
                                                          color=['#ef4444', '#f59e0b', '#2563eb', '#10b981'], 
                                                          ax=ax, edgecolor='black', alpha=0.85)
    ax.set_title(f'Final Result by {col.replace("_", " ").title()}', fontsize=12, fontweight='bold')
    ax.set_ylabel('Percentage (%)')
    ax.set_xlabel('')
    ax.tick_params(axis='x', rotation=25)
    ax.legend(loc='lower left', bbox_to_anchor=(0.0, 1.02), ncol=4, frameon=False, fontsize=9)

plt.tight_layout()
plt.savefig('04_Machine_Learning/reports/figures/demographics_by_target.png', dpi=300)
plt.close()

# 4. Assessment Deadlines Timeline
assess_df['date'] = pd.to_numeric(assess_df['date'], errors='coerce')
valid_dates = assess_df.dropna(subset=['date'])

fig, ax = plt.subplots(figsize=(12, 5))
sns.histplot(valid_dates['date'], bins=40, color='#0284c7', kde=False, ax=ax, edgecolor='black')
ax.axvline(28, color='#7c3aed', linestyle='--', linewidth=2.5, label='Day 28 Cutoff')
early_assess_count = (valid_dates['date'] <= 28).sum()
ax.text(32, 15, f'17 Early Assessments\n(TMA 1 / CMA 1 in AAA, BBB, CCC, DDD, FFF)\nSubmissions: 25,614 records',
        bbox=dict(boxstyle='round,pad=0.5', facecolor='#e0e7ff', edgecolor='#6366f1', alpha=0.9), fontsize=10)

ax.set_title('Assessment Deadlines Distribution across OULAD Modules', fontsize=13, fontweight='bold')
ax.set_xlabel('Assessment Due Date (Relative Days)')
ax.set_ylabel('Number of Assessments Defined')
ax.legend(loc='upper right', frameon=True)
plt.tight_layout()
plt.savefig('04_Machine_Learning/reports/figures/early_assessments_day28.png', dpi=300)
plt.close()

print('All 4 visualization figures created and saved successfully in 04_Machine_Learning/reports/figures/')
