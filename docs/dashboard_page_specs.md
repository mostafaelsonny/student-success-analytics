# 🎨 Dashboard Page Architecture & Visual Layout Specifications (`BI-10`)

- **Owner:** Rovan Rafaat (`Power BI Developer & DAX Specialist`)
- **Trello Task:** `[Day 2] BI-10: Dashboard Page Architecture & Visual Layout Mockups`
- **Theme:** `03_PowerBI_Dashboard/Templates/visual_theme_palette.json` (`StudentAnalyticsEnterpriseLight`)
- **Visual Mockup:** `docs/dashboard_mockups.pdf`

---

## Global Layout Grid (16:9 Canvas — 1280×720)
Every page follows a consistent 4-zone executive layout:
1. **Top Header Bar:** Page Title, Subtitle, Active Context Badge, and **Reset All Filters** Bookmark button.
2. **Left Filter Rail (or Top Slicer Strip):** Shared Slicers (`DimCourse[code_module]`, `DimCourse[code_presentation]`, `presentation_year`, `presentation_session`) + Page-specific Slicers.
3. **KPI Summary Row:** 4–6 high-contrast KPI Cards across the top of the analytical area.
4. **Analytical Visuals & Detail Matrix:** Top-level comparative charts in the middle + drillable detail table/matrix at the bottom.

---

## Page 1: Executive Overview (`Executive KPI & Demographic Overview`)
- **Business Questions Answered:**
  - Q1: What is the overall academic performance across all 32,593 enrollments?
  - How do outcomes vary across student demographics (`region`, `highest_education`, `age_band`, `imd_band`, `disability`) and modules?
- **KPI Cards:**
  - `Total Enrollments` (`32,593`), `Unique Students` (`28,785`), `Pass Rate %` (`47.20%`), `Failure Rate %` (`21.64%`), `Withdrawal Rate %` (`31.16%`), `Dropout & Failure Rate %` (`52.80%`)
- **Visuals:**
  - **Donut Chart:** Enrollment Outcome Split (`Pass`, `Distinction`, `Fail`, `Withdrawn`).
  - **Clustered Bar Chart:** Enrollments & Outcome % by `DimCourse[code_module]` (`AAA`–`GGG`).
  - **Stacked Bar Chart:** Outcome Rate % by `DimStudent[highest_education]` & `DimStudent[imd_band]`.
  - **Summary Matrix:** Module × Presentation (`2013B`, `2013J`, `2014B`, `2014J`) with Enrollments, Unique Students, Pass Rate %, Dropout & Failure Rate %.
- **Slicers:** `code_module`, `code_presentation`, `gender`, `age_band`, `disability`.

---

## Page 2: Academic Performance (`Academic Performance & Assessment Milestones`)
- **Business Questions Answered:**
  - Q2 & Q3: Which modules and presentations have the highest failure and withdrawal rates?
  - Q5: How do assessment scores (`TMA`, `CMA`, `Exam`) and late submissions (`is_submitted_late`, `days_late`) relate to final outcomes?
- **KPI Cards:**
  - `Total Submissions` (`173,912`), `Average Score` (`75.80`), `Missing Score Count` (`173`), `Average Weighted Score`, `Late Submission Rate %`
- **Visuals:**
  - **100% Stacked Bar Chart:** Outcome Rates (`Pass`, `Distinction`, `Fail`, `Withdrawn`) by `DimCourse[code_module]`.
  - **Clustered Column Chart:** `Average Score` by `DimAssessment[assessment_type]` (`TMA`, `CMA`, `Exam`).
  - **Scatter / Grouped Bar Chart:** `Average Score` & `Late Submission Rate %` vs `Dropout & Failure Rate %` by Module.
  - **Matrix Table:** Presentation-level Assessment Breakdown (`code_module`, `code_presentation`, `assessment_type`, `date_due`, `weight`, `Average Score`, `Late Submission Rate %`).
