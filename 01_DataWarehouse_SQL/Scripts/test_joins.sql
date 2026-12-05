-- =======================================================================
-- Script: test_joins.sql
-- Module: 01_DataWarehouse_SQL (BI-14: DDL Execution, PK/FK & JOIN Verification)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   1. Verifies all Star Schema tables, Primary Keys, Unique Constraints,
--      Foreign Keys, and Check Constraints are active.
--   2. Tests Staging -> Dimension JOIN integrity (ensures 0 rows lost on lookup).
--   3. Tests Fact -> Dimension Star Schema JOINs (supports both pre-BI-20
--      transactional dry-run and post-BI-20 populated Fact verification).
--   4. Runs Negative Constraint Tests (FK, UQ, CK) inside TRY/CATCH + ROLLBACK.
--   5. Audits FK index coverage on FactEnrollment and FactStudentAssessment.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
PRINT '=================================================================';
PRINT 'BI-14: STAR SCHEMA DDL, PK/FK & JOIN INTEGRITY VERIFICATION';
PRINT '=================================================================';

-- -----------------------------------------------------------------------
-- 1. Metadata Audit: Tables, PKs, UQs, FKs, CKs
-- -----------------------------------------------------------------------
DECLARE @DimCount INT = (
    SELECT COUNT(*) FROM sys.tables t
    JOIN sys.schemas s ON t.schema_id = s.schema_id
    WHERE s.name = 'dbo'
      AND t.name IN ('DimStudent', 'DimCourse', 'DimAssessment', 'DimVleResource', 'DimDate')
);
DECLARE @FactCount INT = (
    SELECT COUNT(*) FROM sys.tables t
    JOIN sys.schemas s ON t.schema_id = s.schema_id
    WHERE s.name = 'dbo'
      AND t.name IN ('FactEnrollment', 'FactStudentAssessment', 'FactStudentActivity')
);
DECLARE @FkCount INT = (
    SELECT COUNT(*) FROM sys.foreign_keys
    WHERE OBJECT_SCHEMA_NAME(parent_object_id) = 'dbo'
      AND OBJECT_NAME(parent_object_id) IN ('FactEnrollment', 'FactStudentAssessment', 'FactStudentActivity')
);

SELECT
    @DimCount AS DimensionTablesPresent,
    @FactCount AS FactTablesPresent,
    @FkCount AS EnforcedForeignKeys,
    CASE WHEN @DimCount = 5 AND @FactCount = 3 AND @FkCount = 10 THEN 'PASS' ELSE 'FAIL' END AS SchemaMetadataStatus;

-- -----------------------------------------------------------------------
-- 2. Staging -> Dimension Lookup JOIN Verification (Zero Unmatched Keys)
-- -----------------------------------------------------------------------
IF OBJECT_ID('stg.studentInfo', 'U') IS NOT NULL
   AND EXISTS (SELECT 1 FROM stg.studentInfo)
   AND EXISTS (SELECT 1 FROM dbo.DimStudent)
   AND EXISTS (SELECT 1 FROM dbo.DimCourse)
