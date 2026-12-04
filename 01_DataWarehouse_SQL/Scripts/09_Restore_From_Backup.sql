-- =======================================================================
-- Script: 09_Restore_From_Backup.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-38)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Verifies end-to-end restorability of StudentDW_Final_Backup.bak
--   by restoring into an isolated test database (StudentAnalytics_DW_RestoreTest),
--   checking core Star Schema row counts, and dropping the test database.
--
-- Usage (sqlcmd — both variables are required):
--   sqlcmd -S localhost -E -b -v BackupFilePath="C:\Backup\StudentDW_Final_Backup.bak" RestoreDataDir="C:\SQLTest" -i "01_DataWarehouse_SQL\Scripts\09_Restore_From_Backup.sql"
-- =======================================================================

USE master;
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 1 - RESTORE INTO ISOLATED TEST DATABASE';
PRINT '=================================================================';

IF DB_ID(N'StudentAnalytics_DW_RestoreTest') IS NOT NULL
BEGIN
    ALTER DATABASE StudentAnalytics_DW_RestoreTest SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE StudentAnalytics_DW_RestoreTest;
END;

RESTORE DATABASE StudentAnalytics_DW_RestoreTest
FROM DISK = N'$(BackupFilePath)'
WITH REPLACE,
     STATS = 10,
     MOVE N'StudentAnalytics_DW' TO N'$(RestoreDataDir)\StudentAnalytics_DW_RestoreTest.mdf',
     MOVE N'StudentAnalytics_DW_log' TO N'$(RestoreDataDir)\StudentAnalytics_DW_RestoreTest_log.ldf';
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 2 - VERIFY RESTORED ROW COUNTS';
PRINT '=================================================================';

USE StudentAnalytics_DW_RestoreTest;
GO

SELECT N'DimStudent' AS TableName, COUNT_BIG(*) AS TotalRows FROM dbo.DimStudent
UNION ALL
SELECT N'FactEnrollment', COUNT_BIG(*) FROM dbo.FactEnrollment
UNION ALL
SELECT N'FactStudentAssessment', COUNT_BIG(*) FROM dbo.FactStudentAssessment
UNION ALL
SELECT N'FactStudentActivity', COUNT_BIG(*) FROM dbo.FactStudentActivity
UNION ALL
SELECT N'ML_Predictions', COUNT_BIG(*) FROM dbo.ML_Predictions;
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 3 - CLEANUP TEST DATABASE';
PRINT '=================================================================';

USE master;
GO

IF DB_ID(N'StudentAnalytics_DW_RestoreTest') IS NOT NULL
BEGIN
    ALTER DATABASE StudentAnalytics_DW_RestoreTest SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE StudentAnalytics_DW_RestoreTest;
END;
PRINT 'Restore verification completed and test database cleaned up.';
GO
