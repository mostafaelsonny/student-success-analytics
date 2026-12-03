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
1. نفذ `DDL/01_create_database.sql` أولاً.
2. نفذ `DDL/02_create_dimensions.sql` لبناء جداول الأبعاد الخمسة وتعبئة `DimDate` (`-400..+650`).
3. نفذ `DDL/03_create_facts.sql` لتهيئة/ترقية جداول الحقائق بالقيود والمفاتيح (`PK`, `UQ`, `FK`, `CK`).
4. نفذ `DDL/04_create_ml_predictions.sql` و `Views/01_create_analytical_views.sql` لإنشاء جدول التوقعات والـ 5 Analytical Views (`BI-26`).
5. نفذ `Scripts/test_referential_integrity.sql` و `Scripts/test_joins.sql` للتأكد من سلامة الهيكل والقيود ونجاح الـ JOINs وخلو البيانات من الـ Orphan Records.
6. **تحذير:** لا تشغل `Indexes/01_columnstore_indexes.sql` إلا بعد انتهاء تحميل الـ `10.65M` سجل بالكامل لتفادي بطء الإدخال!
