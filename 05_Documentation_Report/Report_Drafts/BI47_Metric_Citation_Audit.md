# BI-47 Metric & Citation Audit

**Task:** BI-47 — Report Metric Cross-Verification & Citation Audit  
**Owner:** Ebrahim — Data Profiling, Analyst & Documentation  
**Scope:** Completed project material available before BI-47; no commit or PR included.  
**Report reviewed:** [`Project_Report_RC1.md`](Project_Report_RC1.md)

## 1. Metric crosswalk

**Table 1. Metric crosswalk**

| Metric / claim | Report value | Evidence reviewed | Audit result / treatment |
|---|---:|---|---|
| Enrollment grain | 32,593 enrollment rows; 28,785 distinct students | `studentInfo.csv` profile; BI-45 `DELIVERY_STATUS.md`; report source profile | Consistent. Always distinguish enrollment count from people count. |
| Pass / Fail / Withdrawn | 47.2034% / 21.6365% / 31.1601% | BI-45 live Power BI reconciliation; `DAX_Calculations_Dictionary.md`; outcome definitions | Consistent; rates partition the 32,593 result-bearing enrollments (100.0000% before rounding). |
| Combined Fail + Withdrawn | 52.7966% (displayed 52.80%) | BI-45 reconciliation; outcome measures | Consistent. This overlaps the separate Failure and Withdrawal rates and must not be added to them. |
| Assessment rows and score mean | 173,912 rows; 75.7996 (displayed 75.80) | BI-45 reconciliation; DAX measures; report/profile | Consistent. Numeric recorded scores only; 173 missing scores remain excluded rather than set to zero. |
| Weighted assessment-row score | 9.0976 (displayed 9.1) | BI-45 reconciliation; DAX dictionary | Consistent with row-level `score × weight / 100` average. Not a final course weighted grade. |
| Late assessment measure | 49,318 / 173,912 = 28.3580% (displayed 28.36%) | `01_core_measures.dax`: `DIVIDE([Late Assessments], [Assessment Records])`; DAX dictionary caveat; BI-45 value | Arithmetic matches. Definition caveat: denominator is every assessment fact row, not a validated eligible-submission population. RC1 calls this late assessment-row share; 28.36% must not be described as eligible-submission lateness rate without an agreed denominator. |
| Total VLE clicks | 39,605,099 | BI-45 reconciliation; report source profile | Consistent; source activity rows are preserved. |
| Day 28 clicks | 10,093,730 | BI-45 reconciliation; ETL SQL `05_LoadDimensionsAndFacts.sql`; ML feature code/audit | Inclusive cutoff is confirmed: `date_relative <= 28`. This resolves the stale dictionary instruction to verify the boundary. |
| Active VLE students | 26,074 | BI-45 reconciliation | Consistent with reported distinct active student keys in current context; do not add subgroup distinct counts. |
| Prediction coverage and intervention | 32,593 predictions; 17,955 intervention (55.0885%) | BI-45 reconciliation; prediction table context | Consistent. |
| Risk-tier population | Critical 9,635; Moderate 8,320; Safe/Low 14,638 | BI-45 reconciliation; `ml_predictions_sql_ready.csv` profile in report chapter | Sum = 32,593; consistent. |
| BI-28 selected-model OOF | ROC-AUC .8406; PR-AUC .8765; recall .7852; precision .7526; F1 .7685; TN/FP/FN/TP = 10,944/4,441/3,697/13,511; Brier .1607 | `04_Machine_Learning/reports/final_model_metrics.json` | Matches source values; keep explicitly labeled as model-selection run. |
| BI-46 audit OOF | ROC-AUC .8406; PR-AUC .8765; recall .7853; precision .7526; F1 .7686; TN/FP/FN/TP = 10,943/4,442/3,695/13,513; Brier .1607 | `04_Machine_Learning/reports/ml_model_audit_metrics.json`; `ML_Model_Audit_Report.md` | Matches audit artifact. The small differences from BI-28 reflect separate evaluation runs, not a single inconsistent confusion matrix. RC1 preserves the provenance. |
| Dashboard/page filter verification | Cross-module checks `AAA`–`GGG` passed for enrollments, assessments, clicks, and predictions | BI-45 `03_PowerBI_Dashboard/DELIVERY_STATUS.md` | Supersedes stale “still requires BI-45 validation” wording in `DAX_Calculations_Dictionary.md`. The separate `PowerBI_QA_Signoff.md` was not found in reviewed materials; no signed document is claimed. |

