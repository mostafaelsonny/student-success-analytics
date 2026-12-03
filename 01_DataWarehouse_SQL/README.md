# 🏛️ 01_DataWarehouse_SQL (Monzer Hassan)

## 📌 المسار الفني والمسؤول
- **المهندس المسؤول:** منذر حسن (Monzer Hassan)
- **الدور:** مهندس مستودع البيانات وقواعد البيانات (SQL Server & DW Architect)
- **لون التتبع في Trello:** 🔵 أزرق (Blue)

---

## 🗂️ هيكل المجلد
- `STAR_SCHEMA_DESIGN.md`: الوثيقة المعمارية الكاملة لتعريف الـ Grain، حلول جودة البيانات، وتصميم الـ Star Schema (`BI-09`).
- `DDL/`: سكربتات إنشاء قاعدة البيانات، جداول الأبعاد الخمسة (`DimStudent`, `DimCourse`, `DimAssessment`, `DimVleResource`, `DimDate`)، وجداول الحقائق الثلاثة (`FactEnrollment`, `FactStudentAssessment`, `FactStudentActivity`) مع القيود (`PK`, `UQ`, `FK`, `CK`).
- `Indexes/`: سكربت الفهرس العمودي التجميعي (Clustered Columnstore) على جدول النشاط.
- `Views/`: استعلامات الـ SQL Views لتغذية Power BI ونماذج الـ ML (`BI-26`).
- `Scripts/`: أدوات التحقق من التكامل المرجعي واختبار استعلامات الـ JOIN (`test_referential_integrity.sql`, `test_joins.sql`) والنسخ الاحتياطي.
- مخطط ERD المرئي: [star_schema.png](../docs/database/star_schema.png) و [star_schema.pdf](../docs/database/star_schema.pdf).

---

## 🚀 تعليمات البدء والتنفيذ بالترتيب
1. نفذ `DDL/01_create_database.sql` أولاً.
2. نفذ `DDL/02_create_dimensions.sql` لبناء جداول الأبعاد الخمسة وتعبئة `DimDate` (`-400..+650`).
3. نفذ `DDL/03_create_facts.sql` لتهيئة/ترقية جداول الحقائق بالقيود والمفاتيح (`PK`, `UQ`, `FK`, `CK`).
4. نفذ `Scripts/test_referential_integrity.sql` و `Scripts/test_joins.sql` للتأكد من سلامة الهيكل والقيود ونجاح الـ JOINs وخلو البيانات من الـ Orphan Records.
5. **تحذير:** لا تشغل `Indexes/01_columnstore_indexes.sql` إلا بعد انتهاء تحميل الـ `10.65M` سجل بالكامل لتفادي بطء الإدخال!
