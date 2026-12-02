# 📊 BI-08: Source-to-Staging ETL Mapping Matrix (OULAD CSVs ➔ SQL Server Staging)

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهام المرتبطة:** `[BI-02]` `[BI-08]` `[BI-13]` `[BI-19]`
- **المرجع المعتمد للـ Staging:** [STAGING_SCHEMA.md](../STAGING_SCHEMA.md) و [01_create_staging_tables.sql](../Staging/01_create_staging_tables.sql) (مدمجة في `develop` عبر `BI-03`)
- **المرجع المعتمد لجودة البيانات:** [data_profiling_report.md](../../docs/data_profiling_report.md) و [data_dictionary.md](../../docs/data_dictionary.md) (مدمجة في `develop` عبر `BI-06`)
- **الترميز المعتمد لجميع الملفات:** `UTF-8 (Code Page 65001)` | **الفاصل:** `,` (Comma) | **مُحدّد النصوص:** `"` (Double Quote) | **رمز القيم المفقودة الخام:** `?` | **صف العناوين:** `HeaderRow = True`

---

## 1. ملخص فحص الملفات السبعة (CSV Deep Audit)

| # | الملف المصدر (`data/raw/` أو `samples/`) | عدد الصفوف الفعلي | أعمدة تحتوي على `"?"` (عدد الصفوف) | جدول Staging المستهدف | حالة جدول Staging في `01_create_staging_tables.sql` |
|---|---|---|---|---|---|
| 1 | `courses.csv` | `22` | لا يوجد (`0`) | `stg.courses` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 2 | `assessments.csv` | `206` | `date` (`11`) | `stg.assessments` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 3 | `vle.csv` | `6,364` | `week_from` (`5,243`), `week_to` (`5,243`) | `stg.vle` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 4 | `studentInfo.csv` | `32,593` | `imd_band` (`1,111`) | `stg.studentInfo` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 5 | `studentRegistration.csv` | `32,593` | `date_registration` (`45`), `date_unregistration` (`22,521`) | `stg.studentRegistration` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 6 | `studentAssessment.csv` | `173,912` | `score` (`173`) | `stg.studentAssessment` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** |
| 7 | `studentVle.csv` *(العينة: `sample_studentVle_10k.csv`)* | `10,655,280` *(عينة: `10,000`)* | لا يوجد (`0` في الملف الكامل والعينة) | `stg.studentVle` | ✅ **تم إنشاؤه ومُعتمد في `BI-03`** (بدون PK/FK للضخ السريع) |

> **قاعدة عامة في طبقة Staging (`STAGING_SCHEMA.md`):** جميع أعمدة جداول `stg.*` تسمح بـ **`NULL`** ولا تحتوي على Primary Keys أو Foreign Keys؛ ويتم تحويل أي فراغ أو علامة `"?"` إلى `SQL NULL` داخل SSIS قبل التحويل الرقمي والإدخال.

---

## 2. مصفوفة التحويل التفصيلية (Column-by-Column Mapping)

### 2.1 `courses.csv` ➔ `stg.courses` *(و`dbo.DimCourse`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.courses` | العمود والنوع في `dbo.DimCourse` | ملاحظات |
|---|---:|---|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | مفتاح مشترك |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | مثال `2013J` |
| `module_presentation_length` | 3 | `DT_I4` | — | `module_presentation_length INT NULL` | `INT NULL` | المدى الملاحظ `234–269` |
| *(مُشتق لـ DW)* `presentation_year` | — | `DT_I4` | `(DT_I4)SUBSTRING(code_presentation,1,4)` | *(غير مطلوب في Staging)* | `INT NULL` | يشتق في `01_Load_DimCourse` |
| *(مُشتق لـ DW)* `presentation_session` | — | `DT_WSTR (10)` | `SUBSTRING(code_presentation,5,1)` | *(غير مطلوب في Staging)* | `NVARCHAR(10) NULL` | `B` أو `J` |

