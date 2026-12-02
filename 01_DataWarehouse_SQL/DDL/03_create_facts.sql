-- =======================================================================
-- Script: 03_create_facts.sql
-- Module: 01_DataWarehouse_SQL
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: DDL definitions for Fact Tables (Enrollment, Assessment, Activity)
-- Note: Grain for FactEnrollment is (StudentKey, CourseKey) = 1 row per registration!
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- 1. Fact: FactEnrollment (Grain: 1 row per student registration course presentation)
IF OBJECT_ID('dbo.FactEnrollment', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactEnrollment (
        EnrollmentKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        CourseKey INT NOT NULL,
        date_registration INT NULL,
        date_unregistration INT NULL,
        is_withdrawn BIT NOT NULL DEFAULT 0,
        final_result NVARCHAR(50) NOT NULL,
        is_passed BIT NOT NULL DEFAULT 0,
        is_distinction BIT NOT NULL DEFAULT 0,
        is_failed BIT NOT NULL DEFAULT 0,
        CONSTRAINT FK_FactEnrollment_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactEnrollment_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey)
    );
    CREATE INDEX IX_FactEnrollment_StudentKey ON dbo.FactEnrollment(StudentKey);
    CREATE INDEX IX_FactEnrollment_CourseKey ON dbo.FactEnrollment(CourseKey);
    PRINT 'Table FactEnrollment created successfully.';
END
GO

-- 2. Fact: FactStudentAssessment (Grain: 1 row per student assessment submission)
IF OBJECT_ID('dbo.FactStudentAssessment', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactStudentAssessment (
        StudentAssessmentKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        AssessmentKey INT NOT NULL,
        CourseKey INT NOT NULL,
        date_submitted INT NOT NULL,
        is_banked BIT NOT NULL DEFAULT 0,
        score DECIMAL(5,2) NULL,
        weighted_score DECIMAL(7,2) NULL,
        is_submitted_late BIT NOT NULL DEFAULT 0,
        days_late INT NOT NULL DEFAULT 0,
        CONSTRAINT FK_FactStudentAssessment_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactStudentAssessment_Assessment FOREIGN KEY (AssessmentKey) REFERENCES dbo.DimAssessment(AssessmentKey),
        CONSTRAINT FK_FactStudentAssessment_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey)
    );
    CREATE INDEX IX_FactStudentAssessment_StudentKey ON dbo.FactStudentAssessment(StudentKey);
    CREATE INDEX IX_FactStudentAssessment_AssessmentKey ON dbo.FactStudentAssessment(AssessmentKey);
    PRINT 'Table FactStudentAssessment created successfully.';
END
GO

-- 3. Fact: FactStudentActivity (Grain: 1 row per student per VLE resource per date)
IF OBJECT_ID('dbo.FactStudentActivity', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FactStudentActivity (
        ActivityKey BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        StudentKey INT NOT NULL,
        VleResourceKey INT NOT NULL,
        CourseKey INT NOT NULL,
        date_relative INT NOT NULL,
        sum_click INT NOT NULL DEFAULT 0,
        is_before_day_0 BIT NOT NULL DEFAULT 0,
        is_before_day_28 BIT NOT NULL DEFAULT 0,
        CONSTRAINT FK_FactStudentActivity_Student FOREIGN KEY (StudentKey) REFERENCES dbo.DimStudent(StudentKey),
        CONSTRAINT FK_FactStudentActivity_Vle FOREIGN KEY (VleResourceKey) REFERENCES dbo.DimVleResource(VleResourceKey),
        CONSTRAINT FK_FactStudentActivity_Course FOREIGN KEY (CourseKey) REFERENCES dbo.DimCourse(CourseKey)
    );
    PRINT 'Table FactStudentActivity created successfully (Index will be added post-bulk-load).';
END
GO
