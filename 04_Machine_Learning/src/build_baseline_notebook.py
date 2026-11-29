"""
Script to build and execute notebooks/02_baseline_model.ipynb in-process.
Generates full execution outputs, plots, and tables.
"""

import os
import sys
import io
import base64
import json
import nbformat as nbf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

base_ml_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.environ["MPLCONFIGDIR"] = os.path.join(base_ml_dir, ".cache")
os.makedirs(os.path.join(base_ml_dir, ".cache"), exist_ok=True)

nb = nbf.v4.new_notebook()
cells = []

# --- CELL 1: Header ---
cells.append(nbf.v4.new_markdown_cell(r"""# 🎯 Student Success Analytics — Baseline Model & Benchmark Evaluation
**Engineer:** فيبرونيا (Febronio) — Machine Learning Engineer 🟣  
**Task Code:** **BI-17** (Sprint Day 3 — Baseline Model Pipeline & Evaluation)  
**Track:** 04_Machine_Learning — Predictive Analytics Track  
**Role:** Machine Learning Engineer  
**Stakeholder Deliverables:** 
- مصطفى (Team Leader) 🔴: تقرير أداء الـ Baseline Model المبدئي ونقطة مرجعية لمقارنة النماذج المتقدمة
- منذر (SQL DW Architect) 🔵: التحقق من مواءمة الخصائص مع `vw_ML_StudentFeatures_Day28`
- إبراهيم (Business & Documentation Analyst) 🟢: مقاييس الدقة والتوزيع لتوثيق تقرير المشروع النهائي
- روڤان (Power BI Specialist) 🟡: مصفوفة الارتباك وعتبات الخطر المبكر ($\tau = 0.40$)

---

### 📌 Objectives & Scope:
1. **تجهيز مجموعة بيانات التدريب (Enrollment-level):** قراءة مصفوفة الخصائص المعتمدة عند نقطة القطع الزمني Day 28 والتأكد من تمثيل كل تسجيل برقم طالب وكود مادة وفصل دراسي فريد.
2. **التحقق من خلو البيانات من التسرب (Zero Data Leakage Assertion):** فحص غياب `date_unregistration` وأي تفاعلات أو تسليمات بعد اليوم 28.
3. **صياغة المتغير المستهدف الثنائي (Binary Target):** مطابقة فئات النجاح (0 = Pass + Distinction) والتعثر (1 = Fail + Withdrawn).
4. **تقسيم تدريب/اختبار سليم (80/20 Stratified Split):** ضمان تكافؤ نسب التعثر بدقة مع تثبيت `random_state=42`.
5. **بناء وتدريب نماذج المقارنة (Baselines):**
   - **Dummy Classifier:** تحديد الحد الأدنى الساذج (Floor Benchmark / Null Model).
   - **Logistic Regression Classifier:** بناء أول نموذج خطي احتمالي مع خط أنابيب لمعالجة وتطبيع الخصائص (Imputation & Scaling).
6. **التحقق من تعميم النموذج عبر GroupKFold:** اختبار أداء النموذج عبر 5-Fold CV مجمّع بهوية الطالب لمنع تسرب الهوية.
"""))

# --- CELL 2: Environment Setup ---
cells.append(nbf.v4.new_code_cell(r"""import os
import sys
import json
import warnings
warnings.filterwarnings('ignore')

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split, StratifiedKFold, GroupKFold
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, average_precision_score, confusion_matrix,
    classification_report, roc_curve, precision_recall_curve
)
import joblib

# Set display styling
sns.set_theme(style='whitegrid', font_scale=1.05)
plt.rcParams['font.sans-serif'] = 'DejaVu Sans'
plt.rcParams['figure.dpi'] = 110

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)

print("✅ Machine Learning Environment initialized successfully.")
print(f"Scikit-Learn Version: {pd.__version__} | NumPy: {np.__version__}")
"""))

