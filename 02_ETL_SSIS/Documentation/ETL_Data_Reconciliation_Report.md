# 📊 BI-43: Strict ETL Stress Testing & Statistical Reconciliation Report

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهمة:** `[Day 8] BI-43: Strict ETL Stress Testing & Reconciliation`
- **أداة التدقيق الآلية:** [reconcile_source_to_dw.py](../ETL_Python_Fallback/reconcile_source_to_dw.py) (المتطلبات: [requirements.txt](../ETL_Python_Fallback/requirements.txt)) | **ملف اللقطة المرجعي:** [bi43_reconciliation_metrics.json](bi43_reconciliation_metrics.json) (يُحدَّث اختيارياً عبر `--out`)
- **الحالة النهائية:** ✅ **نسبة التطابق `100.00%`** عبر المصادر السبعة ➔ Staging ➔ Star Schema DW ➔ `dbo.ML_Predictions` (`Orphans = 0`, `Duplicates = 0`, `19` فحص مطابقة ثلاثي `CSV == STG == DW`)

---

## 1. المطابقة الشاملة لأعداد الصفوف والنقرات (`CSV ➔ Staging ➔ Star Schema`)

| المسار (`Raw CSV ➔ Staging ➔ Star Schema DW`) | عدد صفوف المصدر (CSV) | عدد صفوف `stg.*` | عدد صفوف `dbo.*` (DW) | نسبة التطابق |
|---|---:|---:|---:|---|
| `courses.csv` ➔ `stg.courses` ➔ `dbo.DimCourse` | `22` | `22` | `22` | ✅ `100.00%` |
| `assessments.csv` ➔ `stg.assessments` ➔ `dbo.DimAssessment` | `206` | `206` | `206` | ✅ `100.00%` |
| `vle.csv` ➔ `stg.vle` ➔ `dbo.DimVleResource` | `6,364` | `6,364` | `6,364` | ✅ `100.00%` |
| `studentInfo.csv` ➔ `stg.studentInfo` ➔ `dbo.FactEnrollment` | `32,593` | `32,593` | `32,593` | ✅ `100.00%` |
| الطلاب الفريدون (`id_student`) ➔ `dbo.DimStudent` | `28,785` | `28,785` *(distinct)* | `28,785` | ✅ `100.00%` |
| `studentRegistration.csv` ➔ `stg.studentRegistration` ➔ `FactEnrollment` | `32,593` | `32,593` | `32,593` | ✅ `100.00%` |
| `studentAssessment.csv` ➔ `stg.studentAssessment` ➔ `dbo.FactStudentAssessment` | `173,912` | `173,912` | `173,912` | ✅ `100.00%` |
| `studentVle.csv` ➔ `stg.studentVle` ➔ `dbo.FactStudentActivity` | `10,655,280` | `10,655,280` | `10,655,280` | ✅ `100.00%` |
| **إجمالي نقرات التفاعل (`SUM(sum_click)`)** *(بدون Deduplication)* | **`39,605,099`** | **`39,605,099`** | **`39,605,099`** | ✅ **`100.00%`** |
| جدول توقعات الـ ML (`dbo.ML_Predictions`) | — | — | `32,593` | ✅ متطابق 100% |
| بُعد الأيام الأكاديمية (`dbo.DimDate`, `-400..+650`) | — | — | `1,051` | ✅ مكتمل |

---

## 2. تدقيق القيم المفقودة (`"?"` ➔ `SQL NULL`) وعدم وجود Unhandled Nulls

| الجدول والعمود | علامات `"?"` في CSV | القيم كـ `NULL` في `stg.*` | القيم في Star Schema (`dbo.*`) | القرار والتحقق |
|---|---:|---:|---:|---|
| `assessments.date` / `DimAssessment.date_due` | `11` | `11` | `11` | ✅ حفظ `NULL` للأختبارات النهائية بدون تاريخ |
| `vle.week_from` & `vle.week_to` | `5,243` | `5,243` | `5,243` | ✅ حفظ `NULL` بدون رفض صفوف |
| `studentInfo.imd_band` | `1,111` | `1,111` | `1,111` *(في `DimStudent`)* | ✅ تحويل `"?"` إلى `NULL` |
| `studentRegistration.date_registration` | `45` | `45` | `45` | ✅ حفظ `NULL` والمدى السالب |
| `studentRegistration.date_unregistration` | `22,521` | `22,521` | `22,521` | ✅ `NULL` للمستمرين والانسحابات غير المؤرخة |
| `studentAssessment.score` | `173` | `173` | `173` (`is_missing_score = 1`) | ✅ `NULL` وليس `0` حسب قاعدة `BI-06` |

---

## 3. مطابقة نتائج الطلاب والانسحابات (`Withdrawn` vs `date_unregistration`)
- **توزيع `final_result` في `dbo.FactEnrollment` (`32,593` تسجيل):**
  - `Pass`: `12,361`
  - `Distinction`: `3,024` *(إجمالي الناجحين `15,385` بنسبة `47.20%`)*
  - `Fail`: `7,052` (`21.64%`)
  - `Withdrawn`: `10,156` (`31.16%`)
- **مطابقة الانسحاب مع `date_unregistration` (`CSV == Staging == FactEnrollment`):**
  - سجلات بها تاريخ انسحاب (`date_unregistration IS NOT NULL`): **`10,072`**
  - تطابق `date_unregistration IS NOT NULL AND is_withdrawn = 1`: **`10,063`**
  - حالات `Withdrawn` بدون تاريخ انسحاب مسجل (`BI-06 edge case`): **`93`** (`is_withdrawn` محسوب من `final_result`)
  - حالات مسجل لها تاريخ انسحاب لكن `final_result != 'Withdrawn'`: **`9`**

---

## 4. فحص الإجهاد، الأداء، وتكامل المفاتيح (`Stress Test & Integrity`)
- **سلامة المفاتيح والتكرار:** إجمالي الـ Orphan Records عبر كل مسارات `Fact ➔ Dim` = **`0`**؛ وتكرار الحبيبية (`StudentKey, CourseKey` و `StudentKey, AssessmentKey`) = **`0`**.
- **زمن التنفيذ وقياس الأداء (أحدث تشغيل بعد التعديلات):**
  - مسح ومطابقة الـ 7 ملفات CSV (بما فيها `studentVle.csv` بحجم `453.8 MB` / `10.65M` صف): **`17.59s`**.
  - التدقيق الإحصائي الكامل على SQL Server (Staging + DW + Integrity + `ML_Predictions`): **`5.33s`**.
  - تم تسجيل حدث إتمام `BI-43_Reconciliation` بنجاح داخل `dbo.ETL_Log` عبر `dbo.sp_LogETLEvent`.
  - التشغيل الافتراضي (`python 02_ETL_SSIS/ETL_Python_Fallback/reconcile_source_to_dw.py`) لا يكتب ملف JSON تلقائياً لتجنب تعديل الملفات المرفوعة في Git، ويمكن تمرير `--out <path>` عند الحاجة.
