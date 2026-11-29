# 🧠 صياغة وتأطير مشكلة التنبؤ بالتعثر الأكاديمي المبكر (Machine Learning Problem Formulation)
## نظام ذكاء الأعمال والتحليلات التنبؤية لنجاح الطلاب — Student Success Analytics

| البيانات التعريفية | التفاصيل |
| :--- | :--- |
| **المستند:** | وثيقة صياغة مشكلة تعلم الآلة (ML Problem Formulation Document) |
| **المسار الهندسي:** | 04_Machine_Learning — Predictive Analytics Track |
| **المهندس المسؤول:** | **فيبرونيو (Febronio)** — Machine Learning & Predictive Engineer 🟣 |
| **تاريخ الاستحقاق:** | Day 1 — 28 نوفمبر 2026 (20:00 UTC) |
| **حالة الاعتماد:** | ✅ مسودة نهائية جاهزة للاعتماد والتكامل المؤسسي |
| **الأطراف المعنية بالتكامل:** | مصطفى (Team Leader) 🔴، منذر (SQL DW Architect) 🔵، روڤان (Power BI Specialist) 🟡، إبراهيم (Data Analyst) 🟢 |

---

## 1. 🎯 السياق الاستراتيجي والأثر المؤسسي (Strategic Objective & Impact)

تسعى الجامعات ومؤسسات التعليم العالي عالمياً إلى حل معضلة **تسرب ورسوب الطلاب (Student Attrition & Failure)**. في الأنظمة التقليدية، تأتي تقارير النتائج بعد انتهاء الفصل الدراسي أو الامتحانات النهائية (Post-Mortem Analysis)، مما يجعل التدخل لإنقاذ الطالب أمراً مستحيلاً بعد فوات الأوان.

### الهدف الاستراتيجي للنظام:
تأسيس **نظام إنذار أكاديمي مبكر (Early Warning Predictive System)** يحدد بدقة احتمالية تعثر الطالب أو انسحابه في **اليوم 28 من بداية الفصل الدراسي (Week 4)**، مما يمنح إدارة الكلية والمرشدين الأكاديميين **مهلة زمنية علاجية تقارب 8 أشهر كاملة** لتنفيذ خطط الدعم الأكاديمي، التواصل المباشر مع الطلاب، وتخفيض معدلات الفاقد التعليمي.

---

## 2. 📐 التأطير الرياضي للمشكلة (Mathematical Problem Definition)

### 2.1 نمط التعلم (Learning Paradigm)
- **نوع المسألة:** Supervised Binary Classification with Calibrated Probabilities.
- **وحدة الملاحظة (Unit of Analysis):** عملية تسجيل الطالب في مقرر وفصل دراسي محدد:
  $$\text{Enrollment Instance } i = (s, m, p)$$
  حيث $s$ هو معرف الطالب (`id_student`)، $m$ هو رمز المقرر (`code_module`)، و $p$ هو رمز الفصل الدراسي (`code_presentation`).

### 2.2 صياغة دالة التنبؤ (Prediction Function)
$$\hat{y}_i = P(\text{At-Risk}_i = 1 \mid \mathbf{X}_{i, t \le 28})$$
حيث:
- $\mathbf{X}_{i, t \le 28}$ هي مصفوفة الميزات المستخرجة حصراً حتى اليوم 28 من التقويم الدراسي.
- $\hat{y}_i \in [0, 1]$ هي احتمالية التعثر المحسوبة لكل تسجيل.

---

## 3. 🎯 تحليل وتوزيع المتغير التابع (`final_result`)

يحتوي جدول `studentInfo` في مجموعة بيانات OULAD على **32,593 عملية تسجيل** لـ **28,785 طالباً فريداً**.

### 3.1 التوزيع الفعلي للفئات الأربع الأصلية (Original 4 Classes)

