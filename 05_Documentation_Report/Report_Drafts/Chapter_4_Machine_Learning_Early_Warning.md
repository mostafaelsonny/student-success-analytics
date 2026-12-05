# Chapter 4: Machine Learning & Day 28 Early Warning System

> **Official ML Chapter** in `05_Documentation_Report/Report_Drafts/` (supersedes [`docs/Draft_Report_ML_Chapter.md`](../../docs/Draft_Report_ML_Chapter.md)).

**Track:** `04_Machine_Learning` (Machine Learning & Predictive Analytics)  
**Author:** Aya (`@Ayataha26`)  
**Related Deliverables:** `Student_Early_Warning_ML.ipynb`, `ML_Model_Audit_Report.pdf`, `early_warning_model.joblib`, `04_Machine_Learning.zip`  

---

## 4.1 Problem Formulation & Binary Target Definition
The predictive modeling task is framed as a **binary early-warning classification** problem at the enrollment grain `(id_student, code_module, code_presentation)` (`32,593` enrollments across `28,785` unique students in OULAD):

| Raw `final_result` | Enrollments | Share (%) | Binary Target (`target_at_risk`) |
|---|---:|---:|---|
| `Pass` | 12,361 | 37.93% | `0` (Successful) |
| `Distinction` | 3,024 | 9.28% | `0` (Successful) |
| `Fail` | 7,052 | 21.64% | `1` (At-Risk) |
| `Withdrawn` | 10,156 | 31.16% | `1` (At-Risk) |
| **Total** | **32,593** | **100.00%** | **52.80% At-Risk / 47.20% Successful** |

- **Day 28 Cutoff (`DAY_28_CUTOFF = 28`):** Observation is locked at the end of Week 4. Analysis of `studentRegistration.date_unregistration` (`10,072` non-null unregistration dates in `studentRegistration.csv`) confirms that **49.81% (5,017)** occur **after Day 28**, making Day 28 both informative and actionable for academic advisor intervention.

---

## 4.2 Zero Data Leakage & Feature Engineering (`33` Features)
Implemented in `04_Machine_Learning/src/feature_engineering.py` and `prepare_day28_dataset.py` (`day28_feature_matrix.csv`, `32,593 × 38`):
1. **Temporal Cutoff Gate:** `prepare_day28_dataset.py` streams `studentVle.csv` (`10,655,280` raw rows from OULAD) in chunks and retains `2,847,851` interactions with `date <= 28` to produce `04_Machine_Learning/data/processed/day28_feature_matrix.csv`. Early assessments are filtered to `assessments.date <= 28` AND `studentAssessment.date_submitted <= 28`.
2. **Forbidden Columns Excluded from `X`:** `date_unregistration`, `final_result`, `raw_final_result`, `target_at_risk`.
3. **Feature Groups:**
   - *VLE Engagement (`<= Day 28`):* `clicks_before_day0`, `total_clicks_day28`, `active_days_day28`, `clicks_per_active_day`, `days_since_last_click`, `clicks_week1_2`, `clicks_week3_4`, `engagement_trend_ratio`, and activity-type clicks (`clicks_forumng`, `clicks_oucontent`, `clicks_homepage`, `clicks_quiz`, `clicks_subpage`, `clicks_resource`, `clicks_url`, `clicks_other`).
   - *Early Assessments (`<= Day 28`):* `early_assessments_available`, `early_assessments_submitted`, `early_submission_rate`, `avg_early_score` (`?` preserved as `NaN`), `early_score_missing_count`.
   - *Demographics & Registration:* `date_registration`, `num_of_prev_attempts`, `studied_credits`, `highest_education_ord`, `age_band_ord`, `disability_flag`, `gender`, `region`, `imd_band`.

---

## 4.3 Baseline & Multi-Model Evaluation (`Test Set, n = 6,519`)
All preprocessing (`SimpleImputer`, `StandardScaler`, `OneHotEncoder(handle_unknown="ignore")`) is encapsulated inside `sklearn.pipeline.Pipeline` and fitted **exclusively on training folds**.

