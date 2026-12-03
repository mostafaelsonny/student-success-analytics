-- =======================================================================
-- Script: 04_create_ml_predictions.sql
-- Module: 01_DataWarehouse_SQL / DDL (BI-26)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Idempotent DDL for dbo.ML_Predictions storing Day-28 Early Warning
--   predictions & top-3 SHAP drivers exported by 04_Machine_Learning (BI-31).
--   Column names, order, and types match export_predictions_to_sql.py 100%.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
GO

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

    CREATE INDEX IX_ML_Predictions_RiskTier
        ON dbo.ML_Predictions (risk_tier, requires_intervention)
        INCLUDE (risk_probability, code_module, code_presentation);

    CREATE INDEX IX_ML_Predictions_CourseProb
        ON dbo.ML_Predictions (code_module, code_presentation, risk_probability DESC)
        INCLUDE (id_student, risk_tier, requires_intervention, top_reasons);

    PRINT 'Table dbo.ML_Predictions created successfully with PK, CHECK constraints, and Power BI indexes.';
END
ELSE
BEGIN
    -- Idempotent upgrade path if table was pre-created by export_predictions_to_sql.py
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Cutoff', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Cutoff CHECK (cutoff_day > 0);
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Class', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Class CHECK (predicted_class IN (N'At-Risk', N'Successful'));
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Probability', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Probability CHECK (risk_probability >= 0.0000 AND risk_probability <= 1.0000);
    IF OBJECT_ID(N'dbo.CK_ML_Predictions_Tier', N'C') IS NULL
        ALTER TABLE dbo.ML_Predictions ADD CONSTRAINT CK_ML_Predictions_Tier CHECK (risk_tier IN (N'Critical Risk', N'Moderate Risk', N'Safe / Low Risk'));
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ML_Predictions_RiskTier' AND object_id = OBJECT_ID(N'dbo.ML_Predictions'))
        CREATE INDEX IX_ML_Predictions_RiskTier
            ON dbo.ML_Predictions (risk_tier, requires_intervention)
            INCLUDE (risk_probability, code_module, code_presentation);
    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_ML_Predictions_CourseProb' AND object_id = OBJECT_ID(N'dbo.ML_Predictions'))
        CREATE INDEX IX_ML_Predictions_CourseProb
            ON dbo.ML_Predictions (code_module, code_presentation, risk_probability DESC)
            INCLUDE (id_student, risk_tier, requires_intervention, top_reasons);

    PRINT 'Table dbo.ML_Predictions verified/upgraded for BI-26.';
END
GO
