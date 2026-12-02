# Staging Database Schema â€“ Student Analytics DW

## 1. Overview

The Staging Layer is the landing area for raw OULAD CSV files before transforming and loading the data into the Data Warehouse dimensions and fact tables.

**Database:** `StudentAnalytics_DW`
**Schema:** `stg`
**Number of Staging Tables:** 7

## 2. Staging Tables

| Staging Table | Columns | Source CSV |
|---|---:|---|
| `stg.courses` | 3 | courses.csv |
| `stg.assessments` | 6 | assessments.csv |
| `stg.vle` | 6 | vle.csv |
| `stg.studentInfo` | 12 | studentInfo.csv |
| `stg.studentRegistration` | 5 | studentRegistration.csv |
| `stg.studentAssessment` | 5 | studentAssessment.csv |
| `stg.studentVle` | 6 | studentVle.csv |

## 3. Column Definitions

### stg.courses
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `module_presentation_length` â€“ INT, NULL

### stg.assessments
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `id_assessment` â€“ INT, NULL
- `assessment_type` â€“ NVARCHAR(50), NULL
- `date` â€“ INT, NULL
- `weight` â€“ DECIMAL(5,2), NULL

### stg.vle
- `id_site` â€“ INT, NULL
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `activity_type` â€“ NVARCHAR(50), NULL
- `week_from` â€“ INT, NULL
- `week_to` â€“ INT, NULL

### stg.studentInfo
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `id_student` â€“ INT, NULL
- `gender` â€“ NVARCHAR(10), NULL
- `region` â€“ NVARCHAR(100), NULL
- `highest_education` â€“ NVARCHAR(100), NULL
- `imd_band` â€“ NVARCHAR(50), NULL
- `age_band` â€“ NVARCHAR(20), NULL
- `num_of_prev_attempts` â€“ INT, NULL
- `studied_credits` â€“ INT, NULL
- `disability` â€“ NVARCHAR(10), NULL
- `final_result` â€“ NVARCHAR(30), NULL

### stg.studentRegistration
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `id_student` â€“ INT, NULL
- `date_registration` â€“ INT, NULL
- `date_unregistration` â€“ INT, NULL

### stg.studentAssessment
- `id_assessment` â€“ INT, NULL
- `id_student` â€“ INT, NULL
- `date_submitted` â€“ INT, NULL
- `is_banked` â€“ INT, NULL
- `score` â€“ DECIMAL(5,2), NULL

### stg.studentVle
- `code_module` â€“ NVARCHAR(20), NULL
- `code_presentation` â€“ NVARCHAR(20), NULL
- `id_student` â€“ INT, NULL
- `id_site` â€“ INT, NULL
- `date` â€“ INT, NULL
- `sum_click` â€“ INT, NULL

## 4. ETL Loading Rules

1. All staging columns allow SQL NULL values.
2. Empty CSV fields must be converted to SQL NULL before insertion.
3. Empty numeric fields must not be replaced with zero.
4. Negative values in date-related columns must be preserved.
5. Numeric columns must use the data types defined in this document.
6. The staging layer does not enforce primary keys or foreign keys.
7. Raw data should be loaded into staging before transformation into dimensions and fact tables.

## 5. Validation

- All 7 staging tables were created successfully.
- Column names and data types were reviewed.
- A sample of 10,000 `studentVle` records was successfully imported into a temporary test table.
- The imported records were checked for correct column mapping and values.
- NULL handling still requires validation through the actual SSIS loading process.

## 6. Responsibility

**Database / Data Warehouse:** Monzer
Responsible for database setup, staging schema design, table definitions, and structural validation.

**ETL / SSIS:** Aya
Responsible for developing SSIS packages, configuring CSV connections, handling NULL values, and loading source data into staging tables.
