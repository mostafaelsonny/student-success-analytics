# Student Success Analytics — Technical Report Draft (v0.5)

- **Owner:** Ebrahim — Data Analyst & Documentation Specialist
- **Milestone:** `BI-29` (Chapters 1–4 Consolidation: Overview, Data Profiling, ETL & Data Warehouse Architecture, Descriptive Analytics & KPI Catalog)
- **Assigned Domain:** Education
- **Dataset:** Open University Learning Analytics Dataset (OULAD)
- **Status:** Draft v0.5 — Covers finalized `02_ETL_SSIS` (`BI-13`, `BI-19`, `BI-25`, `BI-37`) and `01_DataWarehouse_SQL` (`BI-03`, `BI-09`, `BI-14`, `BI-20`, `BI-26`), plus verified source-data analytics. Final Power BI dashboard screenshots (`BI-21`, `BI-27`) and ML evaluation chapters (`BI-35`, `BI-41`, `BI-53`) will be integrated in subsequent milestones.

---

## Chapter 1. Project Overview, Business Problem & Questions

### 1.1 Project overview
This project implements an end-to-end Business Intelligence (BI) and predictive analytics workflow on the Open University Learning Analytics Dataset (OULAD). The architecture connects seven raw CSV source tables through **SQL Server Integration Services (SSIS)** into a **SQL Server 2022 Star Schema (`StudentAnalytics_DW`)**, feeding **Power BI** analytical dashboards and a **Day-28 early-warning Machine Learning pipeline** whose predictions are written back to SQL Server (`dbo.ML_Predictions`) for advisor decision support.

### 1.2 Business problem
Higher-education courses frequently suffer from high attrition and late failure detection. Across the **32,593** OULAD enrollments, **52.80%** (`17,208` enrollments) end unsuccessfully in **`Fail`** (`21.64%`) or **`Withdrawn`** (`31.16%`). Waiting until final exams leaves academic advisors no actionable window to intervene.

- **Core Business Question:** *Which current course enrollments show signs of academic risk early enough (by Day 28 of the presentation) for an academic advisor to intervene effectively?*
- **Supported Decision:** Prioritizing proactive advisor outreach and targeted learning support using transparent risk signals rather than post-hoc failure reporting.

### 1.3 Key business questions
1. **Overall performance:** What are the pass, distinction, failure, and withdrawal rates across enrollments and unique students?
2. **Course & cohort disparities:** Which modules (`AAA`–`GGG`), presentation sessions (`B` February vs. `J` October), and student cohorts (e.g., repeat attempts) experience the highest failure or withdrawal rates?
3. **VLE engagement:** How strongly does early and cumulative Virtual Learning Environment interaction (`sum_click` and `activity_type`) relate to final outcomes, and where do clicks fall short as a standalone indicator?
4. **Assessment patterns:** How do `TMA`, `CMA`, and `Exam` scores, missing scores, and submission timing vary across assessment types?
5. **Early warning (Day 28):** Can demographic, registration, and Day-28 behavioral features identify at-risk enrollments (`Fail` or `Withdrawn`) without future-data leakage?

---

## Chapter 2. Dataset Description, Profiling & Quality Rules

### 2.1 Dataset inventory (`data/raw/`)
OULAD covers 7 modules across 22 module presentations (`2013B`, `2013J`, `2014B`, `2014J`), comprising 43 source columns across 7 CSV tables (`OULAD.names`). All 7 complete files were profiled locally:

| Source File | Rows | Columns | Primary / Natural Grain | Missing Values (`?` Marker) | Duplicate Findings |
|---|---:|---:|---|---|---|
| `courses.csv` | 22 | 3 | `(code_module, code_presentation)` | None (`0`) | 0 exact / 0 key |
| `assessments.csv` | 206 | 6 | `id_assessment` | `date`: 11 | 0 exact / 0 key |
| `vle.csv` | 6,364 | 6 | `id_site` | `week_from`: 5,243; `week_to`: 5,243 | 0 exact / 0 key |
| `studentInfo.csv` | 32,593 | 12 | `(code_module, code_presentation, id_student)` | `imd_band`: 1,111 | 0 exact / 0 key |
| `studentRegistration.csv` | 32,593 | 5 | `(code_module, code_presentation, id_student)` | `date_registration`: 45; `date_unregistration`: 22,521 | 0 exact / 0 key |
| `studentAssessment.csv` | 173,912 | 5 | `(id_assessment, id_student)` | `score`: 173 *(never 0)* | 0 exact / 0 key |
| `studentVle.csv` | 10,655,280 | 6 | Student–presentation–site–day log | None (`0`) | 787,170 repeated rows; 2,195,960 repeated 5-col keys |

