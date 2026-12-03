# 🚀 BI-19: Heavy Dataset ETL Ingestion & Performance Benchmark Report

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهمة:** `[Day 4] BI-19: Heavy Dataset ETL Ingestion (studentVle & studentRegistration)`
- **قاعدة البيانات المستهدفة:** `StudentAnalytics_DW` (`localhost` / `stg.*`)
- **الحالة:** ✅ تم التحقق via SQL Server 2022 `DTExec.exe /Validate` + استيعاب ومطابقة الـ 10.65 مليون سجل بنسبة 100%

---

## 1. حزم SSIS المُنفذة وإعدادات الأداء (Buffer & Fast Load Tuning)

| الحزمة (`.dtsx`) | المصدر (`FF_*`) | الوجهة (`OLE DB`) | إعدادات الأداء والحماية (`SSIS Pipeline`) | نتيجة `DTExec /Validate` |
|---|---|---|---|---|
| `Load_StudentRegistration.dtsx` | `FF_StudentRegistration` (`studentRegistration.csv`) | `[stg].[studentRegistration]` | `Fast Load (TABLOCK, CHECK_CONSTRAINTS)`, `MaxInsertCommitSize = 50,000`, تحويل `"?"` ➔ `NULL(DT_I4)` في `date_registration` و `date_unregistration` | ✅ `DTSER_SUCCESS (0)` |
| `Load_StudentVle.dtsx` | `FF_StudentVle` (`studentVle.csv` / العينة) | `[stg].[studentVle]` | `DefaultBufferMaxRows = 100,000`, `DefaultBufferSize = 52,428,800` (50MB), `Fast Load (TABLOCK)`, `MaxInsertCommitSize = 50,000`, **بدون Deduplication** | ✅ `DTSER_SUCCESS (0)` |

---

## 2. نتائج الاختبار والتحميل الفعلي والزمن (Benchmark & Reconciliation)

### أ) اختبار العينة أولاً (`--scope heavy --vle-sample`)
- `[stg].[studentRegistration]`: `32,593 / 32,593` (`0.89s`)
- `[stg].[studentVle]` (العينة): `10,000 / 10,000` (`0.27s`)

### ب) التشغيل الكامل لـ 10.65 مليون سجل (`--scope heavy` على `data/raw/studentVle.csv` بحجم 453.8 MB)

| جدول Staging | صفوف CSV المصدر | صفوف SQL الفعلي | فحص الـ NULLs / المجموع | زمن التنفيذ | النتيجة |
|---|---:|---:|---|---:|---|
| `[stg].[studentRegistration]` | `32,593` | `32,593` | `date_registration IS NULL`: `45 / 45`<br>`date_unregistration IS NULL`: `22,521 / 22,521` | `0.79s` | ✅ متطابق 100% |
| `[stg].[studentVle]` | `10,655,280` | `10,655,280` | `SUM(CAST(sum_click AS BIGINT))`: `39,605,099 / 39,605,099` | `285.84s` *(~37,277 صف/ث)* | ✅ متطابق 100% بدون أي أخطاء ذاكرة أو فقد نقرات |

---

## 3. ملاحظة الأمان وحجم الملفات (Git & CI)
- لم يتم رفع `data/raw/studentVle.csv` (`453,836,331` بايت) على Git التزاماً بحد الـ 50MB في الـ CI؛ ويظل معامل `$Project::SampleVleFilePath` افتراضياً على `data/samples/sample_studentVle_10k.csv` للتشغيل السريع عند الفريق مع إمكانية توجيهه إلى `studentVle.csv` محلياً عند التحميل الكامل.
