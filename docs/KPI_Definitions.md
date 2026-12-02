# OULAD KPI Definitions

**Status:** Proposed for review by the project lead and Power BI owner. These definitions use the available OULAD files and should be approved before being treated as the team's final business rules.

## Counting rules

- **Enrollment grain:** one student in one module presentation, identified by `(code_module, code_presentation, id_student)`. An `id_student` can have more than one enrollment.
- **Enrollment denominator:** count eligible enrollment rows in the current filter context. For result rates, use enrollments with a populated `final_result`; the inspected OULAD file has a result for all 32,593 enrollment rows.
- **Unique students:** count distinct `id_student` values. This is a population-size measure, not the denominator for enrollment outcome rates.
- **Filter context:** calculate each KPI within the selected module, presentation, activity type, or other displayed group. Numerators and denominators must use the same filters and period.
- **Undefined rate:** show `N/A` when the denominator is zero. Do not replace an undefined rate with zero.

## Core KPIs (8 measures)

| KPI | Business question | Definition | OULAD result across all enrollments |
|---|---|---|---:|
| Total Enrollments | How many course-presentation registrations are in the selected group? | Count rows at `(code_module, code_presentation, id_student)`. | 32,593 |
| Unique Students | How many distinct people are represented in the selected group? | Distinct count of `id_student`. Recalculate distinct people in the current group; do not add unique-student counts across overlapping groups. | 28,785 |
| Pass Rate | What share of enrollments ended in Pass or Distinction? | `(Pass enrollments + Distinction enrollments) / enrollments with a final result × 100` | 47.20% |
| Failure Rate | What share of enrollments ended in Fail? | `Fail enrollments / enrollments with a final result × 100` | 21.64% |
| Withdrawal Rate | What share of enrollments ended in Withdrawn? | `Withdrawn enrollments / enrollments with a final result × 100` | 31.16% |
| Dropout & Failure Rate % | What share of enrollments ended in Fail or Withdrawn? | `(Fail enrollments + Withdrawn enrollments) / enrollments with a final result × 100` | 52.80% |
| Average Recorded Assessment Score | What is the mean of the assessment scores that were recorded? | `Sum of numeric score values / count of numeric score values` in the selected group. | 75.80 across 173,739 numeric scores; 173 source score values are `?`. |
| Total VLE Clicks by Activity Type | How many clicks were recorded for each VLE resource type? | Sum `studentVle.sum_click`, grouped by `vle.activity_type`. Join resource records using `id_site` and validate module/presentation. | 39,605,099 raw source clicks across all activity types |

## Missing scores and non-submissions

The `?` marker in `studentAssessment.score` means no score was recorded. Treat it as NULL, exclude it from the recorded-score average, and report the 173 missing scores separately. The full-file mean is 75.7995729, displayed as 75.80, over the 173,739 numeric scores. Do not convert missing scores to zero.

The absence of a `studentAssessment` row does not by itself prove that a student failed to submit an assessment. A non-submission rate requires a validated list of assessment-enrollment pairs that were actually expected, including eligibility rules for registration timing, withdrawal timing, and assessments with missing due dates. Until those rules are approved, do not publish a non-submission rate or assign zero for an absent row.

## Outcome rate reconciliation

For each displayed group, check that Pass Rate, Failure Rate, and Withdrawal Rate sum to 100%, allowing for rounding, when every enrollment has exactly one of the four source outcomes. Pass Rate combines `Pass` and `Distinction`, so these three KPIs form a complete partition. `Dropout & Failure Rate %` is a separate combined view of Fail and Withdrawn and must not be added to those three rates. In the inspected source, counts are Pass 12,361, Distinction 3,024, Fail 7,052, and Withdrawn 10,156. Their total equals 32,593 enrollments.

If a later data refresh includes a missing or unrecognized `final_result`, report that group as incomplete and investigate the source classification. Do not force the rates to 100% by reclassifying unknown results.

## VLE click quality note

The full activity file contains 10,655,280 rows and sums to 39,605,099 `sum_click`. Profiling found 787,170 repeated full rows and 2,195,960 repeated occurrences of the proposed key `(code_module, code_presentation, id_student, id_site, date)`. The total above is the sum of the supplied rows, including repeated rows. Do not deduplicate or impose a unique key until the source grain and ETL handling are agreed.

## Suggested additional measures

- **Missing Score Count:** count `studentAssessment` rows whose `score` is `?` or NULL. This is a data-quality measure, not a zero score.
- **Assessment Submission Rate:** consider only after the team validates the eligible assessment-enrollment population and its expected-submission rules.
