# 🚀 دليل النشر والتشغيل الإنتاجي لحزم SSIS (`BI-37`: Production Finalization & Package Export)

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **البيئة المستهدفة:** Visual Studio 2022 + SQL Server 2022 (`StudentAnalytics_DW`)
- **ملف النشر الرسمي المُصدر:** [StudentAnalytics_ETL.ispac](../Deployment/StudentAnalytics_ETL.ispac)

---

## 1. إعداد جدول المراقبة وتسجيل الأخطاء (`dbo.ETL_Log`)
قبل تشغيل أو نشر الحزم في بيئة الإنتاج، يتم تنفيذ السكربت [01_create_etl_log_table.sql](../Config/01_create_etl_log_table.sql) على قاعدة البيانات `StudentAnalytics_DW`:
- ينشئ جدول `dbo.ETL_Log` (`LogID`, `ExecutionID`, `PackageName`, `TaskName`, `EventType`, `Status`, `StartTime`, `EndTime`, `RowsRead`, `RowsExtracted`, `RowsInserted`, `RowsRejected`, `ErrorCode`, `ErrorDescription`, `LoggedAtUTC`).
- ينشئ الإجراء المخزن `dbo.sp_LogETLEvent` الذي يتم استدعاؤه تلقائياً من:
  - `SEQ_00_Log_Pipeline_Start` و `SEQ_05_Log_Pipeline_Completion` داخل [Master_ETL_Orchestrator.dtsx](../Packages/StudentSuccess_ETL/Master_ETL_Orchestrator.dtsx).
  - معالجات الأخطاء **`OnError` Event Handlers** المربوطة بجميع الحزم السبع (`Load_*.dtsx`) والحزمة الرئيسية (`Master_ETL_Orchestrator.dtsx`).
  - أداة التحميل الاحتياطية [load_staging_py.py](../ETL_Python_Fallback/load_staging_py.py) عند توفر `dbo.sp_LogETLEvent` على السيرفر.

---

## 2. بارامترات المشروع والتهيئة (`Project.params` & `connections.template.json`)
| البارامتر (`Project.params`) | الاستخدام | القيمة الافتراضية (Dev) | القيمة الإنتاجية (Prod) |
|---|---|---|---|
| `RawDataDirectory` | مجلد ملفات OULAD CSV السبعة | `d:\student-success-analytics\data\raw\` | مسار `data/raw/` على السيرفر |
| `SampleVleFilePath` | مسار ملف تفاعلات VLE (`FF_StudentVle`) | `.../data/samples/sample_studentVle_10k.csv` | `.../data/raw/studentVle.csv` (`10,655,280` صف) |
| `DW_ConnectionString` | سلسلة اتصال SQL Server OLE DB | `Data Source=localhost;Initial Catalog=StudentAnalytics_DW;Provider=MSOLEDBSQL.1;Integrated Security=SSPI;Auto Translate=False;` | السيرفر/Instance الفعلي من قاعدة البيانات |
| `DefaultBufferMaxRows` | سعة البافر لكل دفعة | `100000` | `100000` |
| `DefaultBufferSize` | حجم ذاكرة البافر (`50 MB`) | `52428800` | `52428800` |

---

## 3. حزم المشروع المُضمّنة داخل `StudentAnalytics_ETL.ispac` (`14` حزمة)
- **الحزمة الرئيسية:** `Master_ETL_Orchestrator.dtsx`
- **اختبار الاتصال:** `00_Connection_Test.dtsx`
- **حزم الـ Staging الأساسية (`BI-13`):** `Load_Courses.dtsx`, `Load_Assessments.dtsx`, `Load_Vle.dtsx`, `Load_StudentInfo.dtsx`, `Load_StudentAssessment.dtsx`
- **حزم البيانات الضخمة (`BI-19`):** `Load_StudentRegistration.dtsx`, `Load_StudentVle.dtsx`
- **حزم الأبعاد `Type 1 SCD` (`BI-08`):** `00_Master_Load_Dimensions.dtsx`, `01_Load_DimCourse.dtsx`, `02_Load_DimAssessment.dtsx`, `03_Load_DimVleResource.dtsx`, `04_Load_DimStudent.dtsx`

---

## 4. خطوات إعادة بناء `.ispac` والنشر إلى `SSISDB` أو `DTExec`
1. **تجهيز الجداول المسبقة على SQL Server:**
   ```bash
   sqlcmd -S localhost -E -C -i 02_ETL_SSIS/Staging/01_create_staging_tables.sql
   sqlcmd -S localhost -E -C -i 02_ETL_SSIS/Staging/02_create_dimension_staging_tables.sql
   sqlcmd -S localhost -E -C -i 02_ETL_SSIS/Config/01_create_etl_log_table.sql
   ```
2. **إعادة بناء ملف `.ispac` (اختياري بعد أي تعديل):**
   ```powershell
   powershell -ExecutionPolicy Bypass -File 02_ETL_SSIS/ETL_Python_Fallback/build_ispac.ps1
   ```
   *(أو فتح `02_ETL_SSIS/Packages/StudentSuccess_ETL.sln` في Visual Studio 2022 وعمل Build Solution).*
3. **التحقق من الحزمة عبر `DTExec`:**
   ```powershell
   DTExec.exe /Project 02_ETL_SSIS\Deployment\StudentAnalytics_ETL.ispac /Package Master_ETL_Orchestrator.dtsx /Validate
   ```
4. **النشر والتشغيل الإنتاجي:**
   - نشر `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac` إلى `SSISDB` Catalog عبر `ISDeploymentWizard.exe` وتعيين بارامتر `SampleVleFilePath` لمسار `studentVle.csv` الكامل، ثم تشغيل `Master_ETL_Orchestrator.dtsx`.
   - *(أو عند التشغيل بدون خدمة SSIS المستقلة على جهاز التطوير، تشغيل `python 02_ETL_SSIS/ETL_Python_Fallback/load_staging_py.py --scope all` ثم `load_dimensions_py.py`).*

---

## 5. فحص سلامة الأرشيف والبيانات قبل التسليم
```bash
python 02_ETL_SSIS/ETL_Python_Fallback/audit_raw_csvs.py
python 02_ETL_SSIS/ETL_Python_Fallback/null_rules_validator.py
python 02_ETL_SSIS/ETL_Python_Fallback/verify_etl_artifacts.py
```
