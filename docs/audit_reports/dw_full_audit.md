# BI-23: Data Warehouse Reconciliation & Preliminary Findings

- **Owner:** Ebrahim — Data Analyst & Documentation Specialist
- **Task:** BI-23 — Full Data Warehouse Audit & Preliminary Findings
- **Scope:** Profile all seven OULAD source files, calculate the BI-23 baseline KPIs and preliminary findings, and prepare the checks needed to compare those figures with the warehouse and dashboard.
- **Counting grain:** One enrollment is `(code_module, code_presentation, id_student)`. A student may have multiple enrollments.
- **Verification basis:** Source CSV figures below were recalculated directly from all seven files in `data/raw/`, including the full `studentVle.csv`. Staging results use the pre-BI-23 reports BI-13 and BI-19. BI-14/BI-20 warehouse work and BI-21 KPI definitions are considered only as prior task context. No post-BI-23 reports, query results or dashboard deliverables are used here.

## 1. Source-to-warehouse reconciliation

| Source | Rows in raw CSV | Staging rows reported before BI-23 | DW comparison available before BI-23 |
|---|---:|---:|---|
| `courses.csv` → `dbo.DimCourse` | 22 | 22 (BI-13) | No saved result found |
| `assessments.csv` → `dbo.DimAssessment` | 206 | 206 (BI-13) | No saved result found |
| `vle.csv` → `dbo.DimVleResource` | 6,364 | 6,364 (BI-13) | No saved result found |
| `studentInfo.csv` → `dbo.FactEnrollment` | 32,593 | 32,593 (BI-13) | No saved result found |
| Unique students → `dbo.DimStudent` | 28,785 | Not applicable (dimension grain) | No saved result found |
| `studentRegistration.csv` → `dbo.FactEnrollment` | 32,593 | 32,593 (BI-19) | No saved result found |
| `studentAssessment.csv` → `dbo.FactStudentAssessment` | 173,912 | 173,912 (BI-13) | No saved result found |
| `studentVle.csv` → `dbo.FactStudentActivity` | 10,655,280 | 10,655,280 (BI-19) | No saved result found |

BI-13 and BI-19 document matching CSV-to-staging counts for all seven sources and preserve 39,605,099 source clicks in staging. BI-14/BI-20 describe the Star Schema load and join-integrity work, but the pre-BI-23 artifacts reviewed here do not include saved SQL output proving final DW counts or orphan totals. The raw-to-staging match is documented; the final DW comparison remains open in this BI-23 scope.

### Source checks and data-quality notes

| Check | Recalculated source result | Interpretation |
|---|---:|---|
| Enrollment rows / unique students | 32,593 / 28,785 | Use enrollment as the analysis denominator; do not count a student only once when calculating course outcomes. |
| Registration composite keys absent from `studentInfo` | 0 | The two files reconcile on `(code_module, code_presentation, id_student)`. |
| `studentAssessment` rows / missing `score` / numeric scores | 173,912 / 173 / 173,739 | A missing score is not a zero. The ordinary mean of recorded numeric scores is 75.80. |
| `studentVle` rows / total clicks | 10,655,280 / 39,605,099 | Full local source file was scanned; do not deduplicate source activity rows during this audit. |
| `studentVle.date` range | -25 to 269 | Negative relative days exist before day 0. |
| VLE clicks dated before day 0 | 2,147,947 | Source-derived value; negative relative days occur before the course start. |
| VLE clicks dated `date <= 28` | 10,093,730 | Source-derived preliminary early-window total; includes pre-day-0 clicks. |
| Orphan activity enrollment keys / resource keys | 0 / 0 | Checked against `studentInfo` enrollment keys and `vle` resource keys. |

Repeated activity rows or repeated combinations at a proposed activity key are not grounds for deleting clicks. Retain every raw `studentVle` row and its `sum_click`; assess duplicate constraints only against the activity grain explicitly chosen in the warehouse schema.

## 2. Outcome KPI reconciliation

All percentages use 32,593 enrollments unless the report is filtered to a course or presentation. The four source outcomes cover the full cohort:

| `final_result` | Enrollments | Rate |
|---|---:|---:|
| Pass | 12,361 | 37.93% |
| Distinction | 3,024 | 9.28% |
| Fail | 7,052 | 21.64% |
| Withdrawn | 10,156 | 31.16% |
| **Total** | **32,593** | **100.00%** |

Therefore the source-derived baselines for the BI-21 measures are: `Pass Rate` (Pass + Distinction) 47.20%, `Failure Rate` 21.64%, and `Withdrawal Rate` 31.16%. Fail + Withdrawn is 52.80% as a combined descriptive grouping, not a fourth mutually exclusive outcome category.

