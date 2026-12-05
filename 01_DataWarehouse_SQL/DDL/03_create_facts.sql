-- =======================================================================
-- Script: 03_create_facts.sql
-- Module: 01_DataWarehouse_SQL (BI-03 & BI-09)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: Idempotent DDL definitions for Star Schema Fact Tables:
--              FactEnrollment, FactStudentAssessment, FactStudentActivity
-- Grain Guarantees:
--   1. FactEnrollment        : 1 row per (StudentKey, CourseKey) [32,593 rows]
--   2. FactStudentAssessment : 1 row per (StudentKey, AssessmentKey) [173,912 rows]
--   3. FactStudentActivity   : 1 row per raw studentVle interaction log [10,655,280 rows]
--                              (No deduplication per BI-06 click conservation rule)
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- 1. Fact: FactEnrollment
-- Grain: 1 row per student registration in a course presentation (StudentKey, CourseKey).
-- Stores enrollment-varying student attributes (age_band, num_of_prev_attempts, studied_credits)
-- directly at the enrollment grain per BI-06 / BI-09 architecture alignment.
IF OBJECT_ID('dbo.FactEnrollment', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactEnrollment (
        EnrollmentKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        CourseKey INT NOT NULL,
        age_band NVARCHAR(50) NULL,
        num_of_prev_attempts INT NOT NULL CONSTRAINT DF_FactEnrollment_PrevAttempts DEFAULT 0,
        studied_credits INT NOT NULL CONSTRAINT DF_FactEnrollment_StudiedCredits DEFAULT 0,
        date_registration INT NULL,
        date_unregistration INT NULL,
        registration_duration_days INT NULL,
        is_withdrawn BIT NOT NULL CONSTRAINT DF_FactEnrollment_IsWithdrawn DEFAULT 0,
        final_result NVARCHAR(50) NOT NULL,
        is_passed BIT NOT NULL CONSTRAINT DF_FactEnrollment_IsPassed DEFAULT 0,
        is_distinction BIT NOT NULL CONSTRAINT DF_FactEnrollment_IsDistinction DEFAULT 0,
        is_failed BIT NOT NULL CONSTRAINT DF_FactEnrollment_IsFailed DEFAULT 0,
        CONSTRAINT UQ_FactEnrollment_StudentCourse UNIQUE (StudentKey, CourseKey),
        CONSTRAINT CK_FactEnrollment_FinalResult CHECK (final_result IN (N'Pass', N'Distinction', N'Fail', N'Withdrawn')),
        CONSTRAINT FK_FactEnrollment_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactEnrollment_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey)
    );
    CREATE INDEX IX_FactEnrollment_StudentKey ON dbo.FactEnrollment(StudentKey);
    CREATE INDEX IX_FactEnrollment_CourseKey ON dbo.FactEnrollment(CourseKey);
    CREATE INDEX IX_FactEnrollment_FinalResult ON dbo.FactEnrollment(final_result) INCLUDE (StudentKey, CourseKey);
    PRINT 'Table FactEnrollment created successfully.';
END
ELSE
BEGIN
    -- Idempotent upgrade path from BI-03 to BI-09
    IF COL_LENGTH('dbo.FactEnrollment', 'age_band') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD age_band NVARCHAR(50) NULL;
    IF COL_LENGTH('dbo.FactEnrollment', 'num_of_prev_attempts') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD num_of_prev_attempts INT NOT NULL CONSTRAINT DF_FactEnrollment_PrevAttempts DEFAULT 0;
    IF COL_LENGTH('dbo.FactEnrollment', 'studied_credits') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD studied_credits INT NOT NULL CONSTRAINT DF_FactEnrollment_StudiedCredits DEFAULT 0;
    IF COL_LENGTH('dbo.FactEnrollment', 'registration_duration_days') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD registration_duration_days INT NULL;
    IF OBJECT_ID('dbo.UQ_FactEnrollment_StudentCourse', 'UQ') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD CONSTRAINT UQ_FactEnrollment_StudentCourse UNIQUE (StudentKey, CourseKey);
    IF OBJECT_ID('dbo.CK_FactEnrollment_FinalResult', 'C') IS NULL
        ALTER TABLE dbo.FactEnrollment ADD CONSTRAINT CK_FactEnrollment_FinalResult CHECK (final_result IN (N'Pass', N'Distinction', N'Fail', N'Withdrawn'));
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactEnrollment_FinalResult' AND object_id = OBJECT_ID('dbo.FactEnrollment'))
        CREATE INDEX IX_FactEnrollment_FinalResult ON dbo.FactEnrollment(final_result) INCLUDE (StudentKey, CourseKey);
    PRINT 'Table FactEnrollment verified/upgraded for BI-09/BI-14.';
END
GO