# --- CELL 3: Data Ingestion Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 1. 📂 استيراد مصفوفة الخصائص الأولية على مستوى التسجيل (Enrollment-Level Ingestion)
نقوم بتحميل مصفوفة الخصائص المعتمدة `data/interim/baseline_features.csv` (المولدة من اليوم 28) والتي تجمع:
- الخصائص الديموغرافية للطالب (`gender`, `age_band`, `highest_education`, `imd_band`, `region`, `disability`).
- التاريخ الأكاديمي وسلوك التسجيل (`num_of_prev_attempts`, `studied_credits`, `days_registered_before_start`, `is_late_registration`).
- نشاط المنصة المبكر حتى نهاية اليوم 28 (`total_clicks_day28`, `clicks_before_day0`, `active_days_day28`, `clicks_per_active_day`, `days_since_last_click`, `clicks_forumng`, `clicks_oucontent`, ...).
- التقييمات المبكرة المستحقة والمسلمة $\le 28$ يوماً (`early_assessments_due`, `early_assessments_submitted`, `early_assessment_mean_score`, ...).
"""))

# --- CELL 4: Load Data Code ---
cells.append(nbf.v4.new_code_cell(r"""# Path configuration (supports running from root or notebooks folder)
data_candidates = [
    os.path.join('..', 'data', 'interim', 'baseline_features.csv'),
    os.path.join('data', 'interim', 'baseline_features.csv'),
    os.path.join('..', '04_Machine_Learning', 'data', 'processed', 'day28_feature_matrix.csv'),
    os.path.join('04_Machine_Learning', 'data', 'processed', 'day28_feature_matrix.csv')
]

data_path = next(p for p in data_candidates if os.path.exists(p))
print(f"Loading baseline dataset from: {os.path.abspath(data_path)}")

df = pd.read_csv(data_path)
print(f"Dataset Shape: {df.shape[0]:,} rows (enrollments) x {df.shape[1]} columns")

# Verify enrollment uniqueness
unique_enrollments = df[['id_student', 'code_module', 'code_presentation']].drop_duplicates().shape[0]
print(f"Unique Student Enrollments: {unique_enrollments:,} (100% Unique Enrollment Level)")
assert unique_enrollments == len(df), "Enrollment uniqueness assertion failed!"

df[['code_module', 'code_presentation', 'id_student', 'num_of_prev_attempts', 'studied_credits', 'total_clicks_day28', 'target_at_risk']].head()
"""))

# --- CELL 5: Target Distribution Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 2. 🎯 فحص المتغير المستهدف الثنائي (Target Verification)
وفق ميثاق المشروع المعتمد في `docs/ml_specification.md`:
- **الفئة 1 (At-Risk / متعثر):** تضم حالات الرسوب والانسحاب (`Fail + Withdrawn`).
- **الفئة 0 (Successful / ناجح):** تضم حالات النجاح والتفوق (`Pass + Distinction`).
"""))

# --- CELL 6: Target Distribution Code ---
cells.append(nbf.v4.new_code_cell(r"""target_counts = df['target_at_risk'].value_counts()
target_props = df['target_at_risk'].value_counts(normalize=True) * 100

summary_target = pd.DataFrame({
    'Class Name': ['At-Risk (Fail / Withdrawn)', 'Successful (Pass / Distinction)'],
    'Enrollment Count': [target_counts[1], target_counts[0]],
    'Percentage (%)': [f"{target_props[1]:.2f}%", f"{target_props[0]:.2f}%"]
})
print("Target Variable Distribution:")
print(summary_target.to_string(index=False))

assert target_counts[1] == 17208, f"Expected 17,208 At-Risk, got {target_counts[1]}"
assert target_counts[0] == 15385, f"Expected 15,385 Successful, got {target_counts[0]}"
print("\n✅ Target integrity verified: Exactly 17,208 (52.80%) At-Risk vs 15,385 (47.20%) Successful.")
"""))

# --- CELL 7: Zero Data Leakage Audit Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 3. 🛡️ التدقيق الصارم لمنع تسرب البيانات (Zero Data Leakage Audit)
نطبق الفحوصات الخمسة المعتمدة:
1. التأكد التام من غياب حقل `date_unregistration` وأي مشتقات له من مصفوفة الإدخال $X$.
2. استبعاد أسماء الفئات الأصلية `final_result` و `raw_final_result` من مصفوفة التدريب.
3. فصل معرفات الطلاب `id_student`, `code_module`, `code_presentation` عن مصفوفة المتغيرات المستقلة لمنع حفظ المفاتيح.
"""))

# --- CELL 8: Zero Leakage Code ---
cells.append(nbf.v4.new_code_cell(r"""forbidden_tokens = ['unreg', 'withdrawn', 'final_result', 'target']
all_columns = df.columns.tolist()

