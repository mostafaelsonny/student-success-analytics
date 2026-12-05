-- =======================================================================
-- Script: test_ml_predictions.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-32)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Verifies dbo.ML_Predictions Primary Key uniqueness (0 duplicates),
--   1:1 referential alignment with FactEnrollment / DimStudent / DimCourse,
--   CHECK constraint enforcement, and Analytical View metric parity.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
PRINT '=================================================================';
PRINT 'BI-32: ML_PREDICTIONS INGESTION, PK & ANALYTICAL VIEWS AUDIT';
PRINT '=================================================================';

-- 1. Metadata Audit (PK, CHECK Constraints, Indexes, Views)
SELECT
    OBJECT_NAME(kc.parent_object_id) AS TableName,
    kc.name AS KeyConstraintName,
    kc.type_desc AS ConstraintType
FROM sys.key_constraints kc
WHERE kc.parent_object_id = OBJECT_ID(N'dbo.ML_Predictions');

SELECT
    name AS ViewName
FROM sys.views
WHERE schema_id = SCHEMA_ID(N'dbo')
  AND name IN (
      N'vw_ML_Predictions_With_Enrollment',
      N'vw_PowerBI_Risk_Module_Summary',
      N'vw_ML_Prediction_Evaluation'
  )
ORDER BY name;

-- 2. Uniqueness & Duplicate Detection
SELECT
    COUNT(*) AS TotalRows,
    COUNT(DISTINCT CONCAT(id_student, N'|', code_module, N'|', code_presentation)) AS DistinctEnrollmentKeys,
    COUNT(*) - COUNT(DISTINCT CONCAT(id_student, N'|', code_module, N'|', code_presentation)) AS DuplicateKeyCount,
    CASE
        WHEN COUNT(*) = COUNT(DISTINCT CONCAT(id_student, N'|', code_module, N'|', code_presentation))
        THEN 'PASS' ELSE 'FAIL'
    END AS UniquenessStatus
FROM dbo.ML_Predictions;

-- 3. Referential Alignment (ML_Predictions <-> FactEnrollment 1:1)
SELECT
    (SELECT COUNT(*) FROM dbo.FactEnrollment) AS FactEnrollmentRows,
    (SELECT COUNT(*) FROM dbo.ML_Predictions) AS PredictionRows,
    (
        SELECT COUNT(*)
        FROM dbo.ML_Predictions mp
        LEFT JOIN dbo.DimStudent ds ON mp.id_student = ds.id_student
        LEFT JOIN dbo.DimCourse dc ON mp.code_module = dc.code_module AND mp.code_presentation = dc.code_presentation
        LEFT JOIN dbo.FactEnrollment fe ON ds.StudentKey = fe.StudentKey AND dc.CourseKey = fe.CourseKey
        WHERE fe.EnrollmentKey IS NULL
    ) AS OrphanPredictions,
    (
        SELECT COUNT(*)
        FROM dbo.FactEnrollment fe
        INNER JOIN dbo.DimStudent ds ON fe.StudentKey = ds.StudentKey
        INNER JOIN dbo.DimCourse dc ON fe.CourseKey = dc.CourseKey
        LEFT JOIN dbo.ML_Predictions mp
            ON ds.id_student = mp.id_student
           AND dc.code_module = mp.code_module
           AND dc.code_presentation = mp.code_presentation
        WHERE mp.id_student IS NULL
    ) AS UnpredictedEnrollments;

-- 4. Risk Tier & Confusion Matrix Summary
SELECT
    risk_tier,
    COUNT(*) AS EnrollmentCount,
    SUM(CAST(requires_intervention AS INT)) AS InterventionFlagged,
    CAST(MIN(risk_probability) AS DECIMAL(6, 4)) AS MinProb,
    CAST(MAX(risk_probability) AS DECIMAL(6, 4)) AS MaxProb
FROM dbo.ML_Predictions
GROUP BY risk_tier
ORDER BY MinProb DESC;

SELECT
    SUM(total_enrollments) AS TotalEvaluated,
    SUM(true_positives) AS TP,
    SUM(false_positives) AS FP,
    SUM(true_negatives) AS TN,
    SUM(false_negatives) AS FN,
    CAST(100.0 * SUM(true_positives) / NULLIF(SUM(true_positives) + SUM(false_negatives), 0) AS DECIMAL(5, 2)) AS OverallRecallPct,
    CAST(100.0 * SUM(true_positives) / NULLIF(SUM(true_positives) + SUM(false_positives), 0) AS DECIMAL(5, 2)) AS OverallPrecisionPct,
    CAST(100.0 * (SUM(true_positives) + SUM(true_negatives)) / NULLIF(SUM(total_enrollments), 0) AS DECIMAL(5, 2)) AS OverallAccuracyPct
FROM dbo.vw_ML_Prediction_Evaluation;

-- 5. Negative Constraint Tests (PK duplicate & CHECK bounds)
DECLARE @NegResults TABLE (TestCase NVARCHAR(120), Status NVARCHAR(10), Message NVARCHAR(400));

IF EXISTS (SELECT 1 FROM dbo.ML_Predictions)
BEGIN
    DECLARE @s INT, @m NVARCHAR(20), @p NVARCHAR(20);
    SELECT TOP 1 @s = id_student, @m = code_module, @p = code_presentation FROM dbo.ML_Predictions;
    BEGIN TRY
        INSERT INTO dbo.ML_Predictions (
            id_student, code_module, code_presentation, cutoff_day,
            predicted_class, risk_probability, risk_tier, requires_intervention, model_version
        ) VALUES (@s, @m, @p, 28, N'At-Risk', 0.8000, N'Critical Risk', 1, N'dup_test');
        INSERT INTO @NegResults VALUES ('PK_ML_Predictions rejects duplicate key', 'FAIL', 'Duplicate insert succeeded');
    END TRY
    BEGIN CATCH
        INSERT INTO @NegResults VALUES ('PK_ML_Predictions rejects duplicate key', 'PASS', LEFT(ERROR_MESSAGE(), 400));
    END CATCH;
END

BEGIN TRY
    INSERT INTO dbo.ML_Predictions (
        id_student, code_module, code_presentation, cutoff_day,
        predicted_class, risk_probability, risk_tier, requires_intervention, model_version
    ) VALUES (-999, N'AAA', N'2013J', 28, N'At-Risk', 1.2500, N'Critical Risk', 1, N'ck_test');
    INSERT INTO @NegResults VALUES ('CK_ML_Predictions_Probability rejects > 1.0', 'FAIL', 'Invalid insert succeeded');
END TRY
BEGIN CATCH
    INSERT INTO @NegResults VALUES ('CK_ML_Predictions_Probability rejects > 1.0', 'PASS', LEFT(ERROR_MESSAGE(), 400));
END CATCH;

BEGIN TRY
    INSERT INTO dbo.ML_Predictions (
        id_student, code_module, code_presentation, cutoff_day,
        predicted_class, risk_probability, risk_tier, requires_intervention, model_version
    ) VALUES (-998, N'AAA', N'2013J', 28, N'At-Risk', 0.5000, N'Invalid Tier', 1, N'ck_test');
    INSERT INTO @NegResults VALUES ('CK_ML_Predictions_Tier rejects unknown tier', 'FAIL', 'Invalid insert succeeded');
END TRY
BEGIN CATCH
    INSERT INTO @NegResults VALUES ('CK_ML_Predictions_Tier rejects unknown tier', 'PASS', LEFT(ERROR_MESSAGE(), 400));
END CATCH;

SELECT TestCase, Status, Message FROM @NegResults;
GO
