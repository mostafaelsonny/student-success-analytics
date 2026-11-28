-- =======================================================================
-- Script: 01_create_staging_tables.sql
-- Module: 02_ETL_SSIS
-- Responsible Engineer: Aya (SSIS & ETL Pipeline Engineer)
-- Description: Staging area tables for high-speed bulk ingestion from CSVs
-- =======================================================================

USE StudentAnalytics_DW;
GO

IF SCHEMA_ID('stg') IS NULL
    EXEC('CREATE SCHEMA stg;');
GO

-- Staging table for studentVle (10.6M rows)
IF OBJECT_ID('stg.studentVle', 'U') IS NOT NULL
    DROP TABLE stg.studentVle;
GO

CREATE TABLE stg.studentVle (
    code_module NVARCHAR(20) NOT NULL,
    code_presentation NVARCHAR(20) NOT NULL,
    id_student INT NOT NULL,
    id_site INT NOT NULL,
    date_relative INT NOT NULL,
    sum_click INT NOT NULL
);
PRINT 'Staging table stg.studentVle created.';
GO

-- Staging table for studentRegistration
IF OBJECT_ID('stg.studentRegistration', 'U') IS NOT NULL
    DROP TABLE stg.studentRegistration;
GO

CREATE TABLE stg.studentRegistration (
    code_module NVARCHAR(20) NOT NULL,
    code_presentation NVARCHAR(20) NOT NULL,
    id_student INT NOT NULL,
    date_registration INT NULL,
    date_unregistration INT NULL
);
PRINT 'Staging table stg.studentRegistration created.';
GO
