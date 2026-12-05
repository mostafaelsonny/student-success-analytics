# Initial Load Reconciliation & ETL Audit Report (BI-17)

- **Owner:** Ebrahim — Data Analyst & Documentation Specialist
- **Task:** `[Day 3] BI-17: Initial Load Reconciliation & DW Schema Documentation Draft`
- **Target Database:** `StudentAnalytics_DW` (`stg.*` and `dbo.Dim*`)
- **Audit Scope & Verification Basis:**
  - **Directly verified on local disk:** All 7 source CSVs under `data/raw/`, staging & DW DDL scripts under `01_DataWarehouse_SQL/` and `02_ETL_SSIS/Staging/`, SSIS project/packages/connection managers under `02_ETL_SSIS/Packages/StudentSuccess_ETL/`, and ETL documentation/Python parity scripts (`BI-13`, `BI-19`, `BI-25`).
  - **Reported by ETL execution logs:** SQL Server is not running locally on the documentation workstation; therefore, the SQL Server `StudentAnalytics_DW` row counts and timings shown below reflect the figures recorded in [`BI-13_Core_Staging_Reconciliation.md`](../../02_ETL_SSIS/Documentation/BI-13_Core_Staging_Reconciliation.md), [`BI-19_Heavy_Dataset_Reconciliation.md`](../../02_ETL_SSIS/Documentation/BI-19_Heavy_Dataset_Reconciliation.md), and [`BI-25_Hardening_Idempotency_Report.md`](../../02_ETL_SSIS/Documentation/BI-25_Hardening_Idempotency_Report.md). Run the T-SQL queries in Section 2 directly against `StudentAnalytics_DW` to verify live database state before Sprint sign-off.

---

## 1. Source-to-Staging Reconciliation Matrix (All 7 Tables)

All seven source tables match the staging DDL in [`01_create_staging_tables.sql`](../../02_ETL_SSIS/Staging/01_create_staging_tables.sql) and the reported staging loads with **zero row-count discrepancy**.

| # | Source CSV (`data/raw/`) | Verified CSV Rows | Target Table | Reported `stg.*` Rows | Expected `SQL NULL` (`?` Marker) | Max Observed String Length vs. `stg.*` Width | Status |
|---|---|---:|---|---:|---|---|---|
| 1 | `courses.csv` | 22 | `stg.courses` | 22 | None (`0`) | `code_module`: 3 vs `20`, `code_presentation`: 5 vs `20` | ✅ Reconciled |
| 2 | `assessments.csv` | 206 | `stg.assessments` | 206 | `date`: **11** | `assessment_type`: 4 vs `50` | ✅ Reconciled |
| 3 | `vle.csv` | 6,364 | `stg.vle` | 6,364 | `week_from`: **5,243**; `week_to`: **5,243** | `activity_type`: 14 vs `50` | ✅ Reconciled |
| 4 | `studentInfo.csv` | 32,593 | `stg.studentInfo` | 32,593 | `imd_band`: **1,111** | `region`: 20 vs `100`, `highest_education`: 27 vs `100`, `age_band`: 5 vs `20`, `final_result`: 11 vs `30` | ✅ Reconciled |
| 5 | `studentRegistration.csv` | 32,593 | `stg.studentRegistration` | 32,593 | `date_registration`: **45**; `date_unregistration`: **22,521** | `code_module`: 3 vs `20`, `code_presentation`: 5 vs `20` | ✅ Reconciled |
| 6 | `studentAssessment.csv` | 173,912 | `stg.studentAssessment` | 173,912 | `score`: **173** *(never 0)* | Numeric keys & decimal `score` | ✅ Reconciled |
| 7 | `studentVle.csv` | 10,655,280 | `stg.studentVle` | 10,655,280 | None (`0`) | `code_module`: 3 vs `20`, `code_presentation`: 5 vs `20` | ✅ Reconciled |

### Key Numerical & Integrity Checks

