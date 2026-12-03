# BI-08: تحميل جداول الأبعاد — Surrogate Keys & Type 1 SCD

> **المسؤول:** Febronia (SSIS & ETL Pipeline Engineer)  
> **الوحدة:** `02_ETL_SSIS`  
> **الحالة:** مكتمل ✅

---

## 1. المعمارية المتبعة (Staging + MERGE Pattern)

لضمان **السرعة** و**إعادة التشغيل الآمن (Idempotency)** واستخدام **Surrogate Keys تلقائية**، تم اعتماد النمط التالي في كل حزمة بُعد:

```
CSV File
  ↓
[Flat File Source]
  ↓
[Derived Column] ← تنظيف "?" → NULL + اشتقاق أعمدة جديدة
  ↓
[Sort / Remove Duplicates] ← (DimStudent فقط)
  ↓
[OLE DB Destination - Fast Load] → stg.Dim*
  ↓
[Execute SQL Task - T-SQL MERGE]
  → WHEN MATCHED → UPDATE (Type 1 SCD: تحديث في المكان)
  → WHEN NOT MATCHED → INSERT (Surrogate Key توليد تلقائي IDENTITY)
  ↓
dbo.Dim*  (جدول البُعد النهائي بـ Surrogate Key)
```

### لماذا Staging + MERGE وليس OLE DB Command مباشرة؟
| المعيار | OLE DB Command (صف بصف) | Staging + MERGE ✅ |
|---------|------------------------|-------------------|
| الأداء | بطيء (cursor-based) | سريع (set-based) |
| Idempotency | يحتاج logic معقد | Truncate + MERGE كافية |
| Surrogate Key | يحتاج Lookup | IDENTITY تلقائية |
| قابلية الصيانة | صعبة | SQL واضح وسهل |

---

## 2. تفاصيل كل حزمة بُعد

### 📦 01_Load_DimCourse.dtsx

**المصدر:** `data/raw/courses.csv`  
**الجدول المستهدف:** `dbo.DimCourse`

**الأعمدة المُشتقَّة (Derived Column):**

| العمود الجديد | التعبير | الغرض |
|--------------|---------|-------|
| `presentation_year` | `(DT_I4)SUBSTRING(code_presentation,1,4)` | استخراج السنة من `code_presentation` (مثال: `2013J` → `2013`) |
| `presentation_session` | `SUBSTRING(code_presentation,5,1)` | استخراج الفصل (`J`=October, `B`=February حسب `OULAD.names`) |

**MERGE Logic:**
```sql
MERGE dbo.DimCourse AS T
USING stg.DimCourse AS S
ON T.code_module = S.code_module AND T.code_presentation = S.code_presentation
WHEN MATCHED AND (
    ISNULL(T.module_presentation_length,-1) <> ISNULL(S.module_presentation_length,-1)
    OR ISNULL(T.presentation_year,-1) <> ISNULL(S.presentation_year,-1)
    OR ISNULL(T.presentation_session,'') <> ISNULL(S.presentation_session,'')
)
    THEN UPDATE SET T.module_presentation_length = S.module_presentation_length,
                    T.presentation_year = S.presentation_year,
                    T.presentation_session = S.presentation_session
WHEN NOT MATCHED BY TARGET
    THEN INSERT (code_module, code_presentation, module_presentation_length,
                 presentation_year, presentation_session)
    VALUES (S.code_module, S.code_presentation, S.module_presentation_length,
            S.presentation_year, S.presentation_session);
```

---

### 📦 02_Load_DimAssessment.dtsx

**المصدر:** `data/raw/assessments.csv`  
**الجدول المستهدف:** `dbo.DimAssessment`

**تنظيف البيانات (Derived Column):**

| العمود | التعبير | الحالة |
|--------|---------|--------|
| `date_due` | `TRIM([date]) == "?" ? NULL(DT_I4) : (DT_I4)[date]` | 11 صفاً تحتوي على `"?"` |

> **ملاحظة:** العمود في CSV اسمه `date` (مشكلة keyword)؛ يُكتب في SSIS كـ `[date]`.

**MERGE Logic:** يعتمد على `id_assessment` كـ Business Key.

---

### 📦 03_Load_DimVleResource.dtsx

**المصدر:** `data/raw/vle.csv`  
**الجدول المستهدف:** `dbo.DimVleResource`

**تنظيف البيانات (Derived Column):**

