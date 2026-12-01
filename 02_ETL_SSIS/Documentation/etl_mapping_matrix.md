# 📊 BI-08: Source-to-Staging ETL Mapping Matrix (OULAD CSVs ➔ SQL Server Staging)

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهام المرتبطة:** `[BI-02]` `[BI-08]` `[BI-13]` `[BI-19]`
- **الترميز المعتمد لجميع الملفات:** `UTF-8 (Code Page 65001)` | **الفاصل:** `,` (Comma) | **مُحدّد النصوص:** `"` (Double Quote) | **رمز القيم المفقودة الخام:** `?`

---

## 1. ملخص فحص الملفات السبعة (CSV Deep Audit)

| # | الملف المصدر (`data/raw/` أو `samples/`) | عدد الصفوف الفعلي | أعمدة تحتوي على `"?"` (عدد الصفوف) | جدول Staging المستهدف | حالة جدول Staging عند منذر (`01_create_staging_tables.sql`) |
|---|---|---|---|---|---|
| 1 | `courses.csv` | `22` | لا يوجد (`0`) | `stg.courses` | ⚠️ **مطلوب من منذر إنشاؤه** (أو اعتماد `stg.DimCourse`) |
| 2 | `assessments.csv` | `206` | `date` (`11`) | `stg.assessments` | ⚠️ **مطلوب من منذر إنشاؤه** (أو اعتماد `stg.DimAssessment`) |
| 3 | `vle.csv` | `6,364` | `week_from` (`5,243`), `week_to` (`5,243`) | `stg.vle` | ⚠️ **مطلوب من منذر إنشاؤه** (أو اعتماد `stg.DimVleResource`) |
| 4 | `studentInfo.csv` | `32,593` | `imd_band` (`1,111`) | `stg.studentInfo` | ⚠️ **مطلوب من منذر إنشاؤه** (أو اعتماد `stg.DimStudent`) |
| 5 | `studentRegistration.csv` | `32,593` | `date_registration` (`45`), `date_unregistration` (`22,521`) | `stg.studentRegistration` | ✅ **موجود في `01_create_staging_tables.sql`** |
| 6 | `studentAssessment.csv` | `173,912` | `score` (`173`) | `stg.studentAssessment` | ⚠️ **مطلوب من منذر إنشاؤه** |
| 7 | `studentVle.csv` *(العينة: `sample_studentVle_10k.csv`)* | `10,655,280` *(عينة: `10,000`)* | لا يوجد في العينة (`0`) | `stg.studentVle` | ✅ **موجود في `01_create_staging_tables.sql`** (بدون فهارس للضخ السريع) |

---

## 2. مصفوفة التحويل التفصيلية (Column-by-Column Mapping)

### 2.1 `courses.csv` ➔ `stg.courses` / `dbo.DimCourse`
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | مفتاح مشترك |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | مفتاح مشترك (مثال `2013J`) |
| `module_presentation_length` | 3 | `DT_I4` | — | `module_presentation_length INT NULL` | مدة الكورس بالأيام |
| *(مُشتق)* `presentation_year` | — | `DT_I4` | `(DT_I4)SUBSTRING(code_presentation,1,4)` | `presentation_year INT NULL` | لجدول `DimCourse` |
| *(مُشتق)* `presentation_session` | — | `DT_WSTR (10)` | `SUBSTRING(code_presentation,5,1)` | `presentation_session NVARCHAR(10) NULL` | `B` أو `J` |

### 2.2 `assessments.csv` ➔ `stg.assessments` / `dbo.DimAssessment`
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | — |
| `id_assessment` | 5 | `DT_I4` | — | `id_assessment INT NOT NULL` | مفتاح التقييم |
| `assessment_type` | 4 | `DT_WSTR (50)` | `TRIM(assessment_type)` | `assessment_type NVARCHAR(50) NOT NULL` | `TMA`, `CMA`, `Exam` |
| `date` | 3 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(date) == "?" ? NULL(DT_I4) : (DT_I4)TRIM(date)` | `date_due INT NULL` | **11 صفاً بقيمة `"?"` (عادة امتحانات نهائية)** |
| `weight` | 4 | `DT_NUMERIC(5,2)` | — | `weight DECIMAL(5,2) NOT NULL` | وزن التقييم من 100 |

### 2.3 `vle.csv` ➔ `stg.vle` / `dbo.DimVleResource`
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `id_site` | 7 | `DT_I4` | — | `id_site INT NOT NULL` | معرف المورد |
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | — |
| `activity_type` | 14 | `DT_WSTR (100)` | `TRIM(activity_type)` | `activity_type NVARCHAR(100) NOT NULL` | نوع النشاط |
| `week_from` | 2 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(week_from) == "?" ? NULL(DT_I4) : (DT_I4)TRIM(week_from)` | `week_from INT NULL` | **5,243 صفاً بقيمة `"?"`** |
| `week_to` | 2 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(week_to) == "?" ? NULL(DT_I4) : (DT_I4)TRIM(week_to)` | `week_to INT NULL` | **5,243 صفاً بقيمة `"?"`** |

### 2.4 `studentInfo.csv` ➔ `stg.studentInfo` / `dbo.DimStudent` + `dbo.FactEnrollment`
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | يذهب لـ `stg.studentInfo` و `FactEnrollment` |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | يذهب لـ `stg.studentInfo` و `FactEnrollment` |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NOT NULL` | ملاحظة: يتكرر في التسجيلات المتعددة (28,785 طالب فريد) |
| `gender` | 1 | `DT_WSTR (10)` | `TRIM(gender)` | `gender NVARCHAR(10) NULL` | `M` / `F` |
| `region` | 20 | `DT_WSTR (100)` | `TRIM(region)` | `region NVARCHAR(100) NULL` | المنطقة |
| `highest_education` | 27 | `DT_WSTR (100)` | `TRIM(highest_education)` | `highest_education NVARCHAR(100) NULL` | المؤهل |
| `imd_band` | 7 | `DT_WSTR (50)` | `TRIM(imd_band) == "?" ? NULL(DT_WSTR,50) : TRIM(imd_band)` | `imd_band NVARCHAR(50) NULL` | **1,111 صفاً بقيمة `"?"` (`NULL` حسب `BI-06`)** |
| `age_band` | 5 | `DT_WSTR (50)` | `TRIM(age_band)` | `age_band NVARCHAR(50) NULL` | ⚠️ **يتغير في 73 حالة عبر التسجيلات (`FactEnrollment`)** |
| `num_of_prev_attempts` | 1 | `DT_I4` | — | `num_of_prev_attempts INT NOT NULL` | ⚠️ **يتغير في 1,474 حالة عبر التسجيلات (`FactEnrollment`)** |
| `studied_credits` | 3 | `DT_I4` | — | `studied_credits INT NOT NULL` | ⚠️ **يتغير في 1,199 حالة عبر التسجيلات (`FactEnrollment`)** |
| `disability` | 1 | `DT_WSTR (10)` | `TRIM(disability)` | `disability NVARCHAR(10) NULL` | `Y` / `N` |
| `final_result` | 11 | `DT_WSTR (50)` | `TRIM(final_result)` | `final_result NVARCHAR(50) NOT NULL` | يذهب لـ `FactEnrollment` |

