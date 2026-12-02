# Staging Database Schema - Student Analytics DW

**Database:** `StudentAnalytics_DW`
**Schema:** `stg`

## 1. Overview

The Staging Layer is the landing area for raw OULAD CSV files before transforming and loading the data into the Data Warehouse.

All staging tables are designed to preserve the source data structure and allow NULL values where the source contains missing information.

## 2. Staging Tables

The staging schema contains seven tables:

1. `stg.courses`
2. `stg.assessments`
3. `stg.vle`
4. `stg.studentInfo`
5. `stg.studentRegistration`
6. `stg.studentAssessment`
7. `stg.studentVle`

## 3. Column Definitions

### stg.courses
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `module_presentation_length` - INT, NULL

### stg.assessments
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `id_assessment` - INT, NULL
- `assessment_type` - NVARCHAR(50), NULL
- `date` - INT, NULL
- `weight` - DECIMAL(5,2), NULL

### stg.vle
- `id_site` - INT, NULL
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `activity_type` - NVARCHAR(50), NULL
- `week_from` - INT, NULL
- `week_to` - INT, NULL

### stg.studentInfo
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `id_student` - INT, NULL
- `gender` - NVARCHAR(10), NULL
- `region` - NVARCHAR(100), NULL
- `highest_education` - NVARCHAR(100), NULL
- `imd_band` - NVARCHAR(50), NULL
- `age_band` - NVARCHAR(20), NULL
- `num_of_prev_attempts` - INT, NULL
- `studied_credits` - INT, NULL
- `disability` - NVARCHAR(10), NULL
- `final_result` - NVARCHAR(30), NULL

### stg.studentRegistration
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `id_student` - INT, NULL
- `date_registration` - INT, NULL
- `date_unregistration` - INT, NULL

### stg.studentAssessment
- `id_assessment` - INT, NULL
- `id_student` - INT, NULL
- `date_submitted` - INT, NULL
- `is_banked` - INT, NULL
- `score` - DECIMAL(5,2), NULL

### stg.studentVle
- `code_module` - NVARCHAR(20), NULL
- `code_presentation` - NVARCHAR(20), NULL
- `id_student` - INT, NULL
- `id_site` - INT, NULL
- `date` - INT, NULL
- `sum_click` - INT, NULL

**Column Mapping:** The source CSV uses the column name `date`, so the staging table keeps this original name. During ETL, `stg.studentVle.date` maps to `dbo.FactStudentActivity.date_relative`.

## 4. ETL Loading Rules

1. All staging columns allow SQL NULL values.
2. Empty CSV fields must be converted to SQL NULL before insertion.
3. The literal missing-value marker `"?"` must also be converted to SQL NULL before type conversion and insertion.
4. Missing numeric values must not be replaced with zero.
5. Negative values in date-related columns must be preserved.
6. Numeric columns must use the data types defined in this document.
7. The staging layer does not enforce primary keys or foreign keys.
8. Raw data should be loaded into staging before transformation into dimensions and fact tables.

**Known source columns containing missing values:**
- `assessments.date`
- `vle.week_from` and `vle.week_to`
- `studentInfo.imd_band`
- `studentRegistration.date_registration` and `studentRegistration.date_unregistration`
- `studentAssessment.score`

The ETL process must handle both empty fields and `"?"` markers before converting values to numeric data types.

## 5. Existing Staging Tables and Schema Updates

The staging creation script uses `IF OBJECT_ID(...) IS NULL` to create tables only when they do not already exist. It does not automatically alter existing tables when the schema definition changes.

Before applying schema changes:
1. Inspect the existing table structure.
2. Confirm whether the table contains data that must be preserved.
3. In a development environment, back up or confirm that existing data is disposable before manually dropping an outdated table.
4. Rerun the staging creation script to create the updated table.

Do not automatically drop existing staging tables or loaded data without approval.

## 6. Validation

- All 7 staging tables were created successfully.
- Column names and data types were reviewed.
- A sample of 10,000 `studentVle` records was successfully imported into a temporary test table.
- The imported records were checked for correct column mapping and values.
- A test INSERT followed by ROLLBACK on `stg.studentVle` completed successfully.
- Actual SSIS handling of empty fields and `"?"` markers still requires validation through the SSIS loading process.

## 7. Responsibility

**Database / Data Warehouse:** Monzer
Responsible for database setup, staging schema design, table definitions, documentation, and structural validation.

**ETL / SSIS:** Aya
Responsible for developing SSIS packages, configuring CSV connections, handling missing values, and loading source data into staging tables.
