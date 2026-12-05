# Student Success Analytics: End-to-End Business Intelligence & Day-28 Early Warning Predictive System

**Final Comprehensive Project Report**

- **Dataset:** Open University Learning Analytics Dataset (OULAD) — 2013–2014 Presentations
- **Track Owners:**
  - **Mostafa Elsonny** (`@mostafaelsonny`) — Team Leader, Integration & Governance Manager
  - **Monzer Hassan** (`@monther90`) — SQL Server & Data Warehouse Architect (`01_DataWarehouse_SQL`)
  - **Febronia Adel** (`Febronia`) — SSIS & ETL Pipeline Engineer (`02_ETL_SSIS`)
  - **Rovan Rafaat** (`Rovan Rafaat`) — Power BI Developer & DAX Specialist (`03_PowerBI_Dashboard`)
  - **Aya Taha** (`@Ayataha26`) & ML Track — Day-28 Predictive Modeling & SHAP Explainability (`04_Machine_Learning`)
  - **Ebrahim Hany** (`@ebrahim-hany2006`) — Data Profiling, Business Analyst & Documentation (`05_Documentation_Report`)
- **Version / Status:** Final Release (`BI-53`) — Audited against `BI-47` (`Project_Report_RC1.md`), `BI-45` Power BI Live Reconciliation, `BI-46` ML Audit, and `BI-48` System Integration Sign-Off (`2026-12-05`).

---

## Table of Contents

