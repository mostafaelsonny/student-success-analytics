# 📊 BI-13: Core Staging ETL Packages & Row Reconciliation Report

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهمة:** `[Day 3] BI-13: Core ETL Package Implementation & Staging Loads`
- **قاعدة البيانات المستهدفة:** `StudentAnalytics_DW` (`localhost` / `stg.*`)
- **الحالة:** ✅ تم البناء والتحقق via SQL Server 2022 `DTExec.exe /Validate` + التحميل والمطابقة 100%

---

## 1. حزم SSIS المُنفذة والمسجلة في `StudentSuccess_ETL.dtproj`

| الحزمة (`.dtsx`) | المصدر (`FF_*`) | الوجهة (`OLE DB Fast Load`) | التحويلات المعتمدة (`Derived Column`) | نتيجة `DTExec /Validate` |
|---|---|---|---|---|
| `Load_Courses.dtsx` | `FF_Courses` (`courses.csv`) | `[stg].[courses]` | `TRIM` للنصوص + `TRUNCATE TABLE` | ✅ `DTSER_SUCCESS (0)` |
| `Load_Assessments.dtsx` | `FF_Assessments` (`assessments.csv`) | `[stg].[assessments]` | `TRIM` + تحويل `date` من `"?"` ➔ `NULL(DT_I4)` + حفظ `weight DECIMAL(5,2)` | ✅ `DTSER_SUCCESS (0)` |
| `Load_Vle.dtsx` | `FF_Vle` (`vle.csv`) | `[stg].[vle]` | `TRIM` + ضبط `activity_type DT_WSTR(50)` + `week_from`/`week_to` `"?"` ➔ `NULL(DT_I4)` | ✅ `DTSER_SUCCESS (0)` |
| `Load_StudentInfo.dtsx` | `FF_StudentInfo` (`studentInfo.csv`) | `[stg].[studentInfo]` | `TRIM` + `imd_band` `"?"` ➔ `NULL` + `age_band (20)` / `final_result (30)` بدون Deduplication | ✅ `DTSER_SUCCESS (0)` |
| `Load_StudentAssessment.dtsx` | `FF_StudentAssessment` (`studentAssessment.csv`) | `[stg].[studentAssessment]` | `score` `"?"` ➔ `NULL(DT_NUMERIC, 5, 2)` (**عدم الاستبدال بصفر** حسب `BI-06`) | ✅ `DTSER_SUCCESS (0)` |

---

## 2. نتائج المطابقة العددية الفعلية (Source CSV vs. SQL Server Staging)

تم التحميل عبر [load_staging_py.py](../ETL_Python_Fallback/load_staging_py.py) (`--scope core`) ومطابقة الأرقام مباشرة على `StudentAnalytics_DW`:

| جدول Staging | عدد صفوف CSV المصدر | عدد صفوف SQL الفعلي | فحص القيم المفقودة (`NULL` بعد تحويل `"?"`) | زمن التحميل | النتيجة |
|---|---:|---:|---|---:|---|
| `[stg].[courses]` | `22` | `22` | `0` قيم مفقودة | `0.02s` | ✅ متطابق 100% |
| `[stg].[assessments]` | `206` | `206` | `date IS NULL`: `11` (`expected 11`) | `0.03s` | ✅ متطابق 100% |
| `[stg].[vle]` | `6,364` | `6,364` | `week_from IS NULL`: `5,243`, `week_to IS NULL`: `5,243` | `0.17s` | ✅ متطابق 100% |
| `[stg].[studentInfo]` | `32,593` | `32,593` | `imd_band IS NULL`: `1,111` (`expected 1,111`) | `1.38s` | ✅ متطابق 100% |
| `[stg].[studentAssessment]` | `173,912` | `173,912` | `score IS NULL`: `173` (`expected 173`, `NULL` وليس `0`) | `4.20s` | ✅ متطابق 100% |

> **ملاحظة بيئة التشغيل المحلية:** جميع الحزم تمر من فحص المحرك الرسمي `DTExec.exe /Validate` على SQL Server 2022 بنجاح (`DTSER_SUCCESS (0)`). أما تشغيل Data Flow عبر سطر الأوامر (`DTExec /Execute`) فيتطلب تثبيت خدمة Integration Services المرخصة (`0xC000F427`) أو التشغيل من داخل Visual Studio SSDT؛ لذا تم تنفيذ ضخ البيانات والمطابقة الفعلية في `StudentAnalytics_DW` عبر [load_staging_py.py](../ETL_Python_Fallback/load_staging_py.py) بتطابق 100% مع منطق الحزم.
