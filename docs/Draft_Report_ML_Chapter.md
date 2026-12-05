> **[Superseded]** This draft (`BI-35`) is superseded by the official ML chapter: [`05_Documentation_Report/Report_Drafts/Chapter_4_Machine_Learning_Early_Warning.md`](../05_Documentation_Report/Report_Drafts/Chapter_4_Machine_Learning_Early_Warning.md).

# Chapter 5. Machine Learning Methodology, Evaluation & Integration (`BI-35`)

- **Owner:** Ebrahim — Data Analyst & Documentation Specialist
- **Milestone:** `BI-35` (ML Methodology, Evaluation Metrics, Integration & Limitations)
- **Primary ML Sources:** [`ML_Model_Audit_Report.md`](../04_Machine_Learning/reports/ML_Model_Audit_Report.md), [`ml_model_comparison.md`](ml_model_comparison.md), [`final_model_metrics.json`](../04_Machine_Learning/reports/final_model_metrics.json), [`ml_model_audit_metrics.json`](../04_Machine_Learning/reports/ml_model_audit_metrics.json), [`inference.py`](../04_Machine_Learning/src/inference.py), and [`export_predictions_to_sql.py`](../04_Machine_Learning/src/export_predictions_to_sql.py)

---

## 5.1 Problem Formulation & Day-28 Cutoff Rationale

The predictive component frames academic risk as a **binary classification** problem at the **enrollment grain** `(code_module, code_presentation, id_student)` across all `32,593` OULAD enrollments:

- **Target Variable (`target_at_risk`):**
  - `1` (**At-Risk**): `final_result IN {'Fail', 'Withdrawn'}` — **17,208 enrollments (52.80%)**
  - `0` (**Successful**): `final_result IN {'Pass', 'Distinction'}` — **15,385 enrollments (47.20%)**
- **Temporal Cutoff (`DAY_28_CUTOFF = 28`):** Only registration, demographic, and behavioral/assessment signals recorded on or before **Day 28** of the presentation are permitted. Predicting at Day 28 provides advisors an actionable window months before final examinations while strictly preventing post-cutoff data leakage.

---

## 5.2 Feature Matrix & Zero Data Leakage Engineering

The processed feature matrix ([`day28_feature_matrix.csv`](../04_Machine_Learning/data/processed/day28_feature_matrix.csv)) contains `32,593` enrollments and **33 model input features** (`n_features = 33`):

1. **Leakage Exclusion:** Outcome and post-cutoff columns (`final_result`, `date_unregistration`, and any VLE clicks or assessment submissions with `date > 28`) are excluded. Audit verification confirmed `0` forbidden columns in `X` and `min(days_since_last_click) = 0.0` (maximum implied VLE day = `28`).
2. **Feature Groups:**
   - **Enrollment & Demographics:** `code_module`, `code_presentation`, `gender`, `region`, `highest_education`, `imd_band`, `age_band`, `num_of_prev_attempts`, `studied_credits`, `disability`, `date_registration` (plus ordinal/binary encodings).
   - **Day-28 Engagement & Trends:** `total_clicks_day28`, `clicks_before_day0`, `active_days_day28`, `clicks_week1_2`, `clicks_week3_4`, `clicks_per_active_day`, `days_since_last_click`, `engagement_trend_ratio`.
   - **Activity-Type Breakdown:** `clicks_forumng`, `clicks_homepage`, `clicks_oucontent`, `clicks_quiz`, `clicks_resource`, `clicks_subpage`, `clicks_url`, `clicks_other`.
   - **Early Assessments (`<= Day 28`):** `early_assessments_available`, `early_assessments_submitted`, `avg_early_score`, `early_score_missing_count`, `early_submission_rate`.
3. **Student Identity Isolation (`GroupKFold`):** Because `32,593` enrollments belong to `28,785` unique students (`id_student`), final cross-validation uses **`GroupKFold(n_splits=5)` grouped by `id_student`**, guaranteeing **0 student overlap** between training and validation folds.

---

## 5.3 Model Comparison, Selection & Evaluation Results

### 5.3.1 Multi-model benchmark (`Test Set, n = 6,519`, `@ 0.40` intervention threshold)

