# 🏛️ Star Schema Modeling & Grain Definition (`BI-09`)

- **Responsible Engineer:** Monzer Hassan (`SQL Server & Data Warehouse Architect`)
- **Database:** `StudentAnalytics_DW` (`Latin1_General_100_CI_AS_SC_UTF8`)
- **Trello Task:** `[Day 2] BI-09: Grain Definition, Star Schema Modeling & SQL DDL Scripts`
- **Aligned With:** `docs/relationships.md` (`BI-06`), `docs/KPI_Definitions.md`, `02_ETL_SSIS/Documentation/etl_mapping_matrix.md` (`BI-08`), `docs/kpis_plan.md` (`BI-04`)

---

## 1. Star Schema Diagram (Logical & Physical Model)

> Printable/visual diagram files: [`docs/database/star_schema.png`](../docs/database/star_schema.png) and [`docs/database/star_schema.pdf`](../docs/database/star_schema.pdf)

```mermaid
erDiagram
    DimStudent {
        int StudentKey PK
        int id_student UK
        nvarchar gender
        nvarchar region
        nvarchar highest_education
        nvarchar imd_band
        nvarchar age_band
        int num_of_prev_attempts
        int studied_credits
        nvarchar disability
    }

    DimCourse {
        int CourseKey PK
        nvarchar code_module UK
        nvarchar code_presentation UK
        int module_presentation_length
        int presentation_year
        nvarchar presentation_session
    }

    DimAssessment {
        int AssessmentKey PK
        int id_assessment UK
        nvarchar code_module
        nvarchar code_presentation
        nvarchar assessment_type
        int date_due
        decimal weight
    }

    DimVleResource {
        int VleResourceKey PK
        int id_site UK
        nvarchar code_module
        nvarchar code_presentation
        nvarchar activity_type
        int week_from
        int week_to
    }

    DimDate {
        int DateKey PK
        int date_relative UK
        int week_number
        nvarchar academic_phase
        bit is_before_day_0
        bit is_day_28_window
    }

    FactEnrollment {
        bigint EnrollmentKey PK
        int StudentKey FK
        int CourseKey FK
        nvarchar age_band
        int num_of_prev_attempts
        int studied_credits
        int date_registration
        int date_unregistration
        int registration_duration_days
        bit is_withdrawn
        nvarchar final_result
        bit is_passed
        bit is_distinction
        bit is_failed
    }

    FactStudentAssessment {
        bigint StudentAssessmentKey PK
        int StudentKey FK
        int AssessmentKey FK
        int CourseKey FK
        int date_submitted FK
        bit is_banked
        decimal score
        bit is_missing_score
        decimal weighted_score
        bit is_submitted_late
        int days_late
    }

    FactStudentActivity {
        bigint ActivityKey PK
        int StudentKey FK
        int VleResourceKey FK
        int CourseKey FK
        int date_relative FK
        int sum_click
        bit is_before_day_0
        bit is_before_day_28
    }

    DimStudent ||--o{ FactEnrollment : "StudentKey (1:N)"
    DimCourse ||--o{ FactEnrollment : "CourseKey (1:N)"
    DimStudent ||--o{ FactStudentAssessment : "StudentKey (1:N)"
    DimAssessment ||--o{ FactStudentAssessment : "AssessmentKey (1:N)"
    DimCourse ||--o{ FactStudentAssessment : "CourseKey (1:N)"
    DimDate ||--o{ FactStudentAssessment : "date_submitted (1:N)"
    DimStudent ||--o{ FactStudentActivity : "StudentKey (1:N)"
    DimVleResource ||--o{ FactStudentActivity : "VleResourceKey (1:N)"
    DimCourse ||--o{ FactStudentActivity : "CourseKey (1:N)"
    DimDate ||--o{ FactStudentActivity : "date_relative (1:N)"
```

---

## 2. Formal Grain Definitions (Preventing Row Multiplication)

### Fact Tables

| Fact Table | Exact Grain | Enforced Uniqueness / Key | Expected Rows | Critical Modeling Rule |
|---|---|---|---:|---|
| `dbo.FactEnrollment` | 1 row per student registration in a module presentation | `PK: EnrollmentKey`, `UQ_FactEnrollment_StudentCourse (StudentKey, CourseKey)` | `32,593` | Central enrollment grain. Stores enrollment-varying attributes (`age_band`, `num_of_prev_attempts`, `studied_credits`) and `final_result` outcomes. |
| `dbo.FactStudentAssessment` | 1 row per student assessment submission | `PK: StudentAssessmentKey`, `UQ_FactStudentAssessment_StudentAssessment (StudentKey, AssessmentKey)` | `173,912` | Missing `?` scores (`173` rows) are stored as `SQL NULL` with `is_missing_score = 1` (never `0`). |
| `dbo.FactStudentActivity` | 1 row per raw student-VLE interaction log entry | `PK: ActivityKey` *(no unique key on 5-col interaction tuple)* | `10,655,280` | **No deduplication:** Raw `studentVle.csv` contains `787,170` exact duplicate rows and `2,195,960` repeated 5-column keys. Summing `sum_click` across all rows preserves the exact `39,605,099` total clicks. |

### Dimension Tables

