# Student Success Analytics
## Comprehensive Project Report - Draft v1

**Prepared for:** Project team review  
**Prepared by:** Ebrahim - Data Analyst & Documentation Specialist  
**Status:** First assembled draft; figures and narrative are open for team review  
**Scope:** Materials from tasks preceding BI-41, including Rovan's BI-39 dashboard screenshots supplied for this draft.

---

## Executive Summary

This project combines descriptive analytics, a SQL Server data warehouse, an interactive Power BI dashboard, and an early-warning machine-learning model to help academic teams identify course enrollments that may need support. The analysis uses the Open University Learning Analytics Dataset (OULAD), which contains student demographics, course registration, assessment results, and daily summaries of activity in the Virtual Learning Environment (VLE) (Kuzilek et al., 2017).

The analytical unit is an **enrollment**: one student in one module presentation. The seven source tables represent 32,593 enrollments and 28,785 distinct students. In the observed records, 47.20% of enrollments finish with Pass or Distinction, while 21.64% finish with Fail and 31.16% with Withdrawn. The combined Fail-or-Withdrawn share is 52.80%. These are descriptive outcomes, not proof that any single factor caused a result.

The project organizes the sources into a SQL Server star schema, calculates enrollment, assessment, and VLE indicators, and presents four dashboard pages. A separate Day-28 model estimates whether an enrollment will end as Fail or Withdrawn. In grouped five-fold out-of-fold evaluation, the selected LightGBM model at a 0.40 intervention threshold achieved ROC-AUC 0.8406 and recall 0.7852. The model is intended to prioritize human review; it does not assign final grades or replace academic judgment.

## 1. Introduction and Business Problem

### 1.1 Context

Online and distance-learning environments generate useful signals about participation and assessment progress, but those signals are spread across demographic, registration, assessment, and clickstream tables. Decision-makers need a consistent view that connects these sources without confusing students with course registrations or inflating counts through joins.

The project addresses two related needs: (1) understand where course outcomes and engagement patterns differ, and (2) provide an early, explainable prioritization signal that can help advisors decide which current enrollments to review. Early-warning systems in online learning are most useful when prediction is connected to a practical intervention workflow and is interpreted within its limits (Bañeres et al., 2023).

### 1.2 Business problem

Across the 32,593 observed enrollments, 17,208 (52.80%) ended in Fail or Withdrawn. If a university waits until the final result is known, the opportunity to offer timely support may already have passed. The business problem is therefore:

> Which current course enrollments show signs of academic risk early enough for an advisor to review and potentially offer support?

The project treats the model output as a decision-support signal. It cannot establish why a learner is struggling, guarantee that an intervention will change an outcome, or substitute for direct communication with the learner.

### 1.3 Questions addressed

1. What are the Pass, Distinction, Fail, and Withdrawn outcome distributions at enrollment level?
2. How do outcomes vary by module, presentation session, and previous attempts?
3. How are VLE engagement levels and patterns associated with final outcomes, and what can click counts not tell us?
4. How do assessment type, recorded scores, missing scores, and late submissions vary?
5. Can information available by Day 28 distinguish enrollments that later finish as Fail or Withdrawn, without using post-cutoff information?

### 1.4 Analysis approach

The work follows an end-to-end analytics workflow: profile the source CSVs; define data quality and counting rules; load them through SSIS into SQL Server staging and dimensional tables; calculate KPIs and descriptive comparisons; train and evaluate a Day-28 classification model; and present results through a four-page Power BI report. The KPI denominator is generally enrollment count, not distinct students, because the same person can appear in more than one module presentation.

## 2. Dataset and Data Architecture

### 2.1 Source and coverage

OULAD is a research dataset covering courses presented by The Open University. It includes demographic and registration data, assessments, VLE resources, and aggregated daily click activity. The version used here covers seven modules and 22 presentations in the 2013-2014 period. Its published description reports 32,593 students and 10,655,280 daily VLE activity records (Kuzilek et al., 2017). In project reporting, "student" and "enrollment" are kept distinct because OULAD rows associate a student with a specific module presentation.

### 2.2 Source table profile

