USE master;
GO

IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = N'StudentAnalytics_DW')
BEGIN
    CREATE DATABASE StudentAnalytics_DW
    COLLATE Latin1_General_100_CI_AS_SC_UTF8;
    PRINT 'Database StudentAnalytics_DW created successfully.';
END
ELSE
BEGIN
    PRINT 'Database StudentAnalytics_DW already exists.';
END
GO

USE StudentAnalytics_DW;
GO
