# 🛡️ BI-25: End-to-End SSIS Hardening, Missing-Value Rules & Idempotency Report

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهمة:** `[Day 5] BI-25: End-to-End SSIS Package Hardening, Missing Value Rules & Idempotency`
- **قاعدة البيانات المستهدفة:** `StudentAnalytics_DW` (`localhost`)
- **الحالة:** ✅ تم اعتماد قواعد القيم المفقودة + اجتياز `DTExec.exe /Validate` لكل الـ 15 حزمة + إثبات الـ Idempotency بإعادة التشغيل المزدوج

---

## 1. المخرجات المنفذة في BI-25
1. **الحزمة الرئيسية الشاملة:** [Master_ETL_Orchestrator.dtsx](../Packages/StudentSuccess_ETL/Master_ETL_Orchestrator.dtsx) (مسجلة في `StudentSuccess_ETL.dtproj`) وتدير التنفيذ بالترتيب:
   - `SEQ_01_Truncate_Staging`: تفريغ كل جداول `stg.*` قبل التحميل.
   - `SEQ_02_Core_Staging_Loads`: تشغيل حزم `Load_Courses`, `Load_Assessments`, `Load_Vle`, `Load_StudentInfo`, `Load_StudentAssessment`.
   - `SEQ_03_Heavy_Staging_Loads`: تشغيل حزمتي `Load_StudentRegistration` و `Load_StudentVle`.
   - `SEQ_04_Load_Dimensions_SCD`: تشغيل `00_Master_Load_Dimensions.dtsx` (Type 1 SCD `MERGE` لـ `dbo.Dim*`).
2. **قالب التنظيف Idempotent:** [03_truncate_staging_template.sql](../Staging/03_truncate_staging_template.sql) يغطي كل جداول Staging الـ 7 وجداول `stg.Dim*` الـ 4.
3. **مرجع قواعد الـ Nulls:** [DerivedColumn_NullRules.md](../Config/DerivedColumn_NullRules.md) المنسق مع قرارات `BI-03` و `BI-06` (`score` `"?"` ➔ `SQL NULL` وليس `0`).
4. **أداة التحقق الآلي:** [null_rules_validator.py](../ETL_Python_Fallback/null_rules_validator.py) تفحص جميع ملفات CSV الـ 7 + العينة + وجود `TRUNCATE TABLE` و `DerivedColumn` وقواعد الأوركسترا في جميع ملفات `.dtsx`.

---

## 2. نتائج اختبارات التحقق وإعادة التشغيل المزدوج (Idempotency Proof)

| الفحص / الجدول | Run #1 | Run #2 (Re-Run) | فحص الـ NULLs / التكامل | الحالة |
|---|---:|---:|---|---|
| `[stg].[courses]` | `22` | `22` | `0` مفقود | ✅ ثبات 100% |
| `[stg].[assessments]` | `206` | `206` | `date IS NULL`: `11 / 11` | ✅ ثبات 100% |
| `[stg].[vle]` | `6,364` | `6,364` | `week_from`/`week_to IS NULL`: `5,243 / 5,243` | ✅ ثبات 100% |
| `[stg].[studentInfo]` | `32,593` | `32,593` | `imd_band IS NULL`: `1,111 / 1,111` | ✅ ثبات 100% |
| `[stg].[studentAssessment]` | `173,912` | `173,912` | `score IS NULL`: `173 / 173` *(بدون استبدال بصفر)* | ✅ ثبات 100% |
| `[stg].[studentRegistration]` | `32,593` | `32,593` | `date_registration IS NULL`: `45` \| `date_unregistration IS NULL`: `22,521` | ✅ ثبات 100% |
| `[stg].[studentVle]` | `10,655,280` | `10,655,280` | `SUM(sum_click)`: `39,605,099 / 39,605,099` | ✅ ثبات 100% |
| `dbo.DimCourse` (SCD MERGE) | `22` | `22` | Type 1 SCD بدون تكرار | ✅ ثبات 100% |
| `dbo.DimAssessment` (SCD MERGE) | `206` | `206` | Type 1 SCD بدون تكرار | ✅ ثبات 100% |
| `dbo.DimVleResource` (SCD MERGE) | `6,364` | `6,364` | Type 1 SCD بدون تكرار | ✅ ثبات 100% |
| `dbo.DimStudent` (SCD MERGE) | `28,785` | `28,785` | Deduplicated من `32,593` تسجيل | ✅ ثبات 100% |

- `DTExec.exe /Project ... /Package Master_ETL_Orchestrator.dtsx /Validate` ➔ **`DTSER_SUCCESS (0)`** (`0.453s`).
- `python 02_ETL_SSIS/ETL_Python_Fallback/audit_raw_csvs.py` ➔ **`RESULT: PASSED`**.
- `python 02_ETL_SSIS/ETL_Python_Fallback/null_rules_validator.py` ➔ **`ALL BI-25 NULL, CASTING & IDEMPOTENCY RULES PASSED`**.
