# DAX Calculations Dictionary

**Report:** `StudentSuccess_BI_Final.pbix` (`25.88 MB`)  
**Measure source:** `DAX_Measures/01_core_measures.dax`  
**Status:** Verified (`BI-45` passed). Both the DAX source file and final PBIX semantic model contain all **43 measures** across the 4 report pages.

## Model and filter behavior

- Enrollment grain is one student in one module presentation (`FactEnrollment` row; represented by `StudentKey` + `CourseKey`).
- Outcome rates use enrollments with a populated `final_result`. In this warehouse, `final_result` is required and every row is one of Pass, Distinction, Fail, or Withdrawn.
- `Unique Students` is a distinct count in the current filter context; counts from separate module or presentation groups must not be added because a student may occur in more than one group.
- Recorded-score averages exclude missing `score` values. Missing scores are reported separately and are not treated as zero.
- VLE activity preserves source rows, including repeated source rows. `Total Clicks` is a sum of supplied activity rows and follows the project's click-conservation rule.
- `ML_Predictions` is disconnected from the star schema in the current PBIX. Prediction measures explicitly transfer selected student, module, and presentation values with `TREATAS`.

## Enrollment and outcome measures

| Measure | Calculation and interpretation |
|---|---|
| `Total Enrollments` | Counts rows in `FactEnrollment`; the number of student-module-presentation registrations in the current filter context. |
| `Unique Students` | Distinct count of `FactEnrollment[StudentKey]`; current-context population size, not an additive group count. |
| `Enrollments with Result` | Counts enrollment rows with a nonblank `final_result`; denominator for outcome rates. |
| `Passed Enrollments` | Counts rows with `final_result` Pass or Distinction. |
| `Failed Enrollments` | Counts rows with `final_result` Fail. |
| `Withdrawn Enrollments` | Counts rows with `final_result` Withdrawn. |
| `Pass Rate %` | `Passed Enrollments / Enrollments with Result`. |
| `Failure Rate %` | `Failed Enrollments / Enrollments with Result`. |
| `Withdrawal Rate %` | `Withdrawn Enrollments / Enrollments with Result`. |
| `Dropout & Failure Rate %` | `(Failed Enrollments + Withdrawn Enrollments) / Enrollments with Result`. This is a combined view and must not be added to Pass, Failure, or Withdrawal rates. |

## Assessment measures

| Measure | Calculation and interpretation |
|---|---|
| `Assessment Records` | Counts rows in `FactStudentAssessment`. This is the number of assessment fact rows, not a validated expected-submission denominator. |
| `Average Recorded Assessment Score` | Average of numeric `FactStudentAssessment[score]`; blanks/missing scores are excluded. |
| `Average Weighted Assessment Score` | Average of ETL-calculated `weighted_score` values; each value is score × assessment weight / 100. |
| `Missing Assessment Scores` | Counts assessment rows where `is_missing_score` is TRUE. Missing values are a data-quality count, not zero scores. |
| `Late Assessments` | Counts rows where `is_submitted_late` is TRUE. A late-submission rate still needs a validated eligible assessment denominator. |

## VLE engagement measures

| Measure | Calculation and interpretation |
|---|---|
| `Total Clicks` | Sum of `FactStudentActivity[sum_click]` over supplied fact rows. |
| `Early Clicks` | `Total Clicks` filtered to `is_before_day_0` TRUE. |
| `Day 28 Clicks` | `Total Clicks` filtered to `is_before_day_28` TRUE. Confirm the flag's exact inclusive/exclusive boundary against the feature specification before final publication. |
| `Active VLE Students` | Distinct count of `FactStudentActivity[StudentKey]`. |
| `Active Learning Days` | Distinct count of `FactStudentActivity[date_relative]` in the current context. This is distinct relative-day values, not a count of student-days. |
| `Clicks per Active Student` | `Total Clicks / Active VLE Students`; undefined when no active students are in context. |
| `Average Clicks per Enrollment` | `Total Clicks / Total Enrollments`; compares supplied activity volume with enrollment count in the selected module/presentation context. |
| `Day 28 Clicks - Pass / Distinction / Fail / Withdrawn` | Day-28 click total for the distinct `(StudentKey, CourseKey)` pairs in the named final-result group. Uses paired keys via `TREATAS` to avoid a student/course cross-product. |