- **Slicers:** `code_module`, `code_presentation`, `assessment_type`, `is_banked`.

---

## Page 3: Student Engagement (`VLE Digital Engagement & Drop-off Trends`)
- **Business Questions Answered:**
  - Q4: Is student engagement (`sum_click`) associated with final academic outcomes?
  - Which VLE resource types (`forumng`, `oucontent`, `subpage`, `quiz`, `url`, etc.) drive the most engagement, and when do students drop off?
- **KPI Cards:**
  - `Total Clicks` (`39,605,099`), `Early Clicks (Pre-Day 0)`, `Day 28 Clicks`, `Avg Clicks per Enrollment`, `Active Days` (`date_relative`)
- **Visuals:**
  - **Line Chart:** Daily Engagement Trajectory (`Total Clicks` by `FactStudentActivity[date_relative]` from `-25` to `269`, split by Outcome Group, with reference markers at `Day 0` and `Day 28`).
  - **Horizontal Bar Chart:** `Total Clicks` by `DimVleResource[activity_type]`.
  - **Clustered Column Chart:** `Avg Clicks per Enrollment` vs `Avg Day 28 Clicks` across `Distinction`, `Pass`, `Fail`, `Withdrawn`.
  - **Detail Table:** Module × Activity Type Engagement Summary.
- **Slicers:** `code_module`, `code_presentation`, `activity_type`, `is_before_day_28`.

---

## Page 4: Academic Risk (`Early Warning & Predictive Intervention Console`)
*(Illustrative Mockup Placeholder — Final metrics, risk counts, and thresholds will be populated after ML model training/export (`BI-28` / `BI-31`) and SQL `ML_Predictions` schema sign-off (`BI-26` / `BI-32`).)*

- **Business Questions Answered:**
  - Q6: Can early activity & assessment data up to **Day 28** identify students at risk of failing or withdrawing early enough for advisor intervention?
- **KPI Cards (Illustrative Mockup Placeholders — Pending `BI-28` / `BI-31`):**
  - `Intervention Required (prob >= 0.40)` (`[TBD — Pending BI-31]`), `Intervention Rate %` (`[TBD]`), `Critical Risk (>= 0.70)` (`[TBD]`), `Moderate Risk (0.40–0.69)` (`[TBD]`), `Safe / Low Risk (< 0.40)` (`[TBD]`), `Avg Risk Probability` (`[TBD]`)
  - *Note:* Thresholds and tiers above are aligned with `04_Machine_Learning/src/inference.py` (`prob >= 0.40` for `requires_intervention = True`, `Critical Risk >= 0.70`, `Moderate Risk 0.40–0.69`, `Safe / Low Risk < 0.40`) pending final ML threshold tuning in `BI-28`/`BI-31`.
- **Visuals:**
  - **Donut / Gauge Chart:** Enrollment Distribution by `risk_tier` (`Critical Risk`, `Moderate Risk`, `Safe / Low Risk`).
  - **Clustered Bar Chart:** Predicted At-Risk Rate % & Critical Risk Count by `code_module`.
  - **Operational Advisor Risk Roster (Table):** `id_student`, `code_module`, `code_presentation`, `Day 28 Clicks`, `risk_probability` *(current `inference.py` key; or `risk_score` pending final `BI-26` / `BI-32` SQL table schema alignment between Monzer & Aya)*, `risk_tier`, `requires_intervention`, `top_reasons` (SHAP drivers when exported in `BI-31`), sorted descending by predicted risk probability.
  - **Administrative Disclaimer Banner:** *Illustrative Mockup Placeholder — Final metrics & thresholds will be populated after `BI-28`/`BI-31`. Predictions are Day-28 probabilistic early-warning estimates to support proactive academic advising — not final academic outcomes.*
- **Slicers:** `risk_tier`, `requires_intervention`, `code_module`, `code_presentation`.
