# 🧠 04_Machine_Learning (Febronio)

## 📌 المسار الفني والمسؤول
- **المهندس المسؤول:** فيبرونيو (Febronio)
- **الدور:** مهندس التعلم الآلي والتحليلات التنبؤية (Machine Learning & Predictive Engineer)
- **لون التتبع في Trello:** 🟣 بنفسجي (Purple)

---

## 🗂️ هيكل المجلد
- `notebooks/`: دفاتر الأكواد الاستكشافية والتدريبية:
  - [`01_data_exploration.ipynb`](notebooks/01_data_exploration.ipynb): استكشاف بيانات OULAD، توزيع `final_result` (52.80% At-Risk)، وتحديد عازل اليوم 28 (`BI-05`).
  - [`02_baseline_model.ipynb`](notebooks/02_baseline_model.ipynb): تدريب وتقييم نماذج خط الأساس (`DummyClassifier` مقابل `LogisticRegression`) وحفظ المقاييس والرسوم (`BI-16`).
  - [`03_model_evaluation.ipynb`](notebooks/03_model_evaluation.ipynb): مقارنة النماذج المتقدمة (`RandomForest`, `GradientBoosting`, `XGBoost`, `LightGBM`) ومصفوفات الارتباك (`BI-22`).
- `reports/`:
  - [`baseline_model_report.md`](reports/baseline_model_report.md): تقرير أداء نموذج خط الأساس المبدئي (`ROC-AUC = 0.8301`, `Recall@0.40 = 0.8141`).
  - `baseline_model_metrics.json`: ملف JSON للمقاييس الرقمية.
  - `model_comparison_metrics.json`: نتائج مقارنة النماذج الخمسة ومصفوفات الارتباك.
  - `figures/`: الرسوم البيانية الاستكشافية والتقييمية (`target_distribution.png`, `withdrawal_timing_day28.png`, `demographics_by_target.png`, `early_assessments_day28.png`, `baseline_roc_curve.png`, `baseline_pr_curve.png`, `baseline_confusion_matrix.png`, `baseline_feature_coefficients.png`, `model_comparison_roc_pr.png`, `model_comparison_confusion_matrices.png`, `model_comparison_metrics_bar.png`).
- `src/`: كود الإنتاج النظيف:
  - `feature_engineering.py`: استخراج الميزات المبكرة مع فرض عازل اليوم 28 ومنع تسرب البيانات (`BI-11`).
  - `prepare_day28_dataset.py`: سكربت تجهيز وتوليد مصفوفة خصائص اليوم 28 (`32,593` تسجيل × `33` ميزة).
  - `baseline_model.py`: خط أنابيب تدريب وتقييم نماذج خط الأساس وتصدير النماذج والرسوم (`BI-16`).
  - `model_evaluation.py`: خط أنابيب مقارنة النماذج المتعددة وفحص الـ Overfitting (`BI-22`).
  - `train.py`: التدريب باستخدام GroupKFold لمنع تسرب الهوية عبر الفصول.
  - `inference.py`: استخراج التنبؤات وفئات الخطورة.
- `tests/`: اختبارات التحقق البرمجي:
  - `test_feature_leakage.py`: اختبارات `pytest` لعازل اليوم 28 ومنع تسرب البيانات.
  - `test_baseline_model.py`: اختبارات ثبات النتائج (`random_state=42`) وعزل التدريب.
  - `test_model_evaluation.py`: اختبارات مقارنة النماذج ومصفوفات الارتباك.
- `data/`:
  - `interim/baseline_features.csv`: مصفوفة خصائص خط الأساس على مستوى التسجيل.
  - `processed/day28_feature_matrix.csv`: مصفوفة الخصائص المعالجة الجاهزة للنمذجة.
- `models/`: أوزان النماذج المحفوظة (`.joblib`):
  - `baseline_dummy_classifier.joblib`
  - `baseline_logistic_regression.joblib`
- `requirements.txt`: متطلبات بيئة بايثون الدقيقة.

## 📑 الوثائق المرتبطة
- 📖 [وثيقة صياغة مشكلة تعلم الآلة (docs/ml_problem_formulation.md)](../docs/ml_problem_formulation.md)
- 📖 [وثيقة مواصفات النموذج والخصائص (docs/ml_specification.md)](../docs/ml_specification.md)

---

## 🛑 القواعد الذهبية لمهندس الـ ML:
1. **انعدام تسرب البيانات الزمني (Zero Data Leakage):** يُحظر استخدام أي نشاط أو تقييم بعد اليوم 28.
2. **تقسيم GroupKFold على مستوى الطالب:** الطالب الذي يظهر في الـ Train ممنوع يظهر في الـ Test لمنع تسرب الهوية!
3. **التركيز على Recall الطلاب المتعثرين:** الهدف المؤسسي هو ألا يفلت أي طالب متعثر دون رصده (Minimizing False Negatives).
4. **تفسير القرارات عبر SHAP:** تصدير مصفوفة التأثير لكل طالب لتغذية لوحة المرشد الأكاديمي.