| Model | Threshold | ROC-AUC | PR-AUC | Recall (Class 1) | Precision | F1-Score | Train AUC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Dummy (`most_frequent`) | `0.50` | 0.5000 | 0.5280 | 1.0000 | 0.5280 | 0.6911 | — |
| Logistic Regression | `0.40` | 0.8300 | 0.8647 | 0.7824 | 0.7439 | 0.7627 | 0.8216 |
| Random Forest | `0.40` | 0.8404 | 0.8741 | 0.8199 | 0.7309 | 0.7728 | 0.8958 |
| Gradient Boosting | `0.40` | 0.8498 | 0.8831 | **0.8271** | 0.7374 | **0.7797** | 0.8628 |
| XGBoost | `0.40` | **0.8515** | **0.8851** | 0.8004 | **0.7577** | 0.7785 | 0.8886 |
| LightGBM | `0.40` | 0.8503 | 0.8841 | 0.7949 | 0.7556 | 0.7747 | 0.8979 |

---

## 4.4 Student-Grouped Cross-Validation (`GroupKFold`) & Final Selection
Because `28,785` unique students span `32,593` enrollments, `04_Machine_Learning/src/train.py` enforces **`GroupKFold(n_splits=5)` grouped by `id_student`** (`train_students ∩ test_students = ∅` verified on every fold):

- **Selected Final Model:** **LightGBM** (`early_warning_model.joblib` / `final_risk_model.joblib`, `feature_scaler.joblib`)
  - **OOF ROC-AUC:** `0.8406` | **OOF PR-AUC:** `0.8765`
  - **Recall @ 0.40:** `0.7853` | **Precision @ 0.40:** `0.7526` | **F1-Score @ 0.40:** `0.7686`
  - **Brier Score (Calibration):** `0.1607`
  - **Confusion Matrix (`n = 32,593`):** `TN = 10,943`, `FP = 4,442`, `FN = 3,695`, `TP = 13,513`

---

## 4.5 Explainability (`SHAP`), SQL Integration & Quality Audit
- **SHAP Explainability (`inference.py`):** `shap.TreeExplainer` extracts the **Top-3 risk drivers (`top_reasons`)** per enrollment.
- **Bidirectional SQL Integration (`export_predictions_to_sql.py`):** Supports pulling Day 28 features from `dbo.vw_ML_Features_Day28` (or Star Schema `FactEnrollment` / `DimAssessment.date_due` fallback) and exporting validated predictions (`risk_probability`, `risk_tier`, `requires_intervention`, `top_reasons`) to `dbo.ML_Predictions` via `fast_executemany`.
- **Fairness & Error Analysis (`ML_Model_Audit_Report.pdf`):** All `gender`, `age_band`, and `disability` subgroups exceed `ROC-AUC >= 0.8299` and `Recall >= 0.7343`. Missed cases (`FN = 3,695`) had a median of `308.0` clicks in Month 1 (vs `54.0` for `TP`), indicating late-course disengagement after Day 28.
- **Automated Verification:** `19/19` `pytest` tests passing, `0` `flake8` errors, and packaged in `04_Machine_Learning/04_Machine_Learning.zip` (`5.86 MB`).

---

## 4.6 Practical Recommendations & Deliverables Navigation (Rubric Item 8)
1. **Trigger Advisor Outreach at `risk_probability >= 0.40`:** Prioritize `Critical Risk (>= 0.70)` first, using `SHAP top_reasons` in Power BI Page 4 to tailor outreach (e.g., low `clicks_oucontent`, missed `early_submission_rate`).
2. **File Navigation Checklist for Evaluation:**
   - **Original Datasets:** The 6 core OULAD CSVs (`studentInfo.csv`, `studentRegistration.csv`, `assessments.csv`, `studentAssessment.csv`, `courses.csv`, `vle.csv`) are in `data/raw/`. The full `studentVle.csv` (`10,655,280` rows, sourced from OULAD) is excluded via `.gitignore` (`data/raw/studentVle.csv`) due to GitHub's file size limit; the repository includes a 10k review sample at `data/samples/sample_studentVle_10k.csv`.
   - **ML Notebooks:** `04_Machine_Learning/notebooks/Student_Early_Warning_ML.ipynb` (consolidated) and `01`–`04` stage notebooks.
   - **Production Code & Tests:** `04_Machine_Learning/src/` & `04_Machine_Learning/tests/` (`19/19` passing).
   - **Saved Models & Archive:** `04_Machine_Learning/models/` & `04_Machine_Learning/04_Machine_Learning.zip`.
   - **PDF Audit Report:** `04_Machine_Learning/reports/ML_Model_Audit_Report.pdf`.
