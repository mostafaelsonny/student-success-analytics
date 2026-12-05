-- =======================================================================
-- Script: 00_Full_DW_Schema_DDL.sql
-- Module: 01_DataWarehouse_SQL / DDL (BI-50)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Master DDL Orchestrator for StudentAnalytics_DW.
--   Executes all DDL and View scripts in dependency order.
--   (Note: Indexes\01_columnstore_indexes.sql is executed post-load.)
--
-- Usage (sqlcmd from repository root):
--   sqlcmd -S localhost -E -b -i "01_DataWarehouse_SQL\DDL\00_Full_DW_Schema_DDL.sql"
-- =======================================================================

:r 01_DataWarehouse_SQL\DDL\01_create_database.sql
:r 02_ETL_SSIS\Staging\01_create_staging_tables.sql
:r 02_ETL_SSIS\Staging\02_create_dimension_staging_tables.sql
:r 02_ETL_SSIS\Config\01_create_etl_log_table.sql
:r 01_DataWarehouse_SQL\DDL\02_create_dimensions.sql
:r 01_DataWarehouse_SQL\DDL\03_create_facts.sql
:r 01_DataWarehouse_SQL\DDL\04_create_ml_predictions.sql
:r 01_DataWarehouse_SQL\Views\01_create_analytical_views.sql
:r 01_DataWarehouse_SQL\Views\02_create_ml_prediction_views.sql
GO

PRINT 'Full StudentAnalytics_DW Schema DDL deployed successfully.';
GO