| العمود | التعبير | الحالة |
|--------|---------|--------|
| `week_from` | `TRIM(week_from) == "?" ? NULL(DT_I4) : (DT_I4)week_from` | 5,243 صفاً تحتوي على `"?"` |
| `week_to` | `TRIM(week_to) == "?" ? NULL(DT_I4) : (DT_I4)week_to` | 5,243 صفاً تحتوي على `"?"` |

**MERGE Logic:** يعتمد على `id_site` كـ Business Key.

---

### 📦 04_Load_DimStudent.dtsx

**المصدر:** `data/raw/studentInfo.csv`  
**الجدول المستهدف:** `dbo.DimStudent`

**تنظيف البيانات (Derived Column):**

| العمود | التعبير | الحالة |
|--------|---------|--------|
| `imd_band` | `TRIM(imd_band) == "?" ? NULL(DT_WSTR,50) : TRIM(imd_band)` | 1,111 صفاً تحتوي على `"?"` |

**إزالة التكرار (Sort Component) والتنبيه المعماري (`BI-06`):**
- `studentInfo.csv` يمثل مستوى **التسجيل (`Enrollment`)** (`32,593` صف مقابل `28,785` طالباً فريداً).
- يُستخدم **Sort** مع `EliminateDuplicates=true` على `id_student` لإخراج صف واحد لكل طالب بما يتوافق مع الفهرس الفريد `UX_DimStudent_Id`.
- ⚠️ **تنبيه هام بالتنسيق مع منذر (وفق مخرجات `BI-06` في `docs/data_dictionary.md`):**
  أثبت الفحص أن أعمدة **`num_of_prev_attempts`** (`1,474` اختلافاً)، **`studied_credits`** (`1,199` اختلافاً)، و **`age_band`** (`73` اختلافاً) **تتغير لكل تسجيل لنفس الطالب**.
  لذلك، الاعتماد على `EliminateDuplicates` (`first occurrence wins`) هنا يحمل قيداً معروفاً؛ ويجب تخزين هذه السمات الثلاث على مستوى التسجيل داخل **`FactEnrollment`** (أو إعادة هيكلة `DimStudent` بالتنسيق مع منذر) لتجنب فقدان تاريخ المحاولات والساعات في الكورسات الأخرى.

**MERGE Logic:** يعتمد على `id_student` كـ Business Key؛ يُحدِّث جميع حقول السجل عند وجود فرق.

---

### 📦 00_Master_Load_Dimensions.dtsx

حزمة رئيسية تُشغِّل الحزم الأربعة بالتسلسل عبر `PrecedenceConstraints`:
```
01_Load_DimCourse
        ↓
02_Load_DimAssessment
        ↓
03_Load_DimVleResource
        ↓
04_Load_DimStudent
```

---

## 3. الملفات المضافة

| الملف | الوصف |
|-------|-------|
| `02_ETL_SSIS/Staging/02_create_dimension_staging_tables.sql` | إنشاء جداول `stg.DimCourse`, `stg.DimAssessment`, `stg.DimVleResource`, `stg.DimStudent` (مسودة بانتظار اعتماد منذر) |
| `02_ETL_SSIS/Packages/StudentSuccess_ETL/01_Load_DimCourse.dtsx` | حزمة SSIS لتحميل `dbo.DimCourse` |
| `02_ETL_SSIS/Packages/StudentSuccess_ETL/02_Load_DimAssessment.dtsx` | حزمة SSIS لتحميل `dbo.DimAssessment` |
| `02_ETL_SSIS/Packages/StudentSuccess_ETL/03_Load_DimVleResource.dtsx` | حزمة SSIS لتحميل `dbo.DimVleResource` |
| `02_ETL_SSIS/Packages/StudentSuccess_ETL/04_Load_DimStudent.dtsx` | حزمة SSIS لتحميل `dbo.DimStudent` مع إزالة التكرار |
| `02_ETL_SSIS/Packages/StudentSuccess_ETL/00_Master_Load_Dimensions.dtsx` | حزمة رئيسية تُنفِّذ الأربعة بالتسلسل |
| `02_ETL_SSIS/ETL_Python_Fallback/load_dimensions_py.py` | سكريبت Python بديل (`pyodbc`) لتحميل الأبعاد مباشرةً |

---

## 4. سكريبت Python البديل (ETL Fallback)

في حال عدم توفر بيئة SSIS، يمكن استخدام `load_dimensions_py.py`:

```bash
# تثبيت المتطلبات
pip install pyodbc

# تشغيل التحقق المحلي بدون SQL Server
python 02_ETL_SSIS/ETL_Python_Fallback/load_dimensions_py.py --dry-run

# تشغيل السكريبت على SQL Server
python 02_ETL_SSIS/ETL_Python_Fallback/load_dimensions_py.py
```

**المتطلبات:**
- Python 3.8+
- `pyodbc` مع ODBC Driver 17 for SQL Server
- SQL Server يعمل على `localhost` أو تمرير `--server <INSTANCE>`

---

## 5. خطوات التشغيل اليدوي (SSIS)

> ⚠️ **تنبيه المسارات على الأجهزة الأخرى (`Project.params`):**
> قبل التشغيل على جهاز القائد أو أي عضو آخر في الفريق، افتح `Project.params` (و`Config/connections.template.json`) واضبط:
> - `RawDataDirectory` ليشير إلى مجلد `data\raw\` داخل مسار الريبو على جهازك.
> - `DW_ConnectionString` ليشير إلى اسم سيرفر SQL الفعلي.
> وافتح `StudentSuccess_ETL.sln` في **Visual Studio 2022 (SSIS Designer)** ثم نفّذ تجربة التحقق قبل استخدام `dtexec`.

### المتطلبات الأولية
```sql
-- 1. إنشاء قاعدة البيانات (إذا لم تكن موجودة)
CREATE DATABASE StudentAnalytics_DW;

-- 2. تشغيل DDL لجداول الأبعاد
-- (01_DataWarehouse_SQL/DDL/)

-- 3. إنشاء Staging Tables
-- 02_ETL_SSIS/Staging/02_create_dimension_staging_tables.sql
```

### تشغيل الحزم
```powershell
# تشغيل حزمة واحدة
dtexec /File "02_ETL_SSIS\Packages\StudentSuccess_ETL\01_Load_DimCourse.dtsx"

# تشغيل الكل دفعة واحدة
dtexec /File "02_ETL_SSIS\Packages\StudentSuccess_ETL\00_Master_Load_Dimensions.dtsx"
```

### التحقق من النتائج
```sql
USE StudentAnalytics_DW;

SELECT COUNT(*) AS DimCourse_Count        FROM dbo.DimCourse;
SELECT COUNT(*) AS DimAssessment_Count    FROM dbo.DimAssessment;
SELECT COUNT(*) AS DimVleResource_Count   FROM dbo.DimVleResource;
SELECT COUNT(*) AS DimStudent_Count       FROM dbo.DimStudent;

-- عرض عينة
SELECT TOP 5 * FROM dbo.DimCourse;
SELECT TOP 5 * FROM dbo.DimStudent;
```

---

## 6. مخطط جداول الأبعاد

```
dbo.DimCourse
├── CourseKey (PK, IDENTITY)       ← Surrogate Key
├── code_module (Business Key)
├── code_presentation (Business Key)
├── module_presentation_length
├── presentation_year              ← مشتق من code_presentation
└── presentation_session           ← مشتق من code_presentation

dbo.DimAssessment
├── AssessmentKey (PK, IDENTITY)   ← Surrogate Key
├── id_assessment (Business Key)
├── code_module
├── code_presentation
├── assessment_type
├── date_due                       ← تم تنظيف "?" → NULL
└── weight

dbo.DimVleResource
├── VleResourceKey (PK, IDENTITY)  ← Surrogate Key
├── id_site (Business Key)
├── code_module
├── code_presentation
├── activity_type
├── week_from                      ← تم تنظيف "?" → NULL
└── week_to                        ← تم تنظيف "?" → NULL

dbo.DimStudent
├── StudentKey (PK, IDENTITY)      ← Surrogate Key
├── id_student (Business Key)
├── gender
├── region
├── highest_education
├── imd_band                       ← تم تنظيف "?" → NULL
├── age_band
├── num_of_prev_attempts
├── studied_credits
└── disability
```

---

## 7. ملاحظات SCD Type 1

- **SCD Type 1** = تحديث الصفوف الموجودة في مكانها (لا يوجد تاريخ أو إصدارات).
- مناسب لهذا المشروع لأن التغييرات في بيانات الطلاب والمقررات تعتبر **تصحيح للبيانات** لا تاريخاً.
- إذا احتجنا لاحقاً لـ **SCD Type 2** (تتبع التاريخ)، يجب إضافة `EffectiveDate`, `ExpiryDate`, `IsCurrent`.
