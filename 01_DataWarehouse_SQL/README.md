# 🏛️ 01_DataWarehouse_SQL (Monzer Hassan)

## 📌 المسار الفني والمسؤول
- **المهندس المسؤول:** منذر حسن (Monzer Hassan)
- **الدور:** مهندس مستودع البيانات وقواعد البيانات (SQL Server & DW Architect)
- **لون التتبع في Trello:** 🔵 أزرق (Blue)

---

## 🗂️ هيكل المجلد
- `DDL/`: سكربتات إنشاء قاعدة البيانات، جداول الأبعاد، وجداول الحقائق.
- `Indexes/`: سكربت الفهرس العمودي التجميعي (Clustered Columnstore) على جدول النشاط.
- `Views/`: استعلامات الـ SQL Views لتغذية Power BI ونماذج الـ ML.
- `Scripts/`: أدوات التحقق من التكامل المرجعي (Zero Orphan Records) والنسخ الاحتياطي.

---

## 🚀 تعليمات البدء
1. نفذ `DDL/01_create_database.sql` أولاً.
2. نفذ `DDL/02_create_dimensions.sql` لبناء جداول الأبعاد قبل أن تبدأ آية في الـ SSIS.
3. نفذ `DDL/03_create_facts.sql` لتهيئة جداول الحقائق.
4. **تحذير:** لا تشغل `Indexes/01_columnstore_indexes.sql` إلا بعد انتهاء آية من إدخال الـ 10.6M سجل بالكامل لتفادي بطء الإدخال!
