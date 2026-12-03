# 🛡️ ML Model Quality, Leakage & Fairness Audit Report (BI-46 — Day 8)

**Project:** Student Success Analytics (OULAD Early Warning System)  
**Author:** Aya (`ayataha20820`) — Machine Learning Engineer  
**Task:** `BI-46` (Day 8 — Testing & Quality Assurance)  
**Audience:** Mostafa (Cost Matrix Review), Ebrahim (Final Report), Rovan (Power BI Verification)  

---

## 1. Zero-Leakage & Student Identity Isolation Audit
| Check | Result | Evidence |
|---|---|---|
| Forbidden Columns in `X` | **PASSED (`0` leaked)** | `date_unregistration`, `final_result`, etc. absent from feature matrix |
| Temporal Window (`max(date) <= 28`) | **PASSED (`Day 28`)** | `min(days_since_last_click) = 0.0` → max implied interaction day = `28` |
| Student Identity Isolation (`GroupKFold`) | **PASSED (`0` overlap)** | `len(set(train_students) & set(test_students)) == 0` across all 5 folds |

---

## 2. Final Model Performance & Calibration (`OOF LightGBM @ 0.40`, `n = 32,593`)
| Metric | Value | Acceptance Target | Status |
|---|---:|---:|---|
| **ROC-AUC** | **0.8406** | `> 0.75` | PASSED |
| **PR-AUC** | **0.8765** | — | PASSED |
| **Recall (At-Risk Class 1)** | **0.7853** | `> 0.70` | PASSED |
| **Precision** | **0.7526** | — | PASSED |
| **F1-Score** | **0.7686** | — | PASSED |
| **Brier Score (Calibration)** | **0.1607** | `< 0.25` | PASSED |

---

## 3. Confusion Matrix & False Negative Error Analysis (`thr = 0.40`)
| | Predicted Safe (`0`) | Predicted At-Risk (`1`) |
|---|---:|---:|
| **Actual Safe (`0`)** | `TN = 10,943` | `FP = 4,442` |
| **Actual At-Risk (`1`)** | `FN = 3,695` | `TP = 13,513` |

- **Why False Negatives Occur (`FN = 3,695`):**
  - Missed at-risk enrollments (`2,004` Fail, `1,691` Withdrawn) had a **median of `308.0` clicks** during the first 28 days, compared to **`54.0` clicks** for correctly flagged True Positives (`TP = 13,513`).
  - These students were actively engaged in Month 1 and experienced late-course disengagement or exam difficulty after Day 28—an inherent boundary of a strict Day 28 Early Warning cutoff.

---

## 4. Subgroup Fairness Audit (`@ 0.40`)
| Attribute | Subgroup | Count | At-Risk Rate | ROC-AUC | Recall | Precision |
|---|---|---:|---:|---:|---:|---:|
| `gender` | `F` | 14,718 | 51.56% | 0.8299 | 0.7598 | 0.7413 |
| `gender` | `M` | 17,875 | 53.81% | 0.8485 | 0.8054 | 0.7612 |
| `age_band` | `0-35` | 22,944 | 54.97% | 0.8409 | 0.8038 | 0.7530 |
| `age_band` | `35-55` | 9,433 | 47.84% | 0.8341 | 0.7343 | 0.7525 |
| `age_band` | `55<=` | 216 | 38.43% | 0.8627 | 0.7349 | 0.6932 |
| `disability` | `N` | 29,429 | 51.82% | 0.8400 | 0.7774 | 0.7500 |
| `disability` | `Y` | 3,164 | 61.85% | 0.8362 | 0.8467 | 0.7714 |

All demographic subgroups exceed both `ROC-AUC > 0.75` and `Recall > 0.70`.

---

## 5. Audit Artifacts
- PDF Report: `04_Machine_Learning/reports/ML_Model_Audit_Report.pdf`
- Audit JSON: `04_Machine_Learning/reports/ml_model_audit_metrics.json`
- Figures: `audit_calibration_curve.png`, `audit_subgroup_fairness.png`, `final_model_oof_roc_pr.png`, `final_model_confusion_matrix.png`
