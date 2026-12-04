# 📦 BI-49: SSIS Delivery Archive & Deployment Manifest (`02_ETL_SSIS`)

- **المسؤولة:** فيبرونيا عادل (Febronia Adel) — SSIS & ETL Pipeline Engineer
- **المهمة:** `[Day 9] BI-49: SSIS Package Archiving & Deployment Manifest`
- **تاريخ الإصدار (UTC):** `2026-12-04 16:33:42 UTC`
- **البيئة المعتمدة:** Visual Studio 2022 + SQL Server 2022 (`StudentAnalytics_DW` / `MSOLEDBSQL.1`)
- **ملف النشر الرسمي:** `02_ETL_SSIS/Deployment/StudentAnalytics_ETL.ispac`
- **الأرشيف المضغوط النهائي:** `02_ETL_SSIS/Deployment/02_ETL_SSIS.zip`
- **بصمة الأرشيف المضغوط (`SHA-256`):** `7988e5b27093bb6c2034ff181477539e48d58a36bd39ba6500a70b4d98bd3f93` (`170,674` bytes compressed)
- **توحيد نهايات الأسطر:** جميع الملفات النصية داخل الأرشيف والمانيفست محسوبة بصيغة **`LF` (`\n`)** المطابقة لمحتوى Git، بينما الملفات الثنائية (`.ispac`) محفوظة كما هي دون تعديل.

---

## 1. ملخص المكونات داخل الأرشيف (`02_ETL_SSIS.zip` Payload Inventory)