| Source file | Rows | Columns | Main key / grain | Missing values and notable quality observations |
|---|---:|---:|---|---|
| `courses.csv` | 22 | 3 | `(code_module, code_presentation)` | No missing values; no detected exact or key duplicates. |
| `assessments.csv` | 206 | 6 | `id_assessment` | `date`: 11 missing; no detected exact or key duplicates. |
| `vle.csv` | 6,364 | 6 | `id_site` | `week_from` and `week_to`: 5,243 missing each; no detected exact or key duplicates. |
| `studentInfo.csv` | 32,593 | 12 | `(code_module, code_presentation, id_student)` | `imd_band`: 1,111 missing; no detected exact or enrollment-key duplicates. |
| `studentRegistration.csv` | 32,593 | 5 | `(code_module, code_presentation, id_student)` | `date_registration`: 45 missing; `date_unregistration`: 22,521 missing. |
| `studentAssessment.csv` | 173,912 | 5 | `(id_assessment, id_student)` | `score`: 173 missing (`?` in source); no detected exact or key duplicates. |
| `studentVle.csv` | 10,655,280 | 6 | Student-presentation-site-relative-day activity record | No missing values; 787,170 repeated full rows and 2,195,960 repeated occurrences of the proposed five-column key were reported by profiling. Preserve source rows and click totals unless the source grain is redefined. |

### 2.3 Grain, relationships, and join safety

The main analytical grain is **one enrollment in one module presentation**, identified by `(code_module, code_presentation, id_student)`. The source contains 32,593 such records and 28,785 distinct student IDs. A person may therefore contribute multiple enrollments. Use the composite enrollment key when combining course-specific attributes and outcomes.

The core relationships are:

- `courses` to course presentations and student tables via `code_module` and `code_presentation`.
- `studentInfo` to `studentRegistration` via `(code_module, code_presentation, id_student)`.
- `assessments` to `studentAssessment` via `id_assessment`; `studentAssessment` also contains `id_student`.
- `vle` to `studentVle` via `id_site`, with module and presentation context retained for safe course-level aggregation.
- `studentVle` connects to the enrollment population by student, module, and presentation; aggregate it to the intended reporting grain before joining it to other facts.

Joining raw one-to-many assessment or activity rows directly to enrollment rows can multiply enrollment counts. The warehouse therefore keeps enrollment, assessment, and activity at separate fact grains and uses shared dimensions for filtering.

### 2.4 Data-quality interpretation rules

- A literal `?` in a numeric score is treated as missing (`NULL`), not as zero. The recorded-score mean uses numeric scores only; the 173 missing scores are reported separately.
- `date_unregistration` is not a reliable substitute for the final outcome: 93 Withdrawn enrollments have no unregistration date, while 9 records with an unregistration date are not classified as Withdrawn. Use `final_result` to classify outcome.
- In `studentInfo`, `age_band`, `num_of_prev_attempts`, and `studied_credits` vary for some repeated student IDs. These values must be analyzed at enrollment grain; demographic fields such as gender and region are student-level in the profiled data.
- `studentVle.date` is relative to the course presentation and includes negative days. The full source spans -25 to 269; do not assume every date starts at zero.
- Repeated activity rows and proposed activity keys are retained as supplied. The full-file click sum is 39,605,099; deduplication could remove real click volume.
- Assessment `weight` contains decimal values, so downstream storage should preserve decimals rather than cast it to an integer.

### 2.5 SQL Server warehouse design

The project warehouse is `StudentAnalytics_DW`. Its star schema separates five dimensions - student, course, assessment, VLE resource, and relative date - from three facts:

| Warehouse object | Grain / key | Purpose |
|---|---|---|
| `dbo.FactEnrollment` | One `(StudentKey, CourseKey)` enrollment; 32,593 rows | Final outcome, registration dates, and enrollment-level attributes. |
| `dbo.FactStudentAssessment` | One student-assessment record; 173,912 rows | Recorded score, submission date, banked flag, weighted score, and lateness indicators. |
| `dbo.FactStudentActivity` | One supplied activity row; 10,655,280 rows | `sum_click` at student, course, resource, and relative-day grain; source rows are not deduplicated. |
| `dbo.ML_Predictions` | Composite key `(id_student, code_module, code_presentation)`; 32,593 rows | Day-28 predicted class, risk probability/tier, intervention flag, top reasons, and model metadata. |

`dbo.DimStudent` retains three enrollment-varying fields for loader compatibility; authoritative analysis uses their enrollment-level values in `FactEnrollment`. The design avoids direct fact-to-fact joins and supports course, student, assessment, resource, and time filters.

## 3. Data Preparation and ETL

### 3.1 Pipeline overview

The ETL workflow uses SQL Server Integration Services (SSIS) to extract the OULAD flat files, load staging tables, transform source markers and types, and populate the `StudentAnalytics_DW` star schema. The design separates smaller core files from the larger registration and VLE activity loads, then loads dimensions and facts in a controlled sequence.

### 3.2 Transformations and controls

- Trim and standardize source text, then convert `?` and blank values to typed SQL `NULL` values where appropriate.
- Preserve decimal assessment weights and nullable score values.
- Map source names to warehouse names where required, such as assessment due dates and relative activity dates.
- Preserve all 10,655,280 student activity source records and reconcile total clicks rather than deduplicating repeated rows.
- Load dimensions before facts and retain enrollment attributes at the enrollment grain.
- Use the established staging and warehouse key relationships to detect invalid joins and prevent row multiplication.

