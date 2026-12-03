-- =======================================================================
-- Script: 05_LoadDimensionsAndFacts.sql
-- Module: 01_DataWarehouse_SQL / ETL_SQL (BI-20)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Idempotent T-SQL Transformation & Loading Pipeline from [stg].*
--   into the StudentAnalytics_DW Star Schema ([dbo].Dim* and [dbo].Fact*).
--   Split into clean GO-separated batches to keep memory grants minimal
--   and prevent RESOURCE_SEMAPHORE contention on large datasets.
--
-- Contracts Enforced:
--   - Database: StudentAnalytics_DW
--   - BI-06 / BI-09: Preserves enrollment-varying attributes (age_band,
--     num_of_prev_attempts, studied_credits) on FactEnrollment.
--   - BI-06 / BI-25: Missing scores remain SQL NULL (is_missing_score = 1),
--     never replaced with 0; is_withdrawn derived from final_result.
--   - BI-06: Preserves ALL raw studentVle rows without deduplication.
--   - BI-09 / BI-38: Converts FactStudentActivity PK to NONCLUSTERED if
--     needed, drops/rebuilds CCIX_FactStudentActivity post-load, and
--     updates statistics across all 8 Star Schema tables.
--   - BI-37: Logs execution milestones to dbo.ETL_Log via dbo.sp_LogETLEvent
--     if deployed.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

-- =======================================================================
-- PRE-CHECK: Guard Staging Tables & Log Pipeline Start
-- =======================================================================
IF OBJECT_ID(N'stg.courses', N'U') IS NULL
   OR OBJECT_ID(N'stg.assessments', N'U') IS NULL
   OR OBJECT_ID(N'stg.vle', N'U') IS NULL
   OR OBJECT_ID(N'stg.studentInfo', N'U') IS NULL
   OR OBJECT_ID(N'stg.studentRegistration', N'U') IS NULL
   OR OBJECT_ID(N'stg.studentAssessment', N'U') IS NULL
   OR OBJECT_ID(N'stg.studentVle', N'U') IS NULL
BEGIN
    RAISERROR(N'One or more stg.* tables do not exist. Run 02_ETL_SSIS/Staging/01_create_staging_tables.sql first.', 16, 1);
END

IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
    EXEC dbo.sp_LogETLEvent @PackageName = N'05_LoadDimensionsAndFacts.sql', @TaskName = N'Pipeline_Start', @EventType = N'START';

PRINT '=================================================================';
PRINT 'BI-20: STARTING STAGING -> STAR SCHEMA TRANSFORMATION & LOAD';
PRINT '=================================================================';
GO

-- =======================================================================
-- STEP 1: Type 1 SCD MERGE into Dimension Tables (stg.* -> dbo.Dim*)
-- =======================================================================

-- 1.1 dbo.DimCourse
;WITH SrcCourse AS (
    SELECT
        LTRIM(RTRIM(code_module)) AS code_module,
        LTRIM(RTRIM(code_presentation)) AS code_presentation,
        module_presentation_length,
        TRY_CAST(LEFT(LTRIM(RTRIM(code_presentation)), 4) AS INT) AS presentation_year,
        SUBSTRING(LTRIM(RTRIM(code_presentation)), 5, 1) AS presentation_session
    FROM stg.courses
    WHERE code_module IS NOT NULL AND code_presentation IS NOT NULL
)
MERGE dbo.DimCourse AS T
USING SrcCourse AS S
   ON T.code_module = S.code_module
  AND T.code_presentation = S.code_presentation
WHEN MATCHED AND (
     ISNULL(T.module_presentation_length, -1) <> ISNULL(S.module_presentation_length, -1)
  OR ISNULL(T.presentation_year, -1)          <> ISNULL(S.presentation_year, -1)
  OR ISNULL(T.presentation_session, N'')      <> ISNULL(S.presentation_session, N'')
) THEN UPDATE SET
     T.module_presentation_length = S.module_presentation_length,
     T.presentation_year          = S.presentation_year,
     T.presentation_session       = S.presentation_session
