-- =======================================================================
-- Script: DW_Integrity_Audit_Report.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-44)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Comprehensive Data Warehouse Referential Integrity, Grain Uniqueness,
--   Statistical Parity (vs. Raw CSV / Staging), Constraint Trust, and
--   Query Performance Audit Report for StudentAnalytics_DW.
--
-- Usage:
--   sqlcmd -S localhost -E -b -i "01_DataWarehouse_SQL\Scripts\DW_Integrity_Audit_Report.sql"
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
GO

PRINT '=================================================================';
PRINT 'BI-44: 1. REFERENTIAL INTEGRITY AUDIT (LEFT JOIN ORPHAN CHECKS)';
PRINT '=================================================================';

SELECT CheckName, OrphanCount,
       CASE WHEN OrphanCount = 0 THEN N'PASS' ELSE N'FAIL' END AS Status
FROM (
    SELECT N'FactEnrollment -> DimStudent' AS CheckName,
           (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL) AS OrphanCount
    UNION ALL
    SELECT N'FactEnrollment -> DimCourse',
           (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment f LEFT JOIN dbo.DimCourse d ON f.CourseKey = d.CourseKey WHERE d.CourseKey IS NULL)
    UNION ALL
    SELECT N'FactStudentAssessment -> DimStudent',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL)
    UNION ALL
    SELECT N'FactStudentAssessment -> DimAssessment',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimAssessment d ON f.AssessmentKey = d.AssessmentKey WHERE d.AssessmentKey IS NULL)
    UNION ALL
    SELECT N'FactStudentAssessment -> DimCourse',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimCourse d ON f.CourseKey = d.CourseKey WHERE d.CourseKey IS NULL)
    UNION ALL
    SELECT N'FactStudentAssessment -> DimDate',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment f LEFT JOIN dbo.DimDate d ON f.date_submitted = d.DateKey WHERE d.DateKey IS NULL)
    UNION ALL
    SELECT N'FactStudentActivity -> DimStudent',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimStudent d ON f.StudentKey = d.StudentKey WHERE d.StudentKey IS NULL)
    UNION ALL
    SELECT N'FactStudentActivity -> DimVleResource',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimVleResource d ON f.VleResourceKey = d.VleResourceKey WHERE d.VleResourceKey IS NULL)
    UNION ALL
    SELECT N'FactStudentActivity -> DimCourse',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimCourse d ON f.CourseKey = d.CourseKey WHERE d.CourseKey IS NULL)
    UNION ALL
    SELECT N'FactStudentActivity -> DimDate',
           (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity f LEFT JOIN dbo.DimDate d ON f.date_relative = d.DateKey WHERE d.DateKey IS NULL)
    UNION ALL
    SELECT N'ML_Predictions -> FactEnrollment (Composite Key)',
           (SELECT COUNT_BIG(*)
            FROM dbo.ML_Predictions m
            LEFT JOIN dbo.DimStudent ds ON m.id_student = ds.id_student
            LEFT JOIN dbo.DimCourse dc ON m.code_module = dc.code_module AND m.code_presentation = dc.code_presentation
            LEFT JOIN dbo.FactEnrollment fe ON ds.StudentKey = fe.StudentKey AND dc.CourseKey = fe.CourseKey
            WHERE fe.EnrollmentKey IS NULL)
) AS OrphanChecks;
GO

PRINT '=================================================================';
PRINT 'BI-44: 2. COMPOSITE KEY & GRAIN UNIQUENESS AUDIT';
PRINT '=================================================================';

SELECT GrainCheck, DuplicateGroups,
       CASE WHEN DuplicateGroups = 0 THEN N'PASS' ELSE N'FAIL' END AS Status
FROM (
    SELECT N'DimStudent (id_student)' AS GrainCheck,
           (SELECT COUNT(*) FROM (SELECT id_student FROM dbo.DimStudent GROUP BY id_student HAVING COUNT(*) > 1) x) AS DuplicateGroups
    UNION ALL
    SELECT N'DimCourse (code_module, code_presentation)',
           (SELECT COUNT(*) FROM (SELECT code_module, code_presentation FROM dbo.DimCourse GROUP BY code_module, code_presentation HAVING COUNT(*) > 1) x)
    UNION ALL
    SELECT N'DimAssessment (id_assessment)',
           (SELECT COUNT(*) FROM (SELECT id_assessment FROM dbo.DimAssessment GROUP BY id_assessment HAVING COUNT(*) > 1) x)
    UNION ALL
    SELECT N'FactEnrollment (StudentKey, CourseKey)',
           (SELECT COUNT(*) FROM (SELECT StudentKey, CourseKey FROM dbo.FactEnrollment GROUP BY StudentKey, CourseKey HAVING COUNT(*) > 1) x)
    UNION ALL
    SELECT N'FactStudentAssessment (StudentKey, AssessmentKey)',
           (SELECT COUNT(*) FROM (SELECT StudentKey, AssessmentKey FROM dbo.FactStudentAssessment GROUP BY StudentKey, AssessmentKey HAVING COUNT(*) > 1) x)
    UNION ALL
    SELECT N'ML_Predictions (id_student, code_module, code_presentation)',
           (SELECT COUNT(*) FROM (SELECT id_student, code_module, code_presentation FROM dbo.ML_Predictions GROUP BY id_student, code_module, code_presentation HAVING COUNT(*) > 1) x)
) AS GrainChecks;
GO

PRINT '=================================================================';
PRINT 'BI-44: 3. STATISTICAL PARITY AUDIT (STAGING / RAW CSV VS. STAR SCHEMA)';
PRINT '=================================================================';