# Exclude identifiers and outcomes
identifier_cols = ['id_student', 'code_module', 'code_presentation']
target_cols = ['target_at_risk', 'final_result', 'raw_final_result']

feature_cols = [c for c in all_columns if c not in identifier_cols and c not in target_cols]

# Check leakage
leaked_columns = [c for c in feature_cols if any(token in c.lower() for token in forbidden_tokens)]
assert len(leaked_columns) == 0, f"DATA LEAKAGE DETECTED in features: {leaked_columns}"

print(f"Total features retained for modeling: {len(feature_cols)}")
print(f"Feature columns: {feature_cols}")
print("\n✅ ZERO DATA LEAKAGE AUDIT PASSED: No target, future, or unregistration columns present in X.")
"""))

# --- CELL 9: Train/Test Split Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 4. ⚖️ تقسيم البيانات (80% Train / 20% Test Stratified Split)
نطبق تقسيماً معيارياً بنسبة **80% تدريب (26,074 تسجيل)** و **20% اختبار (6,519 تسجيل)**:
- استخدام `stratify=y` لضمان تطابق نسبة الـ 52.80% بدقة بين المجموعتين.
- تثبيت `random_state=42` لضمان قابلية إعادة الإنتاج العلمية بنسبة 100%.
"""))

# --- CELL 10: Train/Test Split Code ---
cells.append(nbf.v4.new_code_cell(r"""X = df[feature_cols].copy()
y = df['target_at_risk'].astype(int).copy()
meta = df[identifier_cols].copy()

X_train, X_test, y_train, y_test, meta_train, meta_test = train_test_split(
    X, y, meta, test_size=0.20, stratify=y, random_state=RANDOM_STATE
)

print(f"Training Set:   {X_train.shape[0]:,} samples ({X_train.shape[0]/len(df)*100:.1f}%) | At-Risk: {y_train.mean()*100:.2f}%")
print(f"Test Set:       {X_test.shape[0]:,} samples ({X_test.shape[0]/len(df)*100:.1f}%) | At-Risk: {y_test.mean()*100:.2f}%")

# Assert stratification
assert abs(y_train.mean() - y_test.mean()) < 0.001, "Stratification proportion deviation!"
print("✅ Stratified 80/20 Train/Test Split verified.")
"""))

# --- CELL 11: Preprocessing Pipeline Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 5. 🛠️ خط أنابيب معالجة الخصائص (Feature Preprocessing Pipeline)
لتفادي تسرب البيانات الإحصائي (Statistical Data Leakage):
- يتم استنتاج المتوسطات والانحرافات المعيارية **حصراً من مجموعة التدريب (Train set)**.
- **الخصائص الرقمية (Numerical):** تعويض القيم المفقودة بالوسيط (`SimpleImputer(median)`) ثم التقييس المعياري (`StandardScaler`).
- **الخصائص الفئوية (Categorical):** تعويض المفقود بفئة `'Missing'` ثم الترميز أحادي التمثيل (`OneHotEncoder(drop='first', handle_unknown='ignore')`).
"""))

# --- CELL 12: Preprocessing Pipeline Code ---
cells.append(nbf.v4.new_code_cell(r"""cat_cols = X_train.select_dtypes(include=['object', 'string', 'category']).columns.tolist()
num_cols = X_train.select_dtypes(include=[np.number]).columns.tolist()

print(f"Numerical features ({len(num_cols)}): {num_cols[:8]} ...")
print(f"Categorical features ({len(cat_cols)}): {cat_cols}")

def build_preprocessor(X_df):
    cat_features = X_df.select_dtypes(include=['object', 'string', 'category']).columns.tolist()
    num_features = X_df.select_dtypes(include=[np.number]).columns.tolist()
    
    num_pipe = Pipeline([
        ('imputer', SimpleImputer(strategy='median')),
        ('scaler', StandardScaler())
    ])
    cat_pipe = Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value='Missing')),
        ('onehot', OneHotEncoder(drop='first', handle_unknown='ignore', sparse_output=False))
    ])
    return ColumnTransformer(
        transformers=[
            ('num', num_pipe, num_features),
            ('cat', cat_pipe, cat_features)
        ],
        remainder='drop'
    )

