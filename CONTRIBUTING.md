# 📜 سياسة المساهمة وإدارة الفروع (Git Contribution & Branching Strategy)

مرحباً بك في مستودع مشروع **Student Success Analytics — BI & Predictive System**.
لضمان أعلى معايير الجودة والتكامل الهندسي بدون أي تعارضات (Merge Conflicts) أو تلف في خطوط الأنابيب، يلتزم **كافة أعضاء الفريق** بهذه السياسة الصارمة دون أي استثناء.

---

## 🔒 1. القواعد الذهبية للفروع (Golden Rules)

1. **فرع `main` محمي تماماً (Strictly Protected):**
   - **يُحظر منعاً باتاً الدفع المباشر (Direct Push) إلى فرع `main`.**
   - الشخص الوحيد المخول بالدمج (Merge) على فرع `main` هو قائد المشروع **مصطفى (Mostafa Elsonny)** فقط.
   - فرع `main` يحتوي حصراً على الإصدارات الإنتاجية الجاهزة للتسليم (Production Releases).

2. **فرع `develop` هو الفرع الأساسي للتطوير اليومي (Integration Trunk):**
   - كافة طلبات السحب (Pull Requests) يجب أن تستهدف فرع `develop` وليس `main`.
   - يتم اختبار وتكامل عمل الأعضاء على `develop` أولاً قبل الانتقال إلى `main`.

3. **العمل الفردي على الفروع المخصصة (Feature Branching):**
   - يعمل كل عضو حصراً داخل فرعه الفرعي المتفرع من `develop`.
   - لا يجوز لأي عضو العمل مباشرة على `develop` أو فرع زميله.

---

## 🌿 2. اتفاقية تسمية الفروع (Branch Naming Conventions)

يجب تسمية الفروع وفق الصيغة الموحدة التالية:
`feature/<track>-<task-id>-<short-description>`

| المسار والمسؤول | بادئة الفرع (Prefix) | مثال لتسمية الفرع |
| :--- | :--- | :--- |
| **مصطفى (Mostafa)** | `feature/mgmt-` | `feature/mgmt-BI-06-repo-governance` |
| **منذر (Monzer)** | `feature/sql-dw-` | `feature/sql-dw-BI-09-create-dimensions` |
| **آية (Aya)** | `feature/etl-ssis-` | `feature/etl-ssis-BI-08-dimension-pipelines` |
| **روڤان (Rovan)** | `feature/pbi-dax-` | `feature/pbi-dax-BI-22-kpi-page1` |
| **فيبرونيو (Febronio)** | `feature/ml-` | `feature/ml-BI-29-lightgbm-model` |
| **إبراهيم (Ebrahim)** | `feature/docs-` | `feature/docs-BI-07-data-dictionary` |
| **إصلاح الأخطاء (Hotfix)** | `hotfix/<track>-` | `hotfix/sql-dw-fix-orphan-keys` |

---

## 🔄 3. دورة حياة المهمة خطوة بخطوة (Step-by-Step Workflow)

### الخطوة 1: تحديث فرع develop محلياً
```bash
git checkout develop
git pull origin develop
```

### الخطوة 2: إنشاء فرع المهمة الجديد
```bash
git checkout -b feature/sql-dw-BI-09-create-dimensions
```

### الخطوة 3: كتابة الأكواد والاختبار المحلي
تأكد من اختبار الكود والتأكد من عدم كسر أي أجزاء أخرى قبل عمل Commit.

### الخطوة 4: الالتزام برسائل Commit معيارية (Conventional Commits)
```bash
git add .
git commit -m "feat(dw): create DimStudent and DimCourse tables [BI-09]"
```

### الخطوة 5: رفع الفرع إلى GitHub
```bash
git push -u origin feature/sql-dw-BI-09-create-dimensions
```

### الخطوة 6: فتح Pull Request إلى `develop`
- افتح PR مستهدفاً فرع **`develop`**.
- املأ نموذج الـ PR بالكامل (رابط مهمة Trello، التغييرات، نتائج الاختبارات).
- اطلب مراجعة العضو المرتبط بك + مصطفى (Team Leader).

---

## ✅ 4. معايير قبول الـ PR (Definition of Done)

قبل اعتماد أي PR:
1. أن يجتاز الكود فحص الـ CI Pipeline بدون أخطاء.
2. تطابق الأرقام والأسماء مع قاموس البيانات المعتمد.
3. عدم وجود أي ملفات زائدة أو ملفات بيانات ضخمة (> 50MB).
4. موافقة قائد المشروع (Mostafa).
