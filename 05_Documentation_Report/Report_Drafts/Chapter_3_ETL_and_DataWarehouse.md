# Chapter 3. ETL Process and Data Warehouse Architecture

## 3.1 ETL architecture and SSIS pipeline

The extract, transform, and load (ETL) layer is implemented in `02_ETL_SSIS/` using **SQL Server Integration Services (SSIS)** targeting **SQL Server 2022** under the **Project Deployment Model** (`StudentSuccess_ETL.sln` / `StudentSuccess_ETL.dtproj`). It follows a two-stage pattern:

```text
OULAD CSVs (data/raw/)
  ──▶ [FF_*.conmgr + Derived Column (? → SQL NULL)]
  ──▶ Staging Layer (stg.* — 7 raw tables, no PK/FK)
  ──▶ [SCD Type 1 MERGE / Fact Lookups]
  ──▶ Analytical Star Schema (dbo.Dim* and dbo.Fact* in StudentAnalytics_DW)
```

### Flat-file configuration and missing-value rules

All seven Flat File Connection Managers (`FF_Courses`, `FF_Assessments`, `FF_Vle`, `FF_StudentInfo`, `FF_StudentRegistration`, `FF_StudentAssessment`, `FF_StudentVle`) share standardized settings: UTF-8 encoding (`CodePage = 65001`), comma delimiter (`,`), double-quote text qualifier (`"`), and header-row skipping (`HeaderRow = True`). Five project parameters in `Project.params` externalize local directory paths, the OLE DB connection string (`OLEDB_StudentAnalytics_DW.conmgr`), and data-flow memory buffers (`DefaultBufferMaxRows = 100000`, `DefaultBufferSize = 52428800`).

Before numeric casting, SSIS `Derived Column` transformations trim text and convert literal `"?"` or blank markers to typed `SQL NULL` values:
- `assessments.date` (11 missing) ➔ `NULL(DT_I4)`; `assessments.weight` stays `DECIMAL(5,2)` to preserve 14 decimal values.
- `vle.week_from` and `vle.week_to` (5,243 missing each) ➔ `NULL(DT_I4)`.
- `studentInfo.imd_band` (1,111 missing) ➔ `NULL(DT_WSTR, 50)`.
- `studentRegistration.date_registration` (45 missing) and `date_unregistration` (22,521 missing) ➔ `NULL(DT_I4)` while retaining negative pre-start day offsets.
- `studentAssessment.score` (173 missing) ➔ `NULL(DT_NUMERIC, 5, 2)`. Missing scores are **never** converted to `0` so assessment averages remain undistorted against the 329 genuine zero scores.

### Package structure, performance tuning, and idempotency

`StudentSuccess_ETL.dtproj` contains **14 `.dtsx` packages**:
- **Setup & Core Staging (`BI-13`):** `00_Connection_Test.dtsx` plus `Load_Courses.dtsx`, `Load_Assessments.dtsx`, `Load_Vle.dtsx`, `Load_StudentInfo.dtsx`, and `Load_StudentAssessment.dtsx`.
- **Heavy Staging (`BI-19`):** `Load_StudentRegistration.dtsx` and `Load_StudentVle.dtsx`, tuned with `OLE DB Fast Load` (`TABLOCK`, `CHECK_CONSTRAINTS`), `MaxInsertCommitSize = 50,000`, and a 50 MB buffer. `Load_StudentVle.dtsx` performs **no deduplication**, preserving all 10,655,280 rows and 39,605,099 clicks.
- **Dimension Loading (`BI-08`):** `01_Load_DimCourse.dtsx` (derives `presentation_year` and `presentation_session`), `02_Load_DimAssessment.dtsx` (maps `date` to `date_due`), `03_Load_DimVleResource.dtsx`, `04_Load_DimStudent.dtsx` (uses `Sort` with `EliminateDuplicates = true` on `id_student`), and `00_Master_Load_Dimensions.dtsx`.
- **Master Orchestration (`BI-25`):** `Master_ETL_Orchestrator.dtsx` runs four sequential stages: `SEQ_01_Truncate_Staging` ➔ `SEQ_02_Core_Staging_Loads` ➔ `SEQ_03_Heavy_Staging_Loads` ➔ `SEQ_04_Load_Dimensions_SCD`. Every staging load begins with `TRUNCATE TABLE` and dimensions use set-based `T-SQL MERGE` (`Type 1 SCD`), making full reruns idempotent.

