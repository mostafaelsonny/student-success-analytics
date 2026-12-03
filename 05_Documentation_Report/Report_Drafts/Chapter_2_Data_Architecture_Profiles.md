# Chapter 2. Data Architecture and Profiles

## 2.1 Dataset overview

The Open University Learning Analytics Dataset (OULAD) is a set of seven related CSV tables describing course presentations, student enrollments, assessment activity, VLE resources, and student interactions. The source description is supplied as `OULAD.names`. The checked local files contain 32,593 enrollments, 22 module presentations, 6,364 VLE resources, 206 assessments, 173,912 student assessment records, and 10,655,280 student-VLE records.

The main unit for reporting is an **enrollment**, one student in one module presentation. Its key is `(code_module, code_presentation, id_student)`. The source has 28,785 distinct student identifiers across 32,593 enrollments, so `id_student` alone must not be used to count enrollments.

## 2.2 Table inventory and profile

| Source file | Rows | Columns | Grain / key | Missing values or notable quality findings |
|---|---:|---:|---|---|
| `courses.csv` | 22 | 3 | One module presentation; `(code_module, code_presentation)` | No missing values or exact duplicate rows found. |
| `assessments.csv` | 206 | 6 | One assessment; `id_assessment` | 11 missing `date` values (`?`). `weight` has 14 decimal values, so retain decimal precision. |
| `vle.csv` | 6,364 | 6 | One VLE resource; `id_site` | `week_from` and `week_to` are each missing in 5,243 rows (`?`). |
| `studentInfo.csv` | 32,593 | 12 | One enrollment; `(code_module, code_presentation, id_student)` | `imd_band` is missing in 1,111 rows (`?`). 28,785 distinct students. |
| `studentRegistration.csv` | 32,593 | 5 | One enrollment; `(code_module, code_presentation, id_student)` | `date_registration` is missing in 45 rows; `date_unregistration` in 22,521 rows (`?`). |
| `studentAssessment.csv` | 173,912 | 5 | One student-assessment record; `(id_assessment, id_student)` | `score` is missing in 173 rows (`?`). Missing scores are not zero. |
| `studentVle.csv` | 10,655,280 | 6 | Student, module presentation, VLE resource, and day | No missing or malformed values observed; 787,170 repeated full rows and 2,195,960 repeated occurrences of the proposed five-column key. |

For the full `studentVle` file, `date` ranges from -25 to 269, `sum_click` ranges from 1 to 6,977, and the row-level click sum is 39,605,099. No orphan enrollment keys or VLE resource keys were found. The full file is local and excluded from Git because of its size. A separate 10,000-row sample remains available for quick pipeline testing.

## 2.3 Relationships and reporting grain

```mermaid
erDiagram
    COURSES ||--o{ STUDENT_INFO : has_enrollments
    COURSES ||--o{ STUDENT_REGISTRATION : has_registrations
    COURSES ||--o{ ASSESSMENTS : offers
    COURSES ||--o{ VLE : contains_resources
    ASSESSMENTS ||--o{ STUDENT_ASSESSMENT : assessment_id
    STUDENT_INFO ||--o{ STUDENT_VLE : enrollment_activity
    VLE ||--o{ STUDENT_VLE : resource_activity
    COURSES ||--o{ STUDENT_VLE : presentation_activity
```

- Join enrollment tables on `(code_module, code_presentation, id_student)`.
- Join `studentAssessment` to `assessments` through `id_assessment`. Resolve the enrollment using `id_student` plus the assessment's module and presentation.
- Join `studentVle` to `studentInfo` on the enrollment key. Join it to `vle` using `id_site` and validate module/presentation.
- Aggregate one-to-many assessment and activity facts before combining them with enrollment results. Joining both raw child tables at once can multiply rows and inflate measures.
- The database scripts use `StudentAnalytics_DW`. SQL aliases include `assessments.date` to `dbo.DimAssessment.date_due`. `studentVle.date` keeps the name `date` in `stg.studentVle` and maps to `dbo.FactStudentActivity.date_relative`.

## 2.4 Warehouse architecture

The intended flow is:

`OULAD CSV files → SSIS extraction and cleaning → SQL Server staging → StudentAnalytics_DW star schema → Power BI and predictive analysis`

The repository defines the SQL Server database `StudentAnalytics_DW`, a `stg` schema for source staging, dimensions for students, courses, assessments, and VLE resources, and facts for enrollments, assessment records, and student activity. Keep source identifiers and day offsets traceable through ETL. Convert the source marker `?` to SQL NULL before type conversion.

The enrollment grain must be preserved in the warehouse. In the observed records, `num_of_prev_attempts` varied across repeated student records in 1,474 cases, `studied_credits` in 1,199, and `age_band` in 73. These attributes vary by enrollment in this dataset. The current `DimStudent` DDL has a unique index on `id_student` while storing `num_of_prev_attempts` and `studied_credits`; the warehouse design should place these and `age_band` at enrollment grain to avoid losing values. The inspected `gender`, `region`, `highest_education`, `imd_band`, and `disability` values were consistent across repeated records.

## 2.5 Data quality and preparation rules

1. Treat `?` as missing and convert it to NULL before numeric or date conversion. Do not replace it with zero.
2. Keep the 11 missing assessment due-date offsets and the 173 missing assessment scores as NULL. The score average uses recorded numeric values only; it does not classify absent score rows as zero.
3. `date_unregistration = ?` means there is no recorded unregistration date. It is not by itself a withdrawal label. Use `studentInfo.final_result` for outcome classification. In the checked files, 93 withdrawn enrollments have no unregistration date, while 9 enrollments with a recorded unregistration date have another final result.
4. Keep `assessments.weight` in decimal form to preserve its 14 observed decimal values.
5. Do not silently remove repeated `studentVle` rows. Review the source grain and aggregation behavior before applying uniqueness or deduplication rules, because repeated keys may have different `sum_click` values.
6. Do not calculate a non-submission rate until the team defines and validates which enrollment-assessment pairs were eligible and expected to submit.

## 2.6 Outcome baseline

| Final result | Enrollments | Share of enrollments |
|---|---:|---:|
| Pass | 12,361 | 37.93% |
| Distinction | 3,024 | 9.28% |
| Fail | 7,052 | 21.64% |
| Withdrawn | 10,156 | 31.16% |
| **Total** | **32,593** | **100.00%** |

The four displayed category percentages add to 100.01% because each category is rounded to two decimal places. The exact counts sum to all 32,593 enrollments.

For the proposed KPIs, Pass Rate combines Pass and Distinction (47.20%); Failure Rate is 21.64%; Withdrawal Rate is 31.16%. These are enrollment-level rates and should be recalculated within each report filter.

## 2.7 Sources and companion documents

- Dataset field descriptions and reference counts: `OULAD.names`.
- Data quality findings and field profiles: this chapter and the `Overview` sheet in [Data_Dictionary_Final.xlsx](../../docs/Data_Dictionary_Final.xlsx).
- Full field descriptions: [Data_Dictionary_Final.xlsx](../../docs/Data_Dictionary_Final.xlsx).
- KPI formulas and handling rules: [KPI_Definitions.md](../../docs/KPI_Definitions.md).
- Source descriptions: [OULAD.names](../../data/raw/OULAD.names).
