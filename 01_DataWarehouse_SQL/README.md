# 🏛️ 01_DataWarehouse_SQL (Monzer Hassan)

## 📌 المسار الفني والمسؤول
- **المهندس المسؤول:** منذر حسن (Monzer Hassan)
- **الدور:** مهندس مستودع البيانات وقواعد البيانات (SQL Server & DW Architect)
- **لون التتبع في Trello:** 🔵 أزرق (Blue)

---

## 🗂️ هيكل المجلد
- `STAR_SCHEMA_DESIGN.md`: الوثيقة المعمارية الكاملة لتعريف الـ Grain، حلول جودة البيانات، وتصميم الـ Star Schema (`BI-09`).
- `DDL/`: سكربتات إنشاء قاعدة البيانات، جداول الأبعاد الخمسة (`DimStudent`, `DimCourse`, `DimAssessment`, `DimVleResource`, `DimDate`)، جداول الحقائق الثلاثة (`FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`)، وجدول `ML_Predictions` (`04_create_ml_predictions.sql`).
- `Indexes/`: سكربت الفهرس العمودي التجميعي (Clustered Columnstore) على جدول النشاط.
- `Views/`: استعلامات الـ SQL Views لتغذية Power BI (الصفحات 1–4) ونموذج الـ ML (`01_create_analytical_views.sql` — `BI-26`).
- `Scripts/`: أدوات التحقق من التكامل المرجعي واختبار استعلامات الـ JOIN (`test_referential_integrity.sql`, `test_joins.sql`) والنسخ الاحتياطي.
- مخطط ERD المرئي: [star_schema.png](../docs/database/star_schema.png) و [star_schema.pdf](../docs/database/star_schema.pdf).

---

## 🚀 تعليمات البدء والتنفيذ بالترتيب
1. **التنفيذ الشامل السريع (اختياري):** نفذ `DDL/00_Full_DW_Schema_DDL.sql` عبر `sqlcmd` لبناء القاعدة وجداول الـ Staging والـ Star Schema والـ Views دفعة واحدة.
2. أو نفذ يدوياً بالترتيب: `DDL/01_create_database.sql` ➔ `DDL/02_create_dimensions.sql` ➔ `DDL/03_create_facts.sql` ➔ `DDL/04_create_ml_predictions.sql` ➔ `Views/01_create_analytical_views.sql` و `Views/02_create_ml_prediction_views.sql`.
3. نفذ `Scripts/test_referential_integrity.sql` و `Scripts/test_joins.sql` للتأكد من سلامة الهيكل والقيود ونجاح الـ JOINs وخلو البيانات من الـ Orphan Records.
4. **النسخ الاحتياطي والاسترجاع:** استخدم `Scripts/07_Backup_And_Integrity_Check.sql` لأخذ النسخة المضغوطة، و`Scripts/09_Restore_From_Backup.sql` للاختبار المعزول، أو `Scripts/10_Quick_Restore_Submission.sql` للاسترجاع السريع فوق `StudentAnalytics_DW`.
5. **تحذير:** لا تشغل `Indexes/01_columnstore_indexes.sql` إلا بعد انتهاء تحميل الـ `10.65M` سجل بالكامل لتفادي بطء الإدخال!