Because command-line `DTExec /Execute` requires a licensed SSIS runtime service (`0xC000F427`) or interactive Visual Studio SSDT execution, all 14 packages were validated via `DTExec.exe /Validate`, packaged into `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac` (`BI-37`) with audit logging to `dbo.ETL_Log` (`01_create_etl_log_table.sql`), and verified locally against `StudentAnalytics_DW` using the parity Python loaders (`load_staging_py.py` and `load_dimensions_py.py`). Full reconciliation counts are documented in [Initial Load Reconciliation & ETL Audit Report](../../docs/audit_reports/initial_load_audit.md).

---

## 3.2 Star Schema selection rationale

The analytical warehouse (`StudentAnalytics_DW`, created with collation `Latin1_General_100_CI_AS_SC_UTF8` in `01_create_database.sql`) uses a **Star Schema** rather than a normalized OLTP schema or a deep Snowflake design for three reasons:

1. **Multi-grain isolation:** OULAD spans three distinct event grains — enrollment outcomes (32,593 rows), assessment submissions (173,912 rows), and daily VLE interactions (10,655,280 rows). Separating them into dedicated fact tables linked to conformed dimensions prevents many-to-many row multiplication and inflated click or score totals.
2. **Power BI & DAX clarity:** Surrogate integer keys (`IDENTITY`) and single-hop dimension-to-fact relationships keep filter propagation predictable and avoid ambiguous triangular paths in Power BI.
3. **High-volume analytical performance:** Isolating the 10.65M-row activity log into `dbo.FactStudentActivity` enables a **Clustered Columnstore Index** (`CCIX_FactStudentActivity` in `01_columnstore_indexes.sql`), applied *after* bulk loading for high compression and fast aggregations.

---

## 3.3 Data Warehouse tables, meanings, and grains (`StudentAnalytics_DW`)

### Staging schema (`stg.*`)

Created by `01_create_staging_tables.sql` (7 raw landing tables matching CSV structures with `NULL`-able columns and no PK/FK constraints) and `02_create_dimension_staging_tables.sql` (4 helper `stg.Dim*` tables for dimension `MERGE` loads).

### Dimension tables (`dbo.Dim*`, defined in `02_create_dimensions.sql`)

| Table | Surrogate PK | Business Key (Unique Index) | Grain & Meaning | Key Attributes & Transformations |
|---|---|---|---|---|
| `dbo.DimStudent` | `StudentKey` | `id_student` (`UX_DimStudent_Id`) | One unique student (`28,785` expected rows) | `gender`, `region`, `highest_education`, `imd_band` (`?` ➔ `NULL`), `age_band`, `num_of_prev_attempts`, `studied_credits`, `disability`, `IsActive`, `CreatedDate` *(last three enrollment-varying columns retained for backward compatibility with `04_Load_DimStudent.dtsx`; authoritative analysis uses `dbo.FactEnrollment`)* |
| `dbo.DimCourse` | `CourseKey` | `(code_module, code_presentation)` (`UX_DimCourse_ModulePres`) | One module presentation (`22` expected rows) | `module_presentation_length`, derived `presentation_year` (`INT`), derived `presentation_session` (`B`/`J`) |
| `dbo.DimAssessment` | `AssessmentKey` | `id_assessment` (`UX_DimAssessment_Id`) | One scheduled assessment (`206` expected rows) | `code_module`, `code_presentation`, `assessment_type`, `date_due` (from `assessments.date`, 11 `NULL`s), `weight` (`DECIMAL(5,2)`) |
| `dbo.DimVleResource` | `VleResourceKey` | `id_site` (`UX_DimVleResource_Id`) | One VLE learning resource (`6,364` expected rows) | `code_module`, `code_presentation`, `activity_type`, `week_from`, `week_to` (`5,243` `NULL`s each) |
| `dbo.DimDate` | `DateKey` | `date_relative` (`UX_DimDate_DateRelative`) | One relative academic day (`-400..+650`, `1,051` rows) | `week_number`, `academic_phase`, `is_before_day_0`, `is_day_28_window` (`BI-09`) |

