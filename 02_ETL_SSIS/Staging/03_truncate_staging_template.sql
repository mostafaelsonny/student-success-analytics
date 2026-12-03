-- =======================================================================
-- Script: 03_truncate_staging_template.sql
-- Module: 02_ETL_SSIS (BI-25: Idempotency & Pre-Load Cleanup)
-- Responsible Engineer: Febronia Adel (SSIS & ETL Pipeline Engineer)
-- Description: Safe idempotent TRUNCATE statements executed at the start
--              of each SSIS staging load and in Master_ETL_Orchestrator
--              so pipeline reruns never duplicate rows.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
GO

-- 1. Core Staging Tables (BI-13 — aligned with 01_create_staging_tables.sql)
IF OBJECT_ID('stg.courses', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[courses];

IF OBJECT_ID('stg.assessments', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[assessments];

IF OBJECT_ID('stg.vle', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[vle];

IF OBJECT_ID('stg.studentInfo', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[studentInfo];

IF OBJECT_ID('stg.studentAssessment', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[studentAssessment];

-- 2. Heavy & Enrollment Staging Tables (BI-19 — aligned with 01_create_staging_tables.sql)
IF OBJECT_ID('stg.studentRegistration', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[studentRegistration];

IF OBJECT_ID('stg.studentVle', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[studentVle];

-- 3. Dimension Staging Tables (BI-08 — aligned with 02_create_dimension_staging_tables.sql)
IF OBJECT_ID('stg.DimCourse', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[DimCourse];

IF OBJECT_ID('stg.DimAssessment', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[DimAssessment];

IF OBJECT_ID('stg.DimVleResource', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[DimVleResource];

IF OBJECT_ID('stg.DimStudent', 'U') IS NOT NULL
    TRUNCATE TABLE [stg].[DimStudent];

PRINT 'Idempotent staging truncation completed across all stg.* tables.';
GO