Assessment score reconciliation: the mean is 75.80 across 173,739 recorded numeric scores; 173 missing scores are excluded, not converted to zero. The raw source contains 329 genuine zero scores. This is the simple mean of recorded assessment scores.

## 3. Preliminary analytical findings

### Course modules

| Module | Enrollments | Fail | Withdrawn | Fail + Withdrawn | VLE clicks |
|---|---:|---:|---:|---:|---:|
| AAA | 748 | 12.17% | 16.84% | 29.01% | 1,246,652 |
| BBB | 7,909 | 22.34% | 30.19% | 52.54% | 5,234,176 |
| CCC | 4,434 | 17.61% | 44.54% | 62.16% | 4,682,149 |
| DDD | 6,272 | 22.51% | 35.87% | 58.39% | 5,530,089 |
| EEE | 2,934 | 19.15% | 24.61% | 43.76% | 3,984,227 |
| FFF | 7,762 | 22.04% | 30.96% | 53.00% | 17,593,922 |
| GGG | 2,534 | 28.73% | 11.52% | 40.25% | 1,333,884 |

GGG has the highest Fail rate (28.73%), while AAA has the lowest (12.17%). CCC has the highest combined Fail/Withdrawn rate (62.16%), driven mainly by its 44.54% Withdrawal rate. FFF has the most activity clicks, but click volume alone does not indicate better learning or success. Module sizes differ, so compare rates alongside enrollment counts.

### Presentation B vs. J

| Presentation suffix | Enrollments | Pass + Distinction | Fail | Withdrawn | Fail + Withdrawn |
|---|---:|---:|---:|---:|---:|
| B | 12,488 | 43.67% | 24.62% | 31.72% | 56.34% |
| J | 20,105 | 49.40% | 19.79% | 30.81% | 50.60% |

Presentation J has a 5.73 percentage-point higher Pass + Distinction rate and a 5.74 percentage-point lower combined Fail + Withdrawn rate in this dataset. This is a descriptive comparison; it does not establish that presentation timing caused the difference.

### Early VLE engagement and withdrawal

Across the 32,593 enrollments, 3,801 have no VLE clicks on or before relative day 28 (where “through day 28” means `date <= 28`, including negative days). A simple low-engagement cut at 47 clicks or fewer captures 8,165 enrollments; 4,818 are Withdrawn (59.01%). The cohort-wide withdrawal rate is 31.16%. This is an association useful for further analysis, not evidence that low clicks cause withdrawal. It should be interpreted with assessment activity, course, presentation and the model's Day-28 cutoff in view.

## 4. Join and aggregation safeguards

- Keep `FactEnrollment` at `(code_module, code_presentation, id_student)` grain. Do not use distinct `id_student` as the denominator for course-outcome rates.
- Before joining activity or assessment detail to enrollment outcomes, aggregate the detail to the enrollment key. Joining both raw detail facts together first can multiply rows and inflate clicks or assessment counts.
- Join `studentVle` to `vle` on `(code_module, code_presentation, id_site)` and preserve the original click records. Aggregate `sum_click` for metrics.
- Keep missing scores separate from genuine zero scores. The 173 `?` values are missing; 329 source rows contain a real score of zero.
- The preliminary early-engagement window used here is `date <= 28`, including `date < 0`. Label it as this analysis window, not as a dashboard result.

## 5. BI-21 KPI baseline and handoff

BI-21 defines the expected measures as total enrollments, Pass Rate, Failure Rate, Withdrawal Rate and Average Score. Recalculation from the raw data gives 32,593 enrollments, 47.20% Pass (Pass + Distinction), 21.64% Fail, 31.16% Withdrawn and an average recorded assessment score of 75.80. These values are the source-side baseline for the dashboard measures. The pre-BI-23 artifacts reviewed here do not include saved BI-21 dashboard values or Power BI-versus-SQL comparison results, so this report does not claim that cross-system check passed.

### Open verification items

1. Run and save the BI-14/BI-20 warehouse count and orphan-check results for comparison with the source and staging counts above.
2. Record the BI-21 Power BI measure values and compare them with the source and SQL baselines using the same enrollment grain and filters.

## Sources

- Raw OULAD CSVs: `data/raw/` (all seven files; full `studentVle.csv` was available locally for the scan).
- OULAD source CSVs: `data/raw/`.
- Pre-BI-23 staging reconciliation: `02_ETL_SSIS/Documentation/BI-13_Core_Staging_Reconciliation.md` and `BI-19_Heavy_Dataset_Reconciliation.md`.
- Pre-BI-23 warehouse work: BI-14 and BI-20 SQL Server/Star Schema task outputs; saved query results were not found in the artifacts reviewed.
- BI-21 KPI definitions: total enrollments, Pass Rate, Failure Rate, Withdrawal Rate and Average Score.
