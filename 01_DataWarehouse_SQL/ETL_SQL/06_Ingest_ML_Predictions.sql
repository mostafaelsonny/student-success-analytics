-- =======================================================================
-- Script: 06_Ingest_ML_Predictions.sql
-- Module: 01_DataWarehouse_SQL / ETL_SQL (BI-32)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Idempotent DDL guard + Staging-to-Production MERGE ingestion for
--   dbo.ML_Predictions (Day-28 Early Warning Predictions from BI-31).
--   Ensures PK_ML_Predictions uniqueness (0 unintended duplicates),
--   enforces CHECK constraints & Power BI indexes, and logs to ETL_Log.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

-- 1. Ensure stg schema & stg.ML_Predictions landing table exist
IF SCHEMA_ID(N'stg') IS NULL
    EXEC(N'CREATE SCHEMA stg;');
GO

IF OBJECT_ID(N'stg.ML_Predictions', N'U') IS NULL
BEGIN
    CREATE TABLE stg.ML_Predictions (
        id_student            INT           NULL,
        code_module           NVARCHAR(20)  NULL,
        code_presentation     NVARCHAR(20)  NULL,
        cutoff_day            INT           NULL,
        predicted_class       NVARCHAR(20)  NULL,
        risk_probability      DECIMAL(6, 4) NULL,
        risk_tier             NVARCHAR(30)  NULL,
        requires_intervention BIT           NULL,
        top_reasons           NVARCHAR(300) NULL,
        model_version         NVARCHAR(60)  NULL,
        created_at            DATETIME2     NULL
    );
    PRINT 'Staging table stg.ML_Predictions created successfully.';
END
GO

-- 2. Ensure dbo.ML_Predictions exists with PK, CHECK constraints & Indexes
IF OBJECT_ID(N'dbo.ML_Predictions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ML_Predictions (
        id_student            INT           NOT NULL,
        code_module           NVARCHAR(20)  NOT NULL,
        code_presentation     NVARCHAR(20)  NOT NULL,
        cutoff_day            INT           NOT NULL,
        predicted_class       NVARCHAR(20)  NOT NULL,
        risk_probability      DECIMAL(6, 4) NOT NULL,
        risk_tier             NVARCHAR(30)  NOT NULL,
        requires_intervention BIT           NOT NULL,
        top_reasons           NVARCHAR(300) NULL,
        model_version         NVARCHAR(60)  NOT NULL,
        created_at            DATETIME2     NOT NULL CONSTRAINT DF_ML_Predictions_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_ML_Predictions PRIMARY KEY (id_student, code_module, code_presentation),
        CONSTRAINT CK_ML_Predictions_Cutoff CHECK (cutoff_day > 0),
        CONSTRAINT CK_ML_Predictions_Class CHECK (predicted_class IN (N'At-Risk', N'Successful')),
        CONSTRAINT CK_ML_Predictions_Probability CHECK (risk_probability >= 0.0000 AND risk_probability <= 1.0000),
        CONSTRAINT CK_ML_Predictions_Tier CHECK (risk_tier IN (N'Critical Risk', N'Moderate Risk', N'Safe / Low Risk'))
    );
END
ELSE
BEGIN
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Cutoff', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Cutoff CHECK (cutoff_day > 0);
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Class', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Class CHECK (predicted_class IN (N'At-Risk', N'Successful'));
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Probability', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Probability CHECK (risk_probability >= 0.0000 AND risk_probability <= 1.0000);
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Tier', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Tier CHECK (risk_tier IN (N'Critical Risk', N'Moderate Risk', N'Safe / Low Risk'));
END

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ML_Predictions_RiskTier' AND object_id = OBJECT_ID(N'dbo.ML_Predictions'))
    CREATE INDEX IX_ML_Predictions_RiskTier
        ON dbo.ML_Predictions (risk_tier, requires_intervention)
        INCLUDE (risk_probability, code_module, code_presentation);

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ML_Predictions_CourseProb' AND object_id = OBJECT_ID(N'dbo.ML_Predictions'))
    CREATE INDEX IX_ML_Predictions_CourseProb
        ON dbo.ML_Predictions (code_module, code_presentation, risk_probability DESC)
        INCLUDE (id_student, risk_tier, requires_intervention, top_reasons);
