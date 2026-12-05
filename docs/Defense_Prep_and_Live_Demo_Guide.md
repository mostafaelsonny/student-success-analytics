# BI-55: Defense Preparation, Live Demo Runbook & Final Release Guide

- **Task:** `BI-55` — Final Faculty Submission & Defense Readiness Sign-off
- **Team Leader:** Mostafa Elsonny (`@mostafaelsonny`)
- **Slide Deck Deliverable:** [`Student_Analytics_Defense_Presentation.pdf`](Student_Analytics_Defense_Presentation.pdf) (16:9 16-slide deck)
- **Submission Archive Deliverable:** `output/BI_Project_Student_Success_Analytics_Team.zip` (`43.79 MB`, 198 files; gitignored)

---

## 1. Live Demo Walkthrough Script (5 Minutes)

1. **GitHub Governance & CI (`Mostafa`):** Show `develop` (`4/4` CI workflows green) & `main` Code Owner protection, plus `docs/audit_reports/System_Integration_Signoff.pdf`.
2. **SQL Server Star Schema (`Monzer`):** Open SSMS connected to `.\SQLEXPRESS -> StudentAnalytics_DW`; show 5 Dimensions + 3 Facts (`10,655,280` VLE rows) + `dbo.ML_Predictions`, and run `test_referential_integrity.sql` (`0` orphans).
3. **SSIS ETL Pipeline (`Febronia`):** Show `02_ETL_SSIS/Packages/Master_ETL_Orchestrator.dtsx`, `"?" -> NULL` rule, `50 MB` Fast Load buffer settings, and `dbo.ETL_Log`.
4. **Power BI 4-Page Live Dashboard (`Rovan`):** Open `03_PowerBI_Dashboard/StudentSuccess_BI_Final.pbix` (`25.88 MB`):
   - **Page 1:** `32,593` enrollments / `28,785` students / `52.80%` Dropout & Failure (`CCC` highest withdrawal `44.54%`, `AAA` highest pass `70.99%`).
   - **Page 2:** `75.80` recorded score mean (`173` `NULL`s preserved separately) + `28.36%` late assessment-row share caveat.
   - **Page 3:** `39,605,099` total clicks vs `10,093,730` inclusive Day-28 clicks (`<= 28`).
   - **Page 4:** Filter module `CCC` -> watch Advisor Roster & Intervention KPIs update dynamically (`KEEPFILTERS(TREATAS(...))`), click a Critical Risk student to inspect SHAP `top_reasons` + per-student `Student Day 28 Clicks`.
5. **Day-28 LightGBM + SHAP (`Aya` / ML Track):** Highlight `GroupKFold` (`id_student`), zero post-Day-28 leakage, threshold `0.40` (`Recall 0.7852–0.7853`, `ROC-AUC 0.8406`), and `>= 0.8299` subgroup AUC fairness.

---

## 2. Deep Technical Defense Q&A by Track

- **Q1 (Data Grain & SQL):** *Why aren't `studentInfo` rows `28,785`? Why did you separate 3 fact tables?*
  - **Answer:** A student can enroll in multiple modules/presentations (`32,593` enrollments across `28,785` students). Joining `FactEnrollment` (`32K`), `FactStudentAssessment` (`174K`), and `FactStudentActivity` (`10.65M`) flatly multiplies enrollments and inflates KPIs; Star Schema isolates each grain via conformed dimensions.
- **Q2 (ETL & Data Quality):** *Why did you NOT replace `"?"` assessment scores with `0` or deduplicate repeated rows in `studentVle.csv`?*
  - **Answer:** There are `173` missing scores (`?`) vs `329` genuine numeric zeros; replacing missing with `0` falsely drags mean recorded score below `75.80`. Likewise, `studentVle.csv` retains `39,605,099` real clicks even where composite attributes repeat.
- **Q3 (DAX & Semantic Model):** *How did you shrink the `.pbix` from `>150 MB` to `25.88 MB` without losing data, and why did Page 4 need `KEEPFILTERS(TREATAS(...))`?*
  - **Answer:** Removed unused high-cardinality `FactStudentActivity[ActivityKey]` (~`67.87 MB` dictionary bloat) while retaining all `10,655,280` rows, disabled Auto Date/Time hidden tables, and wrapped virtual `TREATAS` relationships inside `KEEPFILTERS(...)` so module slicers intersect cleanly instead of overriding visual context.
- **Q4 (ML Leakage & Evaluation):** *How did you guarantee zero data leakage in Day-28 predictions?*
  - **Answer:** Restricted both VLE clicks (`date <= 28`) and assessments (`assessments.date <= 28` & `date_submitted <= 28`), stripped `date_unregistration`/`final_result`, kept preprocessing inside `sklearn.pipeline.Pipeline`, and split via `GroupKFold(n_splits=5)` on `id_student` (`0` student overlap across folds).
- **Q5 (KPI Caveat & Ethics):** *Is `28.36%` an eligible-submission lateness rate, and does LightGBM assign student grades?*
  - **Answer:** `28.36%` (`49,318 / 173,912`) divides by all assessment fact rows (`Assessment Records`), so BI-47 explicitly qualifies it as *late assessment-row share*. And the ML model is strictly advisor **decision support**, never automated grading.

---

## 3. Final GitHub Release Checklist (`feature -> develop -> main`)

1. Open PR from Team Leader governance branch (`feature/mgmt-BI-48-55-final-deliverables` -> `develop`).
2. Note on **Code Owner Approval Policy**: Both `develop` and `main` enforce `required_approving_review_count: 1` + `require_code_owner_reviews: true` (`@mostafaelsonny`), and GitHub prevents a PR author from approving their own PR.
   - Option A: Have a teammate (`@ebrahim-hany2006`, `@Ayataha26`, etc.) open the `develop -> main` release PR so `@mostafaelsonny` approves cleanly as Code Owner.
   - Option B: Repository owner review/governance workflow directly in GitHub UI (`enforce_admins` is `false`, though keeping standard Code Owner PR audit trail via Option A is recommended).
3. Tag release (`v1.0.0`) after merge to `main`, archive `output/BI_Project_Student_Success_Analytics_Team.zip` + `05_Documentation_Report/Student_Success_Analytics_Final_Report.pdf` to faculty portal & backup USB/Drive, and capture submission receipt!
