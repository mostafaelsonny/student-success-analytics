-- =======================================================================
-- Script: 02_create_ml_prediction_views.sql
-- Module: 01_DataWarehouse_SQL / Views (BI-32)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Dedicated Analytical Views for ML Predictions, Star-Schema Key
--   bridging, Module Risk Summaries, and Live Prediction Accuracy Audits.
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- -----------------------------------------------------------------------
-- 1. View: dbo.vw_ML_Predictions_With_Enrollment
-- Purpose: 1:1 Star-Schema bridge linking dbo.ML_Predictions natural keys
--          to StudentKey, CourseKey, EnrollmentKey & actual outcomes.
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_ML_Predictions_With_Enrollment
AS
SELECT
    fe.EnrollmentKey,
    fe.StudentKey,
    fe.CourseKey,
    mp.id_student,
    mp.code_module,
    mp.code_presentation,
    dc.presentation_year,
    dc.presentation_session,
    ds.gender,
    ds.region,
    ds.highest_education,
    ds.imd_band,
    ds.disability,
    fe.age_band,
    fe.num_of_prev_attempts,
    fe.studied_credits,
    mp.cutoff_day,
    mp.predicted_class,
    mp.risk_probability,
    mp.risk_tier,
    mp.requires_intervention,
    mp.top_reasons,
    mp.model_version,
    mp.created_at,
    fe.final_result AS actual_final_result,
    CASE WHEN fe.final_result IN (N'Fail', N'Withdrawn') THEN 1 ELSE 0 END AS actual_at_risk
FROM dbo.ML_Predictions mp
INNER JOIN dbo.DimStudent ds
    ON mp.id_student = ds.id_student
INNER JOIN dbo.DimCourse dc
    ON mp.code_module = dc.code_module
   AND mp.code_presentation = dc.code_presentation
INNER JOIN dbo.FactEnrollment fe
    ON ds.StudentKey = fe.StudentKey
   AND dc.CourseKey = fe.CourseKey;
GO

-- -----------------------------------------------------------------------
-- 2. View: dbo.vw_PowerBI_Risk_Module_Summary
-- Purpose: Aggregated Module x Presentation risk profile for Page 4 KPIs
--          and bar/donut visualizations.
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_PowerBI_Risk_Module_Summary
AS
SELECT
    v.code_module,
    v.code_presentation,
    v.presentation_year,
    v.presentation_session,
    COUNT(*) AS total_predicted_enrollments,
    SUM(CAST(v.requires_intervention AS INT)) AS intervention_required_count,
    CAST(100.0 * SUM(CAST(v.requires_intervention AS INT)) / NULLIF(COUNT(*), 0) AS DECIMAL(5, 2)) AS intervention_rate_pct,
    SUM(CASE WHEN v.risk_tier = N'Critical Risk' THEN 1 ELSE 0 END) AS critical_risk_count,
    SUM(CASE WHEN v.risk_tier = N'Moderate Risk' THEN 1 ELSE 0 END) AS moderate_risk_count,
    SUM(CASE WHEN v.risk_tier = N'Safe / Low Risk' THEN 1 ELSE 0 END) AS safe_low_risk_count,
    CAST(AVG(CAST(v.risk_probability AS FLOAT)) AS DECIMAL(6, 4)) AS avg_risk_probability,
    SUM(v.actual_at_risk) AS actual_at_risk_count,
    CAST(100.0 * SUM(v.actual_at_risk) / NULLIF(COUNT(*), 0) AS DECIMAL(5, 2)) AS actual_at_risk_rate_pct
FROM dbo.vw_ML_Predictions_With_Enrollment v
GROUP BY
    v.code_module,
    v.code_presentation,
    v.presentation_year,
    v.presentation_session;
GO

-- -----------------------------------------------------------------------
-- 3. View: dbo.vw_ML_Prediction_Evaluation
-- Purpose: SQL-level confusion matrix & recall/precision/accuracy audit
--          comparing Day-28 predictions against actual FactEnrollment outcomes.
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_ML_Prediction_Evaluation
AS
SELECT
    v.code_module,
    COUNT(*) AS total_enrollments,
    SUM(CASE WHEN v.requires_intervention = 1 AND v.actual_at_risk = 1 THEN 1 ELSE 0 END) AS true_positives,
    SUM(CASE WHEN v.requires_intervention = 1 AND v.actual_at_risk = 0 THEN 1 ELSE 0 END) AS false_positives,
    SUM(CASE WHEN v.requires_intervention = 0 AND v.actual_at_risk = 0 THEN 1 ELSE 0 END) AS true_negatives,
    SUM(CASE WHEN v.requires_intervention = 0 AND v.actual_at_risk = 1 THEN 1 ELSE 0 END) AS false_negatives,
    CAST(
        100.0 * SUM(CASE WHEN v.requires_intervention = 1 AND v.actual_at_risk = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(v.actual_at_risk), 0)
        AS DECIMAL(5, 2)
    ) AS recall_pct,
    CAST(
        100.0 * SUM(CASE WHEN v.requires_intervention = 1 AND v.actual_at_risk = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CAST(v.requires_intervention AS INT)), 0)
        AS DECIMAL(5, 2)
    ) AS precision_pct,
    CAST(
        100.0 * SUM(CASE WHEN CAST(v.requires_intervention AS INT) = v.actual_at_risk THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0)
        AS DECIMAL(5, 2)
    ) AS accuracy_pct
FROM dbo.vw_ML_Predictions_With_Enrollment v
GROUP BY v.code_module;
GO
