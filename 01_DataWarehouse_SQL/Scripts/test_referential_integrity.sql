-- =======================================================================
-- Script: test_referential_integrity.sql
-- Module: 01_DataWarehouse_SQL
-- Verification Tool for Team Leader Mostafa
-- =======================================================================

USE StudentAnalytics_DW;
GO

PRINT '=== RUNNING INTEGRITY AUDIT ===';

-- 1. Check for Orphan Records in FactEnrollment
SELECT 
    'FactEnrollment -> DimStudent' AS CheckName,
    COUNT(*) AS OrphanCount
FROM dbo.FactEnrollment f
LEFT JOIN dbo.DimStudent s ON f.StudentKey = s.StudentKey
WHERE s.StudentKey IS NULL;

-- 2. Check for Orphan Records in FactStudentActivity
SELECT 
    'FactStudentActivity -> DimVleResource' AS CheckName,
    COUNT(*) AS OrphanCount
FROM dbo.FactStudentActivity f
LEFT JOIN dbo.DimVleResource v ON f.VleResourceKey = v.VleResourceKey
WHERE v.VleResourceKey IS NULL;

-- 3. Row Count Reconciliation Verification
SELECT 'DimStudent' AS TableName, COUNT(*) AS TotalRows FROM dbo.DimStudent
UNION ALL
SELECT 'DimCourse', COUNT(*) FROM dbo.DimCourse
UNION ALL
SELECT 'DimAssessment', COUNT(*) FROM dbo.DimAssessment
UNION ALL
SELECT 'DimVleResource', COUNT(*) FROM dbo.DimVleResource
UNION ALL
SELECT 'FactEnrollment' AS TableName, COUNT(*) FROM dbo.FactEnrollment -- Expected: 32,593
UNION ALL
SELECT 'FactStudentActivity', COUNT(*) FROM dbo.FactStudentActivity;  -- Expected: 10,655,280
GO