| الفئة (`final_result`) | الوصف الأكاديمي | عدد التسجيلات | النسبة المئوية (%) | التصنيف الإداري |
| :--- | :--- | :---: | :---: | :---: |
| **Pass** | نجاح الطالب في المقرر واجتيازه | 12,361 | **37.93%** | آمن / ناجح (Safe) |
| **Withdrawn** | انسحاب الطالب من المقرر قبل الاكتمال | 10,156 | **31.16%** | متعثر / خطر (At-Risk) |
| **Fail** | استمرار الطالب ورسوبه في التقييمات/الامتحان | 7,052 | **21.64%** | متعثر / خطر (At-Risk) |
| **Distinction** | اجتياز المقرر بتفوق ومرتبة شرف | 3,024 | **9.28%** | آمن / ناجح (Safe) |
| **الإجمالي** | — | **32,593** | **100.00%** | — |

![Target Distribution](../04_Machine_Learning/reports/figures/target_distribution.png)

### 3.2 الصياغة الثنائية لنظام الإنذار المبكر (Binary Early Warning Target)

من المنظور الإداري للجامعة، يُعتبر الطالب الذي رسب أو انسحب حالة "فقد أكاديمي":
- **الفئة الإيجابية (Class 1 = At-Risk / متعثر):**
  $$\text{At-Risk} = \text{Fail} \cup \text{Withdrawn} = 7,052 + 10,156 = \mathbf{17,208 \text{ (52.80%)}}$$
- **الفئة السلبية (Class 0 = Successful / ناجح):**
  $$\text{Successful} = \text{Pass} \cup \text{Distinction} = 12,361 + 3,024 = \mathbf{15,385 \text{ (47.20%)}}$$

> **💡 ملاحظة إحصائية وتحليلية جوهرية:**
> تمثل الحالات غير الناجحة **52.80%** من إجمالي التسجيلات، وهو ما يطابق بدقة الدراسات المرجعية المنشورة حول OULAD (*Kuzilek et al., 2017*). البيانات شبه متوازنة طبيعياً (Near-Balanced Classes: 52.8% vs 47.2%)، مما يلغي الحاجة لتقنيات التوليد الاصطناعي العنيفة مثل SMOTE، ويجعل التركيز منصباً على معايرة الاحتماليات (Probability Calibration) وضبط عتبة القرار (Classification Threshold Tuning).

---

## 4. ⏱️ فلسفة نافذة اليوم 28 (The Day 28 Cutoff Philosophy)

### 4.1 لماذا اليوم 28 تحديداً؟ (Rationale & Evidence)
تم اختيار اليوم 28 (نهاية الأسبوع الرابع) كنقطة قطع زمنية ثابتة للأسباب المؤسسية والبياناتية التالية:

1. **النافذة العلاجية الفعالة (Actionable Intervention Runway):**
   - متوسط طول فصول OULAD يبلغ 268 يوماً (~9 أشهر).
   - التنبؤ في اليوم 28 يترك للإدارة والمرشد الأكاديمي **أكثر من 240 يوماً (8 أشهر كاملة)** للتواصل مع الطالب، تقديم ساعات مكتبية إضافية، وجلسات إرشادية قبل موعد الامتحانات النهائية.
2. **التحليل الزمني للانسحابات والرسوب:**
   - يوضح التحليل الإحصائي لـ 10,156 طالباً منسحباً:
     - **2,676 طالباً (26.35%):** انسحبوا قبل بداية المقرر (`date_unregistration < 0`).
     - **2,371 طالباً (23.35%):** انسحبوا خلال أول 28 يوماً من المقرر.
     - **5,016 طالباً (49.39%):** انسحبوا بعد اليوم 28!
     - **7,052 طالباً (100%):** من الراسبين لا يرسبون إلا بنهاية الفصل.
   - **الخلاصة:** **12,068 طالباً متعثراً (70.1% من إجمالي المتعثرين)** ما زالوا مقيدين ونشطين في النظام في اليوم 28 ويمكن إنقاذهم تماماً!

