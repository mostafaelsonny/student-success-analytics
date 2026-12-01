# OULAD Data Dictionary

This dictionary covers all 43 source columns across the seven OULAD tables. “Type” describes the source meaning/type from `OULAD.names`; CSV parsers commonly read every field as text, so ETL should cast only after handling `?` as NULL. Day fields are relative to the start of a module presentation, not calendar dates.

## File format, encoding, and SSIS sizing notes

- **Encoding and delimiters (inspected CSVs):** All six complete CSV files and the 10k `studentVle` sample use pure ASCII / UTF-8 without a BOM (0 non-ASCII bytes observed), comma `,` column delimiters, and double quotes `"` as text qualifiers around every field. Configure SSIS Flat File Connection Managers with UTF-8/ASCII code page, `,` delimiter, and `"` text qualifier, and convert literal `?` strings to `NULL` before numeric casting.
- **Numeric precision note:** `assessments.weight` contains 14 non-integer decimal values in the inspected file despite being described as integer in `OULAD.names`; map it to `DECIMAL(5,2)` rather than `INT`. Non-missing `studentAssessment.score` values are whole integers in `0–100` (`DECIMAL(5,2)` or `INT` are both safe).
- **Observed maximum string lengths (inspected CSVs):** `code_module` (3), `code_presentation` (5), `assessment_type` (4), `activity_type` (14), `gender` (1), `region` (20), `highest_education` (27), `imd_band` (7), `age_band` (5), `disability` (1), `final_result` (11). Leave comfortable SQL buffer lengths (e.g., `NVARCHAR(20)`–`NVARCHAR(100)`) in staging/dimension tables.

## `courses.csv` — 22 rows, 3 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `code_module` | Nominal / text | Module identifier. | Required; part of enrollment and course keys. |
| `code_presentation` | Nominal / text | Presentation identifier (year plus B/J presentation code). | Required; keep as text. |
| `module_presentation_length` | Integer / days | Presentation duration in days. Source description calls this `length`; CSV header is `module_presentation_length`. | Required; observed range 234–269. |

## `assessments.csv` — 206 rows, 6 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `code_module` | Nominal / text | Module to which the assessment belongs. | Required; joins to course presentation. |
| `code_presentation` | Nominal / text | Presentation to which the assessment belongs. | Required; joins to course presentation. |
| `id_assessment` | Integer identifier | Assessment identifier. | Required; unique in inspected file and used to join submissions. |
| `assessment_type` | Nominal / text | Assessment category, such as TMA, CMA, or Exam. | Required; preserve category text. |
| `date` | Integer / days | Scheduled submission date relative to presentation start. | 11 `?` values; parse marker as NULL. |
| `weight` | Numeric / percent | Assessment contribution weight. | Required in source; observed 0–100. Validate totals by presentation and assessment type before interpreting as a percentage sum. |

## `vle.csv` — 6,364 rows, 6 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `id_site` | Integer identifier | VLE learning-resource identifier. | Required and unique in inspected file. |
| `code_module` | Nominal / text | Module containing the resource. | Required. |
| `code_presentation` | Nominal / text | Presentation containing the resource. | Required. |
| `activity_type` | Nominal / text | Resource/activity category (for example, resource, forum, or quiz). | Required; useful for grouping activity. |
| `week_from` | Integer / week | First planned week of use. | 5,243 `?`; retain NULL rather than inventing a week. |
| `week_to` | Integer / week | Last planned week of use. | 5,243 `?`; retain NULL rather than inventing a week. |