### 2.2 Critical data quality & grain rules
1. **Enrollment grain:** `32,593` enrollments belong to **28,785 unique `id_student` values**. Counting `id_student` without `(code_module, code_presentation)` undercounts enrollments; conversely, joining child tables without aggregation inflates enrollment counts.
2. **Enrollment-varying attributes:** Across repeated enrollments of the same student, `num_of_prev_attempts` varies in **1,474** cases, `studied_credits` in **1,199** cases, and `age_band` in **73** cases.
3. **`?` to `SQL NULL` conversion:** Missing markers must never be coerced to `0`. Specifically, `studentAssessment.score` has **173** `?` values alongside **329** genuine `0` scores; converting `?` to `0` would distort averages.
4. **Withdrawal classification:** `studentRegistration` has `10,072` non-missing `date_unregistration` values versus `10,156` `Withdrawn` rows in `studentInfo` (**93** `Withdrawn` enrollments lack `date_unregistration`, and **9** enrollments with `date_unregistration` did not finish as `Withdrawn`). Always classify withdrawal from `final_result = 'Withdrawn'`.
5. **Decimal weights:** `assessments.weight` contains **14** non-integer decimal values and must use `DECIMAL(5,2)`.
6. **VLE click preservation:** `studentVle.csv` sums to **39,605,099** clicks (`date` `-25` to `269`, `sum_click` `1` to `6,977`). Repeated rows/keys can carry distinct click counts and must **not** be deduplicated.

Full profiling details are maintained in [OULAD Data Profiling Report](data_profiling_report.md) and [OULAD Data Dictionary](data_dictionary.md).

---

## Chapter 3. ETL Engineering & Data Warehouse Architecture

### 3.1 SSIS ETL pipeline & deployment (`02_ETL_SSIS/`)
The ETL layer targets **SQL Server 2022** under the **Project Deployment Model** (`StudentSuccess_ETL.sln` / `StudentSuccess_ETL.dtproj`), packaged into [`StudentAnalytics_ETL.ispac`](../02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac) (`BI-37`).

- **Standardized Connection Managers (8):** `OLEDB_StudentAnalytics_DW.conmgr` plus 7 Flat File Connection Managers (`FF_Courses`, `FF_Assessments`, `FF_Vle`, `FF_StudentInfo`, `FF_StudentRegistration`, `FF_StudentAssessment`, `FF_StudentVle`) configured for UTF-8 (`CodePage = 65001`), comma delimiter `,`, double-quote qualifier `"`, and `HeaderRow = True`.
- **Parameterized Tuning (`Project.params`):** `RawDataDirectory`, `SampleVleFilePath` (10k sample for dev, full 10.65M `studentVle.csv` for prod), `DW_ConnectionString`, `DefaultBufferMaxRows = 100000`, and `DefaultBufferSize = 52428800` (50 MB).
- **14 `.dtsx` Packages & Orchestration (`BI-13`, `BI-19`, `BI-08`, `BI-25`):**
  - `Master_ETL_Orchestrator.dtsx` coordinates: `SEQ_00_Log_Pipeline_Start` ➔ `SEQ_01_Truncate_Staging` (`03_truncate_staging_template.sql`) ➔ `SEQ_02_Core_Staging_Loads` (5 packages) ➔ `SEQ_03_Heavy_Staging_Loads` (`Load_StudentRegistration.dtsx`, `Load_StudentVle.dtsx` with `Fast Load TABLOCK`, `MaxInsertCommitSize = 50,000`, no deduplication) ➔ `SEQ_04_Load_Dimensions_SCD` (`00_Master_Load_Dimensions.dtsx` running `01`–`04_Load_Dim*.dtsx`) ➔ `SEQ_05_Log_Pipeline_Completion`.