GO

-- 3. Idempotent MERGE from stg.ML_Predictions -> dbo.ML_Predictions (when staging populated)
IF EXISTS (SELECT 1 FROM stg.ML_Predictions)
BEGIN
    DECLARE @StepStart DATETIME2 = SYSUTCDATETIME();
    DECLARE @RowsRead BIGINT = (SELECT COUNT_BIG(*) FROM stg.ML_Predictions);
    DECLARE @RowsAffected BIGINT = 0;

    ;WITH DeduplicatedPredictions AS (
        SELECT
            id_student,
            LTRIM(RTRIM(code_module)) AS code_module,
            LTRIM(RTRIM(code_presentation)) AS code_presentation,
            cutoff_day,
            LTRIM(RTRIM(predicted_class)) AS predicted_class,
            risk_probability,
            LTRIM(RTRIM(risk_tier)) AS risk_tier,
            requires_intervention,
            top_reasons,
            LTRIM(RTRIM(model_version)) AS model_version,
            COALESCE(created_at, SYSUTCDATETIME()) AS created_at,
            ROW_NUMBER() OVER (
                PARTITION BY id_student, LTRIM(RTRIM(code_module)), LTRIM(RTRIM(code_presentation))
                ORDER BY created_at DESC
            ) AS rn
        FROM stg.ML_Predictions
        WHERE id_student IS NOT NULL
          AND code_module IS NOT NULL
          AND code_presentation IS NOT NULL
          AND risk_probability IS NOT NULL
    )
    MERGE dbo.ML_Predictions AS T
    USING (SELECT * FROM DeduplicatedPredictions WHERE rn = 1) AS S
       ON T.id_student = S.id_student
      AND T.code_module = S.code_module
      AND T.code_presentation = S.code_presentation
    WHEN MATCHED AND (
         T.cutoff_day            <> S.cutoff_day
      OR T.predicted_class       <> S.predicted_class
      OR T.risk_probability      <> S.risk_probability
      OR T.risk_tier             <> S.risk_tier
      OR T.requires_intervention <> S.requires_intervention
      OR ISNULL(T.top_reasons, N'') <> ISNULL(S.top_reasons, N'')
      OR T.model_version         <> S.model_version
    ) THEN UPDATE SET
         T.cutoff_day            = S.cutoff_day,
         T.predicted_class       = S.predicted_class,
         T.risk_probability      = S.risk_probability,
         T.risk_tier             = S.risk_tier,
         T.requires_intervention = S.requires_intervention,
         T.top_reasons           = S.top_reasons,
         T.model_version         = S.model_version,
         T.created_at            = S.created_at
    WHEN NOT MATCHED BY TARGET THEN INSERT (
        id_student, code_module, code_presentation, cutoff_day,
        predicted_class, risk_probability, risk_tier, requires_intervention,
        top_reasons, model_version, created_at
    ) VALUES (
        S.id_student, S.code_module, S.code_presentation, S.cutoff_day,
        S.predicted_class, S.risk_probability, S.risk_tier, S.requires_intervention,
        S.top_reasons, S.model_version, S.created_at
    )
    WHEN NOT MATCHED BY SOURCE THEN DELETE
    OPTION (MAXDOP 1, MAX_GRANT_PERCENT = 1);

    SET @RowsAffected = @@ROWCOUNT;
    UPDATE STATISTICS dbo.ML_Predictions;

    IF OBJECT_ID(N'dbo.sp_LogETLEvent', N'P') IS NOT NULL
        EXEC dbo.sp_LogETLEvent
             @PackageName = N'06_Ingest_ML_Predictions.sql',
             @TaskName = N'MERGE_ML_Predictions',
             @EventType = N'SUCCESS',
             @StartTime = @StepStart,
             @RowsRead = @RowsRead,
             @RowsInserted = @RowsAffected,
             @RowsRejected = 0;

    PRINT CONCAT('BI-32: Merged stg.ML_Predictions -> dbo.ML_Predictions (affected rows: ', @RowsAffected, ').');
END
ELSE
BEGIN
    PRINT 'INFO: stg.ML_Predictions is empty; schema, PK, constraints, and indexes verified.';
END
GO