-- 2. Fact: FactStudentAssessment
-- Grain: 1 row per student assessment submission (StudentKey, AssessmentKey).
IF OBJECT_ID('dbo.FactStudentAssessment', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactStudentAssessment (
        StudentAssessmentKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        AssessmentKey INT NOT NULL,
        CourseKey INT NOT NULL,
        date_submitted INT NOT NULL,
        is_banked BIT NOT NULL CONSTRAINT DF_FactStudentAssessment_IsBanked DEFAULT 0,
        score DECIMAL(5,2) NULL,
        is_missing_score BIT NOT NULL CONSTRAINT DF_FactStudentAssessment_IsMissingScore DEFAULT 0,
        weighted_score DECIMAL(7,2) NULL,
        is_submitted_late BIT NOT NULL CONSTRAINT DF_FactStudentAssessment_IsSubmittedLate DEFAULT 0,
        days_late INT NOT NULL CONSTRAINT DF_FactStudentAssessment_DaysLate DEFAULT 0,
        CONSTRAINT UQ_FactStudentAssessment_StudentAssessment UNIQUE (StudentKey, AssessmentKey),
        CONSTRAINT CK_FactStudentAssessment_Score CHECK (score IS NULL OR (score >= 0.00 AND score <= 100.00)),
        CONSTRAINT FK_FactStudentAssessment_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactStudentAssessment_Assessment FOREIGN KEY (AssessmentKey) REFERENCES dbo.DimAssessment(AssessmentKey),
        CONSTRAINT FK_FactStudentAssessment_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey),
        CONSTRAINT FK_FactStudentAssessment_Date FOREIGN KEY (date_submitted) REFERENCES dbo.DimDate(DateKey)
    );
    CREATE INDEX IX_FactStudentAssessment_StudentKey ON dbo.FactStudentAssessment(StudentKey);
    CREATE INDEX IX_FactStudentAssessment_AssessmentKey ON dbo.FactStudentAssessment(AssessmentKey);
    CREATE INDEX IX_FactStudentAssessment_CourseKey ON dbo.FactStudentAssessment(CourseKey);
    CREATE INDEX IX_FactStudentAssessment_DateSubmitted ON dbo.FactStudentAssessment(date_submitted) INCLUDE (StudentKey, AssessmentKey, CourseKey, score);
    PRINT 'Table FactStudentAssessment created successfully.';
END
ELSE
BEGIN
    IF COL_LENGTH('dbo.FactStudentAssessment', 'is_missing_score') IS NULL
        ALTER TABLE dbo.FactStudentAssessment ADD is_missing_score BIT NOT NULL CONSTRAINT DF_FactStudentAssessment_IsMissingScore DEFAULT 0;
    IF OBJECT_ID('dbo.UQ_FactStudentAssessment_StudentAssessment', 'UQ') IS NULL
        ALTER TABLE dbo.FactStudentAssessment ADD CONSTRAINT UQ_FactStudentAssessment_StudentAssessment UNIQUE (StudentKey, AssessmentKey);
    IF OBJECT_ID('dbo.CK_FactStudentAssessment_Score', 'C') IS NULL
        ALTER TABLE dbo.FactStudentAssessment ADD CONSTRAINT CK_FactStudentAssessment_Score CHECK (score IS NULL OR (score >= 0.00 AND score <= 100.00));
    IF OBJECT_ID('dbo.FK_FactStudentAssessment_Date', 'F') IS NULL
        ALTER TABLE dbo.FactStudentAssessment ADD CONSTRAINT FK_FactStudentAssessment_Date FOREIGN KEY (date_submitted) REFERENCES dbo.DimDate(DateKey);
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactStudentAssessment_CourseKey' AND object_id = OBJECT_ID('dbo.FactStudentAssessment'))
        CREATE INDEX IX_FactStudentAssessment_CourseKey ON dbo.FactStudentAssessment(CourseKey);
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactStudentAssessment_DateSubmitted' AND object_id = OBJECT_ID('dbo.FactStudentAssessment'))
        CREATE INDEX IX_FactStudentAssessment_DateSubmitted ON dbo.FactStudentAssessment(date_submitted) INCLUDE (StudentKey, AssessmentKey, CourseKey, score);
    PRINT 'Table FactStudentAssessment verified/upgraded for BI-09/BI-14.';
END
GO

-- 3. Fact: FactStudentActivity
-- Grain: 1 row per raw student-VLE interaction event (preserves all 10,655,280 source rows
--        and 39,605,099 clicks; no unique constraint on interaction keys per BI-06).
IF OBJECT_ID('dbo.FactStudentActivity', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactStudentActivity (
        ActivityKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        VleResourceKey INT NOT NULL,
        CourseKey INT NOT NULL,
        date_relative INT NOT NULL,
        sum_click INT NOT NULL CONSTRAINT DF_FactStudentActivity_SumClick DEFAULT 0,
        is_before_day_0 BIT NOT NULL CONSTRAINT DF_FactStudentActivity_BeforeDay0 DEFAULT 0,
        is_before_day_28 BIT NOT NULL CONSTRAINT DF_FactStudentActivity_BeforeDay28 DEFAULT 0,
        CONSTRAINT CK_FactStudentActivity_SumClick CHECK (sum_click >= 0),
        CONSTRAINT FK_FactStudentActivity_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactStudentActivity_Vle FOREIGN KEY (VleResourceKey) REFERENCES dbo.DimVleResource(VleResourceKey),
        CONSTRAINT FK_FactStudentActivity_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey),
        CONSTRAINT FK_FactStudentActivity_Date FOREIGN KEY (date_relative) REFERENCES dbo.DimDate(DateKey)
    );
    PRINT 'Table FactStudentActivity created successfully (Columnstore index applied post-bulk-load).';
END
ELSE
BEGIN
    IF OBJECT_ID('dbo.CK_FactStudentActivity_SumClick', 'C') IS NULL
        ALTER TABLE dbo.FactStudentActivity ADD CONSTRAINT CK_FactStudentActivity_SumClick CHECK (sum_click >= 0);
    IF OBJECT_ID('dbo.FK_FactStudentActivity_Date', 'F') IS NULL
        ALTER TABLE dbo.FactStudentActivity ADD CONSTRAINT FK_FactStudentActivity_Date FOREIGN KEY (date_relative) REFERENCES dbo.DimDate(DateKey);
    PRINT 'Table FactStudentActivity verified/upgraded for BI-09.';
END
GO