- [Executive Summary](#executive-summary)
- [List of Figures](#list-of-figures)
- [List of Tables](#list-of-tables)
- [Chapter 1: Introduction & Business Problem](#chapter-1-introduction--business-problem)
- [Chapter 2: Dataset Profiling & Star Schema Architecture](#chapter-2-dataset-profiling--star-schema-architecture)
- [Chapter 3: ETL Engineering & Data Quality Controls](#chapter-3-etl-engineering--data-quality-controls)
- [Chapter 4: Descriptive Findings & Power BI Analytics](#chapter-4-descriptive-findings--power-bi-analytics)
- [Chapter 5: Day-28 Machine Learning & SHAP Explainability](#chapter-5-day-28-machine-learning--shap-explainability)
- [Chapter 6: End-to-End System Integration Audit & Recommendations](#chapter-6-end-to-end-system-integration-audit--recommendations)
- [References (APA 7th Edition)](#references-apa-7th-edition)

---

## List of Figures

- **Figure 1.** Enterprise Star Schema Architecture (`StudentAnalytics_DW`) — [star_schema.png](../docs/database/star_schema.png)
- **Figure 2.** Power BI Page 1: Executive Overview Dashboard — [Page_1_Executive_Overview.png](../03_PowerBI_Dashboard/Screenshots/Page_1_Executive_Overview.png)
- **Figure 3.** Power BI Page 2: Academic Performance Dashboard — [Page_2_Academic_Performance.png](../03_PowerBI_Dashboard/Screenshots/Page_2_Academic_Performance.png)
- **Figure 4.** Power BI Page 3: Student Engagement Dashboard — [Page_3_Student_Engagement.png](../03_PowerBI_Dashboard/Screenshots/Page_3_Student_Engagement.png)
- **Figure 5.** Power BI Page 4: Early Warning & ML Console — [Page_4_Early_Warning.png](../03_PowerBI_Dashboard/Screenshots/Page_4_Early_Warning.png)
- **Figure 6.** Candidate Model Comparison (ROC & PR Curves, Test Set) — [model_comparison_roc_pr.png](../04_Machine_Learning/reports/figures/model_comparison_roc_pr.png)
- **Figure 7.** Selected LightGBM Out-of-Fold Confusion Matrix (`GroupKFold`, Threshold `0.40`) — [final_model_confusion_matrix.png](../04_Machine_Learning/reports/figures/final_model_confusion_matrix.png)
- **Figure 8.** Global SHAP Feature Importance (`Day <= 28`) — [shap_feature_importance.png](../04_Machine_Learning/reports/figures/shap_feature_importance.png)
- **Figure 9.** Demographic Subgroup Fairness Audit — [audit_subgroup_fairness.png](../04_Machine_Learning/reports/figures/audit_subgroup_fairness.png)

## List of Tables

- **Table 1.** OULAD Source Table Profile and Data-Quality Rules
- **Table 2.** `StudentAnalytics_DW` Star Schema & ML Integration Tables
- **Table 3.** Outcome KPIs and Full-Population Values (`32,593` Enrollments)
- **Table 4.** Recorded Assessment Scores by Type (`CMA`, `TMA`, `Exam`)
- **Table 5.** Candidate-Model Evaluation (`BI-28` Selection vs. `BI-46` Audit)
- **Table 6.** Cross-System Integration Verification Matrix (`BI-48`)
- **Table 7.** Live SQL Analytical View Latency Benchmark (`.\SQLEXPRESS`)

---

## Executive Summary

Higher-education distance and online programs face persistent attrition challenges because warning signals—declining Virtual Learning Environment (VLE) clicks, missed assignments, and registration timing—are fragmented across separate operational tables. This project delivers a unified enterprise Business Intelligence (BI) and Day-28 Early Warning Predictive System built on the Open University Learning Analytics Dataset (OULAD) (Kuzilek et al., 2017).

At the analytical grain of a course **enrollment** `(id_student, code_module, code_presentation)`, the dataset captures **32,593 enrollments** across **28,785 unique students**, **173,912 assessment submissions**, and **10,655,280 daily VLE interaction records** (**39,605,099** total clicks) across seven modules (`AAA`–`GGG`) and 22 presentations. Across all enrollments, **47.20%** achieved Pass (`37.93%`) or Distinction (`9.28%`), whereas **52.80%** ended in Fail (`21.64%`) or Withdrawn (`31.16%`).

The engineered platform spans five integrated layers:
1. **High-Throughput SSIS ETL (`02_ETL_SSIS`):** 14 `.dtsx` packages orchestrated under Project Deployment Model (`StudentAnalytics_ETL.ispac`), preserving raw click volume while safely mapping `"?"` markers to `SQL NULL`.
2. **SQL Server Star Schema DW (`01_DataWarehouse_SQL`):** `StudentAnalytics_DW` cleanly isolates five conformed dimensions and three multi-grain fact tables plus `dbo.ML_Predictions`, verified with **0 orphan records** across all 10 foreign-key paths.
3. **Interactive 4-Page Power BI Dashboard (`03_PowerBI_Dashboard`):** Compact **25.88 MB** `.pbix` semantic model featuring **43 DAX measures** across Executive Overview, Academic Performance, Student Engagement, and Early Warning pages.
4. **Leakage-Free Day-28 ML + SHAP (`04_Machine_Learning`):** A student-grouped 5-fold (`GroupKFold`) **LightGBM** classifier (Ke et al., 2017) using strictly inclusive Week-4 features (`date <= 28`), achieving **ROC-AUC 0.8406**, **PR-AUC 0.8765**, and **Recall 0.7852–0.7853** at a `0.40` intervention threshold, paired with per-student **SHAP** reason codes (Lundberg & Lee, 2017) surfacing **17,955** priority advisor cases (`9,635` Critical, `8,320` Moderate).
5. **End-to-End Integration & Metric Audit (`BI-47`, `BI-48`):** Independent cross-verification of all reported metrics, scholarly citations, and live SQL/SSIS/Power BI execution invariants.

---

## Chapter 1: Introduction & Business Problem

### 1.1 Context & Motivation
Virtual Learning Environments capture rich behavioral telemetry—daily clicks across forums, quizzes, structured course content, and early tutor-marked assignments—yet institutional reporting often isolates registrar demographics from LMS activity logs. Early-warning analytics create operational value only when risk scoring is tied to transparent advisor workflows and interpreted with clear ethical guardrails (Bañeres et al., 2023).

### 1.2 Core Business Problem
With **17,208 of 32,593 enrollments (52.80%)** ending in Fail (`7,052`) or Withdrawn (`10,156`), waiting until final grading misses the intervention window. Notably, **49.81% (`5,017`)** of recorded unregistrations (`10,072` non-null unregistration dates) occur **after Day 28**, confirming that a Week-4 cutoff preserves substantial opportunity for proactive advisor outreach.

> **Core Analytical Question:** *Which active enrollments exhibit measurable disengagement or early academic risk by inclusive Day 28 (`date_relative <= 28`), what drivers explain that risk, and how do outcomes vary across modules, sessions, and assessment types?*

### 1.3 Analytical Scope & Boundaries
The predictive model functions strictly as an advisor **decision-support prioritization queue**, not an automated grading or disciplinary system. All descriptive KPIs distinguish enrollment rows (`32,593`) from unique people (`28,785`) so multi-enrollment students are never miscounted.

---

## Chapter 2: Dataset Profiling & Star Schema Architecture

### 2.1 OULAD Source Profile
OULAD spans seven modules (`AAA`–`GGG`) and 22 course presentations (`2013B`, `2013J`, `2014B`, `2014J`). Direct profiling established strict interpretation rules across all seven CSV sources (Table 1).

**Table 1.** *OULAD Source Table Profile and Data-Quality Rules*

| Source File | Rows | Cols | Main Grain / Key | Data-Quality Observations & Treatment Rules |
|---|---:|---:|---|---|
| `courses.csv` | 22 | 3 | `(code_module, code_presentation)` | Complete; derives `presentation_year` and session (`B`/`J`). |
| `assessments.csv` | 206 | 6 | `id_assessment` | `date`: 11 `NULL`s; decimal `weight` retained as `DECIMAL(5,2)`. |
| `vle.csv` | 6,364 | 6 | `id_site` | `week_from` / `week_to`: 5,243 `NULL`s each. |
| `studentInfo.csv` | 32,593 | 12 | `(code_module, code_presentation, id_student)` | `imd_band`: 1,111 `"?"` -> `NULL`; enrollment-varying fields stored in `FactEnrollment`. |
| `studentRegistration.csv` | 32,593 | 5 | `(code_module, code_presentation, id_student)` | `date_registration`: 45 `NULL`s; `date_unregistration`: 22,521 `NULL`s; negative pre-course offsets preserved. |
| `studentAssessment.csv` | 173,912 | 5 | `(id_assessment, id_student)` | `score`: 173 `"?"` -> `SQL NULL` (never coerced to `0`, preserving 329 true zeros). |
| `studentVle.csv` | 10,655,280 | 6 | Daily activity row | Span `-25..269` days; `787,170` identical raw rows preserved to retain true `39,605,099` click volume. |

### 2.2 Star Schema Design (`StudentAnalytics_DW`)
To prevent many-to-many row inflation when joining enrollments (`32K`), assessments (`174K`), and daily clicks (`10.65M`), `StudentAnalytics_DW` (`Latin1_General_100_CI_AS_SC_UTF8`) enforces a multi-fact Star Schema with 5 conformed dimensions, 3 fact tables, 1 ML output table, and 8 analytical SQL views (Figure 1, Table 2).

![Figure 1. Enterprise Star Schema Architecture (StudentAnalytics_DW)](../docs/database/star_schema.png)

*Figure 1.* Visual Entity-Relationship Diagram (ERD) of `StudentAnalytics_DW` separating conformed dimensions (`DimStudent`, `DimCourse`, `DimAssessment`, `DimVleResource`, `DimDate`) from multi-grain fact tables and `dbo.ML_Predictions`.

**Table 2.** *`StudentAnalytics_DW` Star Schema & ML Integration Tables*

| Warehouse Object | Role & Grain | Verified Live Rows | Key Integrity Controls |
|---|---|---:|---|
| `dbo.DimStudent` | Unique student (`id_student`) | `28,785` | `PK` `StudentKey`, unique index `UX_DimStudent_Id` |
| `dbo.DimCourse` | Module presentation | `22` | `PK` `CourseKey`, unique `(code_module, code_presentation)` |
| `dbo.DimAssessment` | Scheduled assessment | `206` | `PK` `AssessmentKey`, decimal `weight`, nullable `date_due` |
| `dbo.DimVleResource` | VLE site resource | `6,364` | `PK` `VleResourceKey`, `activity_type` |
| `dbo.DimDate` | Relative day (`-400..+650`) | `1,051` | `is_before_day_0`, `is_day_28_window` (`date_relative <= 28`) |
| `dbo.FactEnrollment` | 1 enrollment per course | `32,593` | `UQ_FactEnrollment_StudentCourse`, outcome flags, `0` orphans |
| `dbo.FactStudentAssessment` | Assessment record | `173,912` | `UQ_FactStudentAssessment_StudentAssessment`, `is_missing_score`, `0` orphans |
| `dbo.FactStudentActivity` | Daily VLE click log | `10,655,280` | Composite surrogate FKs, `is_before_day_28`, `0` orphans |
| `dbo.ML_Predictions` | Day-28 risk prediction | `32,593` | Composite `PK_ML_Predictions`, `CHECK` constraints, `1:1` parity |

---

## Chapter 3: ETL Engineering & Data Quality Controls

The ETL tier (`02_ETL_SSIS/`) uses **SQL Server Integration Services (SSIS)** under the Project Deployment Model (`StudentSuccess_ETL.sln` / `StudentAnalytics_ETL.ispac`), comprising **14 `.dtsx` packages** orchestrated by `Master_ETL_Orchestrator.dtsx`.

1. **Standardized Flat-File Extraction:** Seven connection managers (`CodePage = 65001` UTF-8) stream CSVs via project-parameterized paths (`Project.params`) and `50 MB` data-flow buffers (`DefaultBufferMaxRows = 100,000`, `DefaultBufferSize = 52,428,800`).
2. **Literal `"?"` Null Handling & Precision:** Derived Column transformations convert `"?"` to typed `SQL NULL` (`score`, `imd_band`, `date_registration`, `date_unregistration`) while keeping `assessments.weight` as `DECIMAL(5,2)`.
3. **High-Throughput Fast Load:** `Load_StudentVle.dtsx` streams `10,655,280` activity rows using `OLE DB Fast Load` (`TABLOCK`, `MaxInsertCommitSize = 50,000`) without deduplication, preserving `39,605,099` total clicks.
4. **Idempotency & Audit Logging (`dbo.ETL_Log`):** Every run truncates `stg.*`, loads dimensions via Type-1 `T-SQL MERGE`, logs start/completion/rejection metrics into `dbo.ETL_Log`, and leaves `dbo.ML_Predictions` cleanly isolated.

---

## Chapter 4: Descriptive Findings & Power BI Analytics

### 4.1 Population & Outcome KPIs
All headline Power BI measures were cross-verified against live `StudentAnalytics_DW` aggregations (`BI-45`, `BI-47`) (Table 3).

**Table 3.** *Outcome KPIs and Full-Population Values (`32,593` Enrollments)*

| KPI | Definition / Formula Basis | Exact Verified Value | Display |
|---|---|---:|---:|
| **Total Enrollments** | Distinct `(code_module, code_presentation, id_student)` | `32,593` | `32,593` |
| **Unique Students** | `DISTINCTCOUNT(DimStudent[id_student])` | `28,785` | `28,785` |
| **Pass Rate** | `(12,361 Pass + 3,024 Distinction) / 32,593` | `47.2034%` | `47.20%` |
| **Failure Rate** | `7,052 Fail / 32,593` | `21.6365%` | `21.64%` |
| **Withdrawal Rate** | `10,156 Withdrawn / 32,593` | `31.1601%` | `31.16%` |
| **Dropout & Failure Rate** | `(7,052 Fail + 10,156 Withdrawn) / 32,593` *(overlapping summary)* | `52.7966%` | `52.80%` |
| **Recorded Assessment Mean** | Mean of `173,739` numeric scores (`173` `NULL`s excluded) | `75.7996` | `75.80` |
| **Weighted Assessment Row Avg** | Mean of row-level `score * weight / 100` | `9.0976` | `9.1` |
| **Late Assessment-Row Share** | `49,318 / 173,912` *(denominator = all assessment fact rows)* | `28.3580%` | `28.36%` |
| **Total VLE Clicks / Day-28** | Full sum (`-25..269`) / Inclusive Day 28 (`<= 28`) | `39,605,099` / `10,093,730` | `39.61M` / `10.09M` |

> **Audit Definition Caveat (`BI-47`):** The `28.36%` figure divides `49,318` late rows by all `173,912` assessment records (`Assessment Records`), so this report interprets it strictly as **late assessment-row share** rather than an eligible-submission lateness rate.

### 4.2 Module, Session, Assessment & VLE Insights
- **Module Divergence:** Module `AAA` achieved the highest Pass+Distinction share (`70.99%`). `CCC` suffered the highest Withdrawal rate (`44.54%`, combined Fail+Withdrawn `62.16%`), whereas `GGG` recorded the highest raw Fail rate (`28.73%`) alongside the lowest Withdrawal rate (`11.52%`).
- **Presentation & Attempt Gaps:** Session `J` (`20,105` enrollments) reached `49.40%` Pass+Distinction versus `43.67%` in session `B` (`12,488`). First-time enrollments (`28,421`) passed at `49.28%` compared with `33.08%` for repeat attempts (`4,172`).
- **Assessment Type Profile:** Mean scores ranked `CMA` (`81.03`) > `TMA` (`72.56`, containing all `173` missing scores) > `Exam` (`65.57`, with `11.43%` scoring below `40`) (Table 4).
- **Early VLE Behavioral Signal:** Within inclusive Day 28, Distinction enrollments averaged `568.93` clicks (`19.87` active days), Pass `409.55` (`16.53` days), Fail `223.94` (`10.36` days), and Withdrawn `170.50` (`7.88` days). While `30.36%` (`3,083`) of Withdrawn enrollments had zero Day-28 clicks, `92.13%` of Fail enrollments were active in Week 1–4—proving clicks measure activity, not mastery.

**Table 4.** *Recorded Assessment Scores by Type (`CMA`, `TMA`, `Exam`)*

| Assessment Type | Total Rows | Missing (`NULL`) | Numeric Rows | Mean Recorded Score | Below 40 |
|---|---:|---:|---:|---:|---:|
| **CMA** | `70,527` | `0` | `70,527` | `81.03` | `1,733` (`2.46%`) |
| **TMA** | `98,426` | `173` | `98,253` | `72.56` | `5,278` (`5.37%`) |
| **Exam** | `4,959` | `0` | `4,959` | `65.57` | `567` (`11.43%`) |

### 4.3 Power BI Semantic Model, Main DAX Measures & 4-Page Visual Suite
The production workbook (`03_PowerBI_Dashboard/StudentSuccess_BI_Final.pbix`) was engineered via `.pbip` / TMDL + PBIR, trimmed to **25.88 MB** (`< 50 MB`) by removing high-cardinality `FactStudentActivity[ActivityKey]` (`67.87 MB` savings) and disabling auto date/time tables, and enriched with **43 verified DAX measures** (`01_core_measures.dax`). Cross-filtering bugs on `TREATAS` measures were resolved using `KEEPFILTERS(TREATAS(...))` and verified across all modules (`AAA`–`GGG`) against SQL Server (Figures 2–5). Key production measures include:

- **Outcome Measures:** `Total Enrollments`, `Unique Students`, `Pass Rate %`, `Failure Rate %`, `Withdrawal Rate %`, `Dropout & Failure Rate %`
- **Assessment Measures:** `Assessment Records`, `Average Recorded Assessment Score`, `Average Weighted Assessment Score`, `Missing Assessment Scores`, `Late Assessments`, `Late Submission Rate %`
- **Engagement Measures:** `Total Clicks`, `Day 28 Clicks`, `Early Clicks`, `Active VLE Students`, `Outcome Clicks`, `Outcome Avg Day 28 Clicks`
- **ML & Advisor Console Measures:** `Total Predictions`, `Intervention Caseload`, `Intervention Rate %`, `Average Risk Probability`, `Student Day 28 Clicks` (via `KEEPFILTERS(TREATAS(...))` / `TREATAS`)

![Figure 2. Power BI Page 1: Executive Overview Dashboard](../03_PowerBI_Dashboard/Screenshots/Page_1_Executive_Overview.png)

*Figure 2.* Power BI Page 1 summarizing enrollment outcomes (`32,593`), module performance, session `B` vs. `J`, and demographic distribution.

![Figure 3. Power BI Page 2: Academic Performance Dashboard](../03_PowerBI_Dashboard/Screenshots/Page_2_Academic_Performance.png)

*Figure 3.* Power BI Page 2 examining recorded scores (`75.80`), weighted row scores (`9.1`), late row share (`28.36%`), and assessment-type comparisons.

![Figure 4. Power BI Page 3: Student Engagement Dashboard](../03_PowerBI_Dashboard/Screenshots/Page_3_Student_Engagement.png)

*Figure 4.* Power BI Page 3 tracking total (`39.61M`) vs. Day-28 (`10.09M`) VLE clicks, weekly trend trajectories, and active learners (`26,074`).

![Figure 5. Power BI Page 4: Early Warning & ML Console](../03_PowerBI_Dashboard/Screenshots/Page_4_Early_Warning.png)

*Figure 5.* Power BI Page 4 prioritizing `17,955` flagged enrollments (`55.09%`) across Critical (`9,635`), Moderate (`8,320`), and Safe (`14,638`) tiers alongside SHAP top risk reasons and per-student Day-28 clicks.

---

## Chapter 5: Day-28 Machine Learning & SHAP Explainability

### 5.1 Zero-Leakage Feature Matrix & Validation Protocol
`04_Machine_Learning/src/prepare_day28_dataset.py` enforces strict temporal isolation at inclusive Day 28 (`date <= 28`), constructing **33 leak-free features** across `32,593` enrollments while stripping post-cutoff columns (`date_unregistration`, `final_result`, `raw_final_result`, `target_at_risk`). All scaling, median imputation, and one-hot encoding live inside `sklearn.pipeline.Pipeline`, evaluated via **5-fold `GroupKFold` grouped on `id_student`** (`train_students ∩ test_students = ∅` verified on every fold).

### 5.2 Model Comparison, Threshold Tuning & Evaluation Provenance
Four gradient-boosted and ensemble architectures were benchmarked at threshold `0.40` (chosen over `0.50` to elevate at-risk recall) (Figure 6, Table 5). **LightGBM** was selected for balanced ROC-AUC (`0.8406`), PR-AUC (`0.8765`), calibration (Brier `0.1607`), and SQL inference efficiency.

**Table 5.** *Candidate-Model Evaluation (`BI-28` Selection vs. `BI-46` Audit)*

| Model / Evaluation Run | ROC-AUC | PR-AUC | Recall @0.40 | Precision @0.40 | F1 @0.40 | Confusion (`TN / FP / FN / TP`) |
|---|---:|---:|---:|---:|---:|---|
| **Gradient Boosting (`BI-28` OOF)** | `0.8397` | `0.8753` | `0.8081` | `0.7322` | `0.7683` | `10,309 / 5,076 / 3,303 / 13,905` *(OOF)* |
| **XGBoost (`BI-28` OOF)** | `0.8413` | `0.8770` | `0.7842` | `0.7530` | `0.7683` | — |
| **Random Forest (`BI-28` OOF)** | `0.8309` | `0.8674` | `0.8033` | `0.7259` | `0.7626` | — |
| **LightGBM (`BI-28` Selection)** | **`0.8406`** | **`0.8765`** | `0.7852` | `0.7526` | `0.7685` | `10,944 / 4,441 / 3,697 / 13,511` |
| **LightGBM (`BI-46` Audit & Live SQL)** | **`0.8406`** | **`0.8765`** | **`0.7853`** | **`0.7526`** | **`0.7686`** | `10,943 / 4,442 / 3,695 / 13,513` |

*(Provenance note verified in `BI-47`: `BI-28` values reflect `final_model_metrics.json`; `BI-46` values reflect `ml_model_audit_metrics.json` exported to SQL `dbo.ML_Predictions`.)*

![Figure 6. Candidate Model Comparison (ROC & PR Curves, Test Set)](../04_Machine_Learning/reports/figures/model_comparison_roc_pr.png)

*Figure 6.* ROC and Precision-Recall curves across Logistic Regression, Random Forest, Gradient Boosting, XGBoost, and LightGBM.

![Figure 7. Selected LightGBM Out-of-Fold Confusion Matrix](../04_Machine_Learning/reports/figures/final_model_confusion_matrix.png)

*Figure 7.* Out-of-fold confusion matrix for LightGBM at threshold `0.40` (`n = 32,593` enrollments).

### 5.3 SHAP Explainability, Error Analysis & Subgroup Fairness
Using `shap.TreeExplainer` (Lundberg & Lee, 2017), `inference.py` attaches human-readable Top-3 drivers (`top_reasons`) per enrollment—globally led by `days_since_last_click`, `early_submission_rate`, `early_assessments_available`, and `avg_early_score` (Figure 8). Subgroup auditing confirmed robust fairness across gender, age band, and disability status (**all subgroups `ROC-AUC >= 0.8299` and `Recall >= 0.7343`**, Figure 9). Error inspection showed false negatives (`FN = 3,695`) averaged `308.0` median Day-28 clicks (vs. `54.0` for true positives), confirming they largely represent **late-semester disengagement** after Week 4.

![Figure 8. Global SHAP Feature Importance (Day <= 28)](../04_Machine_Learning/reports/figures/shap_feature_importance.png)

*Figure 8.* Global SHAP mean absolute impact ranking of Day-28 early-warning predictors.

![Figure 9. Demographic Subgroup Fairness Audit](../04_Machine_Learning/reports/figures/audit_subgroup_fairness.png)

*Figure 9.* Stratified ROC-AUC and Recall @ `0.40` across gender, age band, and disability subgroups (`>= 0.8299` ROC-AUC).

---

## Chapter 6: End-to-End System Integration Audit & Recommendations

### 6.1 Enterprise Integration Verification (`BI-48`)
On `2026-12-05` (`develop @ 3e75022`), full end-to-end integration verification (`System_Integration_Signoff.pdf`) confirmed exact schema, volume, and KPI alignment across SSIS (`DTExec /Validate = DTSER_SUCCESS`), live SQL Server `StudentAnalytics_DW`, ML exports, Power BI, and GitHub CI (Tables 6 & 7).

**Table 6.** *Cross-System Integration Verification Matrix (`BI-48`)*

| System Layer | Check Executed | Verified Result | Status |
|---|---|---|---|
| **SSIS ETL** | `DTExec.exe /Project StudentAnalytics_ETL.ispac /Validate` | `DTSER_SUCCESS (0)` in `0.484s`; `LogID 49–56` `RowsRejected = 0` | **PASS** |
| **SQL DW Integrity** | `test_referential_integrity.sql` (10 FK paths) | `OrphanCount = 0` across all 10 Fact -> Dim paths | **PASS** |
| **ML SQL Alignment** | `test_ml_predictions.sql` & `vw_ML_Prediction_Evaluation` | `32,593` 1:1 parity, `0` duplicates, `3/3` negative CHECK tests passed | **PASS** |
| **Power BI Model** | `StudentSuccess_BI_Final.pbix` + ADOMD live check | `25.88 MB < 50 MB`, 43 measures, module `AAA`–`GGG` reconciled | **PASS** |
| **GitHub CI/CD** | Branch rules (`develop`, `main`) & CI run `47570827759` | 1-approval Code Owner enforced; `4/4` CI workflows `SUCCESS` | **PASS** |

**Table 7.** *Live SQL Analytical View Latency Benchmark (`.\SQLEXPRESS`)*

| Analytical View | Rows Verified | Live Latency | Primary Consumer |
|---|---:|---:|---|
| `dbo.vw_ML_Features_Day28` | `32,593` | `5 ms` | ML Feature Pipeline |
| `dbo.vw_PowerBI_EnrollmentSummary` | `32,593` | `14 ms` | Power BI Page 1 |
| `dbo.vw_PowerBI_AssessmentPerformance` | `173,912` | `16 ms` | Power BI Page 2 |
| `dbo.vw_PowerBI_EarlyWarning_Risk` | `32,593` | `64 ms` | Power BI Page 4 |
| `dbo.vw_ML_Prediction_Evaluation` | `7` | `70 ms` | Audit Evaluation |
| `dbo.vw_PowerBI_VLE_Engagement_Summary` | `532,612` | `5,728 ms` | Power BI Page 3 |

*(Deployment recommendation: Execute `01_DataWarehouse_SQL/Indexes/01_columnstore_indexes.sql` (`CCIX_FactStudentActivity`) in post-load production setups to further accelerate vector aggregation on `vw_PowerBI_VLE_Engagement_Summary`.)*

### 6.2 Actionable Academic & Operational Recommendations
1. **Two-Tier Advisor Triage at Day 28:** Prioritize immediate 1-on-1 academic advising for **Critical Risk (`>= 0.70`, `9,635` enrollments)** and automated study-skills nudges for **Moderate Risk (`0.40–0.6999`, `8,320` enrollments)**, guided directly by SHAP `top_reasons` on Power BI Page 4.
2. **Focus Early Module Support on High-Attrition Courses:** Deploy Week-2/Week-3 onboarding check-ins specifically in high-withdrawal (`CCC`, `44.54%`) and high-fail (`GGG`, `28.73%`) modules and February (`B`) intakes (`43.67%` Pass+Distinction).
3. **Introduce a Mid-Semester Refresh Gate (Day 56–60):** Because `FN = 3,695` enrollments exhibited healthy Month-1 engagement before later drop-off, pair the Day-28 checkpoint with a mid-term risk refresh.
4. **Preserve Null-Safe KPI & Grain Governance:** Keep enrollment-grain denominators explicit (`32,593`), keep `173` unrecorded scores as `NULL`, and qualify `28.36%` as **late assessment-row share** unless an eligible-submission denominator is standardized.
5. **Re-Calibrate Before Transfer to New Cohorts:** Re-run threshold tuning (`0.40`) and subgroup calibration audits (`Brier <= 0.1607`) whenever new academic years or curricula are ingested.

---

## References (APA 7th Edition)

Bañeres, D., Rodríguez-González, M. E., Guerrero-Roldán, A.-E., & Cortadas, P. (2023). An early warning system to identify and intervene online dropout learners. *International Journal of Educational Technology in Higher Education, 20*, Article 3. https://doi.org/10.1186/s41239-022-00371-5

Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems 30* (pp. 3146–3154). Curran Associates. https://proceedings.neurips.cc/paper_files/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html

Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. *Scientific Data, 4*, Article 170171. https://doi.org/10.1038/sdata.2017.171

Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model predictions. In *Advances in Neural Information Processing Systems 30* (pp. 4765–4774). Curran Associates. https://proceedings.neurips.cc/paper_files/paper/2017/hash/8a20a8621978632d76c43dfd28b67767-Abstract.html
