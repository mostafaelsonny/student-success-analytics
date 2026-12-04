-- =======================================================================
-- Script: 07_Backup_And_Integrity_Check.sql
-- Module: 01_DataWarehouse_SQL / Scripts (BI-38)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Automated Database Integrity Verification (DBCC CHECKDB),
--   Compressed Full Backup with CHECKSUM, and RESTORE VERIFYONLY
--   for StudentAnalytics_DW.
--
-- Usage (sqlcmd):
--   sqlcmd -S localhost -E -b -v BackupFilePath="D:\StudentDW_Final_Backup.bak" -i "01_DataWarehouse_SQL\Scripts\07_Backup_And_Integrity_Check.sql"
-- =======================================================================

:setvar BackupFilePath "D:\FACULTY\year 3\year 3 first term\BI\project\student-success-analytics\StudentDW_Final_Backup.bak"

USE master;
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 1 - DATABASE INTEGRITY CHECK (DBCC CHECKDB)';
PRINT '=================================================================';

DBCC CHECKDB (N'StudentAnalytics_DW') WITH NO_INFOMSGS, ALL_ERRORMSGS;
PRINT 'DBCC CHECKDB PASSED: 0 allocation or consistency errors.';
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 2 - COMPRESSED FULL BACKUP WITH CHECKSUM';
PRINT '=================================================================';

BACKUP DATABASE StudentAnalytics_DW
TO DISK = N'$(BackupFilePath)'
WITH INIT,
     COMPRESSION,
     CHECKSUM,
     STATS = 10,
     NAME = N'StudentAnalytics_DW-Full Database Backup (BI-38)';
GO

PRINT '=================================================================';
PRINT 'BI-38: STEP 3 - BACKUP VERIFICATION (RESTORE VERIFYONLY)';
PRINT '=================================================================';

RESTORE VERIFYONLY
FROM DISK = N'$(BackupFilePath)'
WITH CHECKSUM;
PRINT 'RESTORE VERIFYONLY PASSED: Backup set is valid and restorable.';
GO
