# OULAD Relationship Map

## Enrollment is the central grain

Use `(code_module, code_presentation, id_student)` as the enrollment key. A student identifier can appear in more than one module or presentation; therefore `id_student` alone does not identify an enrollment. Build student-level counts by explicitly counting distinct `id_student`, and enrollment metrics by counting enrollment keys.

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

## Join safety

Assessment and activity tables are one-to-many from enrollment. Joining both raw child tables directly can multiply rows and inflate scores or click counts. Aggregate each fact to the desired reporting grain before combining them. The full studentVle file is not present in this checkout, and its local sample has repeated proposed interaction keys; validate the complete source and target fact grain with the ETL owner before adding uniqueness constraints.

In the analytical Star Schema and Power BI model, avoid creating redundant triangular filter paths (for example, routing active filters from `courses` simultaneously through `studentInfo`, `vle`, and directly to `studentVle`). Route dimensional filters consistently through the conformed dimension keys chosen by the DW and BI owners.