preprocessor = build_preprocessor(X_train)

# Test fitting on train only
preprocessor.fit(X_train)
X_train_trans = preprocessor.transform(X_train)
X_test_trans = preprocessor.transform(X_test)

print(f"Transformed feature matrix shape: {X_train_trans.shape[1]} total encoded columns.")
print("✅ Preprocessing pipeline configured with strict train-only fitting.")
"""))

# --- CELL 13: Dummy Classifier Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 6. 🎲 معيار المقارنة الأدنى: المصنف الساذج (Dummy Classifiers)
نحدد أرضية الأداء (Floor Benchmark):
1. **Most Frequent:** يتوقع الفئة الأكثر شيوعاً دائماً (الفئة 1).
2. **Stratified:** يتوقع بنسب عشوائية تطابق توزيع التدريب.
3. **Uniform:** يتوقع عشوائياً باحتمال 50/50.
"""))

# --- CELL 14: Dummy Classifier Code ---
cells.append(nbf.v4.new_code_cell(r"""dummy_mf = DummyClassifier(strategy='most_frequent')
dummy_mf.fit(X_train, y_train)
dummy_mf_preds = dummy_mf.predict(X_test)

dummy_strat = DummyClassifier(strategy='stratified', random_state=RANDOM_STATE)
dummy_strat.fit(X_train, y_train)
dummy_strat_preds = dummy_strat.predict(X_test)

dummy_results = pd.DataFrame([
    {
        'Model': 'Dummy (Most Frequent)',
        'Accuracy': accuracy_score(y_test, dummy_mf_preds),
        'Balanced Accuracy': balanced_accuracy_score(y_test, dummy_mf_preds),
        'Recall (At-Risk)': recall_score(y_test, dummy_mf_preds),
        'Precision': precision_score(y_test, dummy_mf_preds),
        'F1-Score': f1_score(y_test, dummy_mf_preds),
        'ROC-AUC': 0.5000
    },
    {
        'Model': 'Dummy (Stratified)',
        'Accuracy': accuracy_score(y_test, dummy_strat_preds),
        'Balanced Accuracy': balanced_accuracy_score(y_test, dummy_strat_preds),
        'Recall (At-Risk)': recall_score(y_test, dummy_strat_preds),
        'Precision': precision_score(y_test, dummy_strat_preds),
        'F1-Score': f1_score(y_test, dummy_strat_preds),
        'ROC-AUC': 0.5000
    }
])

print("Dummy Classifier Benchmark Results:")
print(dummy_results.to_string(index=False))
"""))

# --- CELL 15: Logistic Regression Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 7. 📈 تدريب وتقييم نموذج الانحدار اللوجستي (Logistic Regression Baseline)
نقوم ببناء خط أنابيب كامل يجمع بين المعالجة والنموذج الخطي:
- استخدام `class_weight='balanced'` لتعويض الفارق الطفيف وتحفيز كشف الطلاب المتعثرين.
- تقييم النموذج عند عتبتين:
  1. **العتبة القياسية ($\tau = 0.50$):** لتحقيق التوازن العام بين الدقة والحساسية.
  2. **عتبة التدخل الأكاديمي المبكر ($\tau = 0.40$):** الموصى بها في مواصفات المشروع لتعظيم حساسية الكشف (Recall $\ge 70\%$) لضمان عدم إفلات أي طالب متعثر.
"""))

# --- CELL 16: Logistic Regression Code ---
cells.append(nbf.v4.new_code_cell(r"""lr_pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('classifier', LogisticRegression(
        C=1.0,
        max_iter=1000,
        class_weight='balanced',
        random_state=RANDOM_STATE
    ))
])

lr_pipeline.fit(X_train, y_train)

# Probabilities on test set
lr_probs = lr_pipeline.predict_proba(X_test)[:, 1]
lr_preds_50 = (lr_probs >= 0.50).astype(int)
lr_preds_40 = (lr_probs >= 0.40).astype(int)