### 2.2 `assessments.csv` ➔ `stg.assessments` *(و`dbo.DimAssessment`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.assessments` | العمود والنوع في `dbo.DimAssessment` | ملاحظات |
|---|---:|---|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | — |
| `id_assessment` | 5 | `DT_I4` | — | `id_assessment INT NULL` | `INT NOT NULL` | مفتاح التقييم |
| `assessment_type` | 4 | `DT_WSTR (50)` | `TRIM(assessment_type)` | `assessment_type NVARCHAR(50) NULL` | `NVARCHAR(50) NOT NULL` | `TMA`, `CMA`, `Exam` |
| `date` | 3 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM([date]) == "?" \|\| TRIM([date]) == "" ? NULL(DT_I4) : (DT_I4)TRIM([date])` | `date INT NULL` | `date_due INT NULL` | **11 صفاً بقيمة `"?"` ➔ `NULL`** |
| `weight` | 4 | `DT_NUMERIC(5,2)` | — | `weight DECIMAL(5,2) NULL` | `DECIMAL(5,2) NOT NULL` | **يحتوي 14 قيمة عشرية (`BI-06`)** |

### 2.3 `vle.csv` ➔ `stg.vle` *(و`dbo.DimVleResource`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.vle` | العمود والنوع في `dbo.DimVleResource` | ملاحظات |
|---|---:|---|---|---|---|---|
| `id_site` | 7 | `DT_I4` | — | `id_site INT NULL` | `INT NOT NULL` | معرف المورد |
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | `NVARCHAR(20) NOT NULL` | — |
| `activity_type` | 14 | `DT_WSTR (100)` *(في `FF_Vle`)* | `TRIM(activity_type)` *(مع قص آمن لـ `DT_WSTR(50)` عند تحميل `stg.vle`)* | `activity_type NVARCHAR(50) NULL` | `NVARCHAR(100) NOT NULL` | أقصى طول فعلي `14` (بدون فقد بيانات) |
| `week_from` | 2 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(week_from) == "?" \|\| TRIM(week_from) == "" ? NULL(DT_I4) : (DT_I4)TRIM(week_from)` | `week_from INT NULL` | `INT NULL` | **5,243 صفاً بقيمة `"?"` ➔ `NULL`** |
| `week_to` | 2 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(week_to) == "?" \|\| TRIM(week_to) == "" ? NULL(DT_I4) : (DT_I4)TRIM(week_to)` | `week_to INT NULL` | `INT NULL` | **5,243 صفاً بقيمة `"?"` ➔ `NULL`** |

