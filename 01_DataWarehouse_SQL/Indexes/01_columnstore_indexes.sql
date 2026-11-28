-- =======================================================================
-- Script: 01_columnstore_indexes.sql
-- Module: 01_DataWarehouse_SQL
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description: Applies Clustered Columnstore Index on FactStudentActivity (10.6M+ rows)
-- Note: Execute ONLY after full SSIS bulk insertion is complete!
-- =======================================================================

USE StudentAnalytics_DW;
GO

PRINT 'Starting Clustered Columnstore Index creation on FactStudentActivity...';

IF NOT EXISTS (SELECT name FROM sys.indexes WHERE name = N'CCIX_FactStudentActivity')
BEGIN
    CREATE CLUSTERED COLUMNSTORE INDEX CCIX_FactStudentActivity
    ON dbo.FactStudentActivity
    WITH (MAXDOP = 4, DATA_COMPRESSION = COLUMNSTORE);
    
    PRINT 'CCIX_FactStudentActivity created successfully. High compression and vector query speed enabled.';
END
ELSE
BEGIN
    PRINT 'CCIX_FactStudentActivity already exists.';
END
GO