![Withdrawal Timing](../04_Machine_Learning/reports/figures/withdrawal_timing_day28.png)

### 4.2 النزاهة العلمية وانعدام تسرب البيانات الزمني (Strict Zero Temporal Data Leakage)
- **القاعدة الذهبية:** أي حدث، نقرة VLE، تسجيل تقييم، أو إلغاء قيد يحدث بعد اليوم 28 (`date > 28`) يُحظر حظراً تاماً تضمينه في تدريب النموذج.
- النموذج يحاكي تماماً بيئة الإنتاج الحقيقية: تشغيل التنبؤ في صباح اليوم 29 بناءً على تاريخ أول 28 يوماً فقط.

---

## 5. 🧱 مصفوفة الميزات المرشحة حتى اليوم 28 (Candidate Feature Matrix)

تم حصر الميزات المسموح بها في 4 مجموعات رئيسية تخلو تماماً من التسرب الزمني:

| المجموعة (Category) | اسم الميزة (Feature Name) | الوصف الهندسي والحسابي | مصدر البيانات |
| :--- | :--- | :--- | :--- |
| **البيانات الديموغرافية والاجتماعية** | `gender` | نوع الطالب (ذكر / أنثى) | `DimStudent` / `studentInfo` |
| | `age_band` | الفئة العمرية (0-35, 35-55, 55<=) | `DimStudent` / `studentInfo` |
| | `highest_education` | أعلى مؤهل علمي مسبق | `DimStudent` / `studentInfo` |
| | `imd_band` | مؤشر الحرمان الاجتماعي والمنطقة السكنية | `DimStudent` / `studentInfo` |
| | `disability` | وجود إعاقة مسجلة (Y / N) | `DimStudent` / `studentInfo` |
| **التاريخ الأكاديمي والعبء** | `studied_credits` | إجمالي الساعات/النقاط المعتمدة المسجلة في الفصل | `FactEnrollment` / `studentInfo` |
| | `num_of_prev_attempts` | عدد المحاولات السابقة لنفس المقرر (مؤشر تعثر تكراري) | `FactEnrollment` / `studentInfo` |
| **سلوك التسجيل والالتزام** | `days_registered_before_start` | عدد الأيام بين تسجيل الطالب وتاريخ بدء المقرر (`-date_registration`) | `studentRegistration` |
| | `is_late_registration` | مؤشر ثنائي للتسجيل المتأخر بعد بدء الدراسة (`date_registration > 0`) | `studentRegistration` |
| **التفاعل الرقمي المبكر (VLE)** | `clicks_before_day0` | عدد النقرات التحضيرية قبل انطلاق المقرر رسمياً | `FactStudentActivity` / `studentVle` |
| | `total_clicks_day28` | إجمالي النقرات التراكمية في أول 28 يوماً | `FactStudentActivity` / `studentVle` |
| | `active_days_day28` | عدد الأيام الفعلية التي دخل فيها الطالب على المنصة ($t \le 28$) | `FactStudentActivity` / `studentVle` |
| | `clicks_per_active_day` | كثافة التفاعل في أيام النشاط (`total_clicks / active_days`) | حساب مشتق |
| | `clicks_oucontent_day28` | نقرات قراءة المحتوى التعليمي والمذكرات | تفريغ نوع النشاط من `DimVle` |
| | `clicks_forumng_day28` | نقرات المشاركة في المنتديات الطلابية والنقاشات | تفريغ نوع النشاط من `DimVle` |
| | `clicks_quiz_day28` | التفاعل مع الاختبارات التدريبية القصيرة | تفريغ نوع النشاط من `DimVle` |
| | `clicks_homepage_day28` | الدخول إلى الصفحة الرئيسية للمقرر | تفريغ نوع النشاط من `DimVle` |
| **التقييمات المبكرة ($t \le 28$)** | `has_early_assessment` | هل المقرر يحتوي على تكليف مبكر مستحق $\le 28$؟ | `DimAssessment` / `assessments` |
| | `early_assessment_submitted` | هل قام الطالب بتسليم التكليف المبكر في موعده؟ | `FactStudentAssessment` |
| | `early_assessment_score` | درجة أول تكليف دراسي مسلّم (أو 0 في حال التخلف) | `FactStudentAssessment` |
| | `early_submission_delay` | فارق أيام التسليم مقارنة بالموعد النهائي | `FactStudentAssessment` |