## Prediction and intervention measures

| Measure | Calculation and interpretation |
|---|---|
| `Total Predictions` | Counts `ML_Predictions` rows after applying current `DimStudent[id_student]`, `DimCourse[code_module]`, and `DimCourse[code_presentation]` filters through `TREATAS`. |
| `At-Risk Predictions` | Counts prediction rows where `predicted_class` is `At-Risk`, using the same transferred dimension filters. |
| `Intervention Caseload` | Counts prediction rows where `requires_intervention` is TRUE, using the same transferred dimension filters. The current SSMS reconciliation returned 17,955. |
| `Critical Risk Students` | Counts prediction rows with `risk_tier` equal to `Critical Risk`, using the same transferred dimension filters. |
| `Moderate Risk Students` | Counts prediction rows with `risk_tier` equal to `Moderate Risk`, using the same transferred dimension filters. |
| `Safe / Low Risk Students` | Counts prediction rows with `risk_tier` equal to `Safe / Low Risk`, using the same transferred dimension filters. |
| `Average Risk Probability` | Average `risk_probability` over prediction rows in the transferred student/module/presentation filter context. |
| `Risk Rate %` | `At-Risk Predictions / Total Predictions`; undefined when there are no prediction rows. |
| `Intervention Rate %` | `Intervention Caseload / Total Predictions`; undefined when there are no prediction rows. |

## Current reconciliation snapshot

The SSMS result supplied by the project owner reconciles these full-population values:

- Enrollments: 32,593; unique students: 28,785.
- Pass rate: 47.2034%; failure rate: 21.6365%; withdrawal rate: 31.1601%; combined dropout and failure: 52.7966%.
- Average recorded assessment score: 75.7996; missing assessment scores: 173.
- Total VLE clicks: 39,605,099.
- ML predictions: 32,593; intervention caseload: 17,955.
- Invalid risk probabilities: 0; predictions not at cutoff day 28: 0.

These values are full-data reconciliation checks. Page-level and module-level filter behavior still requires BI-45 validation.

## Cross-filtered & added analytical measures (43 total)

All 43 measures are active in `StudentSuccess_BI_Final.pbix` and `DAX_Measures/01_core_measures.dax`. The following measures complete the `BI-10` / `BI-45` specifications cleanly without breaking single-directional Star Schema filtering:

- `Late Submission Rate %`: `DIVIDE([Late Assessments], [Assessment Records])`.
- `Outcome Avg Assessment Score`: `TREATAS`-bridged average recorded score by `(StudentKey, CourseKey)` across `FactEnrollment[final_result]`.
- `Outcome Late Submission Rate %`: `TREATAS`-bridged late submission rate by `(StudentKey, CourseKey)` across `FactEnrollment[final_result]`.
- `Avg Day 28 Clicks per Enrollment`: `DIVIDE([Day 28 Clicks], [Total Enrollments])`.
- `Outcome Clicks`: `TREATAS`-bridged total VLE clicks across `FactEnrollment[final_result]` (`Distinction`, `Pass`, `Fail`, `Withdrawn`).
- `Outcome Avg Clicks per Enrollment`: `DIVIDE([Outcome Clicks], [Total Enrollments])`.
- `Outcome Avg Day 28 Clicks`: `TREATAS`-bridged Day-28 clicks per enrollment across `FactEnrollment[final_result]`.
- `Student Day 28 Clicks`: `TREATAS`-bridged per-student Day-28 click total for `ML_Predictions` Advisor Roster rows (`id_student`, `code_module`, `code_presentation`).
- `Total Predictions` & `Average Risk Probability`: Updated with `KEEPFILTERS(TREATAS(...))` so direct `ML_Predictions` charts/slicers and `DimCourse`/`DimStudent` slicers compose cleanly.
