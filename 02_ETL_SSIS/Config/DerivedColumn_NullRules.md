# 🛡️ BI-25: SSIS Derived Column Missing-Value Rules & Idempotency Standard

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **الغرض:** توحيد قواعد التعامل مع القيم المفقودة المرموز لها بـ `"?"` في ملفات OULAD الـ 7 وضمان خاصية **Idempotency** في كافة حزم SSIS داخل `StudentSuccess_ETL.dtproj`.

---

## 1. جدول تعبيرات Derived Column المعتمدة (منسّق مع `BI-03`, `BI-06`, `BI-08`)

| الملف المصدر | العمود | نوع القراءة الأولية (Flat File) | تعبير SSIS Derived Column | النوع الناتج في SQL | الحالات المفقودة (`"?"`) | القرار المعتمد |
|---|---|---|---|---|---:|---|
| `courses.csv` | `code_module`, `code_presentation` | `DT_WSTR(20)` | `(DT_WSTR, 20)TRIM(...)` | `NVARCHAR(20) NULL` | `0` | تنظيف المسافات بدون تغيير المفاتيح |
| `assessments.csv` | `date` | `DT_WSTR(20)` | `TRIM(date) == "?" \|\| TRIM(date) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date)` | `INT NULL` | `11` | تحويل `"?"` إلى `SQL NULL` (Exam بدون تاريخ محدد) |
| `assessments.csv` | `weight` | `DT_NUMERIC(5,2)` | قراءة مباشرة (`14` قيمة عشرية) | `DECIMAL(5,2) NULL` | `0` | حفظ الكسور العشرية (`BI-06`) |
| `vle.csv` | `week_from`, `week_to` | `DT_WSTR(20)` | `TRIM(col) == "?" \|\| TRIM(col) == "" ? NULL(DT_I4) : (DT_I4)TRIM(col)` | `INT NULL` | `5,243` | تحويل `"?"` إلى `SQL NULL` |
| `vle.csv` | `activity_type` | `DT_WSTR(100)` | `(DT_WSTR, 50)TRIM(activity_type)` | `NVARCHAR(50) NULL` | `0` | مطابقة `stg.vle.activity_type` (`أقصى طول 14`) |
| `studentInfo.csv` | `imd_band` | `DT_WSTR(50)` | `TRIM(imd_band) == "?" \|\| TRIM(imd_band) == "" ? NULL(DT_WSTR, 50) : (DT_WSTR, 50)TRIM(imd_band)` | `NVARCHAR(50) NULL` | `1,111` | تحويل `"?"` إلى `SQL NULL` |
| `studentInfo.csv` | `age_band`, `final_result` | `DT_WSTR(50)` | `(DT_WSTR, 20)TRIM(age_band)` / `(DT_WSTR, 30)TRIM(final_result)` | `NVARCHAR(20/30)` | `0` | مطابقة أطوال `stg.studentInfo` بدون Truncation |
| `studentRegistration.csv` | `date_registration` | `DT_WSTR(20)` | `TRIM(date_registration) == "?" \|\| TRIM(date_registration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_registration)` | `INT NULL` | `45` | تحويل `"?"` إلى `SQL NULL` مع حفظ الأيام السالبة |
| `studentRegistration.csv` | `date_unregistration` | `DT_WSTR(20)` | `TRIM(date_unregistration) == "?" \|\| TRIM(date_unregistration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_unregistration)` | `INT NULL` | `22,521` | `NULL` = مستمر؛ مع `93` حالة `Withdrawn` بدون تاريخ انسحاب — يُحسم `is_withdrawn` من `final_result` |
| `studentAssessment.csv` | `score` | `DT_WSTR(20)` | `TRIM(score) == "?" \|\| TRIM(score) == "" ? NULL(DT_NUMERIC, 5, 2) : (DT_NUMERIC, 5, 2)TRIM(score)` | `DECIMAL(5,2) NULL` | `173` | **قرار `BI-06` & `BI-03` المعتمد:** تحويل `"?"` إلى `SQL NULL` **وليس `0`** لتفادي تشويه متوسط الدرجات |
| `studentVle.csv` | `code_module`, `code_presentation` | `DT_WSTR(20)` | `(DT_WSTR, 20)TRIM(...)` *(بدون أي Deduplication)* | `NVARCHAR(20) NULL` | `0` | حفظ جميع الـ `10,655,280` سجل (`39,605,099` نقرة) |

> **ملاحظة حسم تعارض `score`:** نص بطاقة `BI-25` المبدئي ذكر إمكانية استبدال الدرجة الفارغة بـ `0` أو علامة غياب موثقة؛ وبناءً على قرار جودة البيانات المعتمد في `BI-06` (`docs/data_profiling_report.md`) وهيكل `BI-03` (`STAGING_SCHEMA.md`) ومصفوفة `BI-08` (`etl_mapping_matrix.md`)، تم اعتماد **`SQL NULL`** (`173` سجل) كعلامة عدم تقييم واضحة ومنعاً لاعتبار الطالب الغائب حاصلاً على درجة `0`.

---

## 2. قواعد الـ Idempotency (عدم التكرار عند إعادة التشغيل)
1. **على مستوى كل حزمة تحميل (`Load_*.dtsx` و `0*_Load_Dim*.dtsx`):** تبدأ كل حزمة بمهمة `SQL_Truncate_Staging` (`Execute SQL Task`) تنفذ `TRUNCATE TABLE [stg].[<table_name>];` قبل الـ `Data Flow Task`.
2. **على مستوى جداول الأبعاد (`dbo.Dim*`):** تستخدم حزم `01`–`04_Load_Dim*.dtsx` تعليمة `MERGE` (`Type 1 SCD`) لمنع تكرار السجلات والحفاظ على نفس الـ Surrogate Keys.
3. **على مستوى الأوركسترا الشاملة (`Master_ETL_Orchestrator.dtsx`):**
   - تبدأ بـ `SEQ_01_Truncate_Staging` لتنظيف كل جداول `stg.*` وفق [03_truncate_staging_template.sql](../Staging/03_truncate_staging_template.sql).
   - يتبعها بالترتيب: `SEQ_02_Core_Staging_Loads` ➔ `SEQ_03_Heavy_Staging_Loads` ➔ `SEQ_04_Load_Dimensions_SCD`.
   - تم التحقق عملياً بإعادة التشغيل مرتين متتاليتين وثبات كافة الأعداد (`22`, `206`, `6,364`, `32,593`, `32,593`, `173,912`, `10,655,280`).