- **No text truncation:** Every `NVARCHAR` width in `stg.*` exceeds the maximum observed character length in the source CSVs (e.g., `highest_education` max 27 fits in `NVARCHAR(100)`, `activity_type` max 14 fits in `NVARCHAR(50)`, `final_result` max 11 fits in `NVARCHAR(30)`).
- **Decimal weight preservation:** `assessments.weight` contains 14 non-integer decimal values in `data/raw/assessments.csv` and is typed as `DECIMAL(5,2)` in both `stg.assessments` and `dbo.DimAssessment`.
- **Missing score anti-zero rule:** `data/raw/studentAssessment.csv` has **173** rows with `score = ?` and **329** rows with genuine `score = 0`. Staging must show `173` `NULL`s and `329` zeros (never `502` zeros).
- **Full click preservation (`stg.studentVle`):** No deduplication is applied in staging; all `10,655,280` rows and `39,605,099` total clicks (`SUM(CAST(sum_click AS BIGINT))`) are preserved.
- **Dimension SCD Type 1 reconciliation (reported in `BI-25`):** `dbo.DimCourse` = **22**, `dbo.DimAssessment` = **206**, `dbo.DimVleResource` = **6,364**, `dbo.DimStudent` = **28,785** (deduplicated from 32,593 enrollments).

---

## 2. T-SQL Audit Queries (Source vs. Staging & Dimension Verification)

Execute this script on `StudentAnalytics_DW` after running the staging and dimension loads to verify live counts, `NULL` conversions, zero-marker cleanliness, and click totals:

```sql
USE StudentAnalytics_DW;
GO

-- =====================================================================
-- 1. ROW COUNT RECONCILIATION (All 7 Staging Tables + 4 Dimensions)
-- =====================================================================
SELECT 'stg.courses' AS TableName, COUNT(*) AS ActualRows, 22 AS ExpectedRows FROM stg.courses
UNION ALL
SELECT 'stg.assessments', COUNT(*), 206 FROM stg.assessments
UNION ALL
SELECT 'stg.vle', COUNT(*), 6364 FROM stg.vle
UNION ALL
SELECT 'stg.studentInfo', COUNT(*), 32593 FROM stg.studentInfo
UNION ALL
SELECT 'stg.studentRegistration', COUNT(*), 32593 FROM stg.studentRegistration
UNION ALL
SELECT 'stg.studentAssessment', COUNT(*), 173912 FROM stg.studentAssessment
UNION ALL
SELECT 'stg.studentVle', COUNT(*), 10655280 FROM stg.studentVle
UNION ALL
SELECT 'dbo.DimCourse', COUNT(*), 22 FROM dbo.DimCourse
UNION ALL
SELECT 'dbo.DimAssessment', COUNT(*), 206 FROM dbo.DimAssessment
UNION ALL
SELECT 'dbo.DimVleResource', COUNT(*), 6364 FROM dbo.DimVleResource
UNION ALL
SELECT 'dbo.DimStudent', COUNT(*), 28785 FROM dbo.DimStudent;
GO

-- =====================================================================
-- 2. NULL PRESERVATION & ANTI-ZERO CHECKS ('?' -> SQL NULL)
-- =====================================================================
SELECT
    'stg.assessments.date IS NULL' AS AuditCheck,
    SUM(CASE WHEN [date] IS NULL THEN 1 ELSE 0 END) AS ActualValue,
    11 AS ExpectedValue
FROM stg.assessments
UNION ALL
SELECT
    'stg.vle.week_from IS NULL',
    SUM(CASE WHEN week_from IS NULL THEN 1 ELSE 0 END),
    5243
FROM stg.vle
UNION ALL
SELECT
    'stg.vle.week_to IS NULL',
    SUM(CASE WHEN week_to IS NULL THEN 1 ELSE 0 END),
    5243
FROM stg.vle
UNION ALL
SELECT
    'stg.studentInfo.imd_band IS NULL',
    SUM(CASE WHEN imd_band IS NULL THEN 1 ELSE 0 END),
    1111
FROM stg.studentInfo
UNION ALL
SELECT
    'stg.studentRegistration.date_registration IS NULL',
    SUM(CASE WHEN date_registration IS NULL THEN 1 ELSE 0 END),
    45
FROM stg.studentRegistration
UNION ALL
SELECT
    'stg.studentRegistration.date_unregistration IS NULL',
    SUM(CASE WHEN date_unregistration IS NULL THEN 1 ELSE 0 END),
    22521
FROM stg.studentRegistration
UNION ALL
SELECT
    'stg.studentAssessment.score IS NULL',
    SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END),
    173
FROM stg.studentAssessment
UNION ALL
SELECT
    'stg.studentAssessment.score = 0 (genuine zeros only)',
    SUM(CASE WHEN score = 0 THEN 1 ELSE 0 END),
    329
FROM stg.studentAssessment;
GO

-- =====================================================================
-- 3. RESIDUAL '?' OR BLANK STRING CHECKS (Should all be 0)
-- =====================================================================
SELECT
    'stg.studentInfo residual ? or blank' AS AuditCheck,
    COUNT(*) AS BadRows
FROM stg.studentInfo
WHERE imd_band IN ('?', '')
   OR code_module IN ('?', '')
   OR code_presentation IN ('?', '')
   OR gender IN ('?', '')
   OR region IN ('?', '')
   OR highest_education IN ('?', '')
   OR age_band IN ('?', '')
   OR disability IN ('?', '')
   OR final_result IN ('?', '');
GO

-- =====================================================================
-- 4. STUDENT VLE VOLUME, CLICK TOTAL & DATE RANGE RECONCILIATION
-- =====================================================================
SELECT
    COUNT(*) AS TotalRows,                  -- Expected: 10,655,280
    SUM(CAST(sum_click AS BIGINT)) AS TotalClicks, -- Expected: 39,605,099
    MIN([date]) AS MinRelativeDay,          -- Expected: -25
    MAX([date]) AS MaxRelativeDay,          -- Expected: 269
    MIN(sum_click) AS MinClicksPerRow,      -- Expected: 1
    MAX(sum_click) AS MaxClicksPerRow       -- Expected: 6,977
FROM stg.studentVle;
GO
```

