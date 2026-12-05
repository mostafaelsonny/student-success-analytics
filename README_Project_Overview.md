# Student Success Analytics — Master Project Overview & Submission Guide (`BI-54`)

- **Project Title:** Student Success Analytics — Enterprise Business Intelligence & Day-28 Early Warning Predictive System
- **Domain:** Higher Education / Online Learning Retention (Open University Learning Analytics Dataset — OULAD, 2013–2014)
- **Repository:** `mostafaelsonny/student-success-analytics` (`develop @ 3e75022` baseline)
- **Author / Governance Sign-Off:** Mostafa Elsonny (`@mostafaelsonny`) — Team Leader & Integration Manager

---

## 1. Team Members & Engineering Ownership

| Member | Track & Role | Primary Deliverable Folder |
|---|---|---|
| **Mostafa Elsonny** (`@mostafaelsonny`) | Team Leader, Architecture Governance, Integration & Testing | `.github/`, `docs/audit_reports/System_Integration_Signoff.pdf`, `README_Project_Overview.md` |
| **Monzer Hassan** (`@monther90`) | SQL Server & Data Warehouse Architect | `01_DataWarehouse_SQL/` |
| **Febronia Adel** (`Febronia`) | SSIS & ETL Pipeline Engineer | `02_ETL_SSIS/` |
| **Rovan Rafaat** (`Rovan Rafaat`) | Power BI Developer & DAX Specialist | `03_PowerBI_Dashboard/` |
| **Aya Taha** (`@Ayataha26`) & ML Track | Machine Learning & SHAP Explainability | `04_Machine_Learning/` |
| **Ebrahim Hany** (`@ebrahim-hany2006`) | Data Profiling, Business Analyst & Documentation | `05_Documentation_Report/`, `docs/Data_Dictionary_Final.xlsx`, `docs/audit_reports/dw_full_audit.md` |

---

## 2. Five-Folder Delivery Architecture

```text
├── 01_DataWarehouse_SQL/      # Star Schema DDL, Views, Columnstore Script, Integrity & ML Parity Tests
├── 02_ETL_SSIS/               # 14 SSIS .dtsx Packages, Project.params, StudentAnalytics_ETL.ispac, Python Fallback
├── 03_PowerBI_Dashboard/      # StudentSuccess_BI_Final.pbix (25.88 MB), 43 DAX Measures, 4 x 1080p Screenshots
├── 04_Machine_Learning/       # Day-28 Leakage-Free Pipeline, LightGBM + SHAP, 19 Unit Tests, .joblib, .ipynb
├── 05_Documentation_Report/   # Student_Success_Analytics_Final_Report.pdf (BI-53), RC1 & Citation Audit (BI-47)
├── data/                      # Core OULAD CSVs (data/raw/) + 10k sample (data/samples/)
└── docs/                      # ERD (star_schema.png/pdf), Audits (System_Integration_Signoff.pdf), Specs
```

---

## 3. End-to-End Execution Order (Reproduction Steps)

1. **Create SQL Server Data Warehouse (`01_DataWarehouse_SQL`):**
   - Execute `DDL/00_Full_DW_Schema_DDL.sql` (or `DDL/01..04` sequentially) followed by `Views/01_create_analytical_views.sql` and `Views/02_create_ml_prediction_views.sql` against SQL Server 2022 (`StudentAnalytics_DW`).
2. **Run ETL Pipeline (`02_ETL_SSIS`):**
   - Validate or deploy `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac` (`Master_ETL_Orchestrator.dtsx`, targeting `data/raw/*.csv` including full `studentVle.csv` with `10,655,280` rows), or run the parity SQL/Python loaders and `01_DataWarehouse_SQL/ETL_SQL/05_LoadDimensionsAndFacts.sql`.
   - Apply post-load Columnstore compression via `01_DataWarehouse_SQL/Indexes/01_columnstore_indexes.sql`.
3. **Train / Score Day-28 Early Warning Model (`04_Machine_Learning`):**
   - Install `04_Machine_Learning/requirements.txt`, inspect `notebooks/Student_Early_Warning_ML.ipynb`, run `src/prepare_day28_dataset.py` -> `src/train.py` -> `src/inference.py` -> `src/export_predictions_to_sql.py` (writes `32,593` scored enrollments with Top-3 SHAP `top_reasons` to `dbo.ML_Predictions`).
4. **Verify DW & ML Integrity (`01_DataWarehouse_SQL/Scripts`):**
   - Execute `test_referential_integrity.sql` (`0` orphans across 10 FK paths) and `test_ml_predictions.sql` (`1:1` alignment + CHECK constraint verification).
5. **Open & Refresh Power BI Report (`03_PowerBI_Dashboard`):**
   - Open `03_PowerBI_Dashboard/StudentSuccess_BI_Final.pbix` (`25.88 MB`, 4 pages, 43 DAX measures) or inspect the rendered captures in `03_PowerBI_Dashboard/Screenshots/Page_1..4_*.png`.

---

## 4. Faculty Rubric Compliance Matrix (`docs/PowerBI_Project_Description.pdf`)

| Rubric Section & Requirement | Verified Project Deliverable | Status |
|---|---|---|
| **A. Business Problem & Multi-Table Dataset** | Educational attrition (`52.80%` Fail+Withdrawn) on 7-table OULAD (`32,593` enrollments, `10.65M` VLE rows); `target_at_risk` binary classification | **Complete** |
| **B. ETL Using SSIS (not Power Query)** | 14 `.dtsx` packages + `StudentAnalytics_ETL.ispac` (`DTExec /Validate = DTSER_SUCCESS`); `"?" -> NULL` conversions & 50 MB Fast Load | **Complete** |
| **C. SQL Server & Star Schema Modeling** | `StudentAnalytics_DW` (5 Dimensions, 3 Facts, `ML_Predictions`, 8 Views, 10 enforced FKs, `0` orphans) | **Complete** |
| **D. Power BI Dashboard & DAX** | `StudentSuccess_BI_Final.pbix` (`25.88 MB`), 4 interactive pages, 43 DAX measures (`01_core_measures.dax`), cross-module filtering verified | **Complete** |
| **E. Machine Learning & Interpretation** | Grouped 5-fold (`GroupKFold`) LightGBM (`ROC-AUC 0.8406`, `Recall 0.7852–0.7853` @ `0.40`), `SHAP` Top-3 drivers, fairness audit | **Complete** |
| **Sec 4. Final Documentation (PDF)** | `05_Documentation_Report/Student_Success_Analytics_Final_Report.pdf` (Cover, TOC, Lists of Figures/Tables, 6 Chapters, DAX & APA refs) | **Complete** |
| **Sec 5. Submission Files Checklist** | `.dtsx` packages, SQL scripts, `.pbix`, `.ipynb`, `data/raw/` sources (+ 10k sample in Git), and final PDF report | **Complete** |