### 2.5 `studentRegistration.csv` ➔ `stg.studentRegistration` (موجود في `01_create_staging_tables.sql`)
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NOT NULL` | — |
| `date_registration` | 4 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(date_registration) == "?" ? NULL(DT_I4) : (DT_I4)TRIM(date_registration)` | `date_registration INT NULL` | **45 صفاً بقيمة `"?"`** |
| `date_unregistration` | 4 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(date_unregistration) == "?" ? NULL(DT_I4) : (DT_I4)TRIM(date_unregistration)` | `date_unregistration INT NULL` | **22,521 صفاً بقيمة `"?"` (`93` حالة `Withdrawn` بدون تاريخ انسحاب — استخدم `final_result` للتمييز)** |

### 2.6 `studentAssessment.csv` ➔ `stg.studentAssessment` / `dbo.FactStudentAssessment`
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `id_assessment` | 5 | `DT_I4` | — | `id_assessment INT NOT NULL` | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NOT NULL` | — |
| `date_submitted` | 3 | `DT_I4` | — | `date_submitted INT NOT NULL` | يوم التسليم النسبي |
| `is_banked` | 1 | `DT_BOOL` أو `DT_UI1` | `(DT_BOOL)(is_banked == "1")` | `is_banked BIT NOT NULL` | — |
| `score` | 3 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(score) == "?" \|\| TRIM(score) == "" ? NULL(DT_NUMERIC,5,2) : (DT_NUMERIC,5,2)TRIM(score)` | `score DECIMAL(5,2) NULL` | ✅ **مُعتمد من `BI-06`: 173 قيمة `"?"` تُحول لـ `NULL` وليس `0`** |

### 2.7 `studentVle.csv` ➔ `stg.studentVle` (موجود في `01_create_staging_tables.sql`)
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في SQL Server | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NOT NULL` | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NOT NULL` | — |
| `id_site` | 6 | `DT_I4` | — | `id_site INT NOT NULL` | — |
| `date` | 3 | `DT_I4` | **تعيين اسم العمود إلى `date_relative`** | `date_relative INT NOT NULL` | ⚠️ اختلاف اسم العمود بين CSV (`date`) وSQL (`date_relative`)؛ المدى من `-25` إلى `269` |
| `sum_click` | 4 *(الكامل: 1–6,977)* | `DT_I4` | — | `sum_click INT NOT NULL` | **⛔ ممنوع عمل Deduplication** لـ `787,170` صف مكرر حفاظاً على إجمالي النقرات (`39,605,099`) |

---

## 3. حالة التوافق مع باقي الفريق (بعد دمج `BI-06` في `develop`)

1. **✅ تم الحسم من إبراهيم (`BI-06` المدمج في `docs/data_dictionary.md` و`docs/data_profiling_report.md`):**
   - تحويل كافة قيم `"?"` إلى **`NULL`** بما فيها `studentAssessment.score` (*"Avoid treating missing scores as zero"*).
   - توثيق `assessments.weight` كـ `DECIMAL(5,2)` بسبب وجود `14` قيمة عشرية.
   - عدم حذف أي تكرارات في `studentVle.csv` (`10,655,280` صف، `39,605,099` نقرة).
2. **⏳ المعلّق مع منذر (Monzer — SQL & DW):**
   - إنشاء جداول `stg.courses`, `stg.assessments`, `stg.vle`, `stg.studentInfo`, `stg.studentAssessment` (أو اعتماد `stg.Dim*` في `02_create_dimension_staging_tables.sql`) قبل تشغيل **BI-13**.
   - تأكيد معالجة السمات الثلاث المتغيرة لكل تسجيل (`num_of_prev_attempts`, `studied_credits`, `age_band`) في `FactEnrollment` بدلاً من الاكتفاء بصف واحد في `DimStudent`.
   - تأكيد **Connection String** الفعلي لـ SQL Server (حالياً القيمة الافتراضية `Data Source=localhost`).
3. **⏳ المعلّق مع مصطفى (Team Leader):**
   - مراجعة واعتماد هذه المصفوفة وتحديثات حزم SSIS لإغلاق **BI-08**.
