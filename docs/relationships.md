# OULAD Relationship Map

## Enrollment is the central grain

Use `(code_module, code_presentation, id_student)` as the enrollment key. A student identifier can appear in more than one module or presentation; therefore `id_student` alone does not identify an enrollment. Build student-level counts by explicitly counting distinct `id_student`, and enrollment metrics by counting enrollment keys.

## Student versus enrollment attributes

The repeated `studentInfo` rows show that `num_of_prev_attempts` (1,474 cases), `studied_credits` (1,199), and `age_band` (73) can vary across a student's enrollments. Treat these as enrollment-level attributes. In the current SQL design, `DimStudent` is unique on `id_student` (`UX_DimStudent_Id`) and contains `num_of_prev_attempts` and `studied_credits`; `FactEnrollment` is already at the enrollment grain. Storing varying values once in `DimStudent` can cause a conflict or lose enrollment-specific values. The warehouse owner should move these fields, plus `age_band`, to `FactEnrollment` or a dedicated enrollment-grain table, while keeping the observed-stable person attributes in `DimStudent`.

The observed repeated rows had consistent `gender`, `region`, `highest_education`, `imd_band`, and `disability`. This is a finding about the files examined, not a guarantee that those fields can never change.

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

## Join paths

| From | To | Join fields | Notes |
|---|---|---|---|
| `courses` | `studentInfo` | `code_module`, `code_presentation` | One presentation has many enrollment rows. Add `id_student` to identify an enrollment. |
| `courses` | `studentRegistration` | `code_module`, `code_presentation` | Registration dates are relative day offsets. |
| `studentInfo` | `studentRegistration` | `code_module`, `code_presentation`, `id_student` | Expected one-to-one at the enrollment grain. |
| `courses` | `assessments` | `code_module`, `code_presentation` | One presentation can offer many assessments. |
| `assessments` | `studentAssessment` | `id_assessment` | One assessment can have many student records. Use `id_student` for the person. |
| `courses` | `vle` | `code_module`, `code_presentation` | Resource catalog scoped to a presentation. |
| `studentInfo` | `studentVle` | `code_module`, `code_presentation`, `id_student` | One enrollment can have many resource-day interactions. |
| `vle` | `studentVle` | `id_site` (and validate module/presentation) | Resource identifier links activity to its catalog entry. |

`studentAssessment` has no module or presentation field. Resolve its presentation through `id_assessment -> assessments`, and its student to enrollment using `id_student` plus the assessment's `code_module` and `code_presentation`.

## SQL warehouse names

The project's database is `StudentAnalytics_DW`. SQL aliases differ from the CSV headers in two places: `assessments.date` maps to `dbo.DimAssessment.date_due`, while `studentVle.date` maps to `stg.studentVle.date_relative` and `dbo.FactStudentActivity.date_relative`. Join logic should use the source business keys even when the warehouse column has a different name.

## Join safety

Assessment and activity tables are one-to-many from enrollment. Joining both raw child tables directly can multiply rows and inflate scores or click counts. Aggregate each fact to the desired reporting grain before combining them. The full `data/raw/studentVle.csv` file (10,655,280 rows) was profiled and contains 787,170 repeated full rows and 2,195,960 repeated proposed interaction keys. Validate the source aggregation rule and target fact grain with the ETL owner before adding uniqueness constraints or deduplicating.

For `studentAssessment`, existence of `id_assessment` and `id_student` separately is not enough to prove the record belongs to the correct enrollment. Resolve the assessment to its module/presentation, then validate the full `(code_module, code_presentation, id_student)` enrollment key.

In the analytical Star Schema and Power BI model, avoid creating redundant triangular filter paths (for example, routing active filters from `courses` simultaneously through `studentInfo`, `vle`, and directly to `studentVle`). Route dimensional filters consistently through the conformed dimension keys chosen by the DW and BI owners.
