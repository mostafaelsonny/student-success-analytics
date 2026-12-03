# 📊 Baseline Model Performance Report (BI-16 — Day 3)

**Project:** Student Success Analytics (OULAD Early Warning System)  
**Author:** Aya (`ayataha20820`) — Machine Learning Engineer  
**Date:** Day 3 (`BI-16`)  
**Audience:** Mostafa (Team Lead) & Technical Review  

---

## 1. Dataset & Split Configuration
- **Granularity:** Enrollment-level `(id_student, code_module, code_presentation)`
- **Total Enrollments:** `32,593` (`52.80%` At-Risk)
- **Feature Matrix (`X`):** `33` strictly pre-Day-28 features (`0` forbidden leakage columns, `final_result` and `date_unregistration` excluded)
- **Train / Test Split:** `80%` Train (`26,074` rows) / `20%` Test (`6,519` rows), stratified on `target_at_risk`, `random_state = 42`
- **Preprocessing Isolation:** `SimpleImputer`, `StandardScaler`, and `OneHotEncoder(handle_unknown="ignore")` fitted **exclusively on `X_train`** inside `sklearn.pipeline.Pipeline`.

---

## 2. Benchmark Results (`Test Set, n = 6,519`)

| Model | Threshold | Accuracy | Precision | Recall (At-Risk) | F1-Score | ROC-AUC | PR-AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Dummy Classifier (`most_frequent`)** | `0.50` | 0.5280 | 0.5280 | 1.0000 | 0.6911 | 0.5000 | 0.5280 |
| **Logistic Regression (Standard)** | `0.50` | **0.7469** | **0.8003** | 0.6938 | 0.7432 | **0.8301** | **0.8647** |
| **Logistic Regression (Early Warning)** | `0.40` | 0.7374 | 0.7233 | **0.8141** | **0.7660** | **0.8301** | **0.8647** |

---

## 3. Key Findings
1. **Strong Day 28 Signal Without Leakage:** Moving from `ROC-AUC = 0.5000` (Dummy) to `0.8301` (Logistic Regression) demonstrates that early VLE engagement and early assessments within the first 28 days carry substantial predictive power.
2. **Threshold Tuning for Early Warning (`0.40`):** Lowering the intervention threshold from `0.50` to `0.40` boosts **Recall from `69.38%` to `81.41%`** (catching significantly more at-risk students early) while maintaining `72.33%` precision and improving overall F1 to `0.7660`.
3. **Artifacts Generated:**
   - Notebook: `04_Machine_Learning/notebooks/02_baseline_model.ipynb`
   - Interim feature snapshot: `04_Machine_Learning/data/interim/baseline_features.csv`
   - Saved pipelines: `04_Machine_Learning/models/baseline_dummy_classifier.joblib`, `04_Machine_Learning/models/baseline_logistic_regression.joblib`
   - Figures: `baseline_roc_curve.png`, `baseline_pr_curve.png`, `baseline_confusion_matrix.png`, `baseline_feature_coefficients.png`

---

## 4. Next Steps (`BI-22` & `BI-28`)
- Transition from standard stratified split to **`GroupKFold(n_splits=5)` grouped by `id_student`** to guarantee zero student-identity overlap across folds.
- Benchmark non-linear gradient-boosted models (`RandomForest`, `XGBoost`, `LightGBM`) against this `0.8301` ROC-AUC / `0.8141` Recall baseline.