BEGIN
    PRINT '--- Checking Staging-to-Dimension JOINs (Enrollment & Assessment) ---';

    SELECT
        'Enrollment Lookup (stg.studentInfo + stg.studentRegistration -> DimStudent + DimCourse)' AS JoinCheck,
        COUNT(*) AS SourceRows,
        SUM(CASE WHEN ds.StudentKey IS NOT NULL AND dc.CourseKey IS NOT NULL THEN 1 ELSE 0 END) AS MatchedRows,
        SUM(CASE WHEN ds.StudentKey IS NULL OR dc.CourseKey IS NULL THEN 1 ELSE 0 END) AS DroppedRows,
        CASE WHEN SUM(CASE WHEN ds.StudentKey IS NULL OR dc.CourseKey IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS Status
    FROM stg.studentInfo si
    LEFT JOIN stg.studentRegistration sr
        ON si.code_module = sr.code_module
       AND si.code_presentation = sr.code_presentation
       AND si.id_student = sr.id_student
    LEFT JOIN dbo.DimStudent ds
        ON si.id_student = ds.id_student
    LEFT JOIN dbo.DimCourse dc
        ON si.code_module = dc.code_module
       AND si.code_presentation = dc.code_presentation;
END
ELSE
BEGIN
    PRINT 'INFO: stg.studentInfo or dbo.DimStudent/DimCourse is empty; skipping Staging enrollment lookup check.';
END

IF OBJECT_ID('stg.studentAssessment', 'U') IS NOT NULL
   AND EXISTS (SELECT 1 FROM stg.studentAssessment)
   AND EXISTS (SELECT 1 FROM dbo.DimAssessment)
   AND EXISTS (SELECT 1 FROM dbo.DimStudent)
BEGIN
    SELECT
        'Assessment Lookup (stg.studentAssessment -> DimAssessment + DimCourse + DimStudent + DimDate)' AS JoinCheck,
        COUNT(*) AS SourceRows,
        SUM(CASE WHEN ds.StudentKey IS NOT NULL AND da.AssessmentKey IS NOT NULL AND dc.CourseKey IS NOT NULL AND dd.DateKey IS NOT NULL THEN 1 ELSE 0 END) AS MatchedRows,
        SUM(CASE WHEN ds.StudentKey IS NULL OR da.AssessmentKey IS NULL OR dc.CourseKey IS NULL OR dd.DateKey IS NULL THEN 1 ELSE 0 END) AS DroppedRows,
        SUM(CASE WHEN sa.score IS NULL THEN 1 ELSE 0 END) AS MissingScoreRows,
        CASE WHEN SUM(CASE WHEN ds.StudentKey IS NULL OR da.AssessmentKey IS NULL OR dc.CourseKey IS NULL OR dd.DateKey IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS Status
    FROM stg.studentAssessment sa
    LEFT JOIN dbo.DimAssessment da
        ON sa.id_assessment = da.id_assessment
    LEFT JOIN dbo.DimCourse dc
        ON da.code_module = dc.code_module
       AND da.code_presentation = dc.code_presentation
    LEFT JOIN dbo.DimStudent ds
        ON sa.id_student = ds.id_student
    LEFT JOIN dbo.DimDate dd
        ON sa.date_submitted = dd.DateKey;
END
ELSE
BEGIN
    PRINT 'INFO: stg.studentAssessment or Dimensions empty; skipping Staging assessment lookup check.';
END

IF OBJECT_ID('stg.studentVle', 'U') IS NOT NULL
   AND EXISTS (SELECT 1 FROM stg.studentVle)
   AND EXISTS (SELECT 1 FROM dbo.DimVleResource)
BEGIN
    SELECT
        'Activity Lookup (stg.studentVle -> DimVleResource + DimCourse + DimStudent + DimDate)' AS JoinCheck,
        COUNT(*) AS SourceRows,
        SUM(CASE WHEN ds.StudentKey IS NOT NULL AND dv.VleResourceKey IS NOT NULL AND dc.CourseKey IS NOT NULL AND dd.DateKey IS NOT NULL THEN 1 ELSE 0 END) AS MatchedRows,
        SUM(CASE WHEN ds.StudentKey IS NULL OR dv.VleResourceKey IS NULL OR dc.CourseKey IS NULL OR dd.DateKey IS NULL THEN 1 ELSE 0 END) AS DroppedRows,
        CASE WHEN SUM(CASE WHEN ds.StudentKey IS NULL OR dv.VleResourceKey IS NULL OR dc.CourseKey IS NULL OR dd.DateKey IS NULL THEN 1 ELSE 0 END) = 0 THEN 'PASS' ELSE 'FAIL' END AS Status
    FROM stg.studentVle sv
    LEFT JOIN dbo.DimVleResource dv
        ON sv.id_site = dv.id_site
    LEFT JOIN dbo.DimCourse dc
        ON sv.code_module = dc.code_module
       AND sv.code_presentation = dc.code_presentation
    LEFT JOIN dbo.DimStudent ds
        ON sv.id_student = ds.id_student
    LEFT JOIN dbo.DimDate dd
        ON sv.date = dd.DateKey;
END
GO

-- -----------------------------------------------------------------------
-- 3. Fact -> Dimension Star Schema JOIN Verification (Zero Dropped Rows)
-- -----------------------------------------------------------------------
PRINT '--- Checking Fact-to-Dimension Star Schema JOINs ---';

DECLARE @FactEnrTotal INT = (SELECT COUNT(*) FROM dbo.FactEnrollment);
DECLARE @FactEnrJoined INT = (
    SELECT COUNT(*)
    FROM dbo.FactEnrollment fe
    INNER JOIN dbo.DimStudent ds ON fe.StudentKey = ds.StudentKey
    INNER JOIN dbo.DimCourse dc ON fe.CourseKey = dc.CourseKey
);

DECLARE @FactAsmtTotal INT = (SELECT COUNT(*) FROM dbo.FactStudentAssessment);
DECLARE @FactAsmtJoined INT = (
    SELECT COUNT(*)
    FROM dbo.FactStudentAssessment fa
    INNER JOIN dbo.DimStudent ds ON fa.StudentKey = ds.StudentKey
    INNER JOIN dbo.DimAssessment da ON fa.AssessmentKey = da.AssessmentKey
    INNER JOIN dbo.DimCourse dc ON fa.CourseKey = dc.CourseKey
    INNER JOIN dbo.DimDate dd ON fa.date_submitted = dd.DateKey
);

DECLARE @FactActTotal BIGINT = (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity);
DECLARE @FactActJoined BIGINT = (
    SELECT COUNT_BIG(*)
    FROM dbo.FactStudentActivity fv
    INNER JOIN dbo.DimStudent ds ON fv.StudentKey = ds.StudentKey
    INNER JOIN dbo.DimVleResource dv ON fv.VleResourceKey = dv.VleResourceKey
    INNER JOIN dbo.DimCourse dc ON fv.CourseKey = dc.CourseKey
    INNER JOIN dbo.DimDate dd ON fv.date_relative = dd.DateKey
);

SELECT 'FactEnrollment INNER JOIN DimStudent + DimCourse' AS JoinTest, @FactEnrTotal AS FactRows, @FactEnrJoined AS JoinedRows, (@FactEnrTotal - @FactEnrJoined) AS DroppedRows,
       CASE WHEN @FactEnrTotal = @FactEnrJoined THEN 'PASS' ELSE 'FAIL' END AS Status
UNION ALL
SELECT 'FactStudentAssessment INNER JOIN DimStudent + DimAssessment + DimCourse + DimDate', @FactAsmtTotal, @FactAsmtJoined, (@FactAsmtTotal - @FactAsmtJoined),
       CASE WHEN @FactAsmtTotal = @FactAsmtJoined THEN 'PASS' ELSE 'FAIL' END
UNION ALL
SELECT 'FactStudentActivity INNER JOIN DimStudent + DimVleResource + DimCourse + DimDate', @FactActTotal, @FactActJoined, (@FactActTotal - @FactActJoined),
       CASE WHEN @FactActTotal = @FactActJoined THEN 'PASS' ELSE 'FAIL' END;

-- If FactEnrollment is still empty (pre-BI-20), run a rolled-back live JOIN + UQ test
IF @FactEnrTotal = 0 AND EXISTS (SELECT 1 FROM dbo.DimStudent) AND EXISTS (SELECT 1 FROM dbo.DimCourse) AND EXISTS (SELECT 1 FROM dbo.DimAssessment)
BEGIN
    PRINT '--- Running Transactional Dry-Run Fact JOIN & Duplicate Grain Test (ROLLBACK) ---';
    DECLARE @SampleStudentKey INT = (SELECT TOP 1 StudentKey FROM dbo.DimStudent ORDER BY StudentKey);
    DECLARE @SampleCourseKey INT = (SELECT TOP 1 CourseKey FROM dbo.DimCourse ORDER BY CourseKey);
    DECLARE @SampleAsmtKey INT = (SELECT TOP 1 AssessmentKey FROM dbo.DimAssessment ORDER BY AssessmentKey);
    DECLARE @DryRunEnrCount INT = 0;
    DECLARE @DryRunAsmtCount INT = 0;
    DECLARE @UniqueViolationCaught BIT = 0;

    BEGIN TRAN;
        INSERT INTO dbo.FactEnrollment (StudentKey, CourseKey, age_band, num_of_prev_attempts, studied_credits, date_registration, final_result, is_passed)
        VALUES (@SampleStudentKey, @SampleCourseKey, N'0-35', 0, 60, -30, N'Pass', 1);

        INSERT INTO dbo.FactStudentAssessment (StudentKey, AssessmentKey, CourseKey, date_submitted, is_banked, score, is_missing_score)
        VALUES (@SampleStudentKey, @SampleAsmtKey, @SampleCourseKey, 18, 0, 85.00, 0);

        SELECT @DryRunEnrCount = COUNT(*)
        FROM dbo.FactEnrollment fe
        INNER JOIN dbo.DimStudent ds ON fe.StudentKey = ds.StudentKey
        INNER JOIN dbo.DimCourse dc ON fe.CourseKey = dc.CourseKey;

        SELECT @DryRunAsmtCount = COUNT(*)
        FROM dbo.FactStudentAssessment fa
        INNER JOIN dbo.DimStudent ds ON fa.StudentKey = ds.StudentKey
        INNER JOIN dbo.DimAssessment da ON fa.AssessmentKey = da.AssessmentKey
        INNER JOIN dbo.DimCourse dc ON fa.CourseKey = dc.CourseKey
        INNER JOIN dbo.DimDate dd ON fa.date_submitted = dd.DateKey;

        BEGIN TRY
            INSERT INTO dbo.FactEnrollment (StudentKey, CourseKey, final_result)
            VALUES (@SampleStudentKey, @SampleCourseKey, N'Pass');
        END TRY
        BEGIN CATCH
            SET @UniqueViolationCaught = 1;
        END CATCH;
    ROLLBACK TRAN;

    SELECT
        @DryRunEnrCount AS DryRunEnrollmentJoinRows,
        @DryRunAsmtCount AS DryRunAssessmentJoinRows,
        @UniqueViolationCaught AS DuplicateEnrollmentRejected,
        CASE WHEN @DryRunEnrCount = 1 AND @DryRunAsmtCount = 1 AND @UniqueViolationCaught = 1 THEN 'PASS' ELSE 'FAIL' END AS DryRunStatus;
END
GO

-- -----------------------------------------------------------------------
-- 4. Negative Constraint Enforcement Tests (FK & CHECK Rejection)
-- -----------------------------------------------------------------------
PRINT '--- Running Negative Constraint Enforcement Tests ---';
DECLARE @Results TABLE (TestCase NVARCHAR(120), Status NVARCHAR(10), ErrorMessage NVARCHAR(400));

BEGIN TRY
    INSERT INTO dbo.FactEnrollment (StudentKey, CourseKey, final_result) VALUES (-999, -999, N'Pass');
    INSERT INTO @Results VALUES ('FK_FactEnrollment_Student rejects invalid StudentKey', 'FAIL', 'Insert succeeded unexpectedly');
END TRY
BEGIN CATCH
    INSERT INTO @Results VALUES ('FK_FactEnrollment_Student rejects invalid StudentKey', 'PASS', LEFT(ERROR_MESSAGE(), 400));
END CATCH;

IF EXISTS (SELECT 1 FROM dbo.DimStudent)
BEGIN
    DECLARE @ValidStudentKey INT = (SELECT TOP 1 StudentKey FROM dbo.DimStudent ORDER BY StudentKey);
    BEGIN TRY
        INSERT INTO dbo.FactEnrollment (StudentKey, CourseKey, final_result) VALUES (@ValidStudentKey, -999, N'Pass');
        INSERT INTO @Results VALUES ('FK_FactEnrollment_Course rejects invalid CourseKey', 'FAIL', 'Insert succeeded unexpectedly');
    END TRY
    BEGIN CATCH
        INSERT INTO @Results VALUES ('FK_FactEnrollment_Course rejects invalid CourseKey', 'PASS', LEFT(ERROR_MESSAGE(), 400));
    END CATCH;
END

BEGIN TRY
    INSERT INTO dbo.FactStudentAssessment (StudentKey, AssessmentKey, CourseKey, date_submitted, score)
    VALUES (-999, -999, -999, -9999, 80.00);
    INSERT INTO @Results VALUES ('FK_FactStudentAssessment rejects invalid Dimension/Date keys', 'FAIL', 'Insert succeeded unexpectedly');
END TRY
BEGIN CATCH
    INSERT INTO @Results VALUES ('FK_FactStudentAssessment rejects invalid Dimension/Date keys', 'PASS', LEFT(ERROR_MESSAGE(), 400));
END CATCH;

IF EXISTS (SELECT 1 FROM dbo.DimStudent) AND EXISTS (SELECT 1 FROM dbo.DimCourse)
BEGIN
    DECLARE @SKey INT = (SELECT TOP 1 StudentKey FROM dbo.DimStudent ORDER BY StudentKey);
    DECLARE @CKey INT = (SELECT TOP 1 CourseKey FROM dbo.DimCourse ORDER BY CourseKey);
    BEGIN TRY
        INSERT INTO dbo.FactEnrollment (StudentKey, CourseKey, final_result) VALUES (@SKey, @CKey, N'InvalidOutcome');
        INSERT INTO @Results VALUES ('CK_FactEnrollment_FinalResult rejects invalid outcome', 'FAIL', 'Insert succeeded unexpectedly');
    END TRY
    BEGIN CATCH
        INSERT INTO @Results VALUES ('CK_FactEnrollment_FinalResult rejects invalid outcome', 'PASS', LEFT(ERROR_MESSAGE(), 400));
    END CATCH;
END

IF EXISTS (SELECT 1 FROM dbo.DimStudent) AND EXISTS (SELECT 1 FROM dbo.DimAssessment) AND EXISTS (SELECT 1 FROM dbo.DimCourse)
BEGIN
    DECLARE @S2 INT = (SELECT TOP 1 StudentKey FROM dbo.DimStudent ORDER BY StudentKey);
    DECLARE @A2 INT = (SELECT TOP 1 AssessmentKey FROM dbo.DimAssessment ORDER BY AssessmentKey);
    DECLARE @C2 INT = (SELECT TOP 1 CourseKey FROM dbo.DimCourse ORDER BY CourseKey);
    BEGIN TRY
        INSERT INTO dbo.FactStudentAssessment (StudentKey, AssessmentKey, CourseKey, date_submitted, score)
        VALUES (@S2, @A2, @C2, 15, 105.00);
        INSERT INTO @Results VALUES ('CK_FactStudentAssessment_Score rejects score > 100', 'FAIL', 'Insert succeeded unexpectedly');
    END TRY
    BEGIN CATCH
        INSERT INTO @Results VALUES ('CK_FactStudentAssessment_Score rejects score > 100', 'PASS', LEFT(ERROR_MESSAGE(), 400));
    END CATCH;
END

SELECT TestCase, Status, ErrorMessage FROM @Results;
GO

-- -----------------------------------------------------------------------
-- 5. Index Coverage Audit (Preventing Unwarranted Full Table Scans on JOINs)
-- -----------------------------------------------------------------------
PRINT '--- Auditing FK Index Coverage on Core Fact Tables ---';
SELECT
    OBJECT_NAME(fkc.parent_object_id) AS FactTable,
    COL_NAME(fkc.parent_object_id, fkc.parent_column_id) AS ForeignKeyColumn,
    COALESCE(MAX(i.name), 'MISSING INDEX') AS SupportingIndex,
    CASE WHEN MAX(i.name) IS NOT NULL THEN 'PASS' ELSE 'WARN (Post-Load CCIX)' END AS IndexStatus
FROM sys.foreign_key_columns fkc
LEFT JOIN sys.index_columns ic
    ON fkc.parent_object_id = ic.object_id
   AND fkc.parent_column_id = ic.column_id
   AND ic.index_column_id = 1
LEFT JOIN sys.indexes i
    ON ic.object_id = i.object_id
   AND ic.index_id = i.index_id
WHERE OBJECT_SCHEMA_NAME(fkc.parent_object_id) = 'dbo'
  AND OBJECT_NAME(fkc.parent_object_id) IN ('FactEnrollment', 'FactStudentAssessment')
GROUP BY fkc.parent_object_id, fkc.parent_column_id
ORDER BY FactTable, ForeignKeyColumn;
GO