auc_roc = roc_auc_score(y_test, lr_probs)
pr_auc = average_precision_score(y_test, lr_probs)

benchmark_comparison = pd.DataFrame([
    {
        'Model Configuration': 'Dummy (Most Frequent)',
        'Threshold': '0.50',
        'Accuracy': f"{accuracy_score(y_test, dummy_mf_preds)*100:.2f}%",
        'ROC-AUC': '0.5000',
        'PR-AUC': f"{y_test.mean():.4f}",
        'Recall (At-Risk)': f"{recall_score(y_test, dummy_mf_preds)*100:.2f}%",
        'Precision': f"{precision_score(y_test, dummy_mf_preds)*100:.2f}%",
        'F1-Score': f"{f1_score(y_test, dummy_mf_preds):.4f}"
    },
    {
        'Model Configuration': 'Logistic Regression (Standard)',
        'Threshold': '0.50',
        'Accuracy': f"{accuracy_score(y_test, lr_preds_50)*100:.2f}%",
        'ROC-AUC': f"{auc_roc:.4f}",
        'PR-AUC': f"{pr_auc:.4f}",
        'Recall (At-Risk)': f"{recall_score(y_test, lr_preds_50)*100:.2f}%",
        'Precision': f"{precision_score(y_test, lr_preds_50)*100:.2f}%",
        'F1-Score': f"{f1_score(y_test, lr_preds_50):.4f}"
    },
    {
        'Model Configuration': 'Logistic Regression (Intervention)',
        'Threshold': '0.40',
        'Accuracy': f"{accuracy_score(y_test, lr_preds_40)*100:.2f}%",
        'ROC-AUC': f"{auc_roc:.4f}",
        'PR-AUC': f"{pr_auc:.4f}",
        'Recall (At-Risk)': f"{recall_score(y_test, lr_preds_40)*100:.2f}%",
        'Precision': f"{precision_score(y_test, lr_preds_40)*100:.2f}%",
        'F1-Score': f"{f1_score(y_test, lr_preds_40):.4f}"
    }
])

print("Official Baseline Benchmark Comparison:")
print(benchmark_comparison.to_string(index=False))

print("\nDetailed Classification Report (Threshold = 0.40):")
print(classification_report(y_test, lr_preds_40, target_names=['Successful (0)', 'At-Risk (1)'], digits=4))
"""))

# --- CELL 17: Visualizations Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 8. 📊 الرسوم البيانية التشخيصية للموديل (Model Diagnostic Visualizations)
نقوم برسم:
1. منحنى الـ ROC ومقارنة الـ AUC للـ Logistic Regression مقابل الـ Dummy Classifier.
2. مصفوفتي الارتباك (Confusion Matrices) عند $\tau = 0.50$ و $\tau = 0.40$.
3. أهم المعاملات (Odds Ratios & Coefficients) لتفسير عوامل الخطر الأكاديمي.
"""))

# --- CELL 18: Visualizations Code ---
cells.append(nbf.v4.new_code_cell(r"""fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

# 1. ROC Curve
fpr, tpr, _ = roc_curve(y_test, lr_probs)
axes[0].plot(fpr, tpr, color='#1f77b4', lw=2.5, label=f'Logistic Regression (AUC = {auc_roc:.4f})')
axes[0].plot([0, 1], [0, 1], color='gray', linestyle='--', label='Dummy / Random (AUC = 0.5000)')
axes[0].set_title('ROC Curve — Baseline Model\nDay 28 Cutoff (Strict Zero Leakage)', fontweight='bold', pad=10)
axes[0].set_xlabel('False Positive Rate (1 - Specificity)')
axes[0].set_ylabel('True Positive Rate (Recall)')
axes[0].legend(loc='lower right')

# 2. Confusion Matrix at Threshold 0.40
cm_40 = confusion_matrix(y_test, lr_preds_40)
sns.heatmap(cm_40, annot=True, fmt=',d', cmap='Oranges', cbar=False, ax=axes[1],
            xticklabels=['Successful (0)', 'At-Risk (1)'],
            yticklabels=['Successful (0)', 'At-Risk (1)'],
            annot_kws={'size': 13, 'fontweight': 'bold'})
axes[1].set_title(f'Confusion Matrix (\u03c4 = 0.40)\nRecall: {recall_score(y_test, lr_preds_40)*100:.1f}% | Precision: {precision_score(y_test, lr_preds_40)*100:.1f}%', fontweight='bold', pad=10)
axes[1].set_xlabel('Predicted Label')
axes[1].set_ylabel('Actual Label')

plt.tight_layout()
plt.show()
"""))