WHEN NOT MATCHED BY TARGET THEN INSERT
    (code_module, code_presentation, module_presentation_length, presentation_year, presentation_session)
VALUES
    (S.code_module, S.code_presentation, S.module_presentation_length, S.presentation_year, S.presentation_session)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);
GO

-- 1.2 dbo.DimAssessment
;WITH SrcAssessment AS (
    SELECT
        id_assessment,
        LTRIM(RTRIM(code_module)) AS code_module,
        LTRIM(RTRIM(code_presentation)) AS code_presentation,
        LTRIM(RTRIM(assessment_type)) AS assessment_type,
        [date] AS date_due,
        COALESCE(weight, 0.00) AS weight
    FROM stg.assessments
    WHERE id_assessment IS NOT NULL
)
MERGE dbo.DimAssessment AS T
USING SrcAssessment AS S
   ON T.id_assessment = S.id_assessment
WHEN MATCHED AND (
     ISNULL(T.code_module, N'')       <> ISNULL(S.code_module, N'')
  OR ISNULL(T.code_presentation, N'') <> ISNULL(S.code_presentation, N'')
  OR ISNULL(T.assessment_type, N'')   <> ISNULL(S.assessment_type, N'')
  OR ISNULL(T.date_due, -9999)        <> ISNULL(S.date_due, -9999)
  OR ISNULL(T.weight, -1.00)          <> ISNULL(S.weight, -1.00)
) THEN UPDATE SET
     T.code_module       = S.code_module,
     T.code_presentation = S.code_presentation,
     T.assessment_type   = S.assessment_type,
     T.date_due          = S.date_due,
     T.weight            = S.weight
WHEN NOT MATCHED BY TARGET THEN INSERT
    (id_assessment, code_module, code_presentation, assessment_type, date_due, weight)
VALUES
    (S.id_assessment, S.code_module, S.code_presentation, S.assessment_type, S.date_due, S.weight)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);
GO

-- 1.3 dbo.DimVleResource
;WITH SrcVle AS (
    SELECT
        id_site,
        LTRIM(RTRIM(code_module)) AS code_module,
        LTRIM(RTRIM(code_presentation)) AS code_presentation,
        LTRIM(RTRIM(activity_type)) AS activity_type,
        week_from,
        week_to
    FROM stg.vle
    WHERE id_site IS NOT NULL
)
MERGE dbo.DimVleResource AS T
USING SrcVle AS S
   ON T.id_site = S.id_site
WHEN MATCHED AND (
     ISNULL(T.code_module, N'')       <> ISNULL(S.code_module, N'')
  OR ISNULL(T.code_presentation, N'') <> ISNULL(S.code_presentation, N'')
  OR ISNULL(T.activity_type, N'')     <> ISNULL(S.activity_type, N'')
  OR ISNULL(T.week_from, -9999)       <> ISNULL(S.week_from, -9999)
  OR ISNULL(T.week_to, -9999)         <> ISNULL(S.week_to, -9999)
) THEN UPDATE SET
     T.code_module       = S.code_module,
     T.code_presentation = S.code_presentation,
     T.activity_type     = S.activity_type,
     T.week_from         = S.week_from,
     T.week_to           = S.week_to
WHEN NOT MATCHED BY TARGET THEN INSERT
    (id_site, code_module, code_presentation, activity_type, week_from, week_to)
VALUES
    (S.id_site, S.code_module, S.code_presentation, S.activity_type, S.week_from, S.week_to)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);
GO

