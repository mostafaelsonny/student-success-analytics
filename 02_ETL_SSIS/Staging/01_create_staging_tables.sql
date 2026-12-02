
-- ============================================================
-- Script: 01_create_staging_tables.sql
-- Module: 02_ETL_SSIS
-- Description: Create OULAD staging tables
-- Database: StudentAnalytics_DW
-- ============================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
GO

-- Create staging schema if it does not exist
IF SCHEMA_ID('stg') IS NULL
BEGIN
    EXEC('CREATE SCHEMA stg');
END;
GO

-- 1. Courses
IF OBJECT_ID('stg.courses', 'U') IS NULL
BEGIN
    CREATE TABLE stg.courses (
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        module_presentation_length INT NULL
    );

    PRINT 'Table stg.courses created successfully.';
END;
GO

-- 2. Assessments
IF OBJECT_ID('stg.assessments', 'U') IS NULL
BEGIN
    CREATE TABLE stg.assessments (
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        id_assessment INT NULL,
        assessment_type NVARCHAR(50) NULL,
        date INT NULL,
        weight DECIMAL(5,2) NULL
    );

    PRINT 'Table stg.assessments created successfully.';
END;
GO

-- 3. VLE Resources
IF OBJECT_ID('stg.vle', 'U') IS NULL
BEGIN
    CREATE TABLE stg.vle (
        id_site INT NULL,
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        activity_type NVARCHAR(50) NULL,
        week_from INT NULL,
        week_to INT NULL
    );

    PRINT 'Table stg.vle created successfully.';
END;
GO

-- 4. Student Information
IF OBJECT_ID('stg.studentInfo', 'U') IS NULL
BEGIN
    CREATE TABLE stg.studentInfo (
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        id_student INT NULL,
        gender NVARCHAR(10) NULL,
        region NVARCHAR(100) NULL,
        highest_education NVARCHAR(100) NULL,
        imd_band NVARCHAR(50) NULL,
        age_band NVARCHAR(20) NULL,
        num_of_prev_attempts INT NULL,
        studied_credits INT NULL,
        disability NVARCHAR(10) NULL,
        final_result NVARCHAR(30) NULL
    );

    PRINT 'Table stg.studentInfo created successfully.';
END;
GO

-- 5. Student Registration
IF OBJECT_ID('stg.studentRegistration', 'U') IS NULL
BEGIN
    CREATE TABLE stg.studentRegistration (
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        id_student INT NULL,
        date_registration INT NULL,
        date_unregistration INT NULL
    );

    PRINT 'Table stg.studentRegistration created successfully.';
END;
GO

-- 6. Student Assessment
IF OBJECT_ID('stg.studentAssessment', 'U') IS NULL
BEGIN
    CREATE TABLE stg.studentAssessment (
        id_assessment INT NULL,
        id_student INT NULL,
        date_submitted INT NULL,
        is_banked INT NULL,
        score DECIMAL(5,2) NULL
    );

    PRINT 'Table stg.studentAssessment created successfully.';
END;
GO

-- 7. Student VLE Interactions
IF OBJECT_ID('stg.studentVle', 'U') IS NULL
BEGIN
    CREATE TABLE stg.studentVle (
        code_module NVARCHAR(20) NULL,
        code_presentation NVARCHAR(20) NULL,
        id_student INT NULL,
        id_site INT NULL,
        date INT NULL,
        sum_click INT NULL
    );

    PRINT 'Table stg.studentVle created successfully.';
END;
GO

PRINT 'OULAD Staging schema setup completed.';
GO
