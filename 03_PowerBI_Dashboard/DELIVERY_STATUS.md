# Power BI delivery status

Updated: 2026-12-05

## Final report deliverable (`StudentSuccess_BI_Final.pbix`)

- `StudentSuccess_BI_Final.pbix` (`25.88 MB` / `27,137,854` bytes) is built, refreshed against `.\SQLEXPRESS / StudentAnalytics_DW`, and verified well below GitHub CI's `50 MB` limit (`FactStudentActivity[ActivityKey]` removed via Power Query `Table.RemoveColumns`; Auto Date/Time disabled cleanly).
- All **43 DAX measures** (`35` base measures + `8` cross-filtered `TREATAS` and rate measures including `Late Submission Rate %`, `Outcome Avg Assessment Score`, `Outcome Late Submission Rate %`, `Outcome Clicks`, `Outcome Avg Clicks per Enrollment`, `Outcome Avg Day 28 Clicks`, `Avg Day 28 Clicks per Enrollment`, and `Student Day 28 Clicks`) are synchronized between `DAX_Measures/01_core_measures.dax` and `StudentSuccess_BI_Final.pbix`.
- All **4 report pages (`1920x1080`, `87 visuals`)** are implemented cleanly using the `StudentAnalyticsEnterpriseLight` theme (`Templates/visual_theme_palette.json`), unified header/page-navigation buttons, `Reset All Filters` (`ClearAllSlicers`) action button, and synced course/presentation slicers (`Pages 1–3`):
  1. `Executive Overview` (`23 visuals`)
  2. `Academic Performance` (`21 visuals`)
  3. `Student Engagement` (`22 visuals`)
  4. `Early Warning` (`21 visuals`, including Advisor Decision-Support Notice, module mix charts, and sorted operational intervention roster with fixed per-student `Student Day 28 Clicks` and SHAP `top_reasons`).
- The empty hidden `Advisor Roster` page has been removed.

## BI-45 Live DAX Reconciliation & Verification

- Reconciled directly against live Power BI Analysis Services engine (`Data Source=localhost:55910`, `CompatibilityLevel: 1606`) on `2026-12-05`:
  - `Total Enrollments = 32,593` | `Unique Students = 28,785` | `Pass Rate % = 47.2034%` | `Failure Rate % = 21.6365%` | `Withdrawal Rate % = 31.1601%` | `Dropout & Failure Rate % = 52.7966%`.
  - `Assessment Records = 173,912` | `Average Recorded Assessment Score = 75.7996` | `Average Weighted Assessment Score = 9.0976` | `Missing Assessment Scores = 173` | `Late Assessments = 49,318` (`28.3580%`).
  - `Total Clicks = 39,605,099` | `Early Clicks = 2,147,947` | `Day 28 Clicks = 10,093,730` | `Active VLE Students = 26,074` | `Active Learning Days = 295`.
  - `Total Predictions = 32,593` | `Intervention Caseload = 17,955` (`55.0885%`) | `Critical Risk = 9,635` | `Moderate Risk = 8,320` | `Safe / Low Risk = 14,638` | `Average Risk Probability = 51.1344%`.
  - Cross-module reconciliation (`AAA`–`GGG`) passed 100% across Enrollments, Assessments, Clicks, and ML Predictions (`KEEPFILTERS(TREATAS(...))` verified); `Student Day 28 Clicks` verified per student row (`6` to `331` clicks).

## Screenshots & Final Package Sign-Off

- Exported and rendered all 4 genuine `1920x1080` page captures into `Screenshots/`:
  - `Screenshots/Page_1_Executive_Overview.png`
  - `Screenshots/Page_2_Academic_Performance.png`
  - `Screenshots/Page_3_Student_Engagement.png`
  - `Screenshots/Page_4_Early_Warning.png`
- Visually inspected all 4 PNGs: semantic color encoding, unclipped KPI/matrix layouts, and module-level risk/outcome stratification verified cleanly.
- Status: **Ready for final integration (`BI-15`, `BI-21`, `BI-27`, `BI-33`, `BI-39`, `BI-45`, `BI-51` & `BI-36` complete).**