---

## 6. 🧪 استراتيجية التحقق والتقييم (Validation & Metrics Strategy)

### 6.1 منع تسرب الهوية عبر الفصول (GroupKFold Student Split)
يوجد في OULAD طلاب يسجلون في أكثر من مقرر أو يكررون المقررات عبر الفصول:
- **القاعدة الصارمة:** استخدام `GroupKFold(n_splits=5, groups=studentInfo['id_student'])`.
- يُحظر تقسيم البيانات عشوائياً (Random Split)، لأن ظهور نفس الطالب في التدريب والاختبار يسبب تضخماً كاذباً في دقة النموذج (Identity Leakage).

### 6.2 مقاييس الأداء ونجم الشمال (North Star Metric)
في أنظمة الإنذار المبكر الأكاديمية:
- تكلفة **الخطأ من النوع الثاني (False Negative):** عدم رصد طالب متعثر مما يؤدي إلى رسوبه أو تسربه دون تدخل الإدارة = **تكلفة باهظة**.
- تكلفة **الخطأ من النوع الأول (False Positive):** توجيه دعم إضافي لطالب قادر على النجاح بمفرده = **تكلفة طفيفة ومقبولة**.

لذا فإن معايير القبول الصارمة للنموذج هي:
1. **Primary Metric (Recall for At-Risk):** $\text{Recall} \ge \mathbf{70.0\%}$ مع ضبط عتبة القرار عند $\tau = 0.40$.
2. **Secondary Metric (AUC-ROC):** $\text{AUC-ROC} \ge \mathbf{0.75}$.
3. **Interpretability:** توفير قيم SHAP لكل طالب لتفسير أسباب التنبؤ.

---

## 7. 🔗 مصفوفة التبعيات والتكامل بين أعضاء الفريق (Inter-Team Contracts)

لضمان تكامل خطوط الأنابيب البرمجية بين أعضاء الفريق، تم اعتماد العقود التقنية التالية:

```
[إبراهيم 🟢: قاموس البيانات وتفسير الأعمدة]
                 │
                 ▼
[فيبرونيو 🟣: صياغة المشكلة، نافذة اليوم 28، ونموذج ML]
        │                                  │
        ▼                                  ▼
[منذر 🔵: جداول DW ومخرجات التنبؤ]    [روڤان 🟡: واجهة Academic Risk في Power BI]
```

### 7.1 المدخلات المستلمة من باقي الأعضاء (Incoming Dependencies):
- **من إبراهيم (Ebrahim):**
  - تم استلام تأكيد معاني الحقول والمؤشرات وتوثيق حقول القيم المفقودة (حقل `imd_band` يعامل كفئة مستقلة، وحقل `date_unregistration` كعلامة انسحاب).
- **من مصطفى (Mostafa - Team Leader):**
  - اعتماد تعريف المتغير التابع الثنائي ($\text{Fail} + \text{Withdrawn}$) وتثبيت اليوم 28 كنقطة التنبؤ الرسمية للمشروع.

### 7.2 المخرجات المسلّمة إلى منذر (Handoff to Monzer Hassan — SQL DW Architect):
مطلوب من منذر تجهيز الأوبجكتس التالية داخل SQL Server:
1. **عرض الميزات (Feature View) باسم `vw_ML_StudentFeatures_Day28`:**
   - يجمع المقاييس حتى اليوم 28 فقط من جدول `FactStudentActivity` وجداول الأبعاد.