| الملف (`02_ETL_SSIS/...`) | الحجم (`LF Bytes`) | البصمة الكاملة (`SHA-256`) |
|---|---:|---|
| `Config/01_create_etl_log_table.sql` | `3,359` | `76fac3c24f005a6b9b1fc3b632a5c63b13b01a92bbc0e23229ea9c40c0d2137f` |
| `Config/connections.template.json` | `619` | `744f70543693e998c6953dde4aac1aab859793f1a84989bc28b19cc17ba6dfb7` |
| `Config/DerivedColumn_NullRules.md` | `5,183` | `88375a44d1e47d3dfa1ce065cb1b5be8c5fd092af859b3f19c0918e80445ff2f` |
| `Deployment/StudentAnalytics_ETL.ispac` | `71,875` | `bd095a4f1554e48cc5550e7379f246c40418899d66ce371e3037e33a022ef639` |
| `Documentation/BI-02_SSIS_Setup_and_Connections.md` | `3,087` | `3b5c104e16ee9475fe4edf086a8304cca57d5585e96ae3240aec1f3838c8a613` |
| `Documentation/BI-08_Dimensions_SCD_Guide.md` | `11,484` | `f0386d1d69b89db9d6320a38fcbe0888d8d85e3618a4259ddeb65680aa41df24` |
| `Documentation/BI-13_Core_Staging_Reconciliation.md` | `3,560` | `07f8765702ebf91de374a13356310fde3a14a07817ae94f76c3092148205739e` |
| `Documentation/BI-19_Heavy_Dataset_Reconciliation.md` | `2,964` | `8dd56b3d59f915f83ab1ff477fc05328c93a3a044caf6d28ea81768f38786493` |
| `Documentation/BI-25_Hardening_Idempotency_Report.md` | `3,849` | `6e116b667af9a04a29b84ed16991e4075be08b66249bf944576f4170d23eee40` |
| `Documentation/bi43_reconciliation_metrics.json` | `3,041` | `912aec60c44d1ff64750fc0c9020d81cf858bb378f83c318d7074effd7fd1803` |
| `Documentation/csv_audit_summary.json` | `7,222` | `13c61bed10832f2d0b51daa27a5c1f7b29447e8a80e93647bb38de3ba80fa4f4` |
| `Documentation/ETL_Data_Reconciliation_Report.md` | `5,641` | `1ea5046d32f5f883f1507f4c82f38a8e0c17efa6aee909ba479b7e9d81c65538` |
| `Documentation/etl_mapping_matrix.md` | `15,023` | `63324a58ddec86582ab49bcfef081dfc3b5b0126c3b93cc07201e3e566df6e6c` |
| `Documentation/README_ETL_Deployment.md` | `5,213` | `0dced14850b989fba6e32c4beddcfe0976adc914620ac188727090ed419228a9` |
| `ETL_Python_Fallback/audit_raw_csvs.py` | `6,346` | `1d3b2aa9e70fe874928e5d5c0208feb63699c71740076cac4049fc7ee824603d` |
| `ETL_Python_Fallback/build_ispac.ps1` | `2,122` | `157764198840e382f742bea8992382ec610392aa77170c1af3ad3e21585034b1` |
| `ETL_Python_Fallback/load_dimensions_py.py` | `14,089` | `1165d0f57c7a8a716840c7330dbce9887db78fe9ac5e51008e359b61260e58af` |
| `ETL_Python_Fallback/load_staging_py.py` | `12,421` | `f8b3374a97b9f2e9c3410105ec75357ea1389c041f519ae3bfb617b8ba2d85a8` |
| `ETL_Python_Fallback/null_rules_validator.py` | `7,819` | `24f32cc440986e1e16fa44a1b8543d9fd2d72a3847abcd15020120b8c38fea34` |
| `ETL_Python_Fallback/package_delivery_archive.py` | `9,135` | `33590762c46a6bb3bb077f32240b9587caeab4186c906355bfee9f8eda169507` |
| `ETL_Python_Fallback/README.md` | `1,703` | `9dbb20a6b72ab5ff8aec8e9df514bdaeeaa2822def23a5e2cf396e9ca39cda5f` |
| `ETL_Python_Fallback/reconcile_source_to_dw.py` | `20,439` | `939253fb479413a61e5549896cd51c7bfab334c12fb8e2457ed52b06aaa77e93` |
| `ETL_Python_Fallback/requirements.txt` | `80` | `6868205e0c1b6df54655e97a8b2614dc216b4cab8861e416a496a87b08d3ee43` |
| `ETL_Python_Fallback/verify_etl_artifacts.py` | `6,925` | `c8a51e74e327a2f12f9eeec8cb8798a400cbf3828336db984b711129c33bbdce` |
| `Packages/StudentSuccess_ETL/00_Connection_Test.dtsx` | `2,099` | `234c3453073e1d0f6780b489c9d989813d377b0731c3cfcb400c05caaaa05140` |
| `Packages/StudentSuccess_ETL/00_Master_Load_Dimensions.dtsx` | `4,862` | `da3ee0b2039d31cb6999adeff95ea2d2716a362e5ca6b073d6cfca1dde5096c3` |
| `Packages/StudentSuccess_ETL/01_Load_DimCourse.dtsx` | `20,780` | `9824859a1986e6a8457d76b5fb9ae6068b9911517a740bfad4d2f9a3e4b86904` |
| `Packages/StudentSuccess_ETL/02_Load_DimAssessment.dtsx` | `23,058` | `ef44e06f1b50650ce4bbf585e34cde1c00dd284d345c934cf0de7e85ff99d326` |
| `Packages/StudentSuccess_ETL/03_Load_DimVleResource.dtsx` | `24,311` | `6477a6f2d75fed6621646ee14f85803d95f9e0d01107e7859ae205ce9084663d` |
| `Packages/StudentSuccess_ETL/04_Load_DimStudent.dtsx` | `42,284` | `86c5a2d8dc4c16fddf0b7deb50bbf5bc0508d3d03acea61e1160240d20ea9f3a` |
| `Packages/StudentSuccess_ETL/FF_Assessments.conmgr` | `2,945` | `bb424268cbb6148a15f8d64d7f60a76394bb8eff83a6795780b3b335ae8ca826` |
| `Packages/StudentSuccess_ETL/FF_Courses.conmgr` | `1,881` | `ced0472c511a8bc65a7e51b32f76da1029b7ba3e5df110e5d5dc74da3954b249` |
| `Packages/StudentSuccess_ETL/FF_StudentAssessment.conmgr` | `2,502` | `66079c969a469d6386dd070dfcb20f360241ecddf0da2641b3cca7f368cf1fe0` |
| `Packages/StudentSuccess_ETL/FF_StudentInfo.conmgr` | `4,851` | `5b0a0ec8e48af2dd08b1cbad046c88312b44d2a1503e0d3953bc520a5cf566af` |
| `Packages/StudentSuccess_ETL/FF_StudentRegistration.conmgr` | `2,635` | `08c412a57d5e0f2b814fb62777887b240e6e614b5dab5acd4fd594a699755a15` |
| `Packages/StudentSuccess_ETL/FF_StudentVle.conmgr` | `2,819` | `966227a36246c0f1362455e9a88ee59f5cb34d5aeabcc8d8ef55c85fe18790bb` |
| `Packages/StudentSuccess_ETL/FF_Vle.conmgr` | `2,897` | `d36b0867841a237dbb50776921e5b9f609529a60c78c5325be05956eab271acf` |
| `Packages/StudentSuccess_ETL/Load_Assessments.dtsx` | `25,915` | `2697537cbb4b5a49e3556a13b8af74db297ed97e57279e3c756a67e476a0c679` |
| `Packages/StudentSuccess_ETL/Load_Courses.dtsx` | `19,118` | `0be5b2f453aa677b7c89d19db28d15d3603bed1162339846bcd05bb55a3c08e8` |
| `Packages/StudentSuccess_ETL/Load_StudentAssessment.dtsx` | `20,828` | `a618a2adf518ffc1637a7705ed956e210c2651c0de3d572d25d1fa4ee13788e4` |
| `Packages/StudentSuccess_ETL/Load_StudentInfo.dtsx` | `40,540` | `733aa2c770b61d954e8863d0721a37eed889ae2481d74bda52b5af892097a662` |
| `Packages/StudentSuccess_ETL/Load_StudentRegistration.dtsx` | `25,135` | `0fab15a5611aae4e06e2c10b1d8c55bd0a9fdadd53c6da0b5ea7971ed1943f37` |
| `Packages/StudentSuccess_ETL/Load_StudentVle.dtsx` | `23,105` | `27f181d12009df34186d42d3f624c0dcc0f6b0340fcf6280e0f3b0af7aa526a9` |
| `Packages/StudentSuccess_ETL/Load_Vle.dtsx` | `27,133` | `2c13908ca6558b0b34074d0386e7b18fda90b2b0e516fbe7a69b7057611fe889` |
| `Packages/StudentSuccess_ETL/Master_ETL_Orchestrator.dtsx` | `14,721` | `2ca2ad02ac4dac605b1ef38321a906ea80a0b3fd7d7feb931ac98e485e94059f` |
| `Packages/StudentSuccess_ETL/OLEDB_StudentAnalytics_DW.conmgr` | `718` | `b30a4923e1c8799440bf7b3ca4fecfcc2881df5f411ab635bd3878e39bd78df2` |
| `Packages/StudentSuccess_ETL/Project.params` | `3,774` | `9cf999acbf659499c17cd554d748472ce262eaa680a7e36cb5ba8d66a00e9ca6` |
| `Packages/StudentSuccess_ETL/StudentSuccess_ETL.dtproj` | `2,702` | `22d36052b85c4cd7df6a83d03568e69eb50d41bc0a9ae8969e8169f5bd8b8f77` |
| `Packages/StudentSuccess_ETL.sln` | `948` | `41ea471b0c34d1aed616e73e85aa364c5d5b0ce4ea01d6e6b456d80ef41b3550` |
| `README.md` | `1,873` | `6418c79449da282b33dab94fd1e31bc0a5c9e9f228833ab6b86180ea651e1434` |
| `Staging/01_create_staging_tables.sql` | `3,299` | `e2ef7f3915fbbe139f8565c1d10820afc1d0e70d56433b1734e2033e679aebf2` |
| `Staging/02_create_dimension_staging_tables.sql` | `2,613` | `58147e4f47427902b4c6157f900a150d8146a993cd952f2b6369a50b652d1c81` |
| `Staging/03_truncate_staging_template.sql` | `1,923` | `b29eda2877048f8dd6ae98fc99a059c15dcbddbf9b1e5b6a166776ba2e39b244` |
| `STAGING_SCHEMA.md` | `4,885` | `98330e64d61ac95d84b6c2c172b7dee1d74b710ac6855a35bd1b4aca47c46b60` |