## `studentInfo.csv` — 32,593 rows, 12 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `code_module` | Nominal / text | Module for this student enrollment. | Required; part of enrollment key. |
| `code_presentation` | Nominal / text | Presentation for this student enrollment. | Required; part of enrollment key. |
| `id_student` | Integer identifier | Student identifier. | Required; not unique across enrollments by itself. |
| `gender` | Nominal / text | Recorded gender category. | Required; preserve source category. |
| `region` | Nominal / text | Student's UK region while taking the presentation. | Required; preserve source category. |
| `highest_education` | Nominal / text | Highest education level on entry. | Required; preserve category spelling. |
| `imd_band` | Nominal / text | Index of Multiple Deprivation band for the student's area. | 1,111 `?`; treat as missing, not a separate deprivation band. |
| `age_band` | Nominal / text | Age band. | Required; categorical, not a precise age. |
| `num_of_prev_attempts` | Integer / count | Prior attempts at this module. | Required; nonnegative count expected. |
| `studied_credits` | Integer / credits | Credits the student is studying in the period. | Required; numeric count. |
| `disability` | Nominal / text | Declared disability indicator. | Required; preserve Y/N text. |
| `final_result` | Nominal / text | Final result: Distinction, Pass, Fail, or Withdrawn. | Required; candidate outcome. Confirm how the team defines “at risk.” |

## `studentRegistration.csv` — 32,593 rows, 5 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `code_module` | Nominal / text | Registered module. | Required; part of enrollment key. |
| `code_presentation` | Nominal / text | Registered presentation. | Required; part of enrollment key. |
| `id_student` | Integer identifier | Registered student identifier. | Required; part of enrollment key. |
| `date_registration` | Integer / days | Registration date relative to presentation start; negative means before start. | 45 `?`; parse marker as NULL. |
| `date_unregistration` | Integer / days | Unregistration date relative to presentation start. | 22,521 `?`; this commonly means no recorded unregistration. Check `final_result` before classifying withdrawal. |

## `studentAssessment.csv` — 173,912 rows, 5 columns

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `id_assessment` | Integer identifier | Assessment submitted/recorded. | Required; joins to `assessments.id_assessment`. |
| `id_student` | Integer identifier | Student who submitted the assessment. | Required; combine with assessment ID for row key. |
| `date_submitted` | Integer / days | Submission date relative to presentation start. | Required in inspected data; use with the assessment due date to derive lateness only under a documented rule. |
| `is_banked` | Integer flag | Indicates a result carried over from a previous presentation. | Required; source flag (0/1). |
| `score` | Numeric / points | Assessment score, on a 0–100 scale. | 173 `?`; observed nonmissing range 0–100. Missing is not zero. |

## `studentVle.csv` — 10,655,280 reference rows, 6 columns

The row count is the reference count in `OULAD.names`, not a locally verified complete-file count in this project checkout. The local sample has 10,000 rows.

| Column | Source type | Meaning | Quality / handling |
|---|---|---|---|
| `code_module` | Nominal / text | Module where the interaction occurred. | Required; preserve text. |
| `code_presentation` | Nominal / text | Presentation where the interaction occurred. | Required; preserve text. |
| `id_student` | Integer identifier | Student who interacted with the resource. | Required; join as part of enrollment key. |
| `id_site` | Integer identifier | VLE resource interacted with. | Required; join to `vle.id_site` and course presentation. |
| `date` | Integer / days | Interaction day relative to presentation start. | Required; retain integer day offset. |
| `sum_click` | Integer / count | Number of clicks for this student/resource/day record. | Required; sum this measure for click totals. Do not count rows as clicks. |

## Key and grain summary

| Table | Recommended key / grain |
|---|---|
| `courses` | `(code_module, code_presentation)` |
| `assessments` | `id_assessment` |
| `vle` | `id_site` (also validate module/presentation when joining) |
| `studentInfo` | `(code_module, code_presentation, id_student)` — one enrollment |
| `studentRegistration` | `(code_module, code_presentation, id_student)` — one enrollment |
| `studentAssessment` | `(id_assessment, id_student)` — one student-assessment record |
| `studentVle` | Source fields identify student, module presentation, site, and day; sample repeats this proposed key. Profile the complete source before imposing uniqueness. |

See [relationship map](relationships.md) and [profiling report](data_profiling_report.md) for joins, measured missingness, and limitations.