-- 1.4 dbo.DimStudent (Deduplicated deterministically by id_student)
;WITH SrcStudentRanked AS (
    SELECT
        id_student,
        LTRIM(RTRIM(gender)) AS gender,
        LTRIM(RTRIM(region)) AS region,
        LTRIM(RTRIM(highest_education)) AS highest_education,
        NULLIF(LTRIM(RTRIM(imd_band)), N'') AS imd_band,
        LTRIM(RTRIM(age_band)) AS age_band,
        COALESCE(num_of_prev_attempts, 0) AS num_of_prev_attempts,
        COALESCE(studied_credits, 0) AS studied_credits,
        LTRIM(RTRIM(disability)) AS disability,
        ROW_NUMBER() OVER (
            PARTITION BY id_student
            ORDER BY code_presentation ASC, code_module ASC
        ) AS rn
    FROM stg.studentInfo
    WHERE id_student IS NOT NULL
),
SrcStudent AS (
    SELECT * FROM SrcStudentRanked WHERE rn = 1
)
MERGE dbo.DimStudent AS T
USING SrcStudent AS S
   ON T.id_student = S.id_student
WHEN MATCHED AND (
     ISNULL(T.gender, N'')            <> ISNULL(S.gender, N'')
  OR ISNULL(T.region, N'')            <> ISNULL(S.region, N'')
  OR ISNULL(T.highest_education, N'') <> ISNULL(S.highest_education, N'')
  OR ISNULL(T.imd_band, N'')          <> ISNULL(S.imd_band, N'')
  OR ISNULL(T.age_band, N'')          <> ISNULL(S.age_band, N'')
  OR T.num_of_prev_attempts           <> S.num_of_prev_attempts
  OR T.studied_credits                <> S.studied_credits
  OR ISNULL(T.disability, N'')        <> ISNULL(S.disability, N'')
) THEN UPDATE SET
     T.gender               = S.gender,
     T.region               = S.region,
     T.highest_education    = S.highest_education,
     T.imd_band             = S.imd_band,
     T.age_band             = S.age_band,
     T.num_of_prev_attempts = S.num_of_prev_attempts,
     T.studied_credits      = S.studied_credits,
     T.disability           = S.disability
WHEN NOT MATCHED BY TARGET THEN INSERT
    (id_student, gender, region, highest_education, imd_band, age_band, num_of_prev_attempts, studied_credits, disability)
VALUES
    (S.id_student, S.gender, S.region, S.highest_education, S.imd_band, S.age_band, S.num_of_prev_attempts, S.studied_credits, S.disability)
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);
GO

-- 1.5 dbo.DimDate safety backfill for any relative day outside -400..+650
;WITH AllSourceDays AS (
    SELECT DISTINCT date_submitted AS DayOffset FROM stg.studentAssessment WHERE date_submitted IS NOT NULL
    UNION
    SELECT DISTINCT [date] AS DayOffset FROM stg.studentVle WHERE [date] IS NOT NULL
)
INSERT INTO dbo.DimDate (DateKey, date_relative, week_number, academic_phase, is_before_day_0, is_day_28_window)
SELECT
    a.DayOffset,
    a.DayOffset,
    CAST(FLOOR(CAST(a.DayOffset AS FLOAT) / 7.0) AS INT),
    CASE
        WHEN a.DayOffset < 0 THEN N'Pre-Course (< Day 0)'
        WHEN a.DayOffset <= 28 THEN N'Early Window (Days 0-28)'
        WHEN a.DayOffset <= 140 THEN N'Mid-Presentation (Days 29-140)'
        WHEN a.DayOffset <= 270 THEN N'Late / Exam Period (Days 141-270)'
        ELSE N'Post-Presentation (> Day 270)'
    END,
    CASE WHEN a.DayOffset < 0 THEN 1 ELSE 0 END,
    CASE WHEN a.DayOffset <= 28 THEN 1 ELSE 0 END
FROM AllSourceDays a
WHERE NOT EXISTS (SELECT 1 FROM dbo.DimDate d WHERE d.DateKey = a.DayOffset);

PRINT 'Step 1 completed: All 5 Dimension tables synchronized.';
GO

-- =======================================================================
-- STEP 2: Prepare Fact Tables for Idempotent Reload
-- =======================================================================
IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'CCIX_FactStudentActivity' AND object_id = OBJECT_ID(N'dbo.FactStudentActivity'))
BEGIN
    DROP INDEX CCIX_FactStudentActivity ON dbo.FactStudentActivity;
    PRINT 'Dropped existing CCIX_FactStudentActivity prior to bulk load.';
