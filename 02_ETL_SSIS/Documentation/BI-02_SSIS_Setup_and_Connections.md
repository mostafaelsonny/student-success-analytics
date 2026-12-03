# BI-02: تهيئة مشروع SSIS وضبط Flat File Connection Managers

## 1. الملفات التي تم إنشاؤها في `02_ETL_SSIS/Packages/`
- `StudentSuccess_ETL.sln`: ملف الحل (Visual Studio 2022 Solution).
- `StudentSuccess_ETL/StudentSuccess_ETL.dtproj`: مشروع SSIS بنظام **Project Deployment Model** وإصدار هدف **SQL Server 2022**.
- `StudentSuccess_ETL/Project.params`: بارامترات المشروع (`RawDataDirectory`, `SampleVleFilePath`, `DW_ConnectionString`, `DefaultBufferMaxRows=100000`, `DefaultBufferSize=52428800`).
- `StudentSuccess_ETL/OLEDB_StudentAnalytics_DW.conmgr`: اتصال OLE DB بقاعدة البيانات `StudentAnalytics_DW`.
- `StudentSuccess_ETL/00_Connection_Test.dtsx`: حزمة مبدئية للتحقق من هيكل الحزمة.

## 2. مديرو اتصالات الملفات المسطحة (Flat File Connection Managers)
تم ضبط جميع الملفات على:
- **Delimiter:** Comma (`,`)
- **Text Qualifier:** Double Quote (`"`)
- **Code Page:** UTF-8 (`65001`)
- **Header Row:** `True`

| Connection Manager | الملف المصدر | الأعمدة التي تحتوي على `"?"` (تم ضبطها كـ `DT_WSTR` لتفادي فشل القراءة) |
|---|---|---|
| `FF_Courses` | `courses.csv` | لا يوجد |
| `FF_Assessments` | `assessments.csv` | `date` (11 صفاً) |
| `FF_Vle` | `vle.csv` | `week_from` (5,243 صفاً)، `week_to` (5,243 صفاً) |
| `FF_StudentInfo` | `studentInfo.csv` | `imd_band` (1,111 صفاً) |
| `FF_StudentRegistration` | `studentRegistration.csv` | `date_registration` (45 صفاً)، `date_unregistration` (22,521 صفاً) |
| `FF_StudentAssessment` | `studentAssessment.csv` | `score` (173 صفاً) |
| `FF_StudentVle` | `sample_studentVle_10k.csv` (افتراضياً للتطوير) | لا يوجد في العينة |

> **ملاحظة مهمة للخطوات القادمة (BI-08 / BI-13):**
> في مرحلة Data Flow، نستخدم **Derived Column** لتحويل `"?"` إلى `NULL` قبل الإدخال في SQL Server، مثلاً:
> `TRIM(date_registration) == "?" ? NULL(DT_I4) : (DT_I4)date_registration`

---

## 3. نقاط الاعتماد على باقي الفريق (Team Dependencies)
- **`OLEDB_StudentAnalytics_DW.conmgr` و `Project.params`:** يحتويان حالياً على قيمة افتراضية `Data Source=localhost`. يجب تحديث اسم السيرفر/الـ Instance بالاتفاق مع **منذر (Monzer)** بمجرد جاهزية قاعدة البيانات الفعلية.
- **التحقق التفاعلي في Visual Studio 2022:** الحزم المولدة برمجياً (`.dtsx`) يلزم فتحها وتشغيلها داخل مصمم SSIS في Visual Studio 2022 للتحقق من بيانات الاتصال الفعلية.
- **البيانات الضخمة (`studentVle.csv`):** تم ربط `FF_StudentVle` مؤقتاً بعينة التطوير (`data/samples/sample_studentVle_10k.csv`) لأن الملف الكامل (10.65M صف) يُضاف محلياً وقت تشغيل BI-19.