- **Idempotency & Audit Logging:** Every staging load starts with `TRUNCATE TABLE`; dimension loads use `T-SQL MERGE` (`Type 1 SCD`). Pipeline events and `OnError` handlers log to `dbo.ETL_Log` via `dbo.sp_LogETLEvent` (`01_create_etl_log_table.sql`). Python parity loaders (`load_staging_py.py`, `load_dimensions_py.py`) provide reproducible execution and reconciliation when SSIS runtime service (`0xC000F427`) is unavailable outside SSDT.

### 3.2 Star Schema rationale & physical model (`StudentAnalytics_DW`)
Database `StudentAnalytics_DW` (`Latin1_General_100_CI_AS_SC_UTF8`) uses a **Star Schema** documented in [`STAR_SCHEMA_DESIGN.md`](../01_DataWarehouse_SQL/STAR_SCHEMA_DESIGN.md) and [`star_schema.png`](database/star_schema.png):

- **Why Star Schema:** Isolates three distinct OULAD grains (`FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`) so 1:N child rows never multiply enrollment metrics; enforces single-direction `Dimension (1) ➔ Fact (*)` filtering in Power BI; and enables Clustered Columnstore compression (`CCIX_FactStudentActivity`) on the 10.65M-row activity fact.
- **Architectural Resolution (`BI-09` & `BI-20`):** Enrollment-varying attributes (`age_band`, `num_of_prev_attempts`, `studied_credits`, plus `registration_duration_days`) were placed directly on `dbo.FactEnrollment` at the `(StudentKey, CourseKey)` grain, while `dbo.DimStudent` remains at the `28,785` unique-student grain (retaining `age_band`, `num_of_prev_attempts`, and `studied_credits` only for backward compatibility with `04_Load_DimStudent.dtsx`; authoritative analysis uses the values on `dbo.FactEnrollment`).

### 3.3 Warehouse tables, grains & analytical views

#### Dimension tables (`02_create_dimensions.sql` — 5 Dimensions)
| Table | PK | Business Key (`UNIQUE`) | Expected Rows | Grain & Role |
|---|---|---|---:|---|
| `dbo.DimStudent` | `StudentKey` | `id_student` (`UX_DimStudent_Id`) | 28,785 | Unique student person (`gender`, `region`, `highest_education`, `imd_band`, `age_band`, `num_of_prev_attempts`, `studied_credits`, `disability`; *the three enrollment-varying columns are retained for backward compatibility with `04_Load_DimStudent.dtsx`, while authoritative analysis uses `dbo.FactEnrollment`*) |
| `dbo.DimCourse` | `CourseKey` | `(code_module, code_presentation)` | 22 | Module presentation (`module_presentation_length`, derived `presentation_year`, `presentation_session`) |
| `dbo.DimAssessment` | `AssessmentKey` | `id_assessment` | 206 | Scheduled assessment (`assessment_type`, `date_due`, `weight DECIMAL(5,2)`) |
| `dbo.DimVleResource` | `VleResourceKey` | `id_site` | 6,364 | VLE resource (`activity_type`, `week_from`, `week_to`) |
| `dbo.DimDate` | `DateKey` | `date_relative` (`-400..+650`) | 1,051 | Relative academic calendar (`week_number`, `academic_phase`, `is_before_day_0`, `is_day_28_window`) |