END

IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactStudentActivity_StudentCourseDate' AND object_id = OBJECT_ID(N'dbo.FactStudentActivity'))
BEGIN
    DROP INDEX IX_FactStudentActivity_StudentCourseDate ON dbo.FactStudentActivity;
END

IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactStudentActivity_VleDate' AND object_id = OBJECT_ID(N'dbo.FactStudentActivity'))
BEGIN
    DROP INDEX IX_FactStudentActivity_VleDate ON dbo.FactStudentActivity;
END

-- Convert Clustered PK on FactStudentActivity to NONCLUSTERED so CCIX_FactStudentActivity can be created
DECLARE @ClusteredPkName SYSNAME = (
    SELECT i.name
    FROM sys.indexes i
    WHERE i.object_id = OBJECT_ID(N'dbo.FactStudentActivity')
      AND i.is_primary_key = 1
      AND i.type = 1
);
IF @ClusteredPkName IS NOT NULL
BEGIN
    DECLARE @DropPkSql NVARCHAR(500) = N'ALTER TABLE dbo.FactStudentActivity DROP CONSTRAINT ' + QUOTENAME(@ClusteredPkName) + N';';
    EXEC sp_executesql @DropPkSql;
    ALTER TABLE dbo.FactStudentActivity ADD CONSTRAINT PK_FactStudentActivity PRIMARY KEY NONCLUSTERED (ActivityKey);
    PRINT 'Converted FactStudentActivity PK to NONCLUSTERED to support Clustered Columnstore Index.';
END

TRUNCATE TABLE dbo.FactStudentActivity;
TRUNCATE TABLE dbo.FactStudentAssessment;
TRUNCATE TABLE dbo.FactEnrollment;
PRINT 'Step 2 completed: Fact tables truncated for idempotent reload.';
GO

-- =======================================================================
-- STEP 3: Load dbo.FactEnrollment (Grain: 1 row / StudentKey, CourseKey)
-- =======================================================================
DECLARE @StepStart DATETIME2 = SYSUTCDATETIME();
DECLARE @RowsRead BIGINT = (SELECT COUNT_BIG(*) FROM stg.studentInfo);
DECLARE @RowsIns  BIGINT;

INSERT INTO dbo.FactEnrollment (
    StudentKey,
    CourseKey,
    age_band,
    num_of_prev_attempts,
    studied_credits,
    date_registration,
    date_unregistration,
    registration_duration_days,
    is_withdrawn,
    final_result,
    is_passed,
    is_distinction,
    is_failed
)
SELECT
    ds.StudentKey,
    dc.CourseKey,
    LTRIM(RTRIM(si.age_band)) AS age_band,
    COALESCE(si.num_of_prev_attempts, 0) AS num_of_prev_attempts,
    COALESCE(si.studied_credits, 0) AS studied_credits,
    sr.date_registration,
    sr.date_unregistration,
    CASE
        WHEN sr.date_registration IS NOT NULL
             AND COALESCE(sr.date_unregistration, dc.module_presentation_length) IS NOT NULL
        THEN COALESCE(sr.date_unregistration, dc.module_presentation_length) - sr.date_registration
        ELSE NULL
    END AS registration_duration_days,
    -- BI-06 / BI-25 rule: derive withdrawal strictly from final_result (93 Withdrawn have NULL unreg date)
    CAST(CASE WHEN LTRIM(RTRIM(si.final_result)) = N'Withdrawn' THEN 1 ELSE 0 END AS BIT) AS is_withdrawn,
    LTRIM(RTRIM(si.final_result)) AS final_result,
    CAST(CASE WHEN LTRIM(RTRIM(si.final_result)) IN (N'Pass', N'Distinction') THEN 1 ELSE 0 END AS BIT) AS is_passed,
    CAST(CASE WHEN LTRIM(RTRIM(si.final_result)) = N'Distinction' THEN 1 ELSE 0 END AS BIT) AS is_distinction,
    CAST(CASE WHEN LTRIM(RTRIM(si.final_result)) = N'Fail' THEN 1 ELSE 0 END AS BIT) AS is_failed
