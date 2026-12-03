# 🎯 ML Problem Formulation: Early Warning Academic Risk Prediction (BI-05)

**Project:** Student Success Analytics (OULAD)  
**Owner:** Aya (`ayataha20820`) — Machine Learning Engineer  
**Task:** `BI-05` (Day 1) — Python Environment, OULAD Exploration & Early Warning Scope  
**Status:** Ready for Review  

---

## 1. Business Objective & Early Warning Scope

Universities using Virtual Learning Environments (VLEs) need to identify students at risk of academic failure or withdrawal **early enough for academic advisors to intervene**—not after final grades are posted.

- **Prediction Question:** Given only a student's demographic profile, registration timing, early VLE engagement, and early assessment activity during the **first 28 days (`date <= 28`)** of a module presentation, what is the probability that the enrollment will end in **Fail** or **Withdrawn**?
- **Prediction Grain:** One enrollment `(id_student, code_module, code_presentation)` — `32,593` total enrollments across `28,785` unique students (`7` modules, `4` presentations).
- **Cutoff Point (`DAY_28_CUTOFF = 28`):** Day 28 (end of Week 4) balances two constraints:
  1. Enough behavioral signal accumulates (pre-course clicks `date < 0`, first 4 weeks of VLE activity, and early TMA/CMA assessments).
  2. Early enough to allow meaningful advisor outreach before major mid-term/late withdrawals occur.

---

## 2. Target Variable Definition (`final_result` → `target_at_risk`)

In `studentInfo.csv` (`32,593` rows, zero missing `final_result`), the raw 4-class outcome distribution is:

| `final_result` | Enrollments | Share (%) | Binary Mapping (`target_at_risk`) |
|---|---:|---:|---|
| **Pass** | 12,361 | 37.93% | `0` (Successful) |
| **Distinction** | 3,024 | 9.28% | `0` (Successful) |
| **Fail** | 7,052 | 21.64% | `1` (At-Risk) |
| **Withdrawn** | 10,156 | 31.16% | `1` (At-Risk) |
| **Total** | **32,593** | **100.00%** | **At-Risk = 52.80% (17,208) / Successful = 47.20% (15,385)** |

- **Primary Evaluation Focus:** Maximize **Recall** for the At-Risk class (`1`) to minimize missed struggling students (False Negatives), balanced with **AUC-ROC**, **PR-AUC**, and **F1-Score**.
- **Operational Intervention Threshold:** `risk_probability >= 0.40` triggers `requires_intervention = 1` (aligned with `inference.py` and Power BI Page 4).

---

## 3. Zero Data Leakage Guardrails

To guarantee real-world validity at Day 28, the following are **strictly prohibited** from entering feature matrix `X`:
1. **Post-Cutoff Activity:** Any `studentVle` interaction with `date > 28`.
2. **Post-Cutoff Assessments:** Any assessment with due date `assessments.date > 28` or submission `studentAssessment.date_submitted > 28`.
3. **Target & Future-State Proxies:** `final_result`, `date_unregistration`, `unregistration_date`, `unregistered`, `is_withdrawn`.
4. **Student Identity Leakage in CV:** Because `28,785` students span `32,593` enrollments, cross-validation **must** use `GroupKFold(n_splits=5)` grouped by `id_student` so `train_students ∩ test_students = ∅`.

---

## 4. Candidate Features (Available ≤ Day 28)

| Category | Candidate Features | Source Table(s) |
|---|---|---|
| **VLE Engagement (≤ Day 28)** | `clicks_before_day0`, `total_clicks_day28`, `active_days_day28`, `clicks_per_active_day`, `days_since_last_click`, `clicks_week1_2`, `clicks_week3_4`, `engagement_trend_ratio` | `studentVle` |
| **VLE Activity Breakdown** | `clicks_forumng`, `clicks_oucontent`, `clicks_homepage`, `clicks_quiz`, `clicks_subpage`, `clicks_resource`, `clicks_url`, `clicks_other` | `studentVle` + `vle` |
| **Early Assessments (≤ Day 28)** | `early_assessments_submitted_count`, `early_assessment_submission_rate`, `avg_early_score`, `early_score_missing_flag` | `assessments` + `studentAssessment` |
| **Registration & Demographics** | `date_registration`, `studied_credits`, `num_of_prev_attempts`, `highest_education`, `age_band`, `imd_band`, `gender`, `region`, `disability` | `studentInfo` + `studentRegistration` |

---

## 5. Inter-Team Dependencies & Contracts

### Inputs Needed From Team
- **Ebrahim (Data Profiling / Docs):** Clarification of `?` missing markers (`173` missing scores in `studentAssessment.score`, missing `imd_band`) and column semantics.
- **Mostafa (Team Lead):** Sign-off on binary target framing (`Fail` + `Withdrawn` = `1`) and `Day 28` cutoff.

### Outputs Expected By Team
- **Monzer (SQL DW / BI-26 & BI-32):**
  - Feature input contract: `vw_ML_Features_Day28` at `(id_student, code_module, code_presentation)` grain.
  - Prediction output table `ML_Predictions`: `id_student`, `code_module`, `code_presentation`, `cutoff_day` (`28`), `risk_probability` (`DECIMAL(6,4)`), `risk_tier` (`Critical >= 0.70`, `Moderate 0.40–0.69`, `Safe < 0.40`), `requires_intervention` (`BIT`), `top_reasons` (`NVARCHAR(300)`).
- **Rovan (Power BI / BI-33):**
  - Consumes `vw_AcademicRiskAnalytics` for **Page 4 (Early Warning Console)** using the unified thresholds above.

---

## 6. Deliverables Produced in `BI-05`
1. Verified Python virtual environment (`04_Machine_Learning/venv`, `requirements.txt` with `pandas`, `numpy`, `scikit-learn`, `matplotlib`, `seaborn`, `sqlalchemy`, `pyodbc`, `jupyter`).
2. Exploratory notebook: `04_Machine_Learning/notebooks/01_data_exploration.ipynb` + generated figures in `04_Machine_Learning/reports/figures/`.
3. This formulation document: `docs/ml_problem_formulation.md`.