---

## 3. Documented ETL Steps, Packages & Connection Managers

### 3.1 SSIS Solution, Deployment Model & Parameters
- **Solution & Project:** [`StudentSuccess_ETL.sln`](../../02_ETL_SSIS/Packages/StudentSuccess_ETL.sln) / [`StudentSuccess_ETL.dtproj`](../../02_ETL_SSIS/Packages/StudentSuccess_ETL/StudentSuccess_ETL.dtproj)
- **Configuration:** SQL Server 2022 (`TargetServerVersion = SQLServer2022`), **Project Deployment Model**, `Run64BitRuntime = true`, `ProtectionLevel = DontSaveSensitive`.
- **Project Parameters ([`Project.params`](../../02_ETL_SSIS/Packages/StudentSuccess_ETL/Project.params)):**
  - `RawDataDirectory`: Path to `data\raw\`
  - `SampleVleFilePath`: Path to `sample_studentVle_10k.csv` (dev default) or `studentVle.csv` (full load)
  - `DW_ConnectionString`: `Data Source=localhost;Initial Catalog=StudentAnalytics_DW;Provider=MSOLEDBSQL.1;Integrated Security=SSPI;Auto Translate=False;`
  - `DefaultBufferMaxRows`: `100000`
  - `DefaultBufferSize`: `52428800` (50 MB)

### 3.2 Connection Managers (8 total)
- **OLE DB Connection Manager (1):** `OLEDB_StudentAnalytics_DW.conmgr` (bound to `@[$Project::DW_ConnectionString]`).
- **Flat File Connection Managers (7):** `FF_Courses.conmgr`, `FF_Assessments.conmgr`, `FF_Vle.conmgr`, `FF_StudentInfo.conmgr`, `FF_StudentRegistration.conmgr`, `FF_StudentAssessment.conmgr`, `FF_StudentVle.conmgr`.
  - Standardized format across all 7: **Code Page `65001` (UTF-8)**, **Column Delimiter `,` (`_x002C_`)**, **Text Qualifier `"` (`_x0022_`)**, **Header Row = True**, row delimiter CRLF (`_x000D__x000A_`).

### 3.3 SSIS Packages Inventory (14 `.dtsx` packages registered in `StudentSuccess_ETL.dtproj`)

