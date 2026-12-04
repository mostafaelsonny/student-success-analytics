-- =======================================================================
-- Script: 08_Query_Performance_Audit.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-38)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Benchmarks Power BI & ML analytical views and audits index usage
--   across the Star Schema (10.65M+ FactStudentActivity rows).
-- =======================================================================

USE StudentAnalytics_DW;
GO

PRINT '=================================================================';
PRINT 'BI-38: INDEX INVENTORY & COVERAGE AUDIT';
PRINT '=================================================================';

SELECT
    OBJECT_SCHEMA_NAME(i.object_id) + N'.' + OBJECT_NAME(i.object_id) AS TableName,
    i.name AS IndexName,
    i.type_desc AS IndexType,
    i.is_unique AS IsUnique
FROM sys.indexes i
INNER JOIN sys.tables t ON i.object_id = t.object_id
WHERE SCHEMA_NAME(t.schema_id) = N'dbo'
  AND t.name IN (
      N'DimStudent', N'DimCourse', N'DimAssessment', N'DimVleResource', N'DimDate',
      N'FactEnrollment', N'FactStudentAssessment', N'FactStudentActivity', N'ML_Predictions'
  )
  AND i.type > 0
ORDER BY TableName, i.type_desc, i.name;
GO

PRINT '=================================================================';
PRINT 'BI-38: POWER BI & ML VIEW EXECUTION BENCHMARK';
PRINT '=================================================================';

SET STATISTICS TIME ON;

SELECT COUNT_BIG(*) AS EnrollmentSummaryRows FROM dbo.vw_PowerBI_EnrollmentSummary;
SELECT COUNT_BIG(*) AS AssessmentPerformanceRows FROM dbo.vw_PowerBI_AssessmentPerformance;
SELECT COUNT_BIG(*) AS VleEngagementSummaryRows FROM dbo.vw_PowerBI_VLE_Engagement_Summary;
SELECT COUNT_BIG(*) AS EarlyWarningRiskRows FROM dbo.vw_PowerBI_EarlyWarning_Risk;
SELECT COUNT_BIG(*) AS MlFeaturesDay28Rows FROM dbo.vw_ML_Features_Day28;

SET STATISTICS TIME OFF;
GO