| Model | Recall (At-Risk) | Precision | F1-Score | Accuracy | ROC-AUC | PR-AUC | AUC Gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| **GradientBoosting** | **0.8271** | 0.7374 | **0.7797** | 0.7532 | 0.8498 | 0.8831 | **0.0130** |
| **XGBoost** | 0.8004 | **0.7577** | 0.7785 | **0.7595** | **0.8515** | **0.8851** | 0.0371 |
| **LightGBM** | 0.7949 | 0.7556 | 0.7747 | 0.7559 | 0.8503 | 0.8841 | 0.0476 |
| **RandomForest** | 0.8199 | 0.7309 | 0.7728 | 0.7455 | 0.8404 | 0.8741 | 0.0554 |
| **LogisticRegression** | 0.7824 | 0.7439 | 0.7627 | 0.7429 | 0.8300 | 0.8647 | -0.0084 |

### 5.3.2 Final model selection (`LightGBM`, 5-Fold `GroupKFold` OOF, `n = 32,593`)

**Selected Production Model:** **`LightGBM`** (`model_version = "lightgbm_day28_v1"`) at intervention threshold **`0.40`**. Lowering the threshold from `0.50` to `0.40` prioritizes **Recall** so fewer at-risk students go undetected without sacrificing precision-recall balance, while TreeSHAP provides fast per-student explanations.

| Audit Metric (`@ 0.40`) | Observed Value | Acceptance Target | Status |
|---|---:|---:|---|
| **ROC-AUC** | **0.8406** | `> 0.75` | ✅ Passed |
| **PR-AUC** | **0.8765** | — | ✅ Passed |
| **Recall (At-Risk Class 1)** | **0.7853** | `> 0.70` | ✅ Passed |
| **Precision** | **0.7526** | — | ✅ Passed |
| **F1-Score** | **0.7686** | — | ✅ Passed |
| **Brier Score (Calibration)** | **0.1607** | `< 0.25` | ✅ Passed |

> **Metric source note:** The figures in the final-model table and confusion matrix are sourced from [`ml_model_audit_metrics.json`](../04_Machine_Learning/reports/ml_model_audit_metrics.json) (`BI-46` audit). The earlier CV model-selection artifact [`final_model_metrics.json`](../04_Machine_Learning/reports/final_model_metrics.json) (`BI-28`) records `Recall = 0.7852`, `F1 = 0.7685`, `TP = 13,511`, `TN = 10,944`, `FP = 4,441`, and `FN = 3,697`, compared with `0.7853`, `0.7686`, `13,513`, `10,943`, `4,442`, and `3,695` in the audit artifact. The small difference reflects separate OOF evaluation runs; both artifacts report the same model and similar performance.

### 5.3.3 Confusion matrix (`OOF LightGBM @ 0.40`, `n = 32,593`)

| Actual \ Predicted | Predicted Safe (`0`) | Predicted At-Risk (`1`) |
|---|---:|---:|
| **Actual Safe (`0`)** | `TN = 10,943` | `FP = 4,442` |
| **Actual At-Risk (`1`)** | `FN = 3,695` | `TP = 13,513` |

### 5.3.4 Subgroup fairness summary (`@ 0.40`)

All evaluated demographic subgroups exceed both `ROC-AUC > 0.75` and `Recall > 0.70`:
- **Gender:** `F` (`ROC-AUC = 0.8299`, `Recall = 0.7598`), `M` (`ROC-AUC = 0.8485`, `Recall = 0.8054`).
- **Age Band:** `0-35` (`ROC-AUC = 0.8409`, `Recall = 0.8038`), `35-55` (`ROC-AUC = 0.8341`, `Recall = 0.7343`), `55<=` (`ROC-AUC = 0.8627`, `Recall = 0.7349`).
- **Disability:** `N` (`ROC-AUC = 0.8400`, `Recall = 0.7774`), `Y` (`ROC-AUC = 0.8362`, `Recall = 0.8467`).

---

## 5.4 End-to-End Integration Flow (`Python ➔ SQL Server ➔ Power BI`)

