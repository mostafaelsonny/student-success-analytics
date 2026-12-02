-- =======================================================================
-- Script: 02_create_dimensions.sql
-- Module: 01_DataWarehouse_SQL
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: DDL definitions for Star Schema Dimension Tables
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- 1. Dimension: DimStudent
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

-- 4. Dimension: DimVleResource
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
