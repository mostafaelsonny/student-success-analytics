# ETL Python Fallback

## الغرض
سكريبت Python بديل لتحميل جداول الأبعاد الأربع (`DimCourse`, `DimAssessment`, `DimVleResource`, `DimStudent`) إلى قاعدة البيانات `StudentAnalytics_DW`.

يُستخدم هذا السكريبت في حال عدم توفر بيئة SSIS أو `dtexec`.

## المتطلبات
```bash
pip install pyodbc
```
- Python 3.8+
- ODBC Driver 17 for SQL Server
- SQL Server يعمل محلياً

## التشغيل
```bash
# الاتصال بـ localhost
python load_dimensions_py.py

# الاتصال بـ SQL Express
python load_dimensions_py.py --server .\SQLEXPRESS

# اتصال بـ instance مخصص
python load_dimensions_py.py --server MYPC\SQLSERVER2022
```

## ما الذي يفعله السكريبت؟
1. **Truncate** جداول `stg.Dim*` (Staging)
2. **قراءة CSV** مع تنظيف القيم (`"?"` → NULL، إزالة تكرار DimStudent)
3. **Bulk Insert** إلى جداول Staging عبر `fast_executemany`
4. **T-SQL MERGE** من Staging إلى جداول `dbo.Dim*` (Type 1 SCD)
5. **التحقق** من أعداد الصفوف في كل جدول

## الإخراج المتوقع
```
Connected ✓

============================
  Loading DimCourse
  Source : ...courses.csv
  Target : stg.DimCourse
============================
  ✓ Inserted 22 rows into stg.DimCourse
  ✓ MERGE completed → dbo.DimCourse

... (etc)

============================
  VERIFICATION
============================
  dbo.DimCourse        :       22 rows
  dbo.DimAssessment    :      206 rows
  dbo.DimVleResource   :   10,655 rows
  dbo.DimStudent       :   28,785 rows

✅ All dimensions loaded successfully!
```
