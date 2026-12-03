-- =======================================================================
-- Script: 02_create_dimensions.sql
-- Module: 01_DataWarehouse_SQL (BI-03 & BI-09)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: Idempotent DDL definitions for Star Schema Dimension Tables:
--              DimStudent, DimCourse, DimAssessment, DimVleResource, DimDate
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- 1. Dimension: DimStudent
-- Grain: 1 row per unique id_student (28,785 distinct students).
-- Note: age_band, num_of_prev_attempts, studied_credits are retained here for
--       backward compatibility with BI-08 SSIS packages (04_Load_DimStudent.dtsx),
--       while enrollment-varying values are stored on dbo.FactEnrollment (BI-06/BI-09).
IF OBJECT_ID('dbo.DimStudent', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimStudent (
        StudentKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        id_student INT NOT NULL,
        gender NVARCHAR(10) NULL,
        region NVARCHAR(100) NULL,
        highest_education NVARCHAR(100) NULL,
        imd_band NVARCHAR(50) NULL,
        age_band NVARCHAR(50) NULL,
        num_of_prev_attempts INT NOT NULL DEFAULT 0,
        studied_credits INT NOT NULL DEFAULT 0,
        disability NVARCHAR(10) NULL,
        IsActive BIT NOT NULL DEFAULT 1,
        CreatedDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE UNIQUE NONCLUSTERED INDEX UX_DimStudent_Id ON dbo.DimStudent(id_student);
    PRINT 'Table DimStudent created successfully.';
END
GO

-- 2. Dimension: DimCourse
-- Grain: 1 row per (code_module, code_presentation) (22 module presentations).
IF OBJECT_ID('dbo.DimCourse', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimCourse (
        CourseKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        code_module NVARCHAR(20) NOT NULL,
        code_presentation NVARCHAR(20) NOT NULL,
        module_presentation_length INT NULL,
        presentation_year INT NULL,
        presentation_session NVARCHAR(10) NULL,
        CreatedDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE UNIQUE NONCLUSTERED INDEX UX_DimCourse_ModulePres ON dbo.DimCourse(code_module, code_presentation);
    PRINT 'Table DimCourse created successfully.';
END
GO

-- 3. Dimension: DimAssessment
-- Grain: 1 row per id_assessment (206 assessments).
IF OBJECT_ID('dbo.DimAssessment', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimAssessment (
        AssessmentKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        id_assessment INT NOT NULL,
        code_module NVARCHAR(20) NOT NULL,
        code_presentation NVARCHAR(20) NOT NULL,
        assessment_type NVARCHAR(50) NOT NULL,
        date_due INT NULL,
        weight DECIMAL(5,2) NOT NULL DEFAULT 0.00,
        CreatedDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE UNIQUE NONCLUSTERED INDEX UX_DimAssessment_Id ON dbo.DimAssessment(id_assessment);
    PRINT 'Table DimAssessment created successfully.';
END
GO

-- 4. Dimension: DimVleResource (Activity / Resource Dimension)
-- Grain: 1 row per id_site (6,364 VLE resources).
IF OBJECT_ID('dbo.DimVleResource', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimVleResource (
        VleResourceKey INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        id_site INT NOT NULL,
        code_module NVARCHAR(20) NOT NULL,
        code_presentation NVARCHAR(20) NOT NULL,
        activity_type NVARCHAR(100) NOT NULL,
        week_from INT NULL,
        week_to INT NULL,
        CreatedDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE UNIQUE NONCLUSTERED INDEX UX_DimVleResource_Id ON dbo.DimVleResource(id_site);
    PRINT 'Table DimVleResource created successfully.';
END
GO

-- 5. Dimension: DimDate (Relative Academic Day Dimension)
-- Grain: 1 row per relative day offset from presentation start (-400 to +650).
-- Covers all observed OULAD day offsets (VLE: -25..269, Assessments: 12..261,
-- Submissions: -11..608, Registrations: -365..444).
IF OBJECT_ID('dbo.DimDate', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.DimDate (
        DateKey INT NOT NULL PRIMARY KEY,
        date_relative INT NOT NULL,
        week_number INT NOT NULL,
        academic_phase NVARCHAR(50) NOT NULL,
        is_before_day_0 BIT NOT NULL,
        is_day_28_window BIT NOT NULL,
        CreatedDate DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );
    CREATE UNIQUE NONCLUSTERED INDEX UX_DimDate_DateRelative ON dbo.DimDate(date_relative);
    PRINT 'Table DimDate created successfully.';
END
GO

-- Idempotently populate DimDate (-400 to +650 = 1,051 relative days)
;WITH E1(N) AS (
    SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1
    UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1 UNION ALL SELECT 1
),
E2(N) AS (SELECT 1 FROM E1 a CROSS JOIN E1 b),
E4(N) AS (SELECT 1 FROM E2 a CROSS JOIN E2 b),
Tally AS (
    SELECT TOP (1051) ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 401 AS DayOffset
    FROM E4
)
INSERT INTO dbo.DimDate (
    DateKey,
    date_relative,
    week_number,
    academic_phase,
    is_before_day_0,
    is_day_28_window
)
SELECT
    t.DayOffset AS DateKey,
    t.DayOffset AS date_relative,
    CAST(FLOOR(CAST(t.DayOffset AS FLOAT) / 7.0) AS INT) AS week_number,
    CASE
        WHEN t.DayOffset < 0 THEN N'Pre-Course (< Day 0)'
        WHEN t.DayOffset <= 28 THEN N'Early Window (Days 0-28)'
        WHEN t.DayOffset <= 140 THEN N'Mid-Presentation (Days 29-140)'
        WHEN t.DayOffset <= 270 THEN N'Late / Exam Period (Days 141-270)'
        ELSE N'Post-Presentation (> Day 270)'
    END AS academic_phase,
    CASE WHEN t.DayOffset < 0 THEN 1 ELSE 0 END AS is_before_day_0,
    CASE WHEN t.DayOffset <= 28 THEN 1 ELSE 0 END AS is_day_28_window
FROM Tally t
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.DimDate d WHERE d.DateKey = t.DayOffset
);
GO