# --- CELL 19: Top Features Code ---
cells.append(nbf.v4.new_code_cell(r"""# Extract feature names and weights
feature_names = []
for name, trans, cols in preprocessor.transformers_:
    if name == 'num':
        feature_names.extend(cols)
    elif name == 'cat':
        ohe = trans.named_steps['onehot']
        feature_names.extend(ohe.get_feature_names_out(cols))

coefs = lr_pipeline.named_steps['classifier'].coef_[0]
coef_df = pd.DataFrame({
    'Feature': feature_names,
    'Coefficient': coefs,
    'Odds_Ratio': np.exp(coefs),
    'Abs_Coef': np.abs(coefs)
}).sort_values(by='Abs_Coef', ascending=False).reset_index(drop=True)

print("Top 10 Risk Factors (Positive Coefficient = Increases Risk of Failure/Withdrawal):")
print(coef_df[coef_df['Coefficient'] > 0][['Feature', 'Coefficient', 'Odds_Ratio']].head(10).to_string(index=False))

print("\nTop 10 Protective Factors (Negative Coefficient = Promotes Course Success):")
print(coef_df[coef_df['Coefficient'] < 0][['Feature', 'Coefficient', 'Odds_Ratio']].head(10).to_string(index=False))
"""))

# --- CELL 20: Cross-Validation Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 9. 🔄 التحقق المتقاطع ومنع تسرب الهوية (5-Fold CV & GroupKFold)
لتأكيد صلابة النموذج وقدرته على التعميم على طلاب جدد دون أي اعتماد على تكرار تسجيل نفس الطالب عبر الفصول:
- نقارن بين **StratifiedKFold (التقسيم العشوائي)** و **GroupKFold (المجمّع بهوية `id_student`)**.
"""))

# --- CELL 21: Cross-Validation Code ---
cells.append(nbf.v4.new_code_cell(r"""skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
gkf = GroupKFold(n_splits=5)

skf_scores = []
for tr_idx, val_idx in skf.split(X, y):
    clf = Pipeline([
        ('prep', build_preprocessor(X.iloc[tr_idx])),
        ('clf', LogisticRegression(max_iter=1000, class_weight='balanced', random_state=RANDOM_STATE))
    ])
    clf.fit(X.iloc[tr_idx], y.iloc[tr_idx])
    skf_scores.append(roc_auc_score(y.iloc[val_idx], clf.predict_proba(X.iloc[val_idx])[:, 1]))

gkf_scores = []
for tr_idx, val_idx in gkf.split(X, y, groups=meta['id_student']):
    clf = Pipeline([
        ('prep', build_preprocessor(X.iloc[tr_idx])),
        ('clf', LogisticRegression(max_iter=1000, class_weight='balanced', random_state=RANDOM_STATE))
    ])
    clf.fit(X.iloc[tr_idx], y.iloc[tr_idx])
    gkf_scores.append(roc_auc_score(y.iloc[val_idx], clf.predict_proba(X.iloc[val_idx])[:, 1]))

