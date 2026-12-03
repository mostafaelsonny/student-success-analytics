-- =======================================================================
-- Script: 01_create_analytical_views.sql
-- Module: 01_DataWarehouse_SQL / Views (BI-26)
-- Responsible Engineer: Monzer Hassan (SQL & DW Architect)
-- Description:
--   Analytical SQL Views for Power BI (Pages 1-4) and Machine Learning
--   (Day-28 Zero-Leakage Feature Matrix).
--   Never joins raw Fact-to-Fact; aggregates each fact to its target
--   grain before joining to prevent row multiplication.
-- =======================================================================

USE StudentAnalytics_DW;
GO

-- -----------------------------------------------------------------------
-- 1. View: dbo.vw_PowerBI_EnrollmentSummary (Page 1 - Executive Overview)
-- Grain: 1 row per enrollment (StudentKey, CourseKey) [32,593 rows]
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_PowerBI_EnrollmentSummary
AS
SELECT
    fe.EnrollmentKey,
    fe.StudentKey,
    fe.CourseKey,
    ds.id_student,
    dc.code_module,
    dc.code_presentation,
    dc.presentation_year,
    dc.presentation_session,
    dc.module_presentation_length,
    ds.gender,
    ds.region,
    ds.highest_education,
    ds.imd_band,
    ds.disability,
    fe.age_band,
    fe.num_of_prev_attempts,
    fe.studied_credits,
    fe.date_registration,
    fe.date_unregistration,
    fe.registration_duration_days,
    fe.final_result,
    fe.is_passed,
    fe.is_distinction,
    fe.is_failed,
    fe.is_withdrawn
FROM dbo.FactEnrollment fe
INNER JOIN dbo.DimStudent ds ON fe.StudentKey = ds.StudentKey
INNER JOIN dbo.DimCourse dc ON fe.CourseKey = dc.CourseKey;
GO

-- -----------------------------------------------------------------------
-- 2. View: dbo.vw_PowerBI_AssessmentPerformance (Page 2 - Assessments)
-- Grain: 1 row per student assessment submission [173,912 rows]
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_PowerBI_AssessmentPerformance
AS
SELECT
    fa.StudentAssessmentKey,
    fa.StudentKey,
    fa.AssessmentKey,
    fa.CourseKey,
    ds.id_student,
    da.id_assessment,
    dc.code_module,
    dc.code_presentation,
    da.assessment_type,
    da.date_due,
    da.weight,
    fa.date_submitted,
    dd.week_number AS submission_week,
    dd.academic_phase AS submission_phase,
    fa.is_banked,
    fa.score,
    fa.is_missing_score,
    fa.weighted_score,
    fa.is_submitted_late,
    fa.days_late
FROM dbo.FactStudentAssessment fa
INNER JOIN dbo.DimStudent ds ON fa.StudentKey = ds.StudentKey
INNER JOIN dbo.DimAssessment da ON fa.AssessmentKey = da.AssessmentKey
INNER JOIN dbo.DimCourse dc ON fa.CourseKey = dc.CourseKey
INNER JOIN dbo.DimDate dd ON fa.date_submitted = dd.DateKey;
GO

-- -----------------------------------------------------------------------
-- 3. View: dbo.vw_PowerBI_VLE_Engagement_Summary (Page 3 - Daily Trends)
-- Grain: 1 row per (CourseKey, VleResourceKey, date_relative)
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_PowerBI_VLE_Engagement_Summary
AS
SELECT
    fv.CourseKey,
    fv.VleResourceKey,
    dc.code_module,
    dc.code_presentation,
    dv.id_site,
    dv.activity_type,
    fv.date_relative,
    dd.week_number,
    dd.academic_phase,
    fv.is_before_day_0,
    fv.is_before_day_28,
    COUNT_BIG(*) AS interaction_rows,
    COUNT(DISTINCT fv.StudentKey) AS active_students,
    SUM(CAST(fv.sum_click AS BIGINT)) AS total_clicks
FROM dbo.FactStudentActivity fv
INNER JOIN dbo.DimCourse dc ON fv.CourseKey = dc.CourseKey
INNER JOIN dbo.DimVleResource dv ON fv.VleResourceKey = dv.VleResourceKey
INNER JOIN dbo.DimDate dd ON fv.date_relative = dd.DateKey
GROUP BY
    fv.CourseKey,
    fv.VleResourceKey,
    dc.code_module,
    dc.code_presentation,
    dv.id_site,
    dv.activity_type,
    fv.date_relative,
    dd.week_number,
    dd.academic_phase,
    fv.is_before_day_0,
    fv.is_before_day_28;
GO

