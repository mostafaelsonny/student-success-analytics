# 🔄 02_ETL_SSIS (Febronia Adel)

## 📌 المسار الفني والمسؤولة
- **المهندسة المسؤولة:** فيبرونيا عادل (Febronia Adel)
- **الدور:** مهندسة خطوط أنابيب البيانات و SSIS (SSIS & ETL Pipeline Engineer)
- **لون التتبع في Trello:** 🟠 برتقالي (Orange)

---

## 🗂️ هيكل المجلد
- `Packages/`: ملفات حزم الـ SSIS (`.dtsx`)، المشروع (`.dtproj`)، والـ Solution (`.sln`).
- `Staging/`: سكربتات إنشاء جداول الـ Staging المؤقتة لتسريع الاستيراد ([مواصفات Staging المعتمدة](STAGING_SCHEMA.md)).
- `Config/`: قوالب إعدادات الاتصال ومعايير الـ Buffering.
- `ETL_Python_Fallback/`: أدوات التحقق المحلية لبيانات CSV وسكربت Python البديل لتحميل الأبعاد.
- `Documentation/`: دليل معمارية تدفق البيانات ومصفوفة التحويل (`etl_mapping_matrix.md`).

---

## 🚀 قواعد هندسية صارمة لمسار الـ ETL:
1. **استخدام Fast Load دائماً:** في وجهة OLE DB Destination عند تحميل `studentVle.csv` (`10,655,280` صف) مع تفعيل `Table lock`.
2. **Buffer Tuning:** ضبط `DefaultBufferMaxRows = 100,000` و `DefaultBufferSize = 52,428,800` (50MB).
3. **معالجة الـ `"?"` و الـ Nulls:** استخدام Derived Column لتحويل القيم المفقودة `"?"` إلى **`NULL`** قبل التحويل الرقمي (بما فيها `score` في `studentAssessment` وفق قاعدة `BI-06` المعتمدة: عدم استبدال الدرجات المفقودة بصفر).
4. **Idempotency:** التأكد من تفريغ جداول الـ Staging (`TRUNCATE TABLE`) قبل كل تشغيل لمنع تكرار البيانات.