2. **جدول تخزين التوقعات باسم `FactStudentRiskPredictions` بالهيكل التالي:**
   ```sql
   CREATE TABLE FactStudentRiskPredictions (
       PredictionKey       INT IDENTITY(1,1) PRIMARY KEY,
       StudentKey          INT NOT NULL FOREIGN KEY REFERENCES DimStudent(StudentKey),
       CourseKey           INT NOT NULL FOREIGN KEY REFERENCES DimCourse(CourseKey),
       RiskProbability     DECIMAL(5, 4) NOT NULL,    -- احتمالية التعثر (0.0000 إلى 1.0000)
       RiskTier            VARCHAR(20) NOT NULL,      -- 'Critical Risk', 'Moderate Risk', 'Safe'
       RequiresIntervention BIT NOT NULL,             -- 1 إذا كان الاحتمال >= 0.40
       TopFeature1         VARCHAR(60) NULL,          -- العامل الأكبر تأثيراً عبر SHAP
       TopFeature2         VARCHAR(60) NULL,
       TopFeature3         VARCHAR(60) NULL,
       ModelVersion        VARCHAR(20) DEFAULT 'LGBM-Day28-v1',
       PredictionDate      DATE DEFAULT GETDATE()
   );
   ```

### 7.3 المخرجات المسلّمة إلى روڤان (Handoff to Rovan Rafaat — Power BI Specialist):
مطلوب من روڤان استخدام المخرجات التالية لتصميم **الصفحة 4: Early Warning & Academic Risk Console**:
- **قواعد تصنيف مستويات الخطورة (Risk Tiers):**
  - 🔴 **Critical Risk (خطر حرج):** الاحتمالية $\ge 70\%$ ⬅️ يتطلب اتصالاً هاتفياً وجلسة إرشاد إلزامية فورية.
  - 🟡 **Moderate Risk (خطر متوسط):** الاحتمالية بين $40\%$ و $69\%$ ⬅️ إرسال خطة دعم ومتابعة عبر البريد الإلكتروني.
  - 🟢 **Safe / Low Risk (آمن):** الاحتمالية $< 40\%$ ⬅️ المتابعة الأكاديمية الدورية العادية.
- **عناصر العرض التفاعلية:**
  - بطاقة مؤشر KPI لعدد ونسبة الطلاب الواقعين في دائرة الخطر الحرج.
  - مصفوفة الطلاب المرتبة تنازلياً حسب احتمالية الخطر مع إظهار العوامل المسببة (Top Risk Drivers).
  - إمكانية التصفية بالمقرر (`code_module`)، الفصل الدراسي (`code_presentation`)، والفئة الديموغرافية.

---

## 8. 🏁 معايير القبول ومصفوفة الإنجاز (Definition of Done)

- [x] تأسيس بيئة بايثون الافتراضية بنجاح وتثبيت كافة المكتبات (`pandas`, `numpy`, `scikit-learn`, `lightgbm`, `xgboost`, `matplotlib`, `seaborn`, `shap`, `sqlalchemy`, `pyodbc`, `ipykernel`).
- [x] قراءة وفحص ملفات OULAD ومعالجة القيم المفقودة والرموز الخاصة (`?`).
- [x] تحليل وتوثيق توزيع المتغير المستهدف `final_result` وحساب نسب الفئات بدقة (Pass: 37.93%, Distinction: 9.28%, Fail: 21.64%, Withdrawn: 31.16%, At-Risk: 52.80%).
- [x] صياغة مسألة التنبؤ المبكر (Early Warning) وتثبيت نقطة القطع عند اليوم 28 بالبراهين الإحصائية.
- [x] إعداد وتوليد الـ Jupyter Notebook الاستكشافي الكامل `notebooks/01_data_exploration.ipynb`.
- [x] توثيق العقود الهندسية المشتركة مع منذر وروڤان وإبراهيم ومصطفى.