#### Fact & ML tables (`03_create_facts.sql`, `04_create_ml_predictions.sql`, `05_LoadDimensionsAndFacts.sql`)
| Table | PK | Enforced Grain | Expected Rows | Key Measures & Flags |
|---|---|---|---:|---|
| `dbo.FactEnrollment` | `EnrollmentKey` | `(StudentKey, CourseKey)` (`UQ_FactEnrollment_StudentCourse`) | 32,593 | `age_band`, `num_of_prev_attempts`, `studied_credits`, `date_registration`, `date_unregistration`, `registration_duration_days`, `final_result`, `is_passed`, `is_distinction`, `is_failed`, `is_withdrawn` |
| `dbo.FactStudentAssessment` | `StudentAssessmentKey` | `(StudentKey, AssessmentKey)` (`UQ_FactStudentAssessment_StudentAssessment`) | 173,912 | `date_submitted` (FK `DimDate`), `is_banked`, `score` (`NULL` preserved), `is_missing_score`, `weighted_score`, `is_submitted_late`, `days_late` |
| `dbo.FactStudentActivity` | `ActivityKey` | Raw interaction log *(no dedup)* | 10,655,280 | `date_relative` (FK `DimDate`), `sum_click`, `is_before_day_0`, `is_before_day_28`; indexed post-load with `CCIX_FactStudentActivity` |
| `dbo.ML_Predictions` | `PK_ML_Predictions` on `(id_student, code_module, code_presentation)` | `(id_student, code_module, code_presentation)` | 32,593 | `cutoff_day`, `predicted_class` (`At-Risk` / `Successful`), `risk_probability`, `risk_tier` (`Critical Risk` / `Moderate Risk` / `Safe / Low Risk`), `requires_intervention` (`BIT`), `top_reasons`, `model_version`, `created_at` |

#### Analytical SQL views (`01_create_analytical_views.sql` — `BI-26`)
1. `dbo.vw_PowerBI_EnrollmentSummary` (Page 1, 32,593 rows)
2. `dbo.vw_PowerBI_AssessmentPerformance` (Page 2, 173,912 rows)
3. `dbo.vw_PowerBI_VLE_Engagement_Summary` (Page 3, aggregated by `(CourseKey, VleResourceKey, date_relative)`)
4. `dbo.vw_ML_Features_Day28` (ML Day-28 zero-leakage feature view, 32,593 rows)
5. `dbo.vw_PowerBI_EarlyWarning_Risk` (Page 4, joins `ML_Predictions` with Day-28 clicks and demographics)

> **Integrity Verification (`BI-14`):** [`test_referential_integrity.sql`](../01_DataWarehouse_SQL/Scripts/test_referential_integrity.sql) and [`test_joins.sql`](../01_DataWarehouse_SQL/Scripts/test_joins.sql) enforce zero orphan keys, grain uniqueness, and Day-28 cutoff compliance.

---

## Chapter 4. Descriptive Analytics, KPI Catalog & Preliminary Business Insights

### 4.1 Core KPI catalog (aligned with `docs/KPI_Definitions.md` & `01_core_measures.dax`)

| KPI Measure | Formula / Definition | Verified OULAD Baseline |
|---|---|---:|
| **Total Enrollments** | `COUNTROWS(FactEnrollment)` at `(code_module, code_presentation, id_student)` | **32,593** |
| **Unique Students** | `DISTINCTCOUNT(id_student)` | **28,785** |
| **Pass Rate %** | `(Pass + Distinction) / Total Enrollments` (`12,361 + 3,024`) | **47.20%** |
| **Failure Rate %** | `Fail / Total Enrollments` (`7,052 / 32,593`) | **21.64%** |
| **Withdrawal Rate %** | `Withdrawn / Total Enrollments` (`10,156 / 32,593`) | **31.16%** |
| **Dropout & Failure Rate %** | `(Fail + Withdrawn) / Total Enrollments` (`17,208 / 32,593`) | **52.80%** |
| **Average Recorded Score** | Mean of numeric `score` values (`173,739` rows; excludes `173` `NULL`s) | **75.80** |
| **Total VLE Clicks** | `SUM(sum_click)` across all raw interaction logs | **39,605,099** |

### 4.2 Module & cohort performance findings (`studentInfo.csv`)

| Module | Enrollments | Pass + Distinction | Fail | Withdrawn | Key Analytical Observation |
|---|---:|---:|---:|---:|---|
| `AAA` | 748 | **70.99%** | 12.17% | 16.84% | Highest completion & success rate |
| `BBB` | 7,909 | 47.46% | 22.34% | 30.19% | Largest cohort; near overall average |
| `CCC` | 4,434 | **37.84%** | 17.61% | **44.54%** | Highest withdrawal & highest combined risk (62.16%) |
| `DDD` | 6,272 | 41.61% | 22.51% | 35.87% | Second-highest withdrawal rate |
| `EEE` | 2,934 | 56.24% | 19.15% | 24.61% | Above-average pass rate |
| `FFF` | 7,762 | 47.00% | 22.04% | 30.96% | Second-largest cohort; near overall average |
| `GGG` | 2,534 | 59.75% | **28.73%** | **11.52%** | Lowest withdrawal, but highest raw failure rate |

