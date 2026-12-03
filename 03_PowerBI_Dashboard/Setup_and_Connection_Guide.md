# ⚙️ Power BI Desktop Setup & SQL Server Connection Guide (`BI-04`)

- **Owner:** Rovan Rafaat (`Power BI Developer & DAX Specialist`)
- **Target File:** `03_PowerBI_Dashboard/Dashboard_v0.1.pbix` (evolving to `StudentSuccess_BI_Final.pbix`)

---

## 1. Storage & Connection Strategy: Import Mode

Power BI connects to SQL Server using **Import Mode** rather than DirectQuery because:
1. **DAX Performance & VertiPaq Compression:** High-speed in-memory aggregations across 32,593 enrollments and 10.65M VLE activity rows.
2. **Full DAX Support:** Unlocks all DAX functions, calculated tables/measures, and fast cross-filtering without SQL round-trip latency during live demos.
3. **Portable Grading Deliverable:** The saved `.pbix` file embeds the compressed data model so reviewers and instructors can open and interact with all 4 pages offline without requiring live SQL Server access.

---

## 2. SQL Server Connection Parameters

Aligned with `01_DataWarehouse_SQL/DDL/01_create_database.sql` and `02_ETL_SSIS/Config/connections.template.json`:

- **Connector:** `Get Data` ➔ `Database` ➔ `SQL Server database`
- **Server:** `localhost` *(or the team's shared SQL Server instance)*
- **Database:** `StudentAnalytics_DW`
- **Data Connectivity Mode:** `Import`
- **Authentication:** Windows (`Use my current credentials`)
- **Power Query Rule:** Per project requirements, **all ETL cleaning and transformations belong in SSIS**, not Power Query. Power Query should only select approved tables/views and remove unused surrogate keys (such as `FactStudentActivity[ActivityKey]`) to keep `.pbix` memory usage and file size optimal (`< 50 MB` for GitHub CI compliance).

---

## 3. Enterprise Theme Setup

Import the standardized color palette before building visuals:
- `View` ➔ `Themes` ➔ `Browse for themes` ➔ select `03_PowerBI_Dashboard/Templates/visual_theme_palette.json` (`StudentAnalyticsEnterpriseLight`).

---

## 4. Star Schema Relationship Rules (Model View)

- **Dimensions (`1`) ➔ Facts (`*`):**
  - `DimStudent[StudentKey]` ➔ `FactEnrollment[StudentKey]`, `FactStudentAssessment[StudentKey]`, `FactStudentActivity[StudentKey]`
  - `DimCourse[CourseKey]` ➔ `FactEnrollment[CourseKey]`, `FactStudentAssessment[CourseKey]`, `FactStudentActivity[CourseKey]`
  - `DimAssessment[AssessmentKey]` ➔ `FactStudentAssessment[AssessmentKey]`
  - `DimVleResource[VleResourceKey]` ➔ `FactStudentActivity[VleResourceKey]`
- **Cross-filter direction:** **Single** (`Dimension -> Fact`) on all relationships.
- **No Fact-to-Fact joins:** Never join `FactStudentAssessment` directly to `FactStudentActivity`.
- **No ambiguous filter paths:** Do not activate secondary relationships between `DimCourse` and `DimAssessment` / `DimVleResource` if `DimCourse` already filters the Fact tables directly.
- **Hidden technical columns:** Hide all `*Key` surrogate columns (`StudentKey`, `CourseKey`, `AssessmentKey`, `VleResourceKey`, `EnrollmentKey`, `StudentAssessmentKey`, `ActivityKey`) from Report View.

---

## 5. Local Verification Checklist (`Dashboard_v0.1.pbix`)

- [x] SQL Server (`localhost` / `MSSQLSERVER`) verified running and `StudentAnalytics_DW` schema initialized via `01_DataWarehouse_SQL/DDL/*.sql` (7 tables: `DimStudent`, `DimCourse`, `DimAssessment`, `DimVleResource`, `FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`).
- [x] Opened Power BI Desktop locally, imported `visual_theme_palette.json` (`StudentAnalyticsEnterpriseLight`), connected to `localhost` / `StudentAnalytics_DW` (Import Mode) with all 7 tables loaded, and saved `03_PowerBI_Dashboard/Dashboard_v0.1.pbix` (`92,738` bytes, `< 50 MB`).
