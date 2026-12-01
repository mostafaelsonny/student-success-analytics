# OULAD Data Profiling Report

**Owner:** Ebrahim — Data Analyst & Documentation Specialist  
**Purpose:** Share one verified view of the source tables, data quality, and join paths with the ETL, warehouse, BI, and ML workstreams.

## Scope and evidence

The seven OULAD CSV tables are `courses`, `assessments`, `vle`, `studentInfo`, `studentRegistration`, `studentAssessment`, and `studentVle`. The checked-out project contains the first six complete CSVs and `data/samples/sample_studentVle_10k.csv`; it does **not** contain `data/raw/studentVle.csv`. Therefore, counts and quality results below are complete for six tables and sample-only for studentVle. Do not treat the sample's measurements as full-table measurements.

The files were inspected locally with PowerShell CSV parsing. Empty strings and the source missing-value marker `?` were counted as missing. Exact duplicate rows and candidate natural-key duplicates were counted separately. `OULAD.names` and the project notes supplied the source field meanings and expected reference counts. No source files were changed.

## Profile summary

| Source table | Rows inspected | Columns | Missing values by column | Exact duplicate rows | Candidate key duplicates |
|---|---:|---:|---|---:|---:|
| `courses.csv` | 22 | 3 | None | 0 | 0 (`code_module`, `code_presentation`) |
| `assessments.csv` | 206 | 6 | `date`: 11 (`?`) | 0 | 0 (`id_assessment`) |
| `vle.csv` | 6,364 | 6 | `week_from`: 5,243 (`?`); `week_to`: 5,243 (`?`) | 0 | 0 (`id_site`) |
| `studentInfo.csv` | 32,593 | 12 | `imd_band`: 1,111 (`?`) | 0 | 0 (enrollment key) |
| `studentRegistration.csv` | 32,593 | 5 | `date_registration`: 45 (`?`); `date_unregistration`: 22,521 (`?`) | 0 | 0 (enrollment key) |
| `studentAssessment.csv` | 173,912 | 5 | `score`: 173 (`?`) | 0 | 0 (`id_assessment`, `id_student`) |
| `studentVle.csv` (sample only) | 10,000 | 6 | None observed | 202 | 958 (`code_module`, `code_presentation`, `id_student`, `id_site`, `date`) |

The complete-table row counts agree with the reference counts recorded in `data/raw/OULAD.names`. The published description gives 10,655,280 rows for the complete studentVle table, but that count was **not** verified against a local full file during this profiling run.

## Quality findings and interpretation

1. **Missing values use `?`.** They are not ordinary empty CSV cells. Configure SSIS and downstream SQL loads to convert `?` to NULL before numeric/date conversion. Keep a way to distinguish “not recorded” from zero.
2. **Withdrawal is not the only meaning of missing unregistration date.** In OULAD, `date_unregistration = ?` indicates no recorded unregistration date; it is common for students who remained registered/completed. Do not replace it with zero. Cross-checking `studentRegistration` (10,072 non-missing `date_unregistration`) against `studentInfo` (10,156 `Withdrawn`) shows 93 `Withdrawn` enrollments with `date_unregistration = ?` and 9 enrollments with a recorded `date_unregistration` whose `final_result` is not `Withdrawn`. Always check `final_result` when deriving withdrawal status.
3. **Assessment schedule dates can be missing.** Eleven assessment rows have `date = ?`; preserve this as NULL and do not infer a due date without a documented rule.
4. **VLE calendar weeks are often unspecified.** 5,243 of 6,364 VLE resource rows have `week_from = ?` and `week_to = ?`. The associated `id_site` and `activity_type` remain populated in the inspected file.
5. **A small number of scores are missing.** The 173 `score = ?` rows must not be treated as zero or as a failed assessment.
6. **The sample has repeated interaction keys.** Besides 202 exact duplicate rows, 958 rows in the 10k sample share the proposed natural key when `sum_click` is excluded. This finding applies only to this sample. Before enforcing uniqueness or deduplicating a full load, inspect source behavior and aggregate only under an agreed rule; never silently discard clicks.
7. **Observed numeric checks:** module presentation lengths range from 234 to 269 days; non-missing assessment dates range from day 12 to 261; assessment weights range from 0 to 100 (including 14 decimal weights); available VLE week values range from 0 to 29; scores range from 0 to 100. Registration days range from `-322` to `167` and unregistration days range from `-365` to `444` relative to presentation start, reflecting early registration or activity outside the teaching window. These ranges are observations, not automatic error rules.
8. No exact duplicate rows were found in the six complete tables. The enrollment tables are unique on `(code_module, code_presentation, id_student)` and match 1-to-1 across all 32,593 rows; assessments are unique on `id_assessment`, and assessment submissions on `(id_assessment, id_student)` with zero orphan `id_assessment` or `id_student` keys against `assessments` and `studentInfo`.

## Enrollment grain, outcome baseline, and measures

The central analytical unit is an **enrollment**: one student in one module presentation, keyed by `(code_module, code_presentation, id_student)`. `studentInfo` and `studentRegistration` each have 32,593 rows at this grain, representing **28,785 unique `id_student` values**. `id_student` alone is not a row key because the same person can take different modules or presentations.

Observed `final_result` baseline distribution across the 32,593 enrollments:
- `Pass`: 12,361 (37.9%)
- `Withdrawn`: 10,156 (31.2%)
- `Fail`: 7,052 (21.6%)
- `Distinction`: 3,024 (9.3%)
- Combined `Fail + Withdrawn` (candidate at-risk baseline): **17,208 (52.8%)**

Useful measures include enrollment count, withdrawals/final-result categories, assessment score and submission timing, and daily resource clicks. Counts at different grains must not be added together: one enrollment may have multiple assessment submissions and many VLE interactions. For click totals, use `sum_click`; the number of rows is not the number of clicks.

## Proposed business problem

The repository frames the project as an education student-success and early-warning system. The business question is: **Which enrolled students are at risk of failing or withdrawing, early enough for an advisor to offer support?** Existing team notes propose a day-28 prediction cutoff and a target that groups `Fail` and `Withdrawn` as the at-risk outcome. That choice should be confirmed by the team before it is treated as a final business definition. Exclude information recorded after day 28 from the model features to avoid future-data leakage. The descriptive dashboard can also report final outcomes and engagement across the full presentation, clearly separated from early-warning features.

## Handoff notes

- **Aya / SSIS:** parse `?` to NULL; retain integer day offsets; preserve source files and log rejected conversions. Full `studentVle.csv` is needed for complete-volume profiling and load reconciliation.
- **Monzer / warehouse:** use the enrollment composite key for the enrollment fact and as the bridge grain. Keep assessment and activity facts at their own lower grains.
- **Febronio / ML:** use `final_result` as the candidate outcome source, and observe the day-28 feature cutoff. Avoid treating missing scores as zero.
- **Rovan / Power BI:** label enrollment counts distinctly from unique student counts; avoid double-counting enrollments when joining one-to-many assessment or activity facts.

## Limitations and next profiling pass

This is a local-source audit of the files present in the project directory. The full `studentVle.csv` is absent here, so its actual row count, nulls, duplicates, click distribution, and referential integrity remain unverified. The 10k sample is useful for pipeline smoke checks only. Once the complete file is available, repeat the same checks on the full file and reconcile the loaded row count to 10,655,280 before sign-off.

## Source

OULAD source notes bundled with the project: [`data/raw/OULAD.names`](../data/raw/OULAD.names). Dataset owner: The Open University. Dataset description and reference counts in this report are attributed to that bundled source documentation.
