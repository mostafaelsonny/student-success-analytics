# 🎓 Student Success Analytics — BI & Early Warning Predictive System

[![Trello Board](https://img.shields.io/badge/Trello-Board%20Active-0079BF?style=for-the-badge&logo=trello&logoColor=white)](https://trello.com/b/goOPhJgz/student-success-analytics-bi-predictive-system)
[![Architecture](https://img.shields.io/badge/Architecture-Star%20Schema%20DW-0284c7?style=for-the-badge&logo=microsoftsqlserver&logoColor=white)](01_DataWarehouse_SQL/)
[![ETL Pipeline](https://img.shields.io/badge/ETL-SSIS%20High%20Throughput-f59e0b?style=for-the-badge)](02_ETL_SSIS/)
[![Dashboard](https://img.shields.io/badge/BI-Power%20BI%204--Pages-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](03_PowerBI_Dashboard/)
[![ML Predictive](https://img.shields.io/badge/AI-LightGBM%20Day%2028-8b5cf6?style=for-the-badge&logo=python&logoColor=white)](04_Machine_Learning/)
[![License](https://img.shields.io/badge/Academic-Faculty%20Project-10b981?style=for-the-badge)](LICENSE)

> **نظام مؤسسي متكامل لذكاء الأعمال والتحليلات التنبؤية لدعم اتخاذ القرار الأكاديمي، خفض معدلات تسرب الطلاب، والتدخل العلاجي المبكر في اليوم 28 من الفصل الدراسي.**  
> مبني على بيانات الجامعة المفتوحة الافتراضية (**OULAD: 32,593 عملية تسجيل و 10.65M تفاعل رقمي**).

---

## 🏛️ برج مراقبة قائد المشروع (Team Leader Command Center)
تم تطوير لوحة تحكم تفاعلية متكاملة لإدارة أوركسترا الفريق ومراقبة خطوط الأنابيب والتسليمات اليومية:
👉 **[فتح برج مراقبة المشروع محلياً](docs/Team_Leader_Command_Center.html)**

---

## 👥 فريق العمل وتوزيع الأدوار (Core Team & Roles)

| م | المهندس (Engineer) | الدور الفني والمسؤولية (Role) | المسار (Track) | اللون في Trello |
| :-: | :--- | :--- | :--- | :---: |
| 👑 | **مصطفى السني (Mostafa Elsonny)** | **Team Leader & Integration Manager** | الإدارة الفنية وحوكمة المستودع والتكامل الشامل | 🔴 أحمر (Red) |
| 🗄️ | **منذر حسن (Monzer Hassan)** | **SQL Server & Data Warehouse Architect** | تصميم نموذج النجمة (Star Schema) وفهارس Columnstore | 🔵 أزرق (Blue) |
| 🔄 | **آية (Aya)** | **SSIS & ETL Pipeline Engineer** | خطوط الأنابيب السريعة وضخ الـ 10.6M سجل ومعالجة الأخطاء | 🟠 برتقالي (Orange) |
| 📊 | **روڤان رفعت (Rovan Rafaat)** | **Power BI Developer & DAX Specialist** | تصميم الصفحات الأربع، نمذجة العلاقات، ومعادلات DAX | 🟡 أصفر (Yellow) |
| 🧠 | **فيبرونيو (Febronio)** | **Machine Learning & Predictive Engineer** | نموذج التنبؤ المبكر (Day 28 Cutoff) وتفسير قرارات SHAP | 🟣 بنفسجي (Purple) |
| 📝 | **إبراهيم (Ebrahim)** | **Data Profiling, Analyst & Documentation** | استكشاف البيانات، قاموس البيانات، وصياغة التقرير الشامل | 🟢 أخضر (Green) |

---

## 📐 المعمارية الهندسية للمشروع (System Architecture)

```
[ Raw OULAD CSVs ] ──> (32,593 Enrollments & 10,655,280 VLE Clicks)
        │
        ▼
[ SSIS High-Throughput Pipeline ] ──> (Fast Load, 50MB Buffers, Derived Columns, Logging)
        │
        ▼
[ SQL Server 2022 Enterprise DW ] ──> (Star Schema: DimStudent, DimCourse, DimAssessment, DimVle)
        │                             (Facts: FactEnrollment, FactStudentAssessment, FactStudentActivity)
        │                             (Clustered Columnstore Indexes for 10x Vectorized Compression)
        ├───┬────────────────────────────────────────────────────────┐
        │   │                                                        │
        │   ▼                                                        ▼
        │ [ Machine Learning Engine (Day 28) ]        [ Power BI Executive Dashboard ]
        │   • Strict Zero Data Leakage                   • Page 1: Executive KPI & Demographics
        │   • GroupKFold Student Split                   • Page 2: VLE Digital Engagement
        │   • LightGBM / XGBoost Regressors              • Page 3: Assessment Milestones
        │   • Recall > 70% & SHAP Interpretability       • Page 4: Early Warning Console
        │       │                                                    ▲
        └───────┴────────────────────────────────────────────────────┘
```

---

## 🔒 سياسة الفروع والحوكمة (Strict Git Branching Policy)

لحماية النظام من أي تعارضات أو كسر في خطوط الأنابيب، تطبق القواعد الإلزامية التالية:

1. **فرع `main` محمي بالكامل:**
   - الدفع المباشر (Direct Push) محظور نهائياً.
   - الشخص الوحيد المخول بالدمج على `main` هو قائد المشروع **مصطفى (Mostafa Elsonny)** فقط.
2. **فرع `develop` للتطوير التكاملي اليومي:**
   - كافة طلبات السحب (PRs) للأعضاء تستهدف حصراً فرع `develop`.
3. **تسمية الفروع المعيارية:**
   - `feature/sql-dw-<task-id>` (منذر)
   - `feature/etl-ssis-<task-id>` (آية)
   - `feature/pbi-dax-<task-id>` (روڤان)
   - `feature/ml-<task-id>` (فيبرونيو)
   - `feature/docs-<task-id>` (إبراهيم)
   - `feature/mgmt-<task-id>` (مصطفى)

اقرأ التفاصيل الكاملة في: **[CONTRIBUTING.md](CONTRIBUTING.md)**.

---

## 🗂️ هيكل المستودع المنظم (Repository Directory Layout)

```text
├── .github/                      # إجراءات الحوكمة وأتمتة الـ CI ونماذج الـ PR
├── 01_DataWarehouse_SQL/         # سكربتات قاعدة البيانات، نموذج النجمة، والفهارس (Monzer)
├── 02_ETL_SSIS/                  # حزم الـ SSIS، جداول الـ Staging، وإعدادات التحميل (Aya)
├── 03_PowerBI_Dashboard/         # لوحات Power BI الأربع، قوالب الألوان، ومقاييس DAX (Rovan)
├── 04_Machine_Learning/          # أكواد بايثون لنمذجة اليوم 28 وتفسير SHAP (Febronio)
├── 05_Documentation_Report/      # قاموس البيانات، قواعد التدخل، ومسودات التقرير (Ebrahim)
├── data/                         # عينات البيانات وإرشادات الملفات المليونية
│   ├── raw/                      # ملفات OULAD الأصلية على جهازك المحلي
│   └── samples/                  # عينة 10,000 سجل للاختبار الفوري
├── docs/                         # مواصفات المشروع، دليل التفاصيل، وبرج المراقبة
├── CONTRIBUTING.md               # دليل وقواعد المساهمة الصارمة
└── README.md                     # التوثيق الشامل للمشروع
```

---

## 🚀 دليل البدء السريع لأعضاء الفريق (Getting Started)

### 1. استنساخ المستودع (Clone)
```bash
git clone https://github.com/mostafaelsonny/Student-Success-Analytics-BI-Predictive-System.git
cd Student-Success-Analytics-BI-Predictive-System
```

### 2. التبديل إلى فرع `develop` وإنشاء فرعك الخاص
```bash
git checkout develop
git checkout -b feature/<your-track>-BI-XX-<task-name>
```

### 3. تهيئة بيئة بايثون لمهندس الـ ML
```bash
cd 04_Machine_Learning
python -m venv venv
venv\Scripts\activate   # وعلى لينكس: source venv/bin/activate
pip install -r requirements.txt
```

### 4. تهيئة قاعدة البيانات لمهندس الـ DW
قم بتنفيذ السكربتات بالترتيب التالي داخل SSMS:
1. `01_DataWarehouse_SQL/DDL/01_create_database.sql`
2. `01_DataWarehouse_SQL/DDL/02_create_dimensions.sql`
3. `01_DataWarehouse_SQL/DDL/03_create_facts.sql`

---

## 🎯 لوحة متابعة المهام (Trello Board)
كافة المهام اليومية الـ 55 لخطة الـ 10 أيام مفهرسة ومتابعة لحظياً عبر تريلو:  
👉 **[لوحة Trello الرسمية للمشروع](https://trello.com/b/goOPhJgz/student-success-analytics-bi-predictive-system)**
