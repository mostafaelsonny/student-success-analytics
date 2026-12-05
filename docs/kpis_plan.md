# 📊 Power BI KPIs Plan & Measure Architecture (`BI-04`)

- **Owner:** Rovan Rafaat (`Power BI Developer & DAX Specialist`)
- **Trello Task:** `[Day 1] BI-04: Power BI Setup, Architecture Wireframing & KPI Planning`
- **Aligned With:** `docs/KPI_Definitions.md`, `docs/data_dictionary.md`, `docs/relationships.md`, `01_DataWarehouse_SQL/DDL/`
- **Storage Mode:** **Import Mode** (SQL Server `StudentAnalytics_DW`)

---

## 1. Core Counting & Grain Rules

1. **Enrollment Grain:** `(code_module, code_presentation, id_student)` — **32,593** enrollments across 7 modules and 22 presentations.
2. **Unique Students:** `DISTINCTCOUNT(id_student)` — **28,785** distinct students (never used as denominator for enrollment outcome rates, and never summed across overlapping slices).
3. **Missing Assessment Scores:** The `?` marker (`173` rows in `studentAssessment.score`) must remain `NULL` (not `0`). Average score (`75.80`) is computed over the `173,739` numeric scores.
4. **VLE Click Totals:** Always sum `FactStudentActivity[sum_click]` (**39,605,099** raw source clicks), never `COUNTROWS` (`10,655,280` rows). Use `FactStudentActivity[date_relative]` for relative day offsets (`-25` to `269`).
5. **Undefined Denominators:** Handle zero denominators cleanly in `DIVIDE(...)` (confirm with Team Leader & Documentation whether to display `BLANK()` or `0` on cards).

---

## 2. Planned KPIs by Dashboard Page

### Page 1 — Executive Overview (`Executive KPI & Demographic Overview`)
| KPI / Measure | Planned DAX Logic | Source Table(s) | OULAD Baseline |
| :--- | :--- | :--- | ---: |
| `Total Enrollments` | `COUNTROWS('FactEnrollment')` | `FactEnrollment` | `32,593` |
| `Unique Students` | `DISTINCTCOUNT('FactEnrollment'[StudentKey])` | `FactEnrollment` / `DimStudent` | `28,785` |
| `Passed Students` | `CALCULATE(COUNTROWS('FactEnrollment'), 'FactEnrollment'[final_result] IN {"Pass", "Distinction"})` | `FactEnrollment` | `15,385` |
| `Failed Students` | `CALCULATE(COUNTROWS('FactEnrollment'), 'FactEnrollment'[final_result] = "Fail")` | `FactEnrollment` | `7,052` |
| `Withdrawn Students` | `CALCULATE(COUNTROWS('FactEnrollment'), 'FactEnrollment'[final_result] = "Withdrawn")` | `FactEnrollment` | `10,156` |
| `Pass Rate %` | `DIVIDE([Passed Students], [Total Enrollments])` | `FactEnrollment` | `47.20%` |
| `Failure Rate %` | `DIVIDE([Failed Students], [Total Enrollments])` | `FactEnrollment` | `21.64%` |
| `Withdrawal Rate %` | `DIVIDE([Withdrawn Students], [Total Enrollments])` | `FactEnrollment` | `31.16%` |
| `Dropout & Failure Rate %` | `DIVIDE([Failed Students] + [Withdrawn Students], [Total Enrollments])` | `FactEnrollment` | `52.80%` |

> **Reconciliation Rule:** `Pass Rate % + Failure Rate % + Withdrawal Rate % = 100.00%`. `Dropout & Failure Rate %` is an overlapping combined metric and must not be added to those three rates.

---

### Page 2 — Academic Performance (`Academic Performance & Assessment Milestones`)
| KPI / Measure | Planned DAX Logic | Source Table(s) | Notes |
| :--- | :--- | :--- | :--- |
| `Total Submissions` | `COUNTROWS('FactStudentAssessment')` | `FactStudentAssessment` | `173,912` rows |
| `Recorded Scores Count` | `COUNT('FactStudentAssessment'[score])` | `FactStudentAssessment` | `173,739` non-null scores |
| `Missing Score Count` | `CALCULATE(COUNTROWS('FactStudentAssessment'), ISBLANK('FactStudentAssessment'[score]))` | `FactStudentAssessment` | `173` missing (`?`) scores |
| `Average Score` | `AVERAGE('FactStudentAssessment'[score])` | `FactStudentAssessment` | `75.80` baseline |
| `Average Weighted Score` | `AVERAGE('FactStudentAssessment'[weighted_score])` | `FactStudentAssessment` | Uses `DimAssessment[weight]` |
| `Late Submission Rate %` | `DIVIDE(CALCULATE(COUNTROWS('FactStudentAssessment'), 'FactStudentAssessment'[is_submitted_late] = TRUE()), [Total Submissions])` | `FactStudentAssessment` | Tracks friction points |
| `Avg Days Late` | `AVERAGE('FactStudentAssessment'[days_late])` | `FactStudentAssessment` | Delay distribution |