| Dimension Table | Exact Grain | Surrogate Key | Business Key (`UNIQUE`) | Expected Rows | Notes |
|---|---|---|---|---:|---|
| `dbo.DimStudent` | 1 row per distinct student person | `StudentKey` | `id_student` (`UX_DimStudent_Id`) | `28,785` | Person demographics (`gender`, `region`, `highest_education`, `imd_band`, `disability`). |
| `dbo.DimCourse` | 1 row per module presentation | `CourseKey` | `(code_module, code_presentation)` (`UX_DimCourse_ModulePres`) | `22` | Includes derived `presentation_year` and `presentation_session` (`B`/`J`). |
| `dbo.DimAssessment` | 1 row per scheduled assessment | `AssessmentKey` | `id_assessment` (`UX_DimAssessment_Id`) | `206` | `date_due` preserves `11` `?` values as `NULL`; `weight` uses `DECIMAL(5,2)`. |
| `dbo.DimVleResource` | 1 row per VLE resource (`DimActivity`) | `VleResourceKey` | `id_site` (`UX_DimVleResource_Id`) | `6,364` | `week_from` and `week_to` preserve `5,243` `?` values as `NULL`. |
| `dbo.DimDate` | 1 row per relative academic day offset | `DateKey` | `date_relative` (`UX_DimDate_DateRelative`) | `1,051` | Covers `-400` to `+650` days relative to presentation start (`week_number`, `academic_phase`, `is_before_day_0`, `is_day_28_window`). |

---

## 3. Resolution of Inter-Team Architecture Decisions (`BI-06`, `BI-08`, `BI-04`)

1. **Enrollment-Varying Student Attributes (`docs/relationships.md` & `docs/kpis_plan.md`):**
   - Profiling in `BI-06` identified that `num_of_prev_attempts` (`1,474` cases), `studied_credits` (`1,199` cases), and `age_band` (`73` cases) vary across repeated enrollments for the same `id_student`.
   - **Resolution (`BI-09`):** Added `age_band`, `num_of_prev_attempts`, `studied_credits`, and `registration_duration_days` directly to `dbo.FactEnrollment` at the `(StudentKey, CourseKey)` grain.
   - **Backward Compatibility:** Retained the columns on `dbo.DimStudent` so already-merged `BI-08`/`BI-25` SSIS packages (`04_Load_DimStudent.dtsx` & `load_dimensions_py.py`) continue running without breaking; `BI-20` populates `FactEnrollment` with exact per-enrollment values from `stg.studentInfo` joined with `stg.studentRegistration`, and Power BI slicers for enrollment-specific demographics should prefer `FactEnrollment`.

2. **Dimension Naming (`DimActivity` vs `DimVleResource` & `DimDate`):**
   - `dbo.DimVleResource` is the canonical SQL table name for VLE resources/activities (aligned with `02_ETL_SSIS` and `03_PowerBI_Dashboard`).
   - `dbo.DimDate` is added as a self-populating relative academic calendar dimension (`DateKey` from `-400` to `+650`) linked via Foreign Keys to `FactStudentActivity(date_relative)` and `FactStudentAssessment(date_submitted)`, enabling clean time-series slicing (`academic_phase`, `week_number`, `is_day_28_window`) in Power BI Page 3 and ML Day-28 feature extraction.

3. **Data Quality & Join Safety Rules:**
   - **No Fact-to-Fact Joins:** Never join `FactStudentAssessment` directly to `FactStudentActivity` (both are 1:N from enrollment; joining raw rows multiplies scores/clicks). Aggregate each fact separately to `(StudentKey, CourseKey)` before combining (e.g., in ML Feature Views in `BI-26`).
   - **Single-Direction Star Filtering (Power BI):** All relationships propagate `Dimension (1) ➔ Fact (*)` with Single cross-filter direction. Do not activate redundant relationships between `DimCourse` and `DimAssessment` / `DimVleResource`, as `DimCourse` already filters all three Fact tables directly.
   - **Missing Score Preservation:** `FactStudentAssessment.score` allows `NULL` (`CK_FactStudentAssessment_Score`: `0..100` or `NULL`), and `is_missing_score` flags the `173` missing source scores explicitly.

---

## 4. DDL Execution & Upgrade Order

1. `01_DataWarehouse_SQL/DDL/01_create_database.sql` — Creates `StudentAnalytics_DW`.
2. `01_DataWarehouse_SQL/DDL/02_create_dimensions.sql` — Creates all 5 Dimensions (`DimStudent`, `DimCourse`, `DimAssessment`, `DimVleResource`, `DimDate`) and idempotently seeds `DimDate` (`-400..+650`).
3. `01_DataWarehouse_SQL/DDL/03_create_facts.sql` — Creates or idempotently upgrades all 3 Fact tables (`FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`) with PKs, Unique Grain Constraints, Check Constraints, Foreign Keys, and pre-load B-Tree indexes.
4. *(Post-bulk-load only)* `01_DataWarehouse_SQL/Indexes/01_columnstore_indexes.sql` — Applies `CCIX_FactStudentActivity` after loading the `10.65M` rows in `BI-20`.
5. `01_DataWarehouse_SQL/Scripts/test_referential_integrity.sql` — Validates table existence, FK/UQ constraints, `DimDate` coverage, zero orphan records, and row counts.