### 2.4 `studentInfo.csv` ➔ `stg.studentInfo` *(و`dbo.DimStudent` + `dbo.FactEnrollment`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.studentInfo` | الوجهة في DW | ملاحظات |
|---|---:|---|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | `DimCourse` / `FactEnrollment` | جزء من مفتاح التسجيل |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | `DimCourse` / `FactEnrollment` | جزء من مفتاح التسجيل |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NULL` | `DimStudent` / `FactEnrollment` | `28,785` طالب فريد من `32,593` تسجيل |
| `gender` | 1 | `DT_WSTR (10)` | `TRIM(gender)` | `gender NVARCHAR(10) NULL` | `DimStudent` | `M` / `F` |
| `region` | 20 | `DT_WSTR (100)` | `TRIM(region)` | `region NVARCHAR(100) NULL` | `DimStudent` | المنطقة |
| `highest_education` | 27 | `DT_WSTR (100)` | `TRIM(highest_education)` | `highest_education NVARCHAR(100) NULL` | `DimStudent` | المؤهل |
| `imd_band` | 7 | `DT_WSTR (50)` | `TRIM(imd_band) == "?" \|\| TRIM(imd_band) == "" ? NULL(DT_WSTR,50) : TRIM(imd_band)` | `imd_band NVARCHAR(50) NULL` | `DimStudent` | **1,111 صفاً بقيمة `"?"` ➔ `NULL`** |
| `age_band` | 5 | `DT_WSTR (50)` *(في `FF_StudentInfo`)* | `TRIM(age_band)` *(تحويل لـ `DT_WSTR(20)` لـ `stg.studentInfo`)* | `age_band NVARCHAR(20) NULL` | `DimStudent` *(أو `FactEnrollment`)* | أقصى طول فعلي `5`؛ **يتغير في 73 حالة** |
| `num_of_prev_attempts` | 1 | `DT_I4` | — | `num_of_prev_attempts INT NULL` | `DimStudent` *(أو `FactEnrollment`)* | **يتغير في 1,474 حالة عبر التسجيلات** |
| `studied_credits` | 3 | `DT_I4` | — | `studied_credits INT NULL` | `DimStudent` *(أو `FactEnrollment`)* | **يتغير في 1,199 حالة عبر التسجيلات** |
| `disability` | 1 | `DT_WSTR (10)` | `TRIM(disability)` | `disability NVARCHAR(10) NULL` | `DimStudent` | `Y` / `N` |
| `final_result` | 11 | `DT_WSTR (50)` *(في `FF_StudentInfo`)* | `TRIM(final_result)` *(تحويل لـ `DT_WSTR(30)` لـ `stg.studentInfo`)* | `final_result NVARCHAR(30) NULL` | `FactEnrollment` | أقصى طول فعلي `11` |

### 2.5 `studentRegistration.csv` ➔ `stg.studentRegistration` *(و`dbo.FactEnrollment`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.studentRegistration` | ملاحظات |
|---|---:|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NULL` | — |
| `date_registration` | 4 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(date_registration) == "?" \|\| TRIM(date_registration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_registration)` | `date_registration INT NULL` | **45 صفاً بقيمة `"?"` ➔ `NULL`** (يحفظ القيم السالبة) |
| `date_unregistration` | 4 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(date_unregistration) == "?" \|\| TRIM(date_unregistration) == "" ? NULL(DT_I4) : (DT_I4)TRIM(date_unregistration)` | `date_unregistration INT NULL` | **22,521 صفاً بقيمة `"?"` ➔ `NULL`** (`93` حالة `Withdrawn` بدون تاريخ انسحاب — استخدم `final_result` للتمييز) |

### 2.6 `studentAssessment.csv` ➔ `stg.studentAssessment` *(و`dbo.FactStudentAssessment`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.studentAssessment` | العمود في `dbo.FactStudentAssessment` | ملاحظات |
|---|---:|---|---|---|---|---|
| `id_assessment` | 5 | `DT_I4` | — | `id_assessment INT NULL` | `AssessmentKey` (via lookup) | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NULL` | `StudentKey` (via lookup) | — |
| `date_submitted` | 3 | `DT_I4` | — | `date_submitted INT NULL` | `INT NOT NULL` | يحفظ القيم السالبة والمبكرة |
| `is_banked` | 1 | `DT_I4` | — | `is_banked INT NULL` | `BIT NOT NULL DEFAULT 0` | في Staging نوعه `INT NULL` (`0`/`1`) ويُحول لـ `BIT` في `Fact` |
| `score` | 3 | `DT_WSTR (20)` *(بسبب `"?"`)* | `TRIM(score) == "?" \|\| TRIM(score) == "" ? NULL(DT_NUMERIC,5,2) : (DT_NUMERIC,5,2)TRIM(score)` | `score DECIMAL(5,2) NULL` | `DECIMAL(5,2) NULL` | ✅ **مُعتمد (`BI-03` & `BI-06`): 173 قيمة `"?"` تُحول لـ `NULL` وليس `0`** |

### 2.7 `studentVle.csv` ➔ `stg.studentVle` *(و`dbo.FactStudentActivity`)*
| العمود في CSV | أقصى طول مُلاحظ | نوع Flat File (SSIS) | التحويل (Derived Column / Rule) | العمود والنوع في `stg.studentVle` | العمود في `dbo.FactStudentActivity` | ملاحظات |
|---|---:|---|---|---|---|---|
| `code_module` | 3 | `DT_WSTR (20)` | `TRIM(code_module)` | `code_module NVARCHAR(20) NULL` | `CourseKey` (via lookup) | — |
| `code_presentation` | 5 | `DT_WSTR (20)` | `TRIM(code_presentation)` | `code_presentation NVARCHAR(20) NULL` | `CourseKey` (via lookup) | — |
| `id_student` | 7 | `DT_I4` | — | `id_student INT NULL` | `StudentKey` (via lookup) | — |
| `id_site` | 6 | `DT_I4` | — | `id_site INT NULL` | `VleResourceKey` (via lookup) | — |
| `date` | 3 | `DT_I4` | **يبقى `date` في `stg.studentVle`، ويُربط بـ `date_relative` عند التحميل في `FactStudentActivity`** | `date INT NULL` | `date_relative INT NOT NULL` | ✅ متوافق مع `STAGING_SCHEMA.md`؛ المدى من `-25` إلى `269` |
| `sum_click` | 4 *(الكامل: 1–6,977)* | `DT_I4` | — | `sum_click INT NULL` | `INT NOT NULL DEFAULT 0` | **⛔ ممنوع عمل Deduplication** لـ `787,170` صف مكرر حفاظاً على إجمالي النقرات (`39,605,099`) |

---

## 3. حالة التوافق مع باقي الفريق (مُحدّثة بعد دمج `BI-03` و`BI-06` في `develop`)

1. **✅ تم الحسم والدمج من إبراهيم (`BI-06` في `docs/data_dictionary.md` و`docs/data_profiling_report.md`):**
   - تحويل كافة قيم `"?"` والـ empty strings إلى **`SQL NULL`** بما فيها `studentAssessment.score` (*"Avoid treating missing scores as zero"*).
   - اعتماد `assessments.weight` كـ `DECIMAL(5,2)` بسبب وجود `14` قيمة عشرية.
   - عدم حذف أي تكرارات في `studentVle.csv` (`10,655,280` صف، `39,605,099` نقرة).
2. **✅ تم الحسم والدمج من منذر (`BI-03` في `02_ETL_SSIS/STAGING_SCHEMA.md` و`02_ETL_SSIS/Staging/01_create_staging_tables.sql`):**
   - تم إنشاء جميع جداول الـ Staging السبعة (`stg.courses`, `stg.assessments`, `stg.vle`, `stg.studentInfo`, `stg.studentRegistration`, `stg.studentAssessment`, `stg.studentVle`).
   - تم توحيد تسمية عمود `date` في `stg.studentVle` و`stg.assessments` مع CSV، وتوحيد نوع `is_banked` (`INT NULL`) في `stg.studentAssessment`.
   - تم توثيق ملاحظة أطوال النصوص (`activity_type` `50` في Staging مقابل `100` في `DimVleResource`، `age_band` `20` مقابل `50`، `final_result` `30` مقابل `50`) — وجميعها أكبر من أقصى طول فعلي في البيانات (`14`, `5`, `11`).
3. **⏳ المتبقي بالتنسيق مع منذر ومصطفى قبل/أثناء `BI-13` & `BI-14`:**
   - تأكيد اسم الـ SQL Server Instance الفعلي إذا كان مختلفاً عن `Data Source=localhost`.
   - قرار منذر النهائي بخصوص نقل/تكرار `num_of_prev_attempts`, `studied_credits`, `age_band` داخل `FactEnrollment` (بدلاً من الاكتفاء بـ `DimStudent`) وفق توصية `BI-06` في `docs/relationships.md`.
   - مراجعة واعتماد هذا التحديث وإغلاق **`BI-08`**.
