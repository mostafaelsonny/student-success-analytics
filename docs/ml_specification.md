# 📐 ML Model & Feature Specification (BI-11)

**Project:** Student Success Analytics (OULAD Early Warning System)  
**Owner:** Aya (`ayataha20820`) — Machine Learning Engineer  
**Task:** `BI-11` (Day 2) — Binary Target Definition, Day 28 Cutoff & Zero Data Leakage Specification  
**Status:** Approved Architecture / Ready for Implementation  

---

## 1. Binary Target Formulation (`target_at_risk`)

Every enrollment row at grain `(id_student, code_module, code_presentation)` (`32,593` rows) is mapped from `studentInfo.final_result` as follows:

| Raw `final_result` | Count | Share (%) | `target_at_risk` | Operational Meaning |
|---|---:|---:|---:|---|
| `Pass` | 12,361 | 37.93% | `0` | Successful |
| `Distinction` | 3,024 | 9.28% | `0` | Successful |
| `Fail` | 7,052 | 21.64% | `1` | Unsuccessful / At-Risk |
| `Withdrawn` | 10,156 | 31.16% | `1` | Unsuccessful / At-Risk |

- **Preservation Rule:** The original `final_result` is preserved as `raw_final_result` for descriptive analytics and Power BI slicing, but **never** included in feature matrix `X`.
- **Class Balance:** `17,208` At-Risk (`52.80%`) vs `15,385` Successful (`47.20%`).

---

## 2. Prediction Cutoff Lock (`DAY_28_CUTOFF = 28`)

- **Observation Window:** `date <= 28` (pre-course `date < 0` through end of Week 4 `date = 28`).
- **Rationale:** At Day 28, `49.8%` (`5,016`) of all withdrawals have **not yet occurred**, giving academic advisors a real actionable intervention window while capturing 4 weeks of behavioral engagement and early assessments.

---

## 3. Zero Data Leakage Policy (Mandatory Guardrails)

The following rules are enforced both in `04_Machine_Learning/src/feature_engineering.py` and verified programmatically in `04_Machine_Learning/tests/test_feature_leakage.py`:

1. **VLE Temporal Gate (`studentVle`):**
   - Strictly filter `date <= 28`. Any click record with `date > 28` is pruned before aggregation.
2. **Assessment Temporal Gate (`assessments` & `studentAssessment`):**
   - Include only assessments where `assessments.date <= 28` **AND** `studentAssessment.date_submitted <= 28`.
   - Treat OULAD `?` score markers as `NaN` (per `docs/KPI_Definitions.md`), never silently coercing missing scores to `0` without tracking `early_score_missing_count`.
3. **Forbidden Future/Target Columns (Never in `X`):**
   - `date_unregistration`, `unregistration_date`, `unregistered`, `is_withdrawn`
   - `final_result`, `raw_final_result`, `target_at_risk`
4. **Student Identity Isolation (`GroupKFold`):**
   - Because `28,785` unique students span `32,593` enrollments, CV splits **must** group by `id_student` (`train_students ∩ test_students = ∅`).

---

## 4. Approved Feature Catalog (Day 28 Feature Matrix)

### A. Identifiers & Target (Metadata — Excluded from `X` during fit)
- `id_student`, `code_module`, `code_presentation`
- `raw_final_result`, `target_at_risk`

### B. Demographic & Registration Features (Pre-Course / Day 0)
| Feature | Type | Handling |
|---|---|---|
| `date_registration` | Numeric | Days relative to course start (`<= 0` typical); missing imputed inside pipeline |
| `num_of_prev_attempts` | Numeric | Integer count of prior module attempts |
| `studied_credits` | Numeric | Current total credit load |
| `highest_education_ord` | Ordinal | `0` (`No Formal quals`) to `4` (`Post Graduate Qualification`) |
| `age_band_ord` | Ordinal | `0` (`0-35`), `1` (`35-55`), `2` (`55<=`) |
| `disability_flag` | Binary | `1` (`Y`), `0` (`N`) |
| `gender`, `region`, `imd_band` | Categorical | Encoded inside CV fold (`OneHotEncoder` / `OrdinalEncoder`) |

### C. VLE Behavioral Features (`date <= 28`)
| Feature | Definition |
|---|---|
| `clicks_before_day0` | Sum of `sum_click` where `date < 0` |
| `total_clicks_day28` | Sum of `sum_click` where `date <= 28` |
| `active_days_day28` | Distinct active `date` values where `date <= 28` |
| `clicks_per_active_day` | `total_clicks_day28 / active_days_day28` (`0` if inactive) |
| `days_since_last_click` | `28 - max(date)` (`99` if zero clicks up to Day 28) |
| `clicks_week1_2` | Sum of `sum_click` for `0 <= date <= 14` |
| `clicks_week3_4` | Sum of `sum_click` for `14 < date <= 28` |
| `engagement_trend_ratio` | `(clicks_week3_4 + 1) / (clicks_week1_2 + 1)` |
| `clicks_forumng`, `clicks_oucontent`, `clicks_homepage`, `clicks_quiz`, `clicks_subpage`, `clicks_resource`, `clicks_url`, `clicks_other` | Clicks per `vle.activity_type` up to Day 28 |

### D. Early Assessment Features (`assessments.date <= 28` & `date_submitted <= 28`)
| Feature | Definition |
|---|---|
| `early_assessments_submitted` | Count of valid early submissions `<= Day 28` |
| `early_assessments_available` | Count of assessments due `<= Day 28` for that `(code_module, code_presentation)` |
| `early_submission_rate` | `early_assessments_submitted / early_assessments_available` (`0` if none due) |
| `avg_early_score` | Mean numeric score across early submissions (`NaN` if none; imputed inside pipeline) |
| `early_score_missing_count` | Count of `?` / `NaN` scores among early submissions |

---

## 5. Inter-Team Alignment
- **Monzer (SQL DW / BI-26):** `vw_ML_Features_Day28` mirrors this exact grain `(id_student, code_module, code_presentation)` and Day 28 filter (`date_relative <= 28`), excluding `date_unregistration` and `final_result`.
- **Ebrahim (Documentation):** Uses this specification for the ML methodology section of the final report.
