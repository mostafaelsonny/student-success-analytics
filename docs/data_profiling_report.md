# OULAD Data Profiling Report

**Owner:** Ebrahim — Data Analyst & Documentation Specialist  
**Purpose:** Share one verified view of the source tables, data quality, and join paths with the ETL, warehouse, BI, and ML workstreams.

## Scope and evidence

The seven OULAD CSV tables are `courses`, `assessments`, `vle`, `studentInfo`, `studentRegistration`, `studentAssessment`, and `studentVle`. All seven complete files are under `data/raw/`; `data/samples/sample_studentVle_10k.csv` remains available for quick pipeline testing. The complete activity file is 453,836,331 bytes. All seven tables were profiled for row counts and missing values. The full activity file was additionally checked for date/click ranges and orphan enrollment/resource keys.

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
| `studentVle.csv` (`data/raw/studentVle.csv`) | 10,655,280 | 6 | None | 787,170 repeated rows | 2,195,960 repeated proposed keys |

All seven row counts agree with the reference counts recorded in `data/raw/OULAD.names`, including the locally available full `studentVle.csv`.

## Quality findings and interpretation

1. **Missing values use `?`.** They are not ordinary empty CSV cells. Configure SSIS and downstream SQL loads to convert `?` to NULL before numeric/date conversion. Keep a way to distinguish “not recorded” from zero.
2. **Withdrawal is not the only meaning of missing unregistration date.** In OULAD, `date_unregistration = ?` indicates no recorded unregistration date; it is common for students who remained registered/completed. Do not replace it with zero. Cross-checking `studentRegistration` (10,072 non-missing `date_unregistration`) against `studentInfo` (10,156 `Withdrawn`) shows 93 `Withdrawn` enrollments with `date_unregistration = ?` and 9 enrollments with a recorded `date_unregistration` whose `final_result` is not `Withdrawn`. Always check `final_result` when deriving withdrawal status.
3. **Assessment schedule dates can be missing.** Eleven assessment rows have `date = ?`; preserve this as NULL and do not infer a due date without a documented rule.
4. **VLE calendar weeks are often unspecified.** 5,243 of 6,364 VLE resource rows have `week_from = ?` and `week_to = ?`. The associated `id_site` and `activity_type` remain populated in the inspected file.
5. **A small number of scores are missing.** The 173 `score = ?` rows must not be treated as zero or as a failed assessment.
6. **Full VLE activity file:** all 10,655,280 data rows parsed with six fields; no malformed or nonnumeric date/click rows and no missing values were observed. `date` ranges from `-25` to `269`; `sum_click` ranges from `1` to `6,977`, with total `39,605,099` clicks. A streaming 64-bit fingerprint scan found 787,170 repeated full rows and 2,195,960 rows repeating the proposed key `(code_module, code_presentation, id_student, id_site, date)`; counts are repeated occurrences beyond the first matching row/key. Fingerprint collisions are theoretically possible but negligibly likely at this volume. Treat these as records requiring source/grain review, not as permission to delete rows. Repeated keys can carry different `sum_click` values.
7. **Observed numeric checks:** module presentation lengths range from 234 to 269 days; non-missing assessment dates range from day 12 to 261; assessment weights range from 0 to 100 (including 14 decimal weights); available VLE week values range from 0 to 29; scores range from 0 to 100. Registration days range from `-322` to `167` and unregistration days range from `-365` to `444` relative to presentation start, reflecting early registration or activity outside the teaching window. These ranges are observations, not automatic error rules.
8. No exact duplicate rows were found in the six complete tables. The enrollment tables are unique on `(code_module, code_presentation, id_student)` and match 1-to-1 across all 32,593 rows; assessments are unique on `id_assessment`, and assessment submissions on `(id_assessment, id_student)`. Independent `id_assessment` and `id_student` references were found in their respective parent tables; validate the full enrollment composite key after resolving assessment module/presentation before claiming enrollment-level referential integrity.

## Enrollment grain, outcome baseline, and measures

The central analytical unit is an **enrollment**: one student in one module presentation, keyed by `(code_module, code_presentation, id_student)`. `studentInfo` and `studentRegistration` each have 32,593 rows at this grain, representing **28,785 unique `id_student` values**. `id_student` alone is not a row key because the same person can take different modules or presentations.

Repeated `studentInfo` records also show why the grain matters: `num_of_prev_attempts` differs across repeated student records in 1,474 cases, `studied_credits` in 1,199, and `age_band` in 73. These values belong with the enrollment. The inspected `gender`, `region`, `highest_education`, `imd_band`, and `disability` values were consistent across repeated records.

Observed `final_result` baseline distribution across the 32,593 enrollments:
- `Pass`: 12,361 (37.93%)
- `Withdrawn`: 10,156 (31.16%)
- `Fail`: 7,052 (21.64%)
- `Distinction`: 3,024 (9.28%)
- Combined `Fail + Withdrawn` (candidate at-risk baseline): **17,208 (52.8%)**

Useful measures include enrollment count, withdrawals/final-result categories, assessment score and submission timing, and daily resource clicks. Counts at different grains must not be added together: one enrollment may have multiple assessment submissions and many VLE interactions. For click totals, use `sum_click`; the number of rows is not the number of clicks.

## Proposed business problem

The repository frames the project as an education student-success and early-warning system. The business question is: **Which enrolled students are at risk of failing or withdrawing, early enough for an advisor to offer support?** Existing team notes propose a day-28 prediction cutoff and a target that groups `Fail` and `Withdrawn` as the at-risk outcome. That choice should be confirmed by the team before it is treated as a final business definition. Exclude information recorded after day 28 from the model features to avoid future-data leakage. The descriptive dashboard can also report final outcomes and engagement across the full presentation, clearly separated from early-warning features.

## Handoff notes

- **Aya / SSIS:** parse `?` to NULL; retain integer day offsets; preserve source files and log rejected conversions. Full-volume profiling confirmed 10,655,280 `studentVle` rows, no missing values or orphan enrollment/resource references, date range -25 to 269, and 39,605,099 total clicks. Review the 787,170 repeated full rows and 2,195,960 repeated proposed keys with the source grain before loading or deduplicating.
- **Monzer / warehouse:** use the enrollment composite key for the enrollment fact and as the bridge grain. Keep assessment and activity facts at their own lower grains. Avoid storing `num_of_prev_attempts`, `studied_credits`, or `age_band` only in `DimStudent` keyed by `id_student`; they vary by enrollment. Align documentation to the actual SQL names `StudentAnalytics_DW`, `DimAssessment.date_due`, and `date_relative` in `stg.studentVle` / `FactStudentActivity`.
- **Febronio / ML:** use `final_result` as the candidate outcome source, and observe the day-28 feature cutoff. Avoid treating missing scores as zero.
- **Rovan / Power BI:** label enrollment counts distinctly from unique student counts; avoid double-counting enrollments when joining one-to-many assessment or activity facts.

## Limitations and next profiling pass

This is a local-source audit of the files present in the project directory. The full `studentVle.csv` under `data/raw/` was profiled for row count, missing values, date/click ranges, duplicate fingerprints, and enrollment/resource references. Review the repeated activity rows with the source/ETL owner before imposing a unique constraint, aggregating, or deduplicating them. The large file remains excluded from Git by the existing `.gitignore` rule.

## Source

OULAD source notes bundled with the project: [`data/raw/OULAD.names`](../data/raw/OULAD.names). Dataset owner: The Open University. Dataset description and reference counts in this report are attributed to that bundled source documentation.
