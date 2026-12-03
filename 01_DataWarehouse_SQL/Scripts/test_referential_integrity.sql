-- =======================================================================
-- Script: test_referential_integrity.sql
-- Module: 01_DataWarehouse_SQL (BI-09 / BI-14)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: Verifies Star Schema tables, PK/UQ/FK/CK constraints,
--              DimDate completeness, and Zero Orphan Records across all Facts.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
PRINT '=== RUNNING STAR SCHEMA & INTEGRITY AUDIT ===';

-- 1. Verify all 8 Star Schema tables exist
SELECT
    t.name AS TableName,
    CASE
        WHEN t.name IN ('DimStudent', 'DimCourse', 'DimAssessment', 'DimVleResource', 'DimDate') THEN 'Dimension'
        ELSE 'Fact'
    END AS TableRole
FROM sys.tables t
JOIN sys.schemas s ON t.schema_id = s.schema_id
WHERE s.name = 'dbo'
  AND t.name IN (
      'DimStudent', 'DimCourse', 'DimAssessment', 'DimVleResource', 'DimDate',
      'FactEnrollment', 'FactStudentAssessment', 'FactStudentActivity'
  )
ORDER BY TableRole, t.name;

-- 2. Verify Foreign Key & Unique Grain Constraints
SELECT
    OBJECT_NAME(fk.parent_object_id) AS FactTable,
    fk.name AS ForeignKeyName,
    OBJECT_NAME(fk.referenced_object_id) AS ReferencedDimension
FROM sys.foreign_keys fk
WHERE OBJECT_SCHEMA_NAME(fk.parent_object_id) = 'dbo'
ORDER BY FactTable, ForeignKeyName;

SELECT
    OBJECT_NAME(kc.parent_object_id) AS TableName,
    kc.name AS ConstraintName,
    kc.type_desc AS ConstraintType
FROM sys.key_constraints kc
WHERE OBJECT_SCHEMA_NAME(kc.parent_object_id) = 'dbo'
ORDER BY TableName, ConstraintType, ConstraintName;

-- 3. Verify DimDate coverage (-400 to +650 = 1,051 days)
SELECT
    COUNT(*) AS DimDateRows,
    MIN(DateKey) AS MinDateKey,
    MAX(DateKey) AS MaxDateKey
FROM dbo.DimDate;

-- 4. Check for Orphan Records across ALL Fact -> Dimension paths
SELECT 'FactEnrollment -> DimStudent' AS CheckName, COUNT(*) AS OrphanCount
FROM dbo.FactEnrollment f
LEFT JOIN dbo.DimStudent s ON f.StudentKey = s.StudentKey
WHERE s.StudentKey IS NULL
UNION ALL
SELECT 'FactEnrollment -> DimCourse', COUNT(*)
FROM dbo.FactEnrollment f
LEFT JOIN dbo.DimCourse c ON f.CourseKey = c.CourseKey
WHERE c.CourseKey IS NULL
UNION ALL
SELECT 'FactStudentAssessment -> DimStudent', COUNT(*)
FROM dbo.FactStudentAssessment f
LEFT JOIN dbo.DimStudent s ON f.StudentKey = s.StudentKey
WHERE s.StudentKey IS NULL
UNION ALL
SELECT 'FactStudentAssessment -> DimAssessment', COUNT(*)
FROM dbo.FactStudentAssessment f
LEFT JOIN dbo.DimAssessment a ON f.AssessmentKey = a.AssessmentKey
WHERE a.AssessmentKey IS NULL
UNION ALL
SELECT 'FactStudentAssessment -> DimCourse', COUNT(*)
FROM dbo.FactStudentAssessment f
LEFT JOIN dbo.DimCourse c ON f.CourseKey = c.CourseKey
WHERE c.CourseKey IS NULL
UNION ALL
SELECT 'FactStudentAssessment -> DimDate', COUNT(*)
FROM dbo.FactStudentAssessment f
LEFT JOIN dbo.DimDate d ON f.date_submitted = d.DateKey
WHERE d.DateKey IS NULL
UNION ALL
SELECT 'FactStudentActivity -> DimStudent', COUNT(*)
FROM dbo.FactStudentActivity f
LEFT JOIN dbo.DimStudent s ON f.StudentKey = s.StudentKey
WHERE s.StudentKey IS NULL
UNION ALL
SELECT 'FactStudentActivity -> DimVleResource', COUNT(*)
FROM dbo.FactStudentActivity f
LEFT JOIN dbo.DimVleResource v ON f.VleResourceKey = v.VleResourceKey
WHERE v.VleResourceKey IS NULL
UNION ALL
SELECT 'FactStudentActivity -> DimCourse', COUNT(*)
FROM dbo.FactStudentActivity f
LEFT JOIN dbo.DimCourse c ON f.CourseKey = c.CourseKey
WHERE c.CourseKey IS NULL
UNION ALL
SELECT 'FactStudentActivity -> DimDate', COUNT(*)
FROM dbo.FactStudentActivity f
LEFT JOIN dbo.DimDate d ON f.date_relative = d.DateKey
WHERE d.DateKey IS NULL;

-- 5. Row Count Reconciliation Verification
SELECT 'DimStudent' AS TableName, COUNT(*) AS TotalRows FROM dbo.DimStudent               -- Expected: 28,785
UNION ALL
SELECT 'DimCourse', COUNT(*) FROM dbo.DimCourse                                             -- Expected: 22
UNION ALL
SELECT 'DimAssessment', COUNT(*) FROM dbo.DimAssessment                                     -- Expected: 206
UNION ALL
SELECT 'DimVleResource', COUNT(*) FROM dbo.DimVleResource                                   -- Expected: 6,364
UNION ALL
SELECT 'DimDate', COUNT(*) FROM dbo.DimDate                                                 -- Expected: 1,051
UNION ALL
SELECT 'FactEnrollment', COUNT(*) FROM dbo.FactEnrollment                                   -- Expected: 32,593
UNION ALL
SELECT 'FactStudentAssessment', COUNT(*) FROM dbo.FactStudentAssessment                     -- Expected: 173,912
UNION ALL
SELECT 'FactStudentActivity', COUNT(*) FROM dbo.FactStudentActivity;                        -- Expected: 10,655,280
GO
