-- =======================================================================
-- Script: 10_Quick_Restore_Submission.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-50)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Production quick-restore script for StudentDW_Submission.bak into
--   StudentAnalytics_DW (overwrites existing database with REPLACE).
--   (For non-destructive isolated testing, use 09_Restore_From_Backup.sql.)
--
-- Usage (sqlcmd — both variables are required):
--   sqlcmd -S localhost -E -b -v BackupFilePath="C:\Backup\StudentDW_Submission.bak" -v DataDir="C:\SQLData" -i "01_DataWarehouse_SQL\Scripts\10_Quick_Restore_Submission.sql"
-- =======================================================================

USE master;
GO

BEGIN TRY
    IF DB_ID(N'StudentAnalytics_DW') IS NOT NULL
    BEGIN
        ALTER DATABASE StudentAnalytics_DW SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    END;

    RESTORE DATABASE StudentAnalytics_DW
    FROM DISK = N'$(BackupFilePath)'
    WITH REPLACE,
         STATS = 10,
         MOVE N'StudentAnalytics_DW' TO N'$(DataDir)\StudentAnalytics_DW.mdf',
         MOVE N'StudentAnalytics_DW_log' TO N'$(DataDir)\StudentAnalytics_DW_log.ldf';

    ALTER DATABASE StudentAnalytics_DW SET MULTI_USER;
END TRY
BEGIN CATCH
    IF DB_ID(N'StudentAnalytics_DW') IS NOT NULL
    BEGIN
        ALTER DATABASE StudentAnalytics_DW SET MULTI_USER;
    END;
    THROW;
END CATCH;
GO

USE StudentAnalytics_DW;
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