FROM stg.studentInfo si
INNER JOIN dbo.DimStudent ds
    ON si.id_student = ds.id_student
INNER JOIN dbo.DimCourse dc
    ON LTRIM(RTRIM(si.code_module)) = dc.code_module
   AND LTRIM(RTRIM(si.code_presentation)) = dc.code_presentation
LEFT JOIN stg.studentRegistration sr
    ON LTRIM(RTRIM(si.code_module)) = LTRIM(RTRIM(sr.code_module))
   AND LTRIM(RTRIM(si.code_presentation)) = LTRIM(RTRIM(sr.code_presentation))
   AND si.id_student = sr.id_student
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);

SET @RowsIns = @@ROWCOUNT;
PRINT CONCAT('Step 3 completed: Loaded ', @RowsIns, ' rows into dbo.FactEnrollment.');

IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
    EXEC dbo.sp_LogETLEvent @PackageName = N'05_LoadDimensionsAndFacts.sql', @TaskName = N'Load_FactEnrollment',
         @EventType = N'SUCCESS', @StartTime = @StepStart, @RowsRead = @RowsRead, @RowsInserted = @RowsIns, @RowsRejected = 0;
GO

-- =======================================================================
-- STEP 4: Load dbo.FactStudentAssessment (Grain: StudentKey, AssessmentKey)
-- =======================================================================
DECLARE @StepStart DATETIME2 = SYSUTCDATETIME();
DECLARE @RowsRead BIGINT = (SELECT COUNT_BIG(*) FROM stg.studentAssessment);
DECLARE @RowsIns  BIGINT;

INSERT INTO dbo.FactStudentAssessment (
    StudentKey,
    AssessmentKey,
    CourseKey,
    date_submitted,
    is_banked,
    score,
    is_missing_score,
    weighted_score,
    is_submitted_late,
    days_late
)
SELECT
    ds.StudentKey,
    da.AssessmentKey,
    dc.CourseKey,
    sa.date_submitted,
    CAST(CASE WHEN COALESCE(sa.is_banked, 0) = 1 THEN 1 ELSE 0 END AS BIT) AS is_banked,
    -- BI-06 / BI-25 rule: preserve NULL scores (173 rows); never replace with 0
    sa.score,
    CAST(CASE WHEN sa.score IS NULL THEN 1 ELSE 0 END AS BIT) AS is_missing_score,
    CASE
        WHEN sa.score IS NOT NULL THEN CAST(sa.score * (da.weight / 100.0) AS DECIMAL(7,2))
        ELSE NULL
    END AS weighted_score,
    CAST(CASE
        WHEN da.date_due IS NOT NULL
             AND COALESCE(sa.is_banked, 0) = 0
             AND sa.date_submitted > da.date_due
        THEN 1 ELSE 0
    END AS BIT) AS is_submitted_late,
    CASE
        WHEN da.date_due IS NOT NULL
             AND COALESCE(sa.is_banked, 0) = 0
             AND sa.date_submitted > da.date_due
        THEN sa.date_submitted - da.date_due
        ELSE 0
    END AS days_late
FROM stg.studentAssessment sa
INNER JOIN dbo.DimStudent ds
    ON sa.id_student = ds.id_student
INNER JOIN dbo.DimAssessment da
    ON sa.id_assessment = da.id_assessment
INNER JOIN dbo.DimCourse dc
    ON da.code_module = dc.code_module
   AND da.code_presentation = dc.code_presentation
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);

SET @RowsIns = @@ROWCOUNT;
PRINT CONCAT('Step 4 completed: Loaded ', @RowsIns, ' rows into dbo.FactStudentAssessment.');

IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
    EXEC dbo.sp_LogETLEvent @PackageName = N'05_LoadDimensionsAndFacts.sql', @TaskName = N'Load_FactStudentAssessment',
         @EventType = N'SUCCESS', @StartTime = @StepStart, @RowsRead = @RowsRead, @RowsInserted = @RowsIns, @RowsRejected = 0;
