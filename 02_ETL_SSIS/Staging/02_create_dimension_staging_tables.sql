-- =======================================================================
-- Script: 02_create_dimension_staging_tables.sql
-- Module: 02_ETL_SSIS (BI-08)
-- Responsible Engineer: Febronia (SSIS & ETL Pipeline Engineer)
-- Status: Companion SCD Staging Tables (01_create_staging_tables.sql holds the 7 raw stg.* tables)
-- Note: Monzer's updated 01_create_staging_tables.sql (BI-03) creates the 7 raw
--       staging tables (stg.courses, stg.assessments, stg.vle, stg.studentInfo,
--       stg.studentRegistration, stg.studentAssessment, stg.studentVle).
--       This script creates the optional stg.Dim* tables used by 01..04_Load_Dim*.dtsx
--       for Type 1 SCD MERGE operations into dbo.Dim*.
-- Description: Staging tables for Dimension Type 1 SCD MERGE operations
-- =======================================================================

USE StudentAnalytics_DW;
GO

IF SCHEMA_ID('stg') IS NULL
    EXEC('CREATE SCHEMA stg;');
GO

-- 1. Staging table for DimStudent (deduplicated per id_student in SSIS)
IF OBJECT_ID('stg.DimStudent', 'U') IS NOT NULL
    DROP TABLE stg.DimStudent;
GO

CREATE TABLE stg.DimStudent (
    id_student INT NOT NULL,
    gender NVARCHAR(10) NULL,
    region NVARCHAR(100) NULL,
    highest_education NVARCHAR(100) NULL,
    imd_band NVARCHAR(50) NULL,
    age_band NVARCHAR(50) NULL,
    num_of_prev_attempts INT NOT NULL,
    studied_credits INT NOT NULL,
    disability NVARCHAR(10) NULL
);
GO

-- 2. Staging table for DimCourse
IF OBJECT_ID('stg.DimCourse', 'U') IS NOT NULL
    DROP TABLE stg.DimCourse;
GO

CREATE TABLE stg.DimCourse (
    code_module NVARCHAR(20) NOT NULL,
    code_presentation NVARCHAR(20) NOT NULL,
    module_presentation_length INT NULL,
    presentation_year INT NULL,
    presentation_session NVARCHAR(10) NULL
);
GO

-- 3. Staging table for DimAssessment
IF OBJECT_ID('stg.DimAssessment', 'U') IS NOT NULL
    DROP TABLE stg.DimAssessment;
GO

CREATE TABLE stg.DimAssessment (
    id_assessment INT NOT NULL,
    code_module NVARCHAR(20) NOT NULL,
    code_presentation NVARCHAR(20) NOT NULL,
    assessment_type NVARCHAR(50) NOT NULL,
    date_due INT NULL,
    weight DECIMAL(5,2) NOT NULL
);
GO

-- 4. Staging table for DimVleResource
IF OBJECT_ID('stg.DimVleResource', 'U') IS NOT NULL
    DROP TABLE stg.DimVleResource;
GO

CREATE TABLE stg.DimVleResource (
    id_site INT NOT NULL,
    code_module NVARCHAR(20) NOT NULL,
    code_presentation NVARCHAR(20) NOT NULL,
    activity_type NVARCHAR(100) NOT NULL,
    week_from INT NULL,
    week_to INT NULL
);
GO

PRINT 'All dimension staging tables (stg.Dim*) created successfully.';
GO