The pre-BI-41 ETL documentation records 14 SSIS packages, an orchestration package, deployment packaging, and `dbo.ETL_Log` pipeline logging. Package validation and source-to-target reconciliation are documented by the ETL workstream. Runtime execution of SSIS packages depends on the installed SQL Server/SSIS environment; this report does not claim a new live execution.

### 3.3 Analytical access

The dimensional model and analytical SQL views expose enrollment outcomes, assessment performance, VLE engagement, and Day-28 model features to downstream BI and model workflows. Each view is intended to preserve a clear grain and avoid accidental joins between detailed fact tables.

## 4. Descriptive Findings and KPI Definitions

### 4.1 Outcome KPIs

| KPI | Definition | Full-population value |
|---|---|---:|
| Total Enrollments | Count of `(module, presentation, student)` enrollment records | 32,593 |
| Unique Students | Distinct `id_student` | 28,785 |
| Pass Rate | `(Pass + Distinction) / enrollments with a final result` | 47.20% |
| Failure Rate | `Fail / enrollments with a final result` | 21.64% |
| Withdrawal Rate | `Withdrawn / enrollments with a final result` | 31.16% |
| Dropout & Failure Rate | `(Fail + Withdrawn) / enrollments with a final result` | 52.80% |

Outcome counts are Pass 12,361, Distinction 3,024, Fail 7,052, and Withdrawn 10,156. Pass Rate combines Pass and Distinction. Pass, Failure, and Withdrawal rates are a complete partition and sum to 100% before rounding; the combined Dropout & Failure measure is an overlapping summary, so it must not be added to those three rates.

### 4.2 Module and cohort patterns

The profiles show meaningful differences across modules. Module `AAA` has the highest Pass-or-Distinction share (70.99%) in the observed sample. `CCC` has the highest Withdrawal rate (44.54%) and a 62.16% combined Fail-or-Withdrawn share. `GGG` has the highest raw Fail rate (28.73%) but the lowest Withdrawal rate (11.52%). These comparisons identify where follow-up analysis may be useful; they do not establish that module design alone caused the differences.

Presentation session `J` (October; 20,105 enrollments) has a 49.40% Pass-or-Distinction rate, compared with 43.67% for session `B` (February; 12,488 enrollments), a 5.73 percentage-point difference. First-time enrollments have a 49.28% Pass-or-Distinction rate; repeat enrollments with one or more prior attempts have 33.08%. Cohort composition and other factors may contribute to these descriptive gaps.

### 4.3 Assessment patterns

The overall recorded assessment score mean is 75.80 across 173,739 numeric values; 173 source values are missing. The mean is an unweighted arithmetic average of recorded numeric scores, not a course-final weighted grade. Scores marked `?` are excluded rather than converted to zero.

| Assessment type | Records | Missing scores | Numeric records | Mean numeric score | Below 40 |
|---|---:|---:|---:|---:|---:|
| CMA | 70,527 | 0 | 70,527 | 81.03 | 1,733 (2.46%) |
| TMA | 98,426 | 173 | 98,253 | 72.56 | 5,278 (5.37%) |
| Exam | 4,959 | 0 | 4,959 | 65.57 | 567 (11.43%) |

Exams have the lowest observed mean and the highest below-40 share among these assessment types. This is a descriptive comparison; a below-40 assessment score is not automatically the same as a failed course outcome.

### 4.4 VLE engagement

The full activity file contains 39,605,099 clicks. In the Day-28 profile, withdrawn enrollments averaged 170.50 clicks and 7.88 active days; Pass enrollments averaged 409.55 clicks and 16.53 active days; Distinction enrollments averaged 568.93 clicks and 19.87 active days. About 30.36% of Withdrawn enrollments had no VLE clicks during the first 28 days. Yet 92.13% of Fail enrollments were active in the VLE during that window, averaging 223.94 clicks. The implication is practical: inactivity can be a useful signal, but click volume alone does not demonstrate understanding or mastery.

### 4.5 Power BI report pages

The BI-39 dashboard screenshots supplied by Rovan are included as report figures. They show the four-page navigation and visual design for executive outcomes, academic performance, student engagement, and the early-warning advisor view. Values visible in the screenshots are presented as dashboard displays and have not been independently recalculated for this draft.

![Figure 1. Executive overview dashboard](../../03_PowerBI_Dashboard/Screenshots/Page_1_Executive_Overview.png)

![Figure 2. Academic performance dashboard](../../03_PowerBI_Dashboard/Screenshots/Page_2_Academic_Performance.png)

