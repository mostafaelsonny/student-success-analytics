# 📈 ML Model Comparison & Confusion Matrix Report (BI-22 — Day 4)

**Project:** Student Success Analytics (OULAD Early Warning System)  
**Author:** Aya (`ayataha20820`) — Machine Learning Engineer  
**Task:** `BI-22` (Day 4)  
**Audience:** Mostafa (Team Lead) & Ebrahim (Documentation)  

---

## 1. Evaluation Design & Overfitting Guardrails
- **Dataset:** `04_Machine_Learning/data/processed/day28_feature_matrix.csv` (`32,593` enrollments × `33` strictly Day 28 zero-leakage features).
- **Split Isolation:** `80%` Train (`26,074`) / `20%` Test (`6,519`), stratified on `target_at_risk`, `random_state = 42`. All imputers, scalers, and encoders are fitted **exclusively on `X_train`**.
- **Imbalance & Cost Framing:** Because missing an at-risk student (**False Negative**) means no timely advisor outreach, **Recall (Class 1)** and **F1-Score** at the Early Warning threshold (`0.40`) are prioritized alongside **ROC-AUC** and **PR-AUC**.

---

## 2. Multi-Model Comparison (`Test Set, n = 6,519`)

### A. Early Warning Intervention Threshold (`0.40`)

| Model | Recall (At-Risk) | Precision | F1-Score | Accuracy | ROC-AUC | PR-AUC | Train AUC | AUC Gap | Confusion Matrix (`TN / FP / FN / TP`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **GradientBoosting** | **0.8271** | 0.7374 | **0.7797** | 0.7532 | 0.8498 | 0.8831 | 0.8628 | **0.0130** | `2,063 / 1,014 / 595 / 2,847` |
| **XGBoost** | 0.8004 | **0.7577** | 0.7785 | **0.7595** | **0.8515** | **0.8851** | 0.8886 | 0.0371 | `2,196 / 881 / 687 / 2,755` |
| **LightGBM** | 0.7949 | 0.7556 | 0.7747 | 0.7559 | 0.8503 | 0.8841 | 0.8979 | 0.0476 | `2,192 / 885 / 706 / 2,736` |
| **RandomForest** | 0.8199 | 0.7309 | 0.7728 | 0.7455 | 0.8404 | 0.8741 | 0.8958 | 0.0554 | `2,038 / 1,039 / 620 / 2,822` |
| **LogisticRegression** | 0.7824 | 0.7439 | 0.7627 | 0.7429 | 0.8300 | 0.8647 | 0.8216 | -0.0084 | `2,150 / 927 / 749 / 2,693` |

### B. Standard Threshold (`0.50`)

| Model | Recall (At-Risk) | Precision | F1-Score | Accuracy | ROC-AUC | Confusion Matrix (`TN / FP / FN / TP`) |
|---|---:|---:|---:|---:|---:|---|
| **GradientBoosting** | **0.7365** | 0.8112 | **0.7720** | 0.7704 | 0.8498 | `2,487 / 590 / 907 / 2,535` |
| **LightGBM** | 0.7150 | **0.8309** | 0.7686 | **0.7727** | 0.8503 | `2,576 / 501 / 981 / 2,461` |
| **XGBoost** | 0.7162 | 0.8217 | 0.7653 | 0.7681 | **0.8515** | `2,542 / 535 / 977 / 2,465` |
| **RandomForest** | 0.6912 | 0.8172 | 0.7489 | 0.7553 | 0.8404 | `2,545 / 532 / 1,063 / 2,379` |
| **LogisticRegression** | 0.6647 | 0.8186 | 0.7337 | 0.7452 | 0.8300 | `2,570 / 507 / 1,154 / 2,288` |

---

## 3. Analysis & Recommendation
1. **Why Accuracy Alone Is Misleading:** At `0.50`, `LightGBM` has the highest Accuracy (`0.7727`), yet misses `981` at-risk students (`FN = 981`). Lowering the intervention threshold to `0.40` cuts missed students down to `595` (`GradientBoosting`, **82.71% Recall**) or `687` (`XGBoost`, **80.04% Recall**, **75.77% Precision**).
2. **Overfitting Check:** Every model generalizes cleanly to the unseen Test Set (`AUC Gap <= 0.0554`), with `GradientBoosting` (`0.0130`) and `XGBoost` (`0.0371`) showing particularly tight Train–Test alignment.
3. **Shortlist for Day 5 (`BI-28` GroupKFold Selection):** Carry forward **GradientBoosting**, **XGBoost**, and **LightGBM** into `GroupKFold(n_splits=5)` grouped by `id_student` to select the final production model.

---

## 4. Generated Artifacts
- Notebook: `04_Machine_Learning/notebooks/03_model_evaluation.ipynb`
- Evaluation script: `04_Machine_Learning/src/model_evaluation.py`
- Metrics JSON: `04_Machine_Learning/reports/model_comparison_metrics.json`
- Figures: `model_comparison_roc_pr.png`, `model_comparison_confusion_matrices.png`, `model_comparison_metrics_bar.png`