### Fact, ML & View layers (`03_create_facts.sql`, `04_create_ml_predictions.sql`, `01_create_analytical_views.sql`)

| Table / View | PK / Grain | Expected Rows | Foreign Keys / Purpose | Measures & Analytical Flags |
|---|---|---:|---|---|
| `dbo.FactEnrollment` | `EnrollmentKey` / `(StudentKey, CourseKey)` (`UQ_FactEnrollment_StudentCourse`) | `32,593` | `DimStudent`, `DimCourse` | Enrollment-level `age_band`, `num_of_prev_attempts`, `studied_credits`, `date_registration`, `date_unregistration`, `registration_duration_days`, `final_result`, `is_withdrawn`, `is_passed`, `is_distinction`, `is_failed` |
| `dbo.FactStudentAssessment` | `StudentAssessmentKey` / `(StudentKey, AssessmentKey)` (`UQ_FactStudentAssessment_StudentAssessment`) | `173,912` | `DimStudent`, `DimAssessment`, `DimCourse`, `DimDate` | `date_submitted`, `is_banked`, `score` (`DECIMAL(5,2) NULL`), `is_missing_score`, `weighted_score`, `is_submitted_late`, `days_late` |
| `dbo.FactStudentActivity` | `ActivityKey` / Raw interaction log *(no dedup)* | `10,655,280` | `DimStudent`, `DimVleResource`, `DimCourse`, `DimDate` | `date_relative`, `sum_click`, `is_before_day_0`, `is_before_day_28`; post-load `CCIX_FactStudentActivity` |
| `dbo.ML_Predictions` | Composite PK `(id_student, code_module, code_presentation)` (`PK_ML_Predictions`) | `32,593` | `DimStudent`, `DimCourse` (`BI-26`) | `cutoff_day`, `predicted_class` (`At-Risk` / `Successful`), `risk_probability`, `risk_tier` (`Critical Risk` / `Moderate Risk` / `Safe / Low Risk`), `requires_intervention` (`BIT`), `top_reasons`, `model_version`, `created_at` |

Five analytical views (`dbo.vw_PowerBI_EnrollmentSummary`, `dbo.vw_PowerBI_AssessmentPerformance`, `dbo.vw_PowerBI_VLE_Engagement_Summary`, `dbo.vw_ML_Features_Day28`, and `dbo.vw_PowerBI_EarlyWarning_Risk`) expose pre-aligned Star Schema grains to Power BI Pages 1–4 and the ML Day-28 pipeline without raw Fact-to-Fact joins.

---

## 3.4 Architectural alignment status (`BI-09`, `BI-14`, `BI-20`, `BI-26`)

1. **Resolved — Enrollment-varying attributes (`BI-09` & `BI-20`):** `age_band`, `num_of_prev_attempts`, and `studied_credits` are now stored at enrollment grain on `dbo.FactEnrollment` (populated in `05_LoadDimensionsAndFacts.sql`), while retained on `dbo.DimStudent` for backward compatibility with `04_Load_DimStudent.dtsx`.
2. **Resolved — Integrity & Analytical Views (`BI-14` & `BI-26`):** `UQ_FactEnrollment_StudentCourse`, `UQ_FactStudentAssessment_StudentAssessment`, `DimDate` FKs, `test_referential_integrity.sql`, `test_joins.sql`, and all 5 views are implemented on `develop`. Live Power BI dashboard ingestion (`BI-21` / `BI-27`) and cross-system Power BI-to-SQL reconciliation (`BI-23`) remain the next milestone.