**إجمالي الملفات داخل الأرشيف (`02_ETL_SSIS.zip`):** `54` ملفاً | **إجمالي الحجم غير المضغوط (`LF Bytes`):** `580,353` بايت (`02_ETL_SSIS/Documentation/DEPLOYMENT_MANIFEST.md` يُحفظ بجانب الأرشيف في المستودع ولا يدخل في عدّاد الحمولة).

---

## 2. متطلبات التشغيل المسبقة (`Pre-Requisites`)
1. **قاعدة البيانات والـ Provider:** SQL Server 2022 + `Microsoft OLE DB Driver for SQL Server (MSOLEDBSQL.1)` + `SQL Server Integration Services (SSIS)` (أو SSDT في Visual Studio 2022).
2. **متطلبات Python Fallback:** تنفيذ `pip install -r 02_ETL_SSIS/ETL_Python_Fallback/requirements.txt` (`pyodbc>=5.0.0`).
3. **تنفيذ سكربتات التهيئة بالترتيب قبل تشغيل الحزم:**
   - `01_DataWarehouse_SQL/DDL/01_create_database.sql` (مع مراعاة وجود مساحة قرص كافية لـ 10.65M صف في `StudentAnalytics_DW`).
   - `02_ETL_SSIS/Staging/01_create_staging_tables.sql` و `02_create_dimension_staging_tables.sql`.
   - `02_ETL_SSIS/Config/01_create_etl_log_table.sql` (جدول `dbo.ETL_Log` و `dbo.sp_LogETLEvent`).
   - `01_DataWarehouse_SQL/DDL/02_create_dimensions.sql`, `03_create_facts.sql`, `04_create_ml_predictions.sql`.
4. **متغيرات المشروع (`Project.params`):** ضبط `RawDataDirectory` و `SampleVleFilePath` (من العينة إلى `data/raw/studentVle.csv` الكامل) و `DW_ConnectionString`.
5. **التسليم والربط:** اتبع خطوات [README_ETL_Deployment.md](README_ETL_Deployment.md) لنشر `Deployment/StudentAnalytics_ETL.ispac` عبر `ISDeploymentWizard.exe` إلى `SSISDB` وتشغيل `Master_ETL_Orchestrator.dtsx`.

---

## 3. تقارير الجودة والمطابقة المرفقة
- تقرير إعادة التشغيل والتكامل (`BI-34` — على المستودع الرئيسي): [etl_rerun_test_report.md](https://github.com/mostafaelsonny/student-success-analytics/blob/develop/docs/etl_rerun_test_report.md)
- تقرير المطابقة الإحصائية 100% (`BI-43`): [ETL_Data_Reconciliation_Report.md](ETL_Data_Reconciliation_Report.md)
- قواعد القيم المفقودة والـ Idempotency (`BI-25`): [../Config/DerivedColumn_NullRules.md](../Config/DerivedColumn_NullRules.md)
