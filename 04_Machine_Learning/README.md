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
  - [`04_final_model_selection.ipynb`](notebooks/04_final_model_selection.ipynb): تقسيم `GroupKFold` على مستوى الطالب، اختيار النموذج النهائي (`LightGBM`)، وتوليد توقعات اليوم 28 (`BI-28`).
  - [`Student_Early_Warning_ML.ipynb`](notebooks/Student_Early_Warning_ML.ipynb): الدفتر المجمّع النهائي للتسليم الأكاديمي والهندسي (`BI-52`).
- `reports/`:
  - [`baseline_model_report.md`](reports/baseline_model_report.md): تقرير أداء نموذج خط الأساس المبدئي (`ROC-AUC = 0.8301`, `Recall@0.40 = 0.8141`).
  - `baseline_model_metrics.json`: ملف JSON للمقاييس الرقمية.
  - `model_comparison_metrics.json`: نتائج مقارنة النماذج الخمسة ومصفوفات الارتباك.
  - `final_model_metrics.json`: نتائج `GroupKFold(n_splits=5)` للنموذج النهائي.
  - [`ML_Model_Audit_Report.md`](reports/ML_Model_Audit_Report.md) / `ML_Model_Audit_Report.pdf`: تقرير التدقيق الفني ومنع التسرب وتحليل الأخطاء والعدالة (`BI-46`).
  - `ml_model_audit_metrics.json`: مخرجات التدقيق الكاملة.
  - `figures/`: الرسوم البيانية الاستكشافية والتقييمية (`target_distribution.png`, `withdrawal_timing_day28.png`, `demographics_by_target.png`, `early_assessments_day28.png`, `baseline_*.png`, `model_comparison_*.png`, `final_model_*.png`, `shap_feature_importance.png`, `audit_*.png`).
- `src/`: كود الإنتاج النظيف:
  - `feature_engineering.py`: استخراج الميزات المبكرة مع فرض عازل اليوم 28 ومنع تسرب البيانات (`BI-11`).
  - `prepare_day28_dataset.py`: سكربت تجهيز وتوليد مصفوفة خصائص اليوم 28 (`32,593` تسجيل × `33` ميزة).
  - `baseline_model.py`: خط أنابيب تدريب وتقييم نماذج خط الأساس وتصدير النماذج والرسوم (`BI-16`).
  - `model_evaluation.py`: خط أنابيب مقارنة النماذج المتعددة وفحص الـ Overfitting (`BI-22`).
  - `train.py`: التدريب باستخدام `GroupKFold` على `id_student` واختيار النموذج النهائي وتوليد التوقعات (`BI-28`).
  - `inference.py`: استخراج التنبؤات وفئات الخطورة وأهم 3 أسباب عبر `SHAP` (`BI-31`).
  - `inference_test.py`: اختبار استدلال عينة جديدة ومطابقة مفاتيح التوقعات (`BI-40`).
  - `export_predictions_to_sql.py`: تصدير جدول `ML_Predictions` إلى SQL Server عبر `sqlalchemy` (`method='multi', chunksize=5000`) مع التدقيق العددي (`BI-31`).
  - `audit_model.py`: التدقيق البرمجي لمانع التسرب، المعايرة، العدالة، وتوليد تقرير PDF (`BI-46`).
- `tests/`: اختبارات التحقق البرمجي:
  - `test_feature_leakage.py`: اختبارات `pytest` لعازل اليوم 28 ومنع تسرب البيانات.
  - `test_baseline_model.py`: اختبارات ثبات النتائج (`random_state=42`) وعزل التدريب.
  - `test_model_evaluation.py`: اختبارات مقارنة النماذج ومصفوفات الارتباك.
  - `test_final_model_selection.py`: اختبارات عزل هوية الطالب في `GroupKFold` وصلاحية `predictions_day28.csv`.
  - `test_sql_export.py`: اختبارات `SHAP` والتحقق من قيود التصدير والتدقيق العددي في SQL.
  - `test_reproducibility.py`: اختبارات تثبيت البذور العشوائية و`requirements.txt` ومطابقة المفاتيح (`BI-40`).
  - `test_model_audit.py`: اختبارات التدقيق الفني وعتبات القبول وتوليد تقرير PDF (`BI-46`).
- `data/`:
  - `interim/baseline_features.csv`: مصفوفة خصائص خط الأساس على مستوى التسجيل.
  - `processed/day28_feature_matrix.csv`: مصفوفة الخصائص المعالجة الجاهزة للنمذجة.
  - `processed/predictions_day28.csv`: توقعات اليوم 28 (`32,593` تسجيل) جاهزة للتصدير إلى SQL Server.
  - `processed/ml_predictions_sql_ready.csv`: التوقعات الكاملة مع أسباب `SHAP` جاهزة لجدول `ML_Predictions`.
- `models/`: أوزان النماذج المحفوظة (`.joblib`):
  - `baseline_dummy_classifier.joblib`
  - `baseline_logistic_regression.joblib`
  - `final_risk_model.joblib`
  - `early_warning_model.joblib`
  - `feature_scaler.joblib`
- `04_Machine_Learning.zip`: أرشيف التسليم النهائي المضغوط (`BI-52`).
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