-- -----------------------------------------------------------------------
-- 4. View: dbo.vw_ML_Features_Day28 (BI-11 / BI-26 ML Feature Matrix)
-- Grain: 1 row per enrollment (id_student, code_module, code_presentation)
-- Strict Zero Data Leakage:
--   - VLE filtered to date_relative <= 28
--   - Assessments filtered to date_due <= 28 AND date_submitted <= 28
--   - Excludes date_unregistration and is_withdrawn from feature columns
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_ML_Features_Day28
AS
WITH VLE_Day28 AS (
    SELECT
        fv.StudentKey,
        fv.CourseKey,
        SUM(CAST(fv.sum_click AS BIGINT)) AS total_clicks_day28,
        SUM(CASE WHEN fv.date_relative < 0 THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_before_day0,
        COUNT(DISTINCT fv.date_relative) AS active_days_day28,
        MAX(fv.date_relative) AS last_click_day,
        SUM(CASE WHEN fv.date_relative >= 0 AND fv.date_relative <= 14 THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_week1_2,
        SUM(CASE WHEN fv.date_relative > 14 AND fv.date_relative <= 28 THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_week3_4,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'forumng' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_forumng,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'homepage' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_homepage,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'oucontent' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_oucontent,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'quiz' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_quiz,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'resource' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_resource,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'subpage' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_subpage,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) = N'url' THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_url,
        SUM(CASE WHEN LOWER(LTRIM(RTRIM(dv.activity_type))) NOT IN (N'forumng', N'homepage', N'oucontent', N'quiz', N'resource', N'subpage', N'url')
                 THEN CAST(fv.sum_click AS BIGINT) ELSE 0 END) AS clicks_other
    FROM dbo.FactStudentActivity fv
    INNER JOIN dbo.DimVleResource dv ON fv.VleResourceKey = dv.VleResourceKey
    WHERE fv.date_relative <= 28
    GROUP BY fv.StudentKey, fv.CourseKey
),
Course_Early_Assessments AS (
    SELECT
        dc.CourseKey,
        COUNT(DISTINCT da.AssessmentKey) AS early_assessments_available
    FROM dbo.DimAssessment da
    INNER JOIN dbo.DimCourse dc
        ON da.code_module = dc.code_module
       AND da.code_presentation = dc.code_presentation
    WHERE da.date_due IS NOT NULL
      AND da.date_due <= 28
    GROUP BY dc.CourseKey
),
Student_Early_Assessments AS (
    SELECT
        fa.StudentKey,
        fa.CourseKey,
        COUNT(DISTINCT fa.AssessmentKey) AS early_assessments_submitted,
        CAST(AVG(fa.score) AS DECIMAL(5, 2)) AS avg_early_score,
        SUM(CAST(fa.is_missing_score AS INT)) AS early_score_missing_count
    FROM dbo.FactStudentAssessment fa
    INNER JOIN dbo.DimAssessment da ON fa.AssessmentKey = da.AssessmentKey
    WHERE da.date_due IS NOT NULL
      AND da.date_due <= 28
      AND fa.date_submitted <= 28
    GROUP BY fa.StudentKey, fa.CourseKey
)
SELECT
    dc.code_module,
    dc.code_presentation,
    ds.id_student,
    ds.gender,
    ds.region,
    ds.highest_education,
    ds.imd_band,
    fe.age_band,
    fe.num_of_prev_attempts,
    fe.studied_credits,
    ds.disability,
    fe.date_registration,
    CASE ds.highest_education
        WHEN N'No Formal quals' THEN 0
        WHEN N'Lower Than A Level' THEN 1
        WHEN N'A Level or Equivalent' THEN 2
        WHEN N'HE Qualification' THEN 3
        WHEN N'Post Graduate Qualification' THEN 4
        ELSE NULL
    END AS highest_education_ord,
    CASE fe.age_band
        WHEN N'0-35' THEN 0
        WHEN N'35-55' THEN 1
        WHEN N'55<=' THEN 2
        ELSE NULL
    END AS age_band_ord,
    CASE WHEN ds.disability = N'Y' THEN 1 ELSE 0 END AS disability_flag,
    COALESCE(v.total_clicks_day28, 0) AS total_clicks_day28,
    COALESCE(v.clicks_before_day0, 0) AS clicks_before_day0,
    COALESCE(v.active_days_day28, 0) AS active_days_day28,
    COALESCE(v.clicks_week1_2, 0) AS clicks_week1_2,
    COALESCE(v.clicks_week3_4, 0) AS clicks_week3_4,
    CAST(
        CASE
            WHEN COALESCE(v.active_days_day28, 0) > 0
            THEN CAST(v.total_clicks_day28 AS FLOAT) / v.active_days_day28
            ELSE 0.0
        END AS DECIMAL(10, 2)
    ) AS clicks_per_active_day,
    COALESCE(28 - v.last_click_day, 99) AS days_since_last_click,
    CAST(
        (CAST(COALESCE(v.clicks_week3_4, 0) AS FLOAT) + 1.0)
        / (CAST(COALESCE(v.clicks_week1_2, 0) AS FLOAT) + 1.0)
        AS DECIMAL(10, 3)
    ) AS engagement_trend_ratio,
    COALESCE(v.clicks_forumng, 0) AS clicks_forumng,
    COALESCE(v.clicks_homepage, 0) AS clicks_homepage,
    COALESCE(v.clicks_other, 0) AS clicks_other,
    COALESCE(v.clicks_oucontent, 0) AS clicks_oucontent,
    COALESCE(v.clicks_quiz, 0) AS clicks_quiz,
    COALESCE(v.clicks_resource, 0) AS clicks_resource,
    COALESCE(v.clicks_subpage, 0) AS clicks_subpage,
    COALESCE(v.clicks_url, 0) AS clicks_url,
    COALESCE(cea.early_assessments_available, 0) AS early_assessments_available,
    COALESCE(sea.early_assessments_submitted, 0) AS early_assessments_submitted,
    sea.avg_early_score,
    COALESCE(sea.early_score_missing_count, 0) AS early_score_missing_count,
    CAST(
        CASE
            WHEN COALESCE(cea.early_assessments_available, 0) > 0
            THEN CAST(COALESCE(sea.early_assessments_submitted, 0) AS FLOAT) / cea.early_assessments_available
            ELSE 0.0
        END AS DECIMAL(6, 4)
    ) AS early_submission_rate,
    -- Metadata & Target (Excluded from model feature matrix X)
    fe.final_result AS raw_final_result,
    CASE WHEN fe.final_result IN (N'Fail', N'Withdrawn') THEN 1 ELSE 0 END AS target_at_risk
FROM dbo.FactEnrollment fe
INNER JOIN dbo.DimStudent ds ON fe.StudentKey = ds.StudentKey
INNER JOIN dbo.DimCourse dc ON fe.CourseKey = dc.CourseKey
LEFT JOIN VLE_Day28 v ON fe.StudentKey = v.StudentKey AND fe.CourseKey = v.CourseKey
LEFT JOIN Course_Early_Assessments cea ON fe.CourseKey = cea.CourseKey
LEFT JOIN Student_Early_Assessments sea ON fe.StudentKey = sea.StudentKey AND fe.CourseKey = sea.CourseKey;
GO

-- -----------------------------------------------------------------------
-- 5. View: dbo.vw_PowerBI_EarlyWarning_Risk (Page 4 - Academic Risk)
-- Grain: 1 row per predicted enrollment [32,593 rows]
-- -----------------------------------------------------------------------
CREATE OR ALTER VIEW dbo.vw_PowerBI_EarlyWarning_Risk
AS
WITH VLE_Day28_Totals AS (
    SELECT
        fv.StudentKey,
        fv.CourseKey,
        SUM(CAST(fv.sum_click AS BIGINT)) AS day28_clicks,
        COUNT(DISTINCT fv.date_relative) AS day28_active_days
    FROM dbo.FactStudentActivity fv
    WHERE fv.date_relative <= 28
    GROUP BY fv.StudentKey, fv.CourseKey
)
SELECT
    mp.id_student,
    mp.code_module,
    mp.code_presentation,
    dc.presentation_year,
    dc.presentation_session,
    ds.gender,
    ds.region,
    ds.highest_education,
    fe.age_band,
    fe.studied_credits,
    fe.num_of_prev_attempts,
    COALESCE(v.day28_clicks, 0) AS day28_clicks,
    COALESCE(v.day28_active_days, 0) AS day28_active_days,
    mp.cutoff_day,
    mp.predicted_class,
    mp.risk_probability,
    mp.risk_tier,
    mp.requires_intervention,
    mp.top_reasons,
    mp.model_version,
    mp.created_at,
    fe.final_result AS actual_final_result
FROM dbo.ML_Predictions mp
INNER JOIN dbo.DimStudent ds ON mp.id_student = ds.id_student
INNER JOIN dbo.DimCourse dc ON mp.code_module = dc.code_module AND mp.code_presentation = dc.code_presentation
INNER JOIN dbo.FactEnrollment fe ON ds.StudentKey = fe.StudentKey AND dc.CourseKey = fe.CourseKey
LEFT JOIN VLE_Day28_Totals v ON fe.StudentKey = v.StudentKey AND fe.CourseKey = v.CourseKey;
GO
