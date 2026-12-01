-- =======================================================================
-- Script: 01_create_etl_log_table.sql
-- Module: 02_ETL_SSIS (BI-37: Production Logging & Error Event Handlers)
-- Responsible Engineer: Febronia Adel (SSIS & ETL Pipeline Engineer)
-- Description: Creates dbo.ETL_Log and dbo.sp_LogETLEvent for SSIS
--              OnPreExecute / OnPostExecute / OnError Event Handlers.
-- Note: Coordinate final placement in StudentAnalytics_DW with Monzer.
-- =======================================================================

USE StudentAnalytics_DW;
GO

IF OBJECT_ID('dbo.ETL_Log', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_Log (
        LogID             BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ExecutionID       NVARCHAR(100) NULL,
        PackageName       NVARCHAR(200) NOT NULL,
        TaskName          NVARCHAR(200) NULL,
        EventType         NVARCHAR(50)  NOT NULL,  -- START | SUCCESS | WARNING | ERROR
        RowsExtracted     BIGINT NULL,
        RowsInserted      BIGINT NULL,
        RowsRejected      BIGINT NULL,
        ErrorCode         INT NULL,
        ErrorDescription  NVARCHAR(MAX) NULL,
        LoggedAtUTC       DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
    );

    CREATE INDEX IX_ETL_Log_Package_Time ON dbo.ETL_Log (PackageName, LoggedAtUTC DESC);
    PRINT 'Table dbo.ETL_Log created successfully.';
END
GO

CREATE OR ALTER PROCEDURE dbo.sp_LogETLEvent
    @ExecutionID      NVARCHAR(100) = NULL,
    @PackageName      NVARCHAR(200),
    @TaskName         NVARCHAR(200) = NULL,
    @EventType        NVARCHAR(50),
    @RowsExtracted    BIGINT = NULL,
    @RowsInserted     BIGINT = NULL,
    @RowsRejected     BIGINT = NULL,
    @ErrorCode        INT = NULL,
    @ErrorDescription NVARCHAR(MAX) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO dbo.ETL_Log (
        ExecutionID, PackageName, TaskName, EventType,
        RowsExtracted, RowsInserted, RowsRejected,
        ErrorCode, ErrorDescription
    )
    VALUES (
        @ExecutionID, @PackageName, @TaskName, @EventType,
        @RowsExtracted, @RowsInserted, @RowsRejected,
        @ErrorCode, @ErrorDescription
    );
END
GO