| Group | Package Name | Purpose & Key Transformations |
|---|---|---|
| Setup | `00_Connection_Test.dtsx` | Connectivity smoke check |
| Core Staging (`BI-13`) | `Load_Courses.dtsx`, `Load_Assessments.dtsx`, `Load_Vle.dtsx`, `Load_StudentInfo.dtsx`, `Load_StudentAssessment.dtsx` | `SQL_Truncate_Staging` (`TRUNCATE TABLE`) + `TRIM()` + Derived Column `?` ➔ `NULL` (`date`, `week_from`, `week_to`, `imd_band`, `score`) + OLE DB Fast Load |
| Heavy Staging (`BI-19`) | `Load_StudentRegistration.dtsx`, `Load_StudentVle.dtsx` | `SQL_Truncate_Staging` + Derived Column `?` ➔ `NULL` (`date_registration`, `date_unregistration`) + Fast Load (`TABLOCK`, `MaxInsertCommitSize = 50,000`, 50 MB buffer, **no deduplication**) |
| Dimensions (`BI-08`) | `01_Load_DimCourse.dtsx`, `02_Load_DimAssessment.dtsx`, `03_Load_DimVleResource.dtsx`, `04_Load_DimStudent.dtsx` | Derived columns (`presentation_year`, `presentation_session`), `Sort` (`EliminateDuplicates=true` on `id_student` for `DimStudent`), load `stg.Dim*`, then `T-SQL MERGE` (Type 1 SCD) into `dbo.Dim*` |
| Dimension Orchestrator | `00_Master_Load_Dimensions.dtsx` | Sequential execution of `01` ➔ `02` ➔ `03` ➔ `04` |
| End-to-End Orchestrator (`BI-25`) | `Master_ETL_Orchestrator.dtsx` | `SEQ_01_Truncate_Staging` ➔ `SEQ_02_Core_Staging_Loads` ➔ `SEQ_03_Heavy_Staging_Loads` ➔ `SEQ_04_Load_Dimensions_SCD` |

> **Execution Fallback Note:** All 14 packages passed `DTExec.exe /Validate` (`DTSER_SUCCESS (0)` as reported in `BI-13`/`BI-19`/`BI-25`), while live command-line data-flow execution in local `StudentAnalytics_DW` was performed via the parity Python loaders ([`load_staging_py.py`](../../02_ETL_SSIS/ETL_Python_Fallback/load_staging_py.py) and [`load_dimensions_py.py`](../../02_ETL_SSIS/ETL_Python_Fallback/load_dimensions_py.py)) due to SSIS service licensing (`0xC000F427`) outside Visual Studio SSDT.

---

## 4. Audit Findings & Open Items for Team Sign-Off

1. **Package count note (`BI-25` vs. `.dtproj`):** [`StudentSuccess_ETL.dtproj`](../../02_ETL_SSIS/Packages/StudentSuccess_ETL/StudentSuccess_ETL.dtproj) registers **14** `.dtsx` packages (not 15 as stated in `BI-25_Hardening_Idempotency_Report.md`).
2. **Enrollment-varying attributes in `DimStudent` (`BI-06` / `BI-08`):** `dbo.DimStudent` enforces uniqueness on `id_student` (`UX_DimStudent_Id`) while still holding `num_of_prev_attempts` (varies in 1,474 cases), `studied_credits` (1,199 cases), and `age_band` (73 cases). `04_Load_DimStudent.dtsx` keeps the first occurrence via `Sort`. Align with Monzer before loading `FactEnrollment` (`BI-20`) so enrollment-level values are not lost.
3. **Fact table loading status:** Staging (`stg.*`) and Dimension (`dbo.Dim*`) loads are implemented and documented; Fact table loading (`FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`) and `CCIX_FactStudentActivity` creation remain pending Monzer's `BI-20` completion.
4. **Integrity script scope:** [`test_referential_integrity.sql`](../../01_DataWarehouse_SQL/Scripts/test_referential_integrity.sql) currently checks `FactEnrollment -> DimStudent`, `FactStudentActivity -> DimVleResource`, and core row counts; expand it with `FactStudentAssessment` checks and the staging queries in Section 2 once Fact loading finishes.
