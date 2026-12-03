-- =======================================================================
-- Script: 01_create_etl_log_table.sql
-- Module: 02_ETL_SSIS (BI-37: Production Logging & Error Event Handlers)
-- Responsible Engineer: Febronia Adel (SSIS & ETL Pipeline Engineer)
-- Description: Creates dbo.ETL_Log and dbo.sp_LogETLEvent for SSIS
--              Control Flow / OnError / Execution auditing.
-- =======================================================================

USE StudentAnalytics_DW;
GO

SET NOCOUNT ON;
GO

IF OBJECT_ID('dbo.ETL_Log', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ETL_Log (
        LogID             BIGINT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        ExecutionID       NVARCHAR(100) NULL,
        PackageName       NVARCHAR(200) NOT NULL,
        TaskName          NVARCHAR(200) NULL,
        EventType         NVARCHAR(50)  NOT NULL,  -- START | SUCCESS | WARNING | ERROR
        Status            NVARCHAR(30)  NULL,      -- RUNNING | SUCCEEDED | FAILED
        StartTime         DATETIME2     NULL,
        EndTime           DATETIME2     NULL,
        RowsRead          BIGINT        NULL,
        RowsExtracted     BIGINT        NULL,
        RowsInserted      BIGINT        NULL,
        RowsRejected      BIGINT        NULL,
        ErrorCode         INT           NULL,
        ErrorDescription  NVARCHAR(MAX) NULL,
        LoggedAtUTC       DATETIME2     NOT NULL DEFAULT SYSUTCDATETIME()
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
    @Status           NVARCHAR(30)  = NULL,
    @StartTime        DATETIME2     = NULL,
    @EndTime          DATETIME2     = NULL,
    @RowsRead         BIGINT        = NULL,
    @RowsExtracted    BIGINT        = NULL,
    @RowsInserted     BIGINT        = NULL,
    @RowsRejected     BIGINT        = NULL,
    @ErrorCode        INT           = NULL,
    @ErrorDescription NVARCHAR(MAX) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @EffectiveStatus NVARCHAR(30) = COALESCE(
        @Status,
        CASE @EventType
            WHEN 'START'   THEN 'RUNNING'
            WHEN 'SUCCESS' THEN 'SUCCEEDED'
            WHEN 'ERROR'   THEN 'FAILED'
            ELSE @EventType
        END
    );

    DECLARE @EffectiveStart DATETIME2 = COALESCE(@StartTime, CASE WHEN @EventType = 'START' THEN SYSUTCDATETIME() ELSE NULL END);
    DECLARE @EffectiveEnd   DATETIME2 = COALESCE(@EndTime, CASE WHEN @EventType IN ('SUCCESS', 'ERROR') THEN SYSUTCDATETIME() ELSE NULL END);
    DECLARE @EffectiveRead  BIGINT    = COALESCE(@RowsRead, @RowsExtracted);

    INSERT INTO dbo.ETL_Log (
        ExecutionID, PackageName, TaskName, EventType, Status,
        StartTime, EndTime, RowsRead, RowsExtracted, RowsInserted, RowsRejected,
        ErrorCode, ErrorDescription
    )
    VALUES (
        @ExecutionID, @PackageName, @TaskName, @EventType, @EffectiveStatus,
        @EffectiveStart, @EffectiveEnd, @EffectiveRead, COALESCE(@RowsExtracted, @RowsRead), @RowsInserted, @RowsRejected,
        @ErrorCode, @ErrorDescription
    );
END
GO

PRINT 'dbo.sp_LogETLEvent deployed successfully.';
GO
