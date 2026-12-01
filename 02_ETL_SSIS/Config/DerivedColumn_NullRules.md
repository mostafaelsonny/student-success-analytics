# 🛡️ BI-25: SSIS Derived Column Null-Handling Rules

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **الغرض:** توحيد تعبيرات **Derived Column** في حزم SSIS لتحويل القيم المفقودة المرموز لها بـ `"?"` في ملفات OULAD قبل الإدخال في SQL Server، دون كسر أنواع البيانات الرقمية.

---

## 1. جدول تعبيرات Derived Column المعتمدة

| الملف المصدر | العمود | نوع القراءة الأولية (Flat File) | تعبير SSIS Derived Column | النوع الناتج في SQL | حالة الاعتماد |
|---|---|---|---|---|---|
| `assessments.csv` | `date` | `DT_WSTR(20)` | `TRIM(date) == "?" \|\| TRIM(date) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date)` | `INT NULL` | ✅ جاهز |
| `vle.csv` | `week_from` | `DT_WSTR(20)` | `TRIM(week_from) == "?" \|\| TRIM(week_from) == "" ? NULL(DT_I4) : (DT_I4)TRIM(week_from)` | `INT NULL` | ✅ جاهز |
| `vle.csv` | `week_to` | `DT_WSTR(20)` | `TRIM(week_to) == "?" \|\| TRIM(week_to) == "" ? NULL(DT_I4) : (DT_I4)TRIM(week_to)` | `INT NULL` | ✅ جاهز |
| `studentInfo.csv` | `imd_band` | `DT_WSTR(50)` | `TRIM(imd_band) == "?" \|\| TRIM(imd_band) == "" ? NULL(DT_WSTR,50) : TRIM(imd_band)` | `NVARCHAR(50) NULL` | ✅ معتمد من `BI-06` (`"?"` ➔ `NULL`) |
| `studentRegistration.csv` | `date_registration` | `DT_WSTR(20)` | `TRIM(date_registration) == "?" \|\| TRIM(date_registration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_registration)` | `INT NULL` | ✅ جاهز |
| `studentRegistration.csv` | `date_unregistration` | `DT_WSTR(20)` | `TRIM(date_unregistration) == "?" \|\| TRIM(date_unregistration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_unregistration)` | `INT NULL` | ✅ جاهز (`NULL` = مستمر؛ مع وجود `93` حالة `Withdrawn` بدون تاريخ انسحاب — استخدم `final_result`) |
| `studentRegistration.csv` | *(مُشتق)* `is_withdrawn` | — | `(TRIM(date_unregistration) != "?" && TRIM(date_unregistration) != "")` *(يُحسم نهائياً من `final_result == "Withdrawn"`)* | `BIT NOT NULL` | ✅ معتمد من `BI-06` |
| `studentAssessment.csv` | `score` | `DT_WSTR(20)` | `TRIM(score) == "?" \|\| TRIM(score) == "" ? NULL(DT_NUMERIC,5,2) : (DT_NUMERIC,5,2)TRIM(score)` | `DECIMAL(5,2) NULL` | ✅ **معتمد من `BI-06` (`docs/data_profiling_report.md`):** عدم تحويل الدرجة المفقودة إلى `0` |

---

## 2. قاعدة الـ Idempotency (منع تكرار الصفوف عند إعادة التشغيل)
1. تبدأ كل حزمة Staging بـ **Execute SQL Task** ينفذ `TRUNCATE TABLE stg.<table_name>;` (موجود في `03_truncate_staging_template.sql`).
2. تندرج كافة الحزم تحت الحزمة الرئيسية `Master_ETL_Orchestrator.dtsx` بتسلسل يمنع تداخل الجداول أو تضاعف عدد الصفوف (`32,593` في `studentRegistration` و`10,655,280` في `studentVle`).
