# 📊 01_DataWarehouse_SQL / Views & ML Predictions (`BI-26`)

- **Responsible Engineer:** Monzer Hassan (`SQL Server & Data Warehouse Architect`)
- **Database:** `StudentAnalytics_DW`
- **Scripts:**
  - [`../DDL/04_create_ml_predictions.sql`](../DDL/04_create_ml_predictions.sql) — `dbo.ML_Predictions` table DDL (`PK`, `CHECK` constraints, and Power BI indexes)
  - [`01_create_analytical_views.sql`](01_create_analytical_views.sql) — 5 Analytical Views for Power BI (Pages 1–4) and ML Day-28 feature extraction

---

## 📋 Views & Consumer Mapping

| View / Table | Target Consumer | Grain | Key Guarantees |
|---|---|---|---|
| `dbo.vw_PowerBI_EnrollmentSummary` | Power BI Page 1 | 1 row / enrollment (`32,593`) | Uses enrollment-level `age_band`, `num_of_prev_attempts`, `studied_credits` from `FactEnrollment` |
| `dbo.vw_PowerBI_AssessmentPerformance` | Power BI Page 2 | 1 row / assessment submission (`173,912`) | Joins `DimDate` (`submission_week`, `submission_phase`) & preserves `is_missing_score` (`173` NULLs) |
| `dbo.vw_PowerBI_VLE_Engagement_Summary` | Power BI Page 3 | `(CourseKey, VleResourceKey, date_relative)` | Pre-aggregated clicks & active student counts preserving total clicks |
| `dbo.vw_ML_Features_Day28` | ML Pipeline (`BI-11`) | 1 row / enrollment (`32,593`) | Mirrors `day28_feature_matrix.csv` (`38` columns); enforces Day-28 cutoff (`<= 28`) & excludes `date_unregistration` / `is_withdrawn` |
| `dbo.ML_Predictions` | ML Export (`BI-31`) & `BI-32` | `(id_student, code_module, code_presentation)` | Matches `export_predictions_to_sql.py` 1:1 with `CHECK` constraints & covering indexes |
| `dbo.vw_PowerBI_EarlyWarning_Risk` | Power BI Page 4 | 1 row / predicted enrollment (`32,593`) | Enriches `ML_Predictions` with Day-28 clicks, SHAP `top_reasons`, and demographics |

---

## 🚀 Execution Order
1. Run `DDL/04_create_ml_predictions.sql`
2. Run `Views/01_create_analytical_views.sql`