SELECT
    N'FactEnrollment' AS TableName,
    (SELECT COUNT_BIG(*) FROM stg.studentInfo) AS StagingRows,
    (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment) AS WarehouseRows,
    (SELECT SUM(CASE WHEN LTRIM(RTRIM(final_result)) IN (N'Pass', N'Distinction') THEN 1 ELSE 0 END) FROM stg.studentInfo) AS StagingPassed,
    (SELECT SUM(CAST(is_passed AS INT)) FROM dbo.FactEnrollment) AS WarehousePassed,
    CASE
        WHEN (SELECT COUNT_BIG(*) FROM stg.studentInfo) = (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment)
         AND (SELECT SUM(CASE WHEN LTRIM(RTRIM(final_result)) IN (N'Pass', N'Distinction') THEN 1 ELSE 0 END) FROM stg.studentInfo)
           = (SELECT SUM(CAST(is_passed AS INT)) FROM dbo.FactEnrollment)
        THEN N'PASS' ELSE N'FAIL'
    END AS Status;

SELECT
    N'FactStudentAssessment' AS TableName,
    (SELECT COUNT_BIG(*) FROM stg.studentAssessment) AS StagingRows,
    (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment) AS WarehouseRows,
    (SELECT CAST(AVG(CAST(score AS DECIMAL(10,4))) AS DECIMAL(10,4)) FROM stg.studentAssessment) AS StagingAvgScore,
    (SELECT CAST(AVG(CAST(score AS DECIMAL(10,4))) AS DECIMAL(10,4)) FROM dbo.FactStudentAssessment) AS WarehouseAvgScore,
    (SELECT SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END) FROM stg.studentAssessment) AS StagingNullScores,
    (SELECT SUM(CAST(is_missing_score AS INT)) FROM dbo.FactStudentAssessment) AS WarehouseNullScores,
    CASE
        WHEN (SELECT COUNT_BIG(*) FROM stg.studentAssessment) = (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment)
         AND (SELECT CAST(AVG(CAST(score AS DECIMAL(10,4))) AS DECIMAL(10,4)) FROM stg.studentAssessment)
           = (SELECT CAST(AVG(CAST(score AS DECIMAL(10,4))) AS DECIMAL(10,4)) FROM dbo.FactStudentAssessment)
         AND (SELECT SUM(CASE WHEN score IS NULL THEN 1 ELSE 0 END) FROM stg.studentAssessment)
           = (SELECT SUM(CAST(is_missing_score AS INT)) FROM dbo.FactStudentAssessment)
        THEN N'PASS' ELSE N'FAIL'
    END AS Status;

SELECT
    N'FactStudentActivity' AS TableName,
    (SELECT COUNT_BIG(*) FROM stg.studentVle) AS StagingRows,
    (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity) AS WarehouseRows,
    (SELECT SUM(CAST(sum_click AS BIGINT)) FROM stg.studentVle) AS StagingTotalClicks,
    (SELECT SUM(CAST(sum_click AS BIGINT)) FROM dbo.FactStudentActivity) AS WarehouseTotalClicks,
    CASE
        WHEN (SELECT COUNT_BIG(*) FROM stg.studentVle) = (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity)
         AND (SELECT SUM(CAST(sum_click AS BIGINT)) FROM stg.studentVle)
           = (SELECT SUM(CAST(sum_click AS BIGINT)) FROM dbo.FactStudentActivity)
        THEN N'PASS' ELSE N'FAIL'
    END AS Status;
GO

PRINT '=================================================================';
PRINT 'BI-44: 4. CHECK CONSTRAINTS & FOREIGN KEY TRUST AUDIT';
PRINT '=================================================================';

SELECT
    N'Foreign Keys' AS ConstraintCategory,
    COUNT(*) AS TotalConstraints,
    SUM(CASE WHEN is_disabled = 0 AND is_not_trusted = 0 THEN 1 ELSE 0 END) AS EnforcedAndTrusted,
    CASE WHEN COUNT(*) = SUM(CASE WHEN is_disabled = 0 AND is_not_trusted = 0 THEN 1 ELSE 0 END)
         THEN N'PASS' ELSE N'FAIL' END AS Status
FROM sys.foreign_keys
WHERE SCHEMA_NAME(schema_id) = N'dbo'
UNION ALL
SELECT
    N'Check Constraints',
    COUNT(*),
    SUM(CASE WHEN is_disabled = 0 AND is_not_trusted = 0 THEN 1 ELSE 0 END),
    CASE WHEN COUNT(*) = SUM(CASE WHEN is_disabled = 0 AND is_not_trusted = 0 THEN 1 ELSE 0 END)
         THEN N'PASS' ELSE N'FAIL' END
FROM sys.check_constraints
WHERE SCHEMA_NAME(schema_id) = N'dbo';
GO

PRINT '=================================================================';
PRINT 'BI-44: 5. ANALYTICAL QUERY PERFORMANCE BENCHMARK (< 500ms TARGET)';
PRINT '=================================================================';

SET STATISTICS TIME ON;

SELECT COUNT_BIG(*) AS EnrollmentSummaryRows FROM dbo.vw_PowerBI_EnrollmentSummary;
SELECT COUNT_BIG(*) AS AssessmentPerformanceRows FROM dbo.vw_PowerBI_AssessmentPerformance;
SELECT COUNT_BIG(*) AS EarlyWarningRiskRows FROM dbo.vw_PowerBI_EarlyWarning_Risk;
SELECT COUNT_BIG(*) AS MlFeaturesDay28Rows FROM dbo.vw_ML_Features_Day28;

SET STATISTICS TIME OFF;
GO
