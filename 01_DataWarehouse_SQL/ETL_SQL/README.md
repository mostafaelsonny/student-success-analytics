# 🔄 01_DataWarehouse_SQL / ETL_SQL (`BI-20`)

- **Responsible Engineer:** Monzer Hassan (`SQL Server & Data Warehouse Architect`)
- **Database:** `StudentAnalytics_DW`
- **Script:** [`05_LoadDimensionsAndFacts.sql`](05_LoadDimensionsAndFacts.sql)

---

## 🎯 Purpose
Transforms cleaned OULAD staging tables (`stg.*`) into the production Star Schema (`dbo.Dim*` and `dbo.Fact*`), preserves every business-rule contract (`BI-06`, `BI-09`, `BI-25`, `BI-37`), rebuilds the Clustered Columnstore Index (`CCIX_FactStudentActivity`), updates statistics, and reconciles row counts & KPI baselines.

---

## 📋 Transformation Contracts Applied
1. **Dimensions (`stg.*` ➔ `dbo.Dim*`):** Type 1 SCD `MERGE` for `DimCourse`, `DimAssessment`, `DimVleResource`, `DimStudent` (deterministic deduplication by `id_student`), plus `DimDate` safety backfill.
2. **`dbo.FactEnrollment` (`32,593` rows):**
   - Joins `stg.studentInfo` + `stg.studentRegistration` + `DimStudent` + `DimCourse`.
   - Stores enrollment-varying fields (`age_band`, `num_of_prev_attempts`, `studied_credits`, `registration_duration_days`) at the `(StudentKey, CourseKey)` grain.
   - Derives `is_withdrawn` strictly from `final_result = 'Withdrawn'` (because `93` withdrawn enrollments have `date_unregistration IS NULL`).
   - Sets `is_passed = 1` for `Pass` and `Distinction` (matching `01_core_measures.dax` `Passed Students`).
3. **`dbo.FactStudentAssessment` (`173,912` rows):**
   - Preserves the `173` missing `?` scores as `SQL NULL` with `is_missing_score = 1` (`AVG(score) = 75.80`).
   - Computes `weighted_score = score * (weight / 100.0)` and `is_submitted_late` / `days_late` when `date_due IS NOT NULL` and `is_banked = 0`.
4. **`dbo.FactStudentActivity` (`10,655,280` full / `10,000` sample rows):**
   - Preserves all raw source rows **without deduplication** (`39,605,099` total clicks on full CSV).
   - Sets `is_before_day_0` (`date < 0`) and `is_before_day_28` (`date <= 28`, aligned with ML Day-28 cutoff).
   - Drops/rebuilds post-load Non-Clustered Indexes (`IX_FactStudentActivity_StudentCourseDate`, `IX_FactStudentActivity_VleDate`) and converts `FactStudentActivity` PK to `NONCLUSTERED` so [`../Indexes/01_columnstore_indexes.sql`](../Indexes/01_columnstore_indexes.sql) can apply `CCIX_FactStudentActivity` cleanly without `Msg 35372` on environments with sufficient memory (`BI-38`).

---

## 🚀 Execution
Ensure `stg.*` is loaded first (via SSIS `Master_ETL_Orchestrator.dtsx` or `load_staging_py.py`), then run:
```powershell
sqlcmd -S localhost -E -b -i "01_DataWarehouse_SQL\ETL_SQL\05_LoadDimensionsAndFacts.sql"
```
