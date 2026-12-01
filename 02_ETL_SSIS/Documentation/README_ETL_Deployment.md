# 🚀 دليل نشر وأرشفة خطوط أنابيب الـ SSIS (BI-37 & BI-49 Prep)

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **البيئة المستهدفة:** Visual Studio 2022 + SQL Server 2022 (`StudentAnalytics_DW`)

---

## 1. إعداد جدول المراقبة وتسجيل الأخطاء (`BI-37`)
قبل نشر الحزم للإنتاج، يجب تنفيذ السكربت [Config/01_create_etl_log_table.sql](../Config/01_create_etl_log_table.sql) على قاعدة البيانات `StudentAnalytics_DW` لإنشاء:
- جدول `dbo.ETL_Log` لتوثيق حالة التنفيذ، عدد الصفوف، وأي أخطاء `OnError`.
- الإجراء المخزن `dbo.sp_LogETLEvent` المستدعى من `Master_ETL_Orchestrator.dtsx`.

---

## 2. بارامترات المشروع والتهيئة (`Project.params` & `connections.template.json`)
| البارامتر | الاستخدام | القيمة الافتراضية (Dev) | القيمة الإنتاجية (Prod — بعد تأكيد منذر) |
|---|---|---|---|
| `RawDataDirectory` | مجلد ملفات OULAD CSV السبعة | `d:\student-success-analytics\data\raw\` | مسار مجلد `data/raw/` على السيرفر |
| `SampleVleFilePath` | مسار ملف تفاعلات VLE | `.../sample_studentVle_10k.csv` *(للتطوير)* | `.../studentVle.csv` *(10,655,280 صف)* |
| `DW_ConnectionString` | سلسلة اتصال SQL Server | `Data Source=localhost;Initial Catalog=StudentAnalytics_DW;...` | السيرفر/Instance الفعلي من **منذر** |
| `DefaultBufferMaxRows` | سعة البافر لكل دفعة | `100000` | `100000` |
| `DefaultBufferSize` | حجم الذاكرة للبافر (50MB) | `52428800` | `52428800` |

---

## 3. خطوات بناء ملف النشر `StudentAnalytics_ETL.ispac` (بعد إعلان Feature Freeze — BI-37)
> 🛑 **تنبيه:** لا يتم إصدار `.ispac` النهائي إلا بعد اعتماد **مصطفى** لإعلان الـ Feature Freeze وتأكيد **منذر** ثبات جداول Staging/DW.

1. فتح `02_ETL_SSIS/Packages/StudentSuccess_ETL.sln` في **Visual Studio 2022**.
2. التحقق من مطابقة حزم التحميل (`Load_Courses`, `Load_Assessments`, `Load_Vle`, `Load_StudentInfo`, `Load_StudentRegistration`, `Load_StudentAssessment`, `Load_StudentVle`) وجداول `stg.*`.
3. التأكد من تفعيل **Fast Load** + **Table lock** + `Rows per batch = 100000` في `Load_StudentVle.dtsx`.
4. تنفيذ **Build ➔ Build Solution** لإنتاج `StudentAnalytics_ETL.ispac` تحت `bin\Development\`.
5. النشر على خادم SQL Server Integration Services Catalog (`SSISDB`) أو التشغيل عبر `DTExec`.

---

## 4. قائمة التحقق قبل تسليم الأرشيف النهائي `02_ETL_SSIS.zip` (`BI-49`)
- [ ] حذف المجلدات المؤقتة (`.vs/`, `bin/`, `obj/`) — مع الإبقاء على `StudentAnalytics_ETL.ispac` المعتمد.
- [ ] التحقق من وجود كافة سكربتات `Staging/` و`Config/01_create_etl_log_table.sql`.
- [ ] إرفاق تقرير المطابقة الإحصائية `ETL_Data_Reconciliation_Report.md` بعد توقيعه مع منذر وإبراهيم (BI-43).
- [ ] تشغيل `python 02_ETL_SSIS/ETL_Python_Fallback/verify_etl_artifacts.py` والتأكد من نجاحه.
