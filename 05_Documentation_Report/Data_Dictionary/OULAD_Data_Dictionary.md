# 📖 قاموس بيانات الجامعة المفتوحة (OULAD Data Dictionary)

المسؤول: إبراهيم (Data Profiling, Analyst & Documentation)

## 1. جدول تسجيل الطلاب (`studentRegistration.csv` - 32,593 صف)
- `code_module`: كود المادة (7 مواد: AAA, BBB, CCC, DDD, EEE, FFF, GGG).
- `code_presentation`: الفصل الدراسي (سنة + فصل: 2013J, 2013B, 2014J, 2014B).
- `id_student`: المعرف الفريد للطالب.
- `date_registration`: تاريخ التسجيل بالنسبة لبداية الفصل الدراسي (الأيام السالبة تعني تسجيلاً مبكراً قبل بدء الفصل).
- `date_unregistration`: تاريخ إلغاء التسجيل / الانسحاب. وجود قيمة يعني أن الطالب انسحب (`Withdrawn`).

## 2. جدول معلومات الطالب الديموغرافية (`studentInfo.csv` - 32,593 صف)
- `gender`: النوع الاجتماعي (M / F).
- `region`: المنطقة الجغرافية في المملكة المتحدة.
- `highest_education`: أعلى مؤهل دراسي عند بدء الدراسة.
- `imd_band`: مؤشر الحرمان الجغرافي والاقتصادي (Index of Multiple Deprivation).
- `age_band`: الفئة العمرية (0-35, 35-55, 55<=).
- `num_of_prev_attempts`: عدد المحاولات السابقة لهذه المادة.
- `studied_credits`: إجمالي الساعات المعتمدة المسجلة حالياً.
- `disability`: حالة الإعاقة (Y / N).
- `final_result`: النتيجة النهائية (Distinction: 9.2%, Pass: 38.0%, Fail: 21.6%, Withdrawn: 31.2%).
  - **معدل عدم النجاح العام = 52.8%!**

## 3. جدول تفاعلات المنصة الافتراضية (`studentVle.csv` - 10,655,280 صف)
- `id_student`: معرف الطالب.
- `code_module` & `code_presentation`: كود المادة والفصل.
- `id_site`: المعرف الفريد للمورد التعليمي داخل المنصة.
- `date`: اليوم النسبي للتفاعل بالنسبة لبداية المادة.
- `sum_click`: عدد النقرات في هذا اليوم على هذا المورد.