- **Presentation Session Effect (`B` vs. `J`):** October presentations (`J`, `20,105` enrollments) achieve **49.40%** Pass+Distinction (`19.79%` Fail, `30.81%` Withdrawn), outperforming February presentations (`B`, `12,488` enrollments) at **43.67%** Pass+Distinction (`24.62%` Fail, `31.72%` Withdrawn) — a **5.73 percentage-point** gap.
- **Prior Attempts Effect:** First-time module enrollments (`0` prior attempts, `28,421` rows) succeed at **49.28%**, whereas repeat enrollments (`1+` prior attempts, `4,172` rows) drop to **33.08%** Pass+Distinction (`31.66%` Fail, `35.26%` Withdrawn; **66.92%** unsuccessful).

### 4.3 Early VLE engagement & refuting the "clicks = mastery" fallacy

Evaluating Day-28 engagement from [`day28_feature_matrix.csv`](../04_Machine_Learning/data/processed/day28_feature_matrix.csv) (`32,593` enrollments) shows strong behavioral separation early in the term:

| Final Result | Enrollments | Avg. Clicks (Day ≤ 28) | Avg. Active Days (Day ≤ 28) | Zero-Click Enrollments (Day ≤ 28) |
|---|---:|---:|---:|---:|
| `Distinction` | 3,024 | **568.93** | **19.87** | 21 (0.69%) |
| `Pass` | 12,361 | **409.55** | **16.53** | 142 (1.15%) |
| `Fail` | 7,052 | 223.94 | 10.36 | 555 (7.87%) |
| `Withdrawn` | 10,156 | **170.50** | **7.88** | **3,083 (30.36%)** |

- **Early Withdrawal Signal:** Nearly one-third (**30.36%**) of all withdrawn enrollments recorded **zero VLE clicks** during the first 28 days, confirming that early digital inactivity is a high-value early-warning signal.
- **Why Clicks Alone Do Not Prove Understanding:** Although average clicks rise monotonically from `Withdrawn` (`170.50`) to `Distinction` (`568.93`), **high click volume does not guarantee comprehension**. Failing students still averaged `223.94` clicks across `10.36` active days by Day 28 (`92.13%` of failing students were active on the VLE). Repeatedly opening pages or clicking resources without mastering assessment material does not translate into passing marks; therefore, VLE clicks must be paired with assessment performance (`score`, `days_late`) rather than treated as proof of learning.

### 4.4 Assessment performance patterns (`studentAssessment.csv`)

| Assessment Type | Records | Missing (`?`) | Numeric Records | Avg. Score | Below 40 (Fail Threshold) |
|---|---:|---:|---:|---:|---:|
| `CMA` (Computer-Marked) | 70,527 | 0 | 70,527 | **81.03** | 1,733 (2.46%) |
| `TMA` (Tutor-Marked) | 98,426 | 173 | 98,253 | **72.56** | 5,278 (5.37%) |
| `Exam` | 4,959 | 0 | 4,959 | **65.57** | **567 (11.43%)** |

Exams exhibit the lowest average score (`65.57`) and the highest below-40 rate (`11.43%`), highlighting that high-stakes summative exams represent the steepest academic hurdle even for students who persisted through coursework.

### 4.5 Supporting visuals & pending Power BI screenshots
- **Database Schema Diagram:** [`docs/database/star_schema.png`](database/star_schema.png) / [`star_schema.pdf`](database/star_schema.pdf).
- **Dashboard Layout Mockups:** [`docs/dashboard_mockups.pdf`](dashboard_mockups.pdf) and [`03_PowerBI_Dashboard/Dashboard_v0.1.pbix`](../03_PowerBI_Dashboard/Dashboard_v0.1.pbix).
- **Pending Integration (`BI-21` / `BI-27`):** Final high-resolution Power BI screenshots (`03_PowerBI_Dashboard/Screenshots/`) and live Power BI-to-SQL reconciliation checks (`BI-23`) will be inserted once the Power BI pages are finalized and merged onto `develop`.