---

### Page 3 — Student Engagement (`VLE Digital Engagement & Drop-off Trends`)
| KPI / Measure | Planned DAX Logic | Source Table(s) | OULAD Baseline / Notes |
| :--- | :--- | :--- | :--- |
| `Total Clicks` | `SUM('FactStudentActivity'[sum_click])` | `FactStudentActivity` | `39,605,099` raw clicks |
| `Early Clicks (Pre-Day 0)` | `CALCULATE(SUM('FactStudentActivity'[sum_click]), 'FactStudentActivity'[is_before_day_0] = TRUE())` | `FactStudentActivity` | Activity before course start |
| `Day 28 Clicks` | `CALCULATE(SUM('FactStudentActivity'[sum_click]), 'FactStudentActivity'[is_before_day_28] = TRUE())` | `FactStudentActivity` | Cutoff window engagement |
| `Avg Clicks per Enrollment` | `DIVIDE([Total Clicks], [Total Enrollments])` | `FactStudentActivity` / `FactEnrollment` | Engagement intensity |
| `Avg Day 28 Clicks` | `DIVIDE([Day 28 Clicks], [Total Enrollments])` | `FactStudentActivity` / `FactEnrollment` | Early engagement intensity |
| `Active Days` | `DISTINCTCOUNT('FactStudentActivity'[date_relative])` | `FactStudentActivity` | Uses `date_relative` (SQL DDL) |

---

### Page 4 — Academic Risk (`Early Warning & Predictive Intervention Console`)
*(Dependent on `BI-26` / `BI-28` / `BI-31` / `BI-32` — thresholds aligned with `04_Machine_Learning/src/inference.py` pending final ML model & SQL schema sign-off)*

| KPI / Measure | Planned DAX Logic | Source Table(s) | Notes |
| :--- | :--- | :--- | :--- |
| `At-Risk / Intervention Count` | `CALCULATE(COUNTROWS('ML_Predictions'), 'ML_Predictions'[requires_intervention] = TRUE())` | `ML_Predictions` | Aligned with `inference.py` (`prob >= 0.40`; pending final `BI-28/BI-31` sign-off) |
| `Intervention Rate %` | `DIVIDE([At-Risk / Intervention Count], [Total Enrollments])` | `ML_Predictions` / `FactEnrollment` | Share flagged for advisor outreach |
| `Critical Risk Count` | `CALCULATE(COUNTROWS('ML_Predictions'), 'ML_Predictions'[risk_tier] = "Critical Risk")` | `ML_Predictions` | `risk_probability >= 0.70` |
| `Moderate Risk Count` | `CALCULATE(COUNTROWS('ML_Predictions'), 'ML_Predictions'[risk_tier] = "Moderate Risk")` | `ML_Predictions` | `0.40 <= risk_probability < 0.70` |
| `Safe / Low Risk Count` | `CALCULATE(COUNTROWS('ML_Predictions'), 'ML_Predictions'[risk_tier] = "Safe / Low Risk")` | `ML_Predictions` | `risk_probability < 0.40` |
| `Avg Risk Probability` | `AVERAGE('ML_Predictions'[risk_probability])` | `ML_Predictions` | Current `inference.py` field (`risk_probability` / `risk_score` pending `BI-26`) |

---

## 3. Alignment Notes for Data Warehouse & Team Lead

1. **Enrollment-varying attributes (`docs/relationships.md`):** `num_of_prev_attempts`, `studied_credits`, and `age_band` vary across enrollments for the same student (`1,474`, `1,199`, and `73` cases) and are currently in `dbo.DimStudent` (`UX_DimStudent_Id`). Confirm with Monzer (`BI-09`) whether they will be moved to `dbo.FactEnrollment` before building demographic slicers.
2. **Warehouse naming alignment:** SQL DDL uses database `StudentAnalytics_DW`, dimension `dbo.DimVleResource`, and column `FactStudentActivity[date_relative]`. All Power BI model references and DAX measures will use these exact SQL names.
3. **Page 2 / Page 3 ordering (Confirmed):** Aligned across `03_PowerBI_Dashboard/README.md`, `BI-10`, and Trello: **Page 2 = Academic Performance & Assessment Milestones**, **Page 3 = VLE Digital Engagement & Drop-off Trends**.