**Table 2. Direct source-data spot checks**

| Module and presentation comparisons | AAA Pass+Distinction 70.99%; CCC Withdrawal 44.54%; GGG Fail 28.73%; session J 20,105 rows at 49.4006%; session B 12,488 rows at 43.6659% | Direct group-bys on `data/raw/studentInfo.csv` | Matches the report's displayed two-decimal module/session values. |
| Prior attempts | First attempt: 28,421 enrollments, 49.28% Pass+Distinction; repeat: 4,172, 33.08% | Direct group-by on `studentInfo.csv` by `num_of_prev_attempts = 0` vs `> 0` | Matches. |
| Assessment-type means | CMA 81.0271; TMA 72.5634; Exam 65.5729; missing 173 all in TMA | Direct join of `studentAssessment.csv` to `assessments.csv` by `id_assessment`; `?` parsed as missing | Matches report values after rounding; 329 genuine numeric zeros retained. |
| Outcome-specific Day 28 engagement | Distinction 568.93 clicks / 19.87 active days; Pass 409.55 / 16.53; Fail 223.94 / 10.36; Withdrawn 170.50 / 7.88 | Direct group-by on `day28_feature_matrix.csv` (`raw_final_result`, `total_clicks_day28`, `active_days_day28`) | Matches. Zero-click withdrawn count = 3,083 (30.36%); zero-click Fail count = 555 (7.87%). |
| Full VLE source | 10,655,280 rows; 39,605,099 clicks; 10,093,730 clicks where `date <= 28`; date range -25 to 269 | Chunked direct scan of full `data/raw/studentVle.csv` | Matches BI-45 status and report. |

## 2. Definition and consistency notes

- **Enrollment vs. unique student:** 32,593 is enrollment-level rows; 28,785 is distinct `id_student`. Rates use enrollment rows.
- **Outcome arithmetic:** 12,361 Pass + 3,024 Distinction = 15,385 successful; 7,052 Fail + 10,156 Withdrawn = 17,208 at-risk/unsuccessful. Total = 32,593.
- **Rounding:** displayed rates may sum to 100.00% due to rounding; their precise BI-45 values sum to 100.0000%.
- **Missing assessment score:** 173 missing values are not zero. Average recorded score excludes them.
- **Late submission:** retain dashboard's 28.36% only with its explicit current formula and caveat; a future agreed eligible-submission denominator could produce a different metric.
- **Day 28:** inclusive (`<= 28`), supported by model feature engineering and SQL transformation.
- **Screenshots:** four BI-45 dashboard captures are present in `03_PowerBI_Dashboard/Screenshots/`; values are supported by the BI-45 reconciliation record, not treated as independently recalculated from pixels.

## 3. Citation audit

**Table 3. Scholarly reference checks**

| Reference | In-text placement | Reference check |
|---|---|---|
| Kuzilek, Hlosta, & Zdrahal (2017), OULAD descriptor | Dataset description and source coverage | DOI and title/author/year verified against *Scientific Data* publisher record. |
| Bañeres et al. (2023), early-warning intervention study | Business context / intervention framing | DOI and title/authors/year verified against Springer Nature journal record. |
| Ke et al. (2017), LightGBM | Model-method description | Title, authors, and NIPS 2017 proceedings verified against NeurIPS proceedings record. |

APA-style details and DOI/proceedings links are preserved in the report reference list. Local project-specific statistics cite their source artifacts in this ledger; they are not attributed to scholarly papers.

## 4. Review outcome

The RC1 report is suitable for team review with two clearly disclosed caveats: (1) the dashboard's 28.36% lateness value is a share of all assessment rows, not a validated eligible-submission rate; and (2) BI-28 and BI-46 model OOF values come from separate evaluation runs. The available BI-45 delivery record resolves the stale filter-validation statement, but a standalone signed QA signoff is absent from the reviewed files.