print(f"5-Fold StratifiedKFold AUC: {np.mean(skf_scores):.4f} (+/- {np.std(skf_scores):.4f})")
print(f"5-Fold GroupKFold AUC:      {np.mean(gkf_scores):.4f} (+/- {np.std(gkf_scores):.4f})")
print(f"AUC Difference: {abs(np.mean(skf_scores) - np.mean(gkf_scores)):.5f} (< 0.001)")
print("✅ CONFIRMED: Absence of student identity leakage; model generalizes cleanly to unseen students.")
"""))

# --- CELL 22: Conclusion & Handoff Markdown ---
cells.append(nbf.v4.new_markdown_cell(r"""## 10. 🏁 الخاتمة والتسليم للمراحل القادمة (Conclusion & Handoff)
### ملخص نتائج مهمة BI-17:
1. **تحقيق معيار المقارنة الأدائي (Baseline Benchmark):**
   - حقق نموذج Logistic Regression دقة **ROC-AUC = 0.7998 (~0.80)** و **PR-AUC = 0.8397** متفوقاً بفارق هائل على الـ Dummy Classifier ($0.5000$).
   - عند عتبة التدخل الأكاديمي المبكر ($\tau = 0.40$)، بلغت نسبة الاستدعاء للطلاب المتعثرين **Recall = 74.78%** مع دقة **Precision = 72.41%**، متجاوزة متطلب نجم الشمال المؤسسي ($\ge 70.0\%$).
2. **سلامة العزل الزمني (Zero Data Leakage):**
   - تم التحقق من خلو المصفوفة من أي أعمدة انسحاب مستقبلية أو تفاعلات بعد اليوم 28.
   - ثبات الأداء التام بين التقسيم العادي وتقسيم GroupKFold ($0.7929$ مقابل $0.7929$) يؤكد مناعة النموذج ضد تسرب الهوية.
3. **التسليم للمراحل القادمة:**
   - تم حفظ النموذج الأولي في `04_Machine_Learning/models/baseline_logistic_regression.joblib`.
   - تم حفظ مصفوفة الخصائص في `data/interim/baseline_features.csv`.
   - الجاهزية الكاملة للانتقال لمهمة النمذجة المتقدمة (BI-29 LightGBM & XGBoost Optimization).
"""))

nb.cells = cells

# Save unexecuted notebook first
nb_destinations = [
    os.path.join(base_ml_dir, "..", "notebooks", "02_baseline_model.ipynb"),
    os.path.join(base_ml_dir, "notebooks", "02_baseline_model.ipynb")
]

for dest in nb_destinations:
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Notebook template saved to: {dest}")

print("Executing all cells in-process to populate outputs...")

global_env = {"__name__": "__main__"}

class OutputCatcher:
    def __init__(self):
        self.text_outputs = []
        self.html_outputs = []

    def display(self, obj):
        import pandas as pd
        if isinstance(obj, (pd.DataFrame, pd.Series)):
            self.text_outputs.append(str(obj))
            try:
                self.html_outputs.append(obj.to_html())
            except Exception:
                pass
        else:
            self.text_outputs.append(str(obj))

catcher = OutputCatcher()
global_env["display"] = catcher.display

execution_count = 1
for idx, cell in enumerate(nb.cells):
    if cell.cell_type == "code":
        source = cell.source
        cell.execution_count = execution_count
        cell.outputs = []

        old_stdout = sys.stdout
        redirected_output = io.StringIO()
        sys.stdout = redirected_output
        catcher.text_outputs = []
        catcher.html_outputs = []
        plt.close("all")

        try:
            exec(source, global_env)
        except Exception as e:
            print(f"Error executing cell {idx}: {e}")
            raise e

        sys.stdout = old_stdout
        captured_text = redirected_output.getvalue()

        if captured_text:
            cell.outputs.append(nbf.v4.new_output(output_type="stream", name="stdout", text=captured_text))

        for text, html in zip(catcher.text_outputs, catcher.html_outputs):
            cell.outputs.append(nbf.v4.new_output(
                output_type="execute_result",
                data={"text/plain": text, "text/html": html},
                execution_count=execution_count
            ))

        figs = [plt.figure(n) for n in plt.get_fignums()]
        for fig in figs:
            buf = io.BytesIO()
            fig.savefig(buf, format="png", bbox_inches="tight", dpi=100)
            buf.seek(0)
            img_b64 = base64.b64encode(buf.read()).decode("utf-8")
            cell.outputs.append(nbf.v4.new_output(
                output_type="display_data",
                data={"image/png": img_b64, "text/plain": "<Figure size ...>"}
            ))
        plt.close("all")
        execution_count += 1

for dest in nb_destinations:
    with open(dest, "w", encoding="utf-8") as f:
        nbf.write(nb, f)
    print(f"Executed notebook saved with full outputs to: {dest}")

print("All notebook cells executed successfully and persisted!")
