# 🔄 02_ETL_SSIS (Febronia Adel)

## 📌 المسار الفني والمسؤولة
- **المهندسة المسؤولة:** فيبرونيا عادل (Febronia Adel)
- **الدور:** مهندسة خطوط أنابيب البيانات و SSIS (SSIS & ETL Pipeline Engineer)
- **لون التتبع في Trello:** 🟠 برتقالي (Orange)

---

## 🗂️ هيكل المجلد
- `Packages/`: ملفات حزم الـ SSIS (`.dtsx`)، المشروع (`.dtproj`)، والـ Solution (`.sln`) بما في ذلك `Master_ETL_Orchestrator.dtsx`.
- `Staging/`: سكربتات جداول الـ Staging (`01_create_staging_tables.sql`) وقوالب التفريغ الآمن (`03_truncate_staging_template.sql`).
- `Config/`: قوالب إعدادات الاتصال، قواعد معالجة الـ Nulls (`DerivedColumn_NullRules.md`)، وجدول المراقبة `01_create_etl_log_table.sql`.
- `ETL_Python_Fallback/`: أدوات التحقق المحلية لبيانات CSV وقواعد الـ Nulls وسكربتات الفحص المستقلة.
- `Documentation/`: مصفوفة التحويل (`etl_mapping_matrix.md`) ودليل النشر (`README_ETL_Deployment.md`).

---

## 🚀 قواعد هندسية صارمة لمسار الـ ETL:
1. **استخدام Fast Load دائماً:** في وجهة OLE DB Destination عند تحميل `studentVle.csv` (`10,655,280` صف) مع تفعيل `Table lock`.
2. **Buffer Tuning:** ضبط `DefaultBufferMaxRows = 100,000` و `DefaultBufferSize = 52,428,800` (50MB).
3. **معالجة الـ `"?"` و الـ Nulls:** استخدام Derived Column لتحويل `"?"` إلى `NULL` أو القيم المعتمدة لتفادي فشل التحويل الرقمي.
4. **Idempotency:** تنفيذ `TRUNCATE TABLE stg.<table_name>` قبل كل تحميل لضمان عدم تكرار البيانات عند إعادة التشغيل.