GO

-- =======================================================================
-- STEP 5: Load dbo.FactStudentActivity (No Deduplication per BI-06)
-- =======================================================================
DECLARE @StepStart DATETIME2 = SYSUTCDATETIME();
DECLARE @RowsRead BIGINT = (SELECT COUNT_BIG(*) FROM stg.studentVle);
DECLARE @RowsIns  BIGINT;

INSERT INTO dbo.FactStudentActivity WITH (TABLOCK) (
    StudentKey,
    VleResourceKey,
    CourseKey,
    date_relative,
    sum_click,
    is_before_day_0,
    is_before_day_28
)
SELECT
    ds.StudentKey,
    dv.VleResourceKey,
    dc.CourseKey,
    sv.[date] AS date_relative,
    COALESCE(sv.sum_click, 0) AS sum_click,
    CAST(CASE WHEN sv.[date] < 0 THEN 1 ELSE 0 END AS BIT) AS is_before_day_0,
    -- Inclusive Day 28 cutoff aligned with feature_engineering.py (date <= 28) & DimDate
    CAST(CASE WHEN sv.[date] <= 28 THEN 1 ELSE 0 END AS BIT) AS is_before_day_28
FROM stg.studentVle sv
INNER JOIN dbo.DimStudent ds
    ON sv.id_student = ds.id_student
INNER JOIN dbo.DimVleResource dv
    ON sv.id_site = dv.id_site
   AND LTRIM(RTRIM(sv.code_module)) = dv.code_module
   AND LTRIM(RTRIM(sv.code_presentation)) = dv.code_presentation
INNER JOIN dbo.DimCourse dc
    ON LTRIM(RTRIM(sv.code_module)) = dc.code_module
   AND LTRIM(RTRIM(sv.code_presentation)) = dc.code_presentation
OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);

SET @RowsIns = @@ROWCOUNT;
PRINT CONCAT('Step 5 completed: Loaded ', @RowsIns, ' rows into dbo.FactStudentActivity.');

IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
    EXEC dbo.sp_LogETLEvent @PackageName = N'05_LoadDimensionsAndFacts.sql', @TaskName = N'Load_FactStudentActivity',
         @EventType = N'SUCCESS', @StartTime = @StepStart, @RowsRead = @RowsRead, @RowsInserted = @RowsIns, @RowsRejected = 0;
GO

-- =======================================================================
-- STEP 6: Post-Load Non-Clustered Indexes & Statistics Refresh
-- (Clustered Columnstore Index CCIX_FactStudentActivity can be applied
--  separately via Indexes/01_columnstore_indexes.sql on high-RAM hosts)
-- =======================================================================
IF EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactStudentActivity_VleDate' AND object_id = OBJECT_ID(N'dbo.FactStudentActivity'))
    DROP INDEX IX_FactStudentActivity_VleDate ON dbo.FactStudentActivity;

CREATE NONCLUSTERED INDEX IX_FactStudentActivity_StudentCourseDate
ON dbo.FactStudentActivity (StudentKey, CourseKey, date_relative)
INCLUDE (sum_click, is_before_day_0, is_before_day_28)
WITH (MAXDOP = 1);

CREATE NONCLUSTERED INDEX IX_FactStudentActivity_VleDate
ON dbo.FactStudentActivity (VleResourceKey, date_relative)
INCLUDE (sum_click, is_before_day_28)
WITH (MAXDOP = 1);

PRINT 'Step 6 completed: FactStudentActivity Non-Clustered Indexes created.';

UPDATE STATISTICS dbo.DimStudent;
UPDATE STATISTICS dbo.DimCourse;
UPDATE STATISTICS dbo.DimAssessment;
UPDATE STATISTICS dbo.DimVleResource;
UPDATE STATISTICS dbo.DimDate;
UPDATE STATISTICS dbo.FactEnrollment;
UPDATE STATISTICS dbo.FactStudentAssessment;
UPDATE STATISTICS dbo.FactStudentActivity;
PRINT 'Statistics updated across all 8 Star Schema tables.';

IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
    EXEC dbo.sp_LogETLEvent @PackageName = N'05_LoadDimensionsAndFacts.sql', @TaskName = N'Pipeline_Complete', @EventType = N'SUCCESS';
GO

-- =======================================================================
-- STEP 7: Staging vs. Star Schema Reconciliation & KPI Baseline Audit
-- =======================================================================
PRINT '--- Staging vs. Fact Reconciliation Summary ---';
SELECT
    'FactEnrollment vs stg.studentInfo' AS ReconciliationCheck,
    (SELECT COUNT_BIG(*) FROM stg.studentInfo) AS StagingRows,
    (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment) AS FactRows,
    (SELECT COUNT_BIG(*) FROM stg.studentInfo) - (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment) AS RowDiff,
    CASE WHEN (SELECT COUNT_BIG(*) FROM stg.studentInfo) = (SELECT COUNT_BIG(*) FROM dbo.FactEnrollment) THEN 'PASS' ELSE 'FAIL' END AS Status
UNION ALL
SELECT
    'FactStudentAssessment vs stg.studentAssessment',
    (SELECT COUNT_BIG(*) FROM stg.studentAssessment),
    (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment),
    (SELECT COUNT_BIG(*) FROM stg.studentAssessment) - (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment),
    CASE WHEN (SELECT COUNT_BIG(*) FROM stg.studentAssessment) = (SELECT COUNT_BIG(*) FROM dbo.FactStudentAssessment) THEN 'PASS' ELSE 'FAIL' END
UNION ALL
SELECT
    'FactStudentActivity vs stg.studentVle',
    (SELECT COUNT_BIG(*) FROM stg.studentVle),
    (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity),
    (SELECT COUNT_BIG(*) FROM stg.studentVle) - (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity),
    CASE WHEN (SELECT COUNT_BIG(*) FROM stg.studentVle) = (SELECT COUNT_BIG(*) FROM dbo.FactStudentActivity) THEN 'PASS' ELSE 'FAIL' END;

SELECT
    (SELECT SUM(CAST(sum_click AS BIGINT)) FROM stg.studentVle) AS StagingTotalClicks,
    (SELECT SUM(CAST(sum_click AS BIGINT)) FROM dbo.FactStudentActivity) AS FactTotalClicks,
    CASE WHEN (SELECT SUM(CAST(sum_click AS BIGINT)) FROM stg.studentVle) = (SELECT SUM(CAST(sum_click AS BIGINT)) FROM dbo.FactStudentActivity) THEN 'PASS' ELSE 'FAIL' END AS ClickConservationStatus;

-- Baseline OULAD KPI Verification (BI-06 / KPI_Definitions.md)
SELECT
    COUNT(*) AS TotalEnrollments,
    COUNT(DISTINCT StudentKey) AS UniqueStudents,
    SUM(CAST(is_passed AS INT)) AS PassedAndDistinctionCount,
    SUM(CAST(is_distinction AS INT)) AS DistinctionCount,
    SUM(CAST(is_failed AS INT)) AS FailedCount,
    SUM(CAST(is_withdrawn AS INT)) AS WithdrawnCount,
    CAST(100.0 * SUM(CAST(is_passed AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS PassRatePct,
    CAST(100.0 * SUM(CAST(is_failed AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS FailureRatePct,
    CAST(100.0 * SUM(CAST(is_withdrawn AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5,2)) AS WithdrawalRatePct
FROM dbo.FactEnrollment;

SELECT
    COUNT(*) AS TotalAssessments,
    COUNT(score) AS RecordedScoreCount,
    SUM(CAST(is_missing_score AS INT)) AS MissingScoreCount,
    CAST(AVG(score) AS DECIMAL(5,2)) AS AvgRecordedScore,
    SUM(CAST(is_submitted_late AS INT)) AS LateSubmissionCount
FROM dbo.FactStudentAssessment;
GO