```text
[day28_feature_matrix.csv / vw_ML_Features_Day28]
        │
        ▼  (inference.py: LightGBM + TreeSHAP top_reasons)
[ml_predictions_sql_ready.csv — 32,593 rows]
        │
        ▼  (export_predictions_to_sql.py)
[StudentAnalytics_DW.dbo.ML_Predictions]
        │
        ▼  (01_create_analytical_views.sql: vw_PowerBI_EarlyWarning_Risk)
[Power BI Page 4 — Early Warning & Academic Risk Console]
```

### Risk tier distribution across `32,593` enrollments (`ml_predictions_sql_ready.csv`)

| Risk Tier | Probability Rule | Enrollments | Share | Recommended Advisor Action |
|---|---|---:|---:|---|
| **Critical Risk** | `risk_probability >= 0.70` | **9,635** | 29.56% | Immediate advisor outreach & phone/1-on-1 check-in |
| **Moderate Risk** | `0.40 <= risk_probability < 0.70` | **8,320** | 25.53% | Targeted support plan & forum/resource guidance |
| **Safe / Low Risk** | `risk_probability < 0.40` | **14,638** | 44.91% | Routine monitoring |

Each record in `dbo.ML_Predictions` stores `(id_student, code_module, code_presentation)` as its primary key alongside `risk_probability`, `predicted_class`, `risk_tier`, `requires_intervention`, and `top_reasons` (top-3 per-enrollment SHAP drivers). `dbo.vw_PowerBI_EarlyWarning_Risk` joins these predictions with `FactEnrollment`, `DimStudent`, `DimCourse`, and Day-28 click totals for advisor triage in Power BI Page 4.

---

## 5.5 Model Limitations & Ethical Guardrails

1. **Structural Boundary of the Day-28 Cutoff (`FN = 3,695`):** Missed at-risk enrollments (`2,004` Fail, `1,691` Withdrawn) had a **median of `308.0` clicks** during Days `<= 28` (compared to **`54.0` clicks** for True Positives). These students were active in Month 1 and disengaged later or struggled on final exams after Day 28—events invisible to any strict Day-28 model.
2. **Prediction Is Not Destiny:** A high `risk_probability` is an **early-warning support signal** to prioritize human advisor outreach, never a deterministic verdict or justification for punitive grading or automatic exclusion.
3. **VLE Clicks Measure Activity, Not Comprehension:** `sum_click` captures platform interaction volume, not cognitive understanding or academic mastery. Advisors should interpret risk scores alongside SHAP `top_reasons` and actual assessment performance.
4. **Generalization Scope:** The model is calibrated on seven Open University modules (`2013`–`2014`); deploying it on new curricula or academic calendars requires threshold recalibration and ongoing drift monitoring.

---

## 5.6 Supporting Evaluation Figures & Pending Dashboard Screenshots

### Generated ML figures (`04_Machine_Learning/reports/figures/`)
- Model Comparison: [`model_comparison_roc_pr.png`](../04_Machine_Learning/reports/figures/model_comparison_roc_pr.png), [`model_comparison_confusion_matrices.png`](../04_Machine_Learning/reports/figures/model_comparison_confusion_matrices.png), [`model_comparison_metrics_bar.png`](../04_Machine_Learning/reports/figures/model_comparison_metrics_bar.png)
- Final Model & Audit: [`final_model_oof_roc_pr.png`](../04_Machine_Learning/reports/figures/final_model_oof_roc_pr.png), [`final_model_confusion_matrix.png`](../04_Machine_Learning/reports/figures/final_model_confusion_matrix.png), [`audit_calibration_curve.png`](../04_Machine_Learning/reports/figures/audit_calibration_curve.png), [`audit_subgroup_fairness.png`](../04_Machine_Learning/reports/figures/audit_subgroup_fairness.png)
- Explainability: [`shap_feature_importance.png`](../04_Machine_Learning/reports/figures/shap_feature_importance.png)

### Pending Power BI Page 4 screenshots
- High-resolution screenshots of the Power BI **Academic Risk / Early Warning Console** (`BI-33`) will be embedded in the assembled report (`BI-41` / `BI-53`) once the Power BI dashboard pages are finalized and merged onto `develop`.