![Figure 3. Student engagement dashboard](../../03_PowerBI_Dashboard/Screenshots/Page_3_Student_Engagement.png)

![Figure 4. Early warning dashboard](../../03_PowerBI_Dashboard/Screenshots/Page_4_Early_Warning.png)

## 5. Day-28 Early-Warning Model

### 5.1 Prediction target and cutoff

The binary target marks an enrollment **At-Risk** when its final outcome is Fail or Withdrawn; Pass and Distinction are Successful. The model uses only information available on or before relative Day 28. This cutoff is intended to leave an actionable support window while preventing the model from using later activity or results that would not have been available at decision time.

The selected feature matrix contains 32,593 enrollments and 33 model inputs spanning student/course context, registration history, early assessment information, and early VLE behavior. A five-fold `GroupKFold` split groups records by `id_student`, preventing the same person from appearing in both training and validation folds. This matters because some students have multiple enrollments.

### 5.2 Model selection and evaluation

Four candidate models were compared using grouped out-of-fold evaluation. The selected LightGBM model balances ranking and classification performance at a 0.40 intervention threshold. A lower threshold than 0.50 was chosen to prioritize catching at-risk enrollments; the result is a review queue, not an automatic decision.

| Model | ROC-AUC | PR-AUC | Recall at 0.40 | Precision at 0.40 | F1 at 0.40 | Accuracy at 0.40 |
|---|---:|---:|---:|---:|---:|---:|
| Gradient Boosting | 0.8397 | 0.8753 | 0.8081 | 0.7322 | 0.7683 | 0.7426 |
| XGBoost | 0.8413 | 0.8770 | 0.7842 | 0.7530 | 0.7683 | 0.7503 |
| LightGBM (selected) | 0.8406 | 0.8765 | 0.7852 | 0.7526 | 0.7685 | 0.7503 |
| Random Forest | 0.8309 | 0.8674 | 0.8033 | 0.7259 | 0.7626 | 0.7360 |

For the selected LightGBM out-of-fold results, the confusion counts are TN 10,944, FP 4,441, FN 3,697, and TP 13,511, across 32,593 enrollments. The Brier score is 0.1607. These values are from the model-selection artifact `final_model_metrics.json` and should be interpreted as that evaluation run's results.

### 5.3 Interpretation, limitations, and safeguards

- A false negative is an at-risk enrollment that the model did not flag; there were 3,697 in the reported out-of-fold confusion matrix. A false positive can create unnecessary advisor review, so capacity and thresholds matter.
- Activity clicks measure platform events, not comprehension, motivation, or personal circumstances. A learner with many clicks may still struggle, and a learner with few clicks may be learning through other channels.
- Prediction quality is established only for the observed seven modules and 2013-2014 presentations. New curricula and cohorts require fresh evaluation and calibration.
- Risk probabilities and SHAP-based top reasons can support triage, but should be reviewed with context and human judgment. The output is not a final grade, disciplinary label, or certainty about an individual learner.
- The underlying dataset has demographic fields and missing values. Access, interpretation, and interventions should be handled with care to avoid stigmatizing learners or turning historical patterns into unfair treatment.

## 6. Recommendations and Next Steps

1. Use enrollment-level denominators consistently and label distinct-student counts separately.
2. Keep assessment and activity facts at their own grains; aggregate before combining them with enrollment outcomes.
3. Preserve source score nulls and report missing-score counts alongside score averages.
4. Treat low early VLE activity as a possible prompt for outreach, not as evidence of disengagement or poor learning by itself.
5. Use model predictions to prioritize a human review queue. Monitor false negatives, false positives, subgroup behavior, and calibration before operational use.
6. Re-evaluate thresholds and performance on future cohorts before using the model outside the observed OULAD period.
7. Have the project team review the KPI definitions, the dashboard captions, and the model's operational use before this draft becomes a final report.

## References

Bañeres, D., Rodríguez-González, M. E., Guerrero-Roldán, A.-E., & Cortadas, P. (2023). An early warning system to identify and intervene online dropout learners. *International Journal of Educational Technology in Higher Education, 20*, Article 3. https://doi.org/10.1186/s41239-022-00371-5

Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems 30*. https://papers.nips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html

Kuzilek, J., Hlosta, M., & Zdrahal, Z. (2017). Open University Learning Analytics dataset. *Scientific Data, 4*, Article 170171. https://doi.org/10.1038/sdata.2017.171

## Review Notes

This is an integrated first draft. Before final submission, the team should confirm the business wording, KPI definitions, figure readability, citation style, and whether any additional primary sources are required by the course rubric. Detailed source profiling, the full data dictionary, and per-task engineering documentation remain in their specialist files and are referenced by this report rather than duplicated in full.

