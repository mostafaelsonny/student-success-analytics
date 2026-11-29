# 🧠 04_Machine_Learning (Febronio)

## 📌 المسار الفني والمسؤول
- **المهندس المسؤول:** فيبرونيو (Febronio)
- **الدور:** مهندس التعلم الآلي والتحليلات التنبؤية (Machine Learning & Predictive Engineer)
- **لون التتبع في Trello:** 🟣 بنفسجي (Purple)

---

## 🗂️ هيكل المجلد
- `notebooks/`: دفاتر الأكواد الاستكشافية والتدريبية:
  - [`01_data_exploration.ipynb`](notebooks/01_data_exploration.ipynb): الاستكشاف الشامل وتوزيع الـ Target وحساب نسب الـ 52.8% وتأكيد عازل Day 28.
  - [`02_baseline_model.ipynb`](notebooks/02_baseline_model.ipynb): تدريب وتقييم نموذج خط الأساس (Dummy Classifier & Logistic Regression) وحساب مقاييس الـ AUC و Recall الأولية [BI-17].
- `reports/`:
  - [`baseline_model_report.md`](reports/baseline_model_report.md): التقرير الشامل لتقييم نموذج خط الأساس وتوثيق مقاييس المقارنة وتحليل الأخطاء.
  - `baseline_model_metrics.json`: ملف JSON الحاوي لكافة المقاييس الرقمية بدقة.
  - `figures/`: الرسوم البيانية الإحصائية المعتمدة للمشروع:
    - [`target_distribution.png`](reports/figures/target_distribution.png): توزيع فئات الـ Target الأربع والتصنيف الثنائي.
    - [`withdrawal_timing_day28.png`](reports/figures/withdrawal_timing_day28.png): توزيع توقيت الانسحابات وبرهان نافذة Day 28.
    - [`demographics_by_target.png`](reports/figures/demographics_by_target.png): تباين النتائج حسب التعليم والعمر والإعاقة.
    - [`early_assessments_day28.png`](reports/figures/early_assessments_day28.png): التقييمات المبكرة المستحقة خلال أول 28 يوماً.
    - [`baseline_roc_curve.png`](reports/figures/baseline_roc_curve.png): منحنى ROC لمقارنة الانحدار اللوجستي بالنموذج الساذج (AUC = 0.80).
    - [`baseline_pr_curve.png`](reports/figures/baseline_pr_curve.png): منحنى الدقة والاستدعاء (PR-AUC = 0.84).
    - [`baseline_confusion_matrix.png`](reports/figures/baseline_confusion_matrix.png): مصفوفتي الارتباك للقطع القياسي (0.50) وتدخل الإنذار المبكر (0.40).
    - [`baseline_feature_coefficients.png`](reports/figures/baseline_feature_coefficients.png): معاملات الانحدار اللوجستي ونسب الأرجحية (Odds Ratios).
- `src/`: كود الإنتاج النظيف:
  - `feature_engineering.py`: خط أنابيب استخراج الميزات المبكرة مع فرض عازل اليوم 28 ومنع تسرب البيانات تماماً.
  - `prepare_day28_dataset.py`: سكربت تنفيذي لتنظيف البيانات، تطبيق العازل الزمني، وتوليد مصفوفة الخصائص المعتمدة.
  - `baseline_model.py`: خط أنابيب تدريب وتقييم نموذج خط الأساس (Dummy vs Logistic Regression) وتصدير المقاييس والرسوم.
  - `train.py`: التدريب باستخدام GroupKFold لمنع تسرب الهوية عبر الفصول.
  - `inference.py`: استخراج التنبؤات وفئات الخطورة.
- `tests/`: حزمة الاختبارات الآلية وفحص تسرب البيانات:
  - `test_baseline_model.py`: اختبارات معيارية لنموذج خط الأساس، عزل التدريب، ثبات random_state، ومناعة تسرب الهوية.
  - `test_feature_leakage.py`: فحص برمجي صارم لعوازل اليوم 28، منع تسرب الـ Target، وعزل هوية الطلاب في الـ CV.
- `data/`:
  - `interim/`: مصفوفة الخصائص الأولية على مستوى التسجيل (`baseline_features.csv`).
  - `processed/`: مصفوفة الخصائص المعالجة الجاهزة للنمذجة (`day28_feature_matrix.csv`).
- `models/`: أوزان النماذج المحفوظة بصيغة الإنتاج:
  - `baseline_logistic_regression.joblib`: نموذج الانحدار اللوجستي المعتمد.
  - `baseline_dummy_classifier.joblib`: نموذج خط الأساس الساذج للمقارنة.
- `requirements.txt`: متطلبات بيئة بايثون الدقيقة.

---

## 📑 الوثائق الاستراتيجية المرتبطة:
- 📖 [وثيقة مواصفات النموذج والخصائص (docs/ml_specification.md)](../docs/ml_specification.md)
- 📖 [وثيقة صياغة مشكلة تعلم الآلة (docs/ml_problem_formulation.md)](../docs/ml_problem_formulation.md)
- 📊 [تقرير توزيع الـ Target وقواعد التدخل](../05_Documentation_Report/Business_Rules/Academic_Intervention_Logic.md)

---

## 🛑 القواعد الذهبية لمهندس الـ ML:
1. **انعدام تسرب البيانات الزمني (Zero Data Leakage):** يُحظر استخدام أي نشاط أو تقييم بعد اليوم 28.
2. **تقسيم GroupKFold على مستوى الطالب:** الطالب الذي يظهر في الـ Train ممنوع يظهر في الـ Test لمنع تسرب الهوية!
3. **التركيز على Recall الطلاب المتعثرين:** الهدف المؤسسي هو ألا يفلت أي طالب متعثر دون رصده (Minimizing False Negatives).
4. **تفسير القرارات عبر SHAP:** تصدير مصفوفة التأثير لكل طالب لتغذية لوحة المرشد الأكاديمي.
