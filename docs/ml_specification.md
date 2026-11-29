# 📘 وثيقة مواصفات النموذج والخصائص التنبؤية (Machine Learning & Feature Engineering Specification)
## نظام ذكاء الأعمال والتحليلات التنبؤية لنجاح الطلاب — Student Success Analytics

| البيانات التعريفية | التفاصيل المعتمدة |
| :--- | :--- |
| **المستند:** | وثيقة مواصفات النموذج والخصائص (ML & Feature Engineering Specification) |
| **المسار الهندسي:** | 04_Machine_Learning — Predictive Analytics Track |
| **المهندس المسؤول:** | **فيبرونيا (Febronio)** — Machine Learning Engineer 🟣 |
| **تاريخ الاستحقاق:** | Day 2 — 29 نوفمبر 2026 (20:00 UTC) |
| **كود المهمة المؤسسية:** | **BI-11** (وفق مصفوفة مهام الفريق ومركز قيادة قائد المشروع) |
| **حالة الاعتماد:** | ✅ معتمد رسمياً ومُسلّم لفرق SQL DW و BI و Documentation |
| **الأطراف المعنية بالتكامل:** | مصطفى (Team Leader) 🔴، منذر (SQL DW Architect) 🔵، إبراهيم (Data Profiling & Report) 🟢، روڤان (Power BI Specialist) 🟡 |

---

## 1. 🎯 السياق الاستراتيجي والأثر الأكاديمي (Strategic Objective & Impact)

تهدف هذه الوثيقة إلى وضع الأساس العلمي والتقني الصارم لنموذج التنبؤ بالتعثر الأكاديمي المبكر (Early Warning Predictive Model) لمقررات الجامعة المفتوحة (OULAD).

يعاني التعليم الجامعي والمفتوح عالمياً من فجوة التقييم المتأخر (Post-Mortem Analysis)؛ حيث تظهر تقارير النتائج بعد انتهاء الفصل الدراسي حين يستحيل إنقاذ الطالب. من هنا، جاء قرار بناء نظام تنبؤ عند **نهاية الأسبوع الرابع (اليوم 28 من انطلاق المقرر)**، بما يوفر نافذة تدخل علاجي (Actionable Runway) تمتد لأكثر من **240 يوماً (~8 أشهر كاملة)** لتقديم الدعم التوجيهي، وحصص التقوية، والتواصل الإرشادي المباشر قبل الاختبارات النهائية.

لتحقيق هذا الهدف بنزاهة علمية مطلقة، تقر هذه الوثيقة:
1. **الاعتماد الرسمي للمتغير المستهدف الثنائي (Binary Target Formulation).**
2. **التثبيت النهائي لنقطة القطع الزمني عند اليوم 28 (Early Prediction Cutoff = Day 28).**
3. **ميثاق وضوابط منع تسرب البيانات الزمني والهيكلي تماماً (Strict Zero Data Leakage Policy).**
4. **القاموس الشامل والمعياري للخصائص المسموح بها والمستخرجة حصراً حتى اليوم 28.**
5. **عقود التكامل الهندسي مع باقي أعضاء الفريق (Monzer, Ebrahim, Rovan, Mostafa).**

---

## 2. 🎯 اعتماد المتغير المستهدف (Target Formulation)

### 2.1 التوزيع الفعلي للفئات الأربع في مجموعة بيانات OULAD
يحتوي جدول `studentInfo` على **32,593 عملية تسجيل طلابية** موزعة عبر 7 مقررات و22 فصلاً دراسياً على النحو التالي:

| الفئة الأصلية (`final_result`) | الوصف الأكاديمي | عدد التسجيلات | النسبة المئوية (%) | التصنيف التشغيلي |
| :--- | :--- | :---: | :---: | :---: |
| **Pass** | نجاح الطالب واجتيازه للمقرر الدراسي | 12,361 | **37.93%** | آمن / ناجح (Successful) |
| **Withdrawn** | انسحاب الطالب وإلغاء تسجيله قبل إتمام المقرر | 10,156 | **31.16%** | متعثر / في خطر (At-Risk) |
| **Fail** | استمرار الطالب حتى النهاية ورسوبه في التقييمات | 7,052 | **21.64%** | متعثر / في خطر (At-Risk) |
| **Distinction** | اجتياز المقرر بتفوق استثنائي ومرتبة شرف | 3,024 | **9.28%** | آمن / ناجح (Successful) |
| **الإجمالي (Total Enrollments)** | — | **32,593** | **100.00%** | — |

---

### 2.2 الصياغة الثنائية المعتمدة لنظام الإنذار المبكر (Binary Formulation)

من المنظور المؤسسي لإدارة الجامعة وقطاع شؤون الطلاب، يُعتبر كل من **الرسوب (Fail)** و**الانسحاب (Withdrawn)** حالة **فقد أكاديمي (Academic Loss & Attrition)** تتطلب تدخلاً مسبقاً وتخصيصاً لموارد الإرشاد الأكاديمي. بناءً عليه، تم اعتماد دمج الفئات ثنائياً وفق المعادلة:

$$\text{Target}_i = 
\begin{cases} 
1 & \text{إذا كان } \text{final\_result}_i \in \{\text{'Fail'}, \text{'Withdrawn'}\} \quad \text{(At-Risk / Unsuccessful)} \\
0 & \text{إذا كان } \text{final\_result}_i \in \{\text{'Pass'}, \text{'Distinction'}\} \quad \text{(Successful)}
\end{cases}$$

#### الإحصائيات الرسمية للـ Target الثنائي:
- **الفئة 1 (At-Risk / متعثر):** $7,052 + 10,156 = \mathbf{17,208}$ حالة بنسبة **52.80%**.
- **الفئة 0 (Successful / ناجح):** $12,361 + 3,024 = \mathbf{15,385}$ حالة بنسبة **47.20%**.

```
┌────────────────────────────────────────────────────────────────────────┐
│             إجمالي التسجيلات في OULAD: 32,593 تسجيل                    │
├───────────────────────────────────┬────────────────────────────────────┤
│   الفئة 1: At-Risk (52.80%)       │   الفئة 0: Successful (47.20%)     │
│   17,208 طالب متعثر              │   15,385 طالب ناجح                 │
├─────────────────┬─────────────────┼──────────────────┬─────────────────┤
│ Fail: 7,052     │ Withdrawn: 10,156│ Pass: 12,361     │ Distinction: 3,024│
│ (21.64%)        │ (31.16%)        │ (37.93%)         │ (9.28%)         │
└─────────────────┴─────────────────┴──────────────────┴─────────────────┘
```

#### 💡 الدلالات الإحصائية والهندسية لهذا التوزيع:
1. **توازن طبيعي ممتاز للبيانات (Near-Balanced Distribution):** النسبة (52.8% مقابل 47.2%) تجعل المشكلة متوازنة طبيعياً، مما **يُلغي تماماً الحاجة لتقنيات التوليد الاصطناعي (مثل SMOTE أو ADASYN)** التي قد تسبب تشويشاً وتزويراً في أنماط السلوك الحقيقي للطلاب.
2. **الاحتفاظ بالقيم الأصلية في التحليل الوصفي ومستودع البيانات:** 
   - يتم الاحتفاظ بحقل `final_result` الأصلي بجميع قيمه الأربع داخل جداول البُعد `DimStudent` وعروض التقارير الوصفية لتمكين روڤان وإبراهيم من إجراء تحليلات دقيقة لكل فئة فرعية.
   - يتم تخصيص الحقل المشتق `IsAtRisk` أو `target_at_risk` كقيمة رقمية ثنائية (0 أو 1) حصراً لتدريب نماذج تعلم الآلة وتغذية لوحة الإنذار المبكر.

---

## 3. ⏱️ تثبيت نقطة التنبؤ المبكر (Early Prediction Cutoff = Day 28)

### 3.1 تعريف نقطة القطع الزمني
يتم إغلاق نافذة الملاحظة وجمع البيانات للنموذج عند **نهاية اليوم 28 من بداية التدريس الرسمي للمقرر** ($t \le 28$).
- يُعرّف اليوم $t = 0$ في مجموعة بيانات OULAD بأنه **اليوم الرسمي لانطلاق الفصل الدراسي** (`presentation start date`).
- الأيام السالبة ($t < 0$) تمثل فترة ما قبل بدء الدراسة (Pre-Course Registration & VLE Preparation Window).
- يُسمح للنموذج بقراءة كافة الأحداث والسلوكيات التي وقعت في الفترة الزمنية: $t \in [-\infty, +28]$.

---

### 3.2 البراهين الإحصائية والعملية لاعتماد اليوم 28
تم إخضاع هذا الاختيار لدراسة تحليلية مكثفة بالتعاون مع محلل البيانات (إبراهيم) للتأكد من ملاءمته للواقع الأكاديمي:

1. **النافذة الزمنية المتبقية للعلاج الأكاديمي (Actionable Runway):**
   - متوسط مدة الفصول الدراسية في OULAD هو **268 يوماً** (~9 أشهر).
   - إطلاق التنبؤ في صباح اليوم 29 يمنح المرشد الأكاديمي وإدارة الجامعة **240 يوماً كاملة (~8 أشهر)** للتواصل الشخصي مع الطالب، تقديم ساعات مكتبية، وإعادة توجيهه قبل مواعيد الامتحانات النهائية.
2. **تحليل مواعيد انسحاب الطلاب (Withdrawal Dynamics Analysis):**
   - من بين **10,156 طالباً منسحباً**:
     - **2,676 طالباً (26.35%):** ألغوا تسجيلهم قبل بداية المقرر رسمياً ($date\_unregistration < 0$). هؤلاء لا يملكون أي تفاعل دراسي فعلي.
     - **2,371 طالباً (23.35%):** انسحبوا خلال الأسابيع الأربعة الأولى ($0 \le date\_unregistration \le 28$).
     - **5,016 طالباً (49.39%):** استمروا وسحبوا بعد اليوم 28!
     - **7,052 طالباً (100%):** من الراسبين أكملوا الفصل ورسبوا في النهاية!
   - **الخلاصة الإحصائية الحاسمة:** **12,068 طالباً متعثراً (70.13% من إجمالي الفئة المستهدفة At-Risk)** ما زالوا مقيدين ومنخرطين في النظام في اليوم 28 ويمكن إنقاذهم وتعديل مسارهم بالكامل!

---

## 4. 🛡️ ميثاق وسياسة منع تسرب البيانات الصارمة (Strict Zero Data Leakage Policy)

يُعد تسرب البيانات (Data Leakage) أكبر مهدد لمصداقية نماذج تعلم الآلة في أنظمة تحليلات التعلم (Learning Analytics). إذا سُمح للنموذج بالاطلاع على أي معلومة تنتمي لما بعد اليوم 28، سيعطي دقة وهمية (Over-Optimistic Metrics) تفشل فشلاً ذريعاً عند النشر الفعلي.

تعتمد هذه السياسة 5 ضوابط حديدية إلزامية:

```
                  ┌────────────────────────────────────────────────────────┐
                  │          نقطة القطع الزمني: نهاية اليوم 28            │
                  └──────────────────────────┬─────────────────────────────┘
                                             │
         مسموح ومُعتمد (Past & Present)     │     محظور وممنوع تماماً (Future Leakage)
        ─────────────────────────────────────┼────────────────────────────────────────
         ✔ تفاعلات المنصة: t <= 28           │     ❌ أي نقرة VLE: date > 28
         ✔ التقييمات المستحقة: due <= 28     │     ❌ أي تقييم موعده: due > 28
         ✔ تسليمات التقييمات: submit <= 28   │     ❌ أي تسليم تم: submit > 28
         ✔ بيانات الطالب وتاريخه السابق      │     ❌ حقل تاريخ الانسحاب date_unregistration
         ✔ الساعات والتسجيل المسبق           │     ❌ خلط نفس الطالب بين Train و Test
```

### الضابط 1: حظر أي تفاعل على المنصة بعد اليوم 28 (VLE Activity Boundary)
- **القاعدة:** يُحظر استخدام أي سجل من جدول `studentVle` يحمل $date > 28$.
- **التنفيذ البرمجي:** تصفية مسبقة عبر:
  ```python
  student_vle_filtered = student_vle[student_vle['date'] <= 28]
  ```
- **التنفيذ في SQL Server (من قِبل منذر):**
  ```sql
  WHERE v.date <= 28
  ```

### الضابط 2: حظر التقييمات المستقبلية والتسليمات المتأخرة (Assessment Boundary)
- **القاعدة 1 (التقييمات المجدولة):** يُحظر تضمين أي تكليف أو امتحان تاريخ استحقاقه الرسمي يتجاوز اليوم 28 ($assessments.date > 28$).
- **القاعدة 2 (تسليمات الطلاب):** يُحظر احتساب أي تسليم قام به الطالب بعد اليوم 28 ($studentAssessment.date\_submitted > 28$). إذا كان التكليف مستحقاً في اليوم 20 ولم يسلمه الطالب بحلول اليوم 28، يُعامل الطالب كـ "متخلف عن التسليم" ($score = 0$, $is\_submitted = 0$) حتى لو قام بتسليمه متأخراً في اليوم 35!

### الضابط 3: حظر تسرب المتغير التابع وتاريخ الانسحاب (Target & Unregistration Leakage)
- **القاعدة:** يُحظر تضمين الحقل `date_unregistration` كخاصية (Feature) داخل مصفوفة التدريب نهائياً.
- **التبرير العلمي:** وجود قيمة في `date_unregistration` يعني حتمياً وبنسبة 100% أن الطالب من فئة `Withdrawn` (وهي فئة فرعية من `At-Risk`). تضمين هذا العمود يمثل تسرباً فادحاً للمتغير التابع (Direct Label Leakage) يجعل النموذج يحفظ العمود بدلاً من تعلم الأنماط السلوكية الحقيقية.
- **التنفيذ:** يتم حذف `date_unregistration` و `final_result` من مصفوفة الإدخال $\mathbf{X}$ فوراً بعد إنشاء المتغير التابع $\mathbf{y}$.

### الضابط 4: منع تسرب هوية الطلاب عبر الفصول والمقررات (Identity Leakage via GroupKFold)
- **القاعدة:** في OULAD، يقوم بعض الطلاب بالتسجيل في أكثر من مقرر دراسي أو إعادة المقررات في فصول لاحقة (28,785 طالباً فريداً يملكون 32,593 تسجيلاً).
- **التنفيذ الإلزامي:** يُحظر التقسيم العشوائي البسيط (Random Train-Test Split). التقسيم المعتمد حصراً هو:
  ```python
  from sklearn.model_selection import GroupKFold
  gkf = GroupKFold(n_splits=5)
  splits = gkf.split(X, y, groups=df['id_student'])
  ```
  هذا يضمن أن جميع تسجيلات الطالب الواحد تتواجد حصراً إما داخل مجموعة التدريب أو داخل مجموعة الاختبار، مما يقيس قدرة النموذج على التعميم على طلاب جدد تماماً.

### الضابط 5: العزل الهيكلي في خطوط الأنابيب (ETL & SQL Separation)
- إنشاء View مخصص داخل قاعدة البيانات باسم `vw_ML_StudentFeatures_Day28` يطبق هذه العوازل برمجياً على مستوى محرك البيانات، بحيث لا تستطيع أي مرحلة لاحقة الوصول إلى بيانات ما بعد اليوم 28 عن طريق الخطأ.

---

## 5. 🧱 القاموس الشامل للخصائص المعتمدة (Approved Feature Catalog)

تم تحديد **29 خاصية (Features)** مسموح بها رسمياً، مصنفة في 5 مجموعات دلالية:

### المجموعة 1: البيانات الديموغرافية والاجتماعية (Demographics & Background)
| اسم الخاصية (Feature) | النوع (Data Type) | المصدر الأصلي | الوصف والقاعدة الحسابية | استراتيجية معالجة القيم المفقودة |
| :--- | :--- | :--- | :--- | :--- |
| `gender` | فئوي (Binary) | `studentInfo.gender` | نوع الطالب (`M` أو `F`). | لا توجد قيم مفقودة (0 NaN). |
| `age_band` | ترتيبي (Ordinal) | `studentInfo.age_band` | الفئة العمرية (`0-35`, `35-55`, `55<=`). | لا توجد قيم مفقودة (0 NaN). |
| `highest_education` | ترتيبي (Ordinal) | `studentInfo.highest_education` | المؤهل التعليمي السابق للطالب (5 مستويات: No Formal, Lower Than A Level, A Level, HE Qualification, Post Graduate). | لا توجد قيم مفقودة (0 NaN). |
| `imd_band` | فئوي (Categorical) | `studentInfo.imd_band` | مؤشر الحرمان الجغرافي والاقتصادي للمنطقة (عشريات: 0-10% حتى 90-100%). | 1,111 قيمة مفقودة (~3.4%)، تُعامل كفئة مستقلة تسمى `'Missing'`. |
| `region` | فئوي (Nominal) | `studentInfo.region` | المنطقة الجغرافية بالمملكة المتحدة (13 منطقة). | لا توجد قيم مفقودة. |
| `disability` | ثنائي (Binary) | `studentInfo.disability` | وجود إعاقة مسجلة لدى الطالب (`Y` = 1, `N` = 0). | لا توجد قيم مفقودة (0 NaN). |

---

### المجموعة 2: التاريخ الأكاديمي وسلوك التسجيل (Academic Burden & Registration Behavior)
| اسم الخاصية (Feature) | النوع (Data Type) | المصدر الأصلي | الوصف والقاعدة الحسابية | استراتيجية معالجة القيم المفقودة |
| :--- | :--- | :--- | :--- | :--- |
| `num_of_prev_attempts` | رقمي صحيح (Int) | `studentInfo.num_of_prev_attempts` | عدد المحاولات السابقة لنفس المقرر (مؤشر مباشر على التعثر التكراري). | القيمة الافتراضية 0. |
| `studied_credits` | رقمي صحيح (Int) | `studentInfo.studied_credits` | إجمالي الساعات/النقاط المعتمدة المسجلة في الفصل (يقيس العبء الدراسي). | لا توجد قيم مفقودة. |
| `days_registered_before_start` | رقمي مستمر (Float) | `studentRegistration.date_registration` | فارق الأيام بين التسجيل وبدء الفصل: $$-date\_registration$$. (القيمة الموجبة = تسجيل مبكر). | تعويض القيمة المفقودة بالوسيط (Median = 57 يوماً). |
| `is_late_registration` | ثنائي (Binary) | `studentRegistration.date_registration` | مؤشر على التسجيل المتأخر بعد انطلاق الدراسة: $$\mathbb{I}(date\_registration > 0)$$. | القيمة 0 (تسجيل في الموعد أو قبله). |

---

### المجموعة 3: تفاعل المنصة الإجمالي والنشاط المبكر ($t \le 28$) (VLE Engagement)
| اسم الخاصية (Feature) | النوع (Data Type) | المصدر الأصلي | الوصف والقاعدة الحسابية | استراتيجية معالجة القيم المفقودة |
| :--- | :--- | :--- | :--- | :--- |
| `clicks_before_day0` | رقمي صحيح (Int) | `studentVle (date < 0)` | إجمالي النقرات التحضيرية قبل بدء التدريس الرسمي. | القيمة 0 للطلاب غير المتفاعلين. |
| `total_clicks_day28` | رقمي صحيح (Int) | `studentVle (date <= 28)` | إجمالي النقرات التراكمية من التسجيل وحتى نهاية اليوم 28. | القيمة 0 للطلاب غير المتفاعلين. |
| `active_days_day28` | رقمي صحيح (Int) | `studentVle (date <= 28)` | عدد الأيام الفريدة المنفصلة التي دخل فيها الطالب وسجل نشاطاً ($t \le 28$). | القيمة 0 لمن لم يدخل المنصة. |
| `clicks_per_active_day` | رقمي مستمر (Float) | مشتق | كثافة التفاعل في أيام النشاط: $$total\_clicks / active\_days$$. | القيمة 0 إذا كان $active\_days = 0$. |
| `days_since_last_click` | رقمي مستمر (Float) | `studentVle (date <= 28)` | حداثة التفاعل في اليوم 28: $$28 - \max(date)$$. مقياس لانقطاع الطالب حديثاً. | القيمة 99 لمن لم يدخل مطلقاً. |

---

### المجموعة 4: تفاعل المنصة حسب نوع المورد التعليمي ($t \le 28$) (VLE Resource Breakdown)
يتم ربط `studentVle` بجدول `vle.activity_type` واستخراج مجموع النقرات على الموارد حتى اليوم 28:
| اسم الخاصية (Feature) | نوع المورد (VLE Activity) | الأهمية الأكاديمية والتنبؤية | التعويض عند الغياب |
| :--- | :--- | :--- | :--- |
| `clicks_oucontent` | قراءة المحتوى التعليمي الرقمي والمذكرات | مؤشر أساسي على التحصيل العلمي الذاتي. | 0 |
| `clicks_forumng` | المشاركة وتصفح منتديات النقاش والأسئلة | مؤشر على الاندماج الاجتماعي والأكاديمي. | 0 |
| `clicks_homepage` | زيارة الصفحة الرئيسية للمقرر والإعلانات | مؤشر على المتابعة الدورية للجدول. | 0 |
| `clicks_quiz` | أداء الاختبارات التدريبية التفاعلية القصيرة | مؤشر على الالتزام الذاتي بالتقييم المستمر. | 0 |
| `clicks_subpage` | تصفح الصفحات الفرعية وتفاصيل المهام | مؤشر على التعمق في هيكل المقرر. | 0 |
| `clicks_resource` | تحميل الملفات والمستندات المرفقة | مؤشر على حفظ المراجع الدراسية. | 0 |
| `clicks_url` | زيارة الروابط الخارجية ومصادر الإثراء | مؤشر على الفضول المعرفي. | 0 |
| `clicks_other_types` | تجميع باقي الأنشطة (wiki, collaborate...) | تجميع الموارد الأقل تكراراً لتقليل التشتت. | 0 |

---

### المجموعة 5: التقييمات المبكرة المستحقة قبل اليوم 28 ($t \le 28$) (Early Assessments)
توجد 17 حالة تقييم دراسي مجدولة رسمياً في OULAD بحيث يكون موعد استحقاقها $\le 28$ (في مقررات AAA, BBB, CCC, DDD, FFF):
| اسم الخاصية (Feature) | النوع (Data Type) | المصدر الأصلي | الوصف والقاعدة الحسابية | استراتيجية معالجة القيم المفقودة |
| :--- | :--- | :--- | :--- | :--- |
| `has_early_assessment` | ثنائي (Binary) | `assessments.date <= 28` | هل المقرر المسجل فيه الطالب يتضمن تقييماً مطلوباً $\le 28$؟ | قيمة محددة بدقة حسب المقرر والفصل. |
| `early_assessments_due` | رقمي صحيح (Int) | `assessments.date <= 28` | عدد التقييمات المستحقة في هذا المقرر خلال أول 28 يوماً. | 0 إذا لم توجد تقييمات مبكرة. |
| `early_assessments_submitted` | رقمي صحيح (Int) | `studentAssessment` | عدد التقييمات المبكرة التي سلمها الطالب فعلياً بحلول اليوم 28 ($date\_submitted \le 28$). | 0 لمن لم يسلم أي تقييم. |
| `early_assessment_submission_rate` | رقمي مستمر (Float) | مشتق | نسبة الالتزام بالتسليم المبكر: $$submitted / due$$. | 1.0 للمقررات الخالية من التقييم المبكر. |
| `early_assessment_mean_score` | رقمي مستمر (Float) | `studentAssessment.score` | متوسط الدرجات للتقييمات المبكرة المسلّمة $\le 28$. | القيمة 0 لمن تخلف عن التسليم، أو الوسيط للمقررات الخالية من التكليفات. |
| `early_submission_delay_mean` | رقمي مستمر (Float) | مشتق | متوسط فارق التسليم عن الموعد: $$date\_submitted - due\_date$$. (سالب = مبكر، موجب = متأخر). | القيمة 0 للمقررات الخالية من التقييم، أو +10 للتخلف. |

---

## 6. 🔗 عقود التكامل الهندسي مع أعضاء الفريق (Cross-Team Interfaces)

### 6.1 العقد التقني مع منذر (Monzer Hassan — SQL Data Warehouse Architect 🔵)
مطلوب من منذر تنفيذ الـ View التالي داخل SQL Server لضمان اتساق استخراج الميزات مع محرك البيانات:

```sql
-- View: vw_ML_StudentFeatures_Day28
-- الغرض: تجميع ميزات اليوم 28 المعتمدة من قِبل فيبرونيو دون أي تسرب زمني
CREATE OR ALTER VIEW vw_ML_StudentFeatures_Day28 AS
WITH EarlyVleAgg AS (
    SELECT 
        v.id_student,
        v.code_module,
        v.code_presentation,
        SUM(CASE WHEN v.date < 0 THEN v.sum_click ELSE 0 END) AS clicks_before_day0,
        SUM(v.sum_click) AS total_clicks_day28,
        COUNT(DISTINCT v.date) AS active_days_day28,
        MAX(v.date) AS last_click_day
    FROM FactStudentActivity v
    WHERE v.date <= 28 -- عازل اليوم 28 الإلزامي
    GROUP BY v.id_student, v.code_module, v.code_presentation
),
EarlyAssessmentAgg AS (
    SELECT 
        sa.id_student,
        a.code_module,
        a.code_presentation,
        COUNT(sa.id_assessment) AS early_assessments_submitted,
        AVG(CAST(sa.score AS FLOAT)) AS early_assessment_mean_score
    FROM FactStudentAssessment sa
    INNER JOIN DimAssessment a ON sa.id_assessment = a.id_assessment
    WHERE a.date <= 28               -- التكليف مستحق في أول 28 يوماً
      AND sa.date_submitted <= 28    -- الطالب سلمه بالفعل قبل أو في اليوم 28
    GROUP BY sa.id_student, a.code_module, a.code_presentation
)
SELECT 
    -- معرفات التسجيل
    s.id_student,
    s.code_module,
    s.code_presentation,
    -- الخصائص الديموغرافية
    s.gender,
    s.age_band,
    s.highest_education,
    ISNULL(s.imd_band, 'Missing') AS imd_band,
    s.region,
    CASE WHEN s.disability = 'Y' THEN 1 ELSE 0 END AS disability,
    s.num_of_prev_attempts,
    s.studied_credits,
    -- سلوك التسجيل
    r.date_registration,
    CASE WHEN r.date_registration > 0 THEN 1 ELSE 0 END AS is_late_registration,
    -- ميزات التفاعل الرقمي المبكر
    ISNULL(v.clicks_before_day0, 0) AS clicks_before_day0,
    ISNULL(v.total_clicks_day28, 0) AS total_clicks_day28,
    ISNULL(v.active_days_day28, 0) AS active_days_day28,
    CASE WHEN ISNULL(v.active_days_day28, 0) > 0 
         THEN CAST(v.total_clicks_day28 AS FLOAT) / v.active_days_day28 
         ELSE 0 END AS clicks_per_active_day,
    CASE WHEN v.last_click_day IS NOT NULL 
         THEN 28 - v.last_click_day 
         ELSE 99 END AS days_since_last_click,
    -- ميزات التقييم المبكر
    ISNULL(ea.early_assessments_submitted, 0) AS early_assessments_submitted,
    ISNULL(ea.early_assessment_mean_score, 0) AS early_assessment_mean_score,
    -- المتغير التابع للتدريب والتحقق (Target)
    CASE WHEN s.final_result IN ('Fail', 'Withdrawn') THEN 1 ELSE 0 END AS target_at_risk,
    s.final_result AS raw_final_result
FROM studentInfo s
LEFT JOIN studentRegistration r 
    ON s.id_student = r.id_student 
   AND s.code_module = r.code_module 
   AND s.code_presentation = r.code_presentation
LEFT JOIN EarlyVleAgg v 
    ON s.id_student = v.id_student 
   AND s.code_module = v.code_module 
   AND s.code_presentation = v.code_presentation
LEFT JOIN EarlyAssessmentAgg ea 
    ON s.id_student = ea.id_student 
   AND s.code_module = ea.code_module 
   AND s.code_presentation = ea.code_presentation;
```

---

### 6.2 العقد التقني مع إبراهيم (Ebrahim — Documentation & Business Analyst 🟢)
- تم تزويد إبراهيم بصياغة المشكلة والتعريف الرياضي والإحصائي الكامل لإدراجه في **تقرير المشروع النهائي (Final Project Report)**.
- تم تسليم جداول توزيع الـ Target الأربع والثنائية ونسب التعثر لدعم التحليلات الوصفية.

---

### 6.3 العقد التقني مع روڤان (Rovan Rafaat — Power BI Specialist 🟡)
- اعتماد مستويات الخطورة الثلاثة (Risk Tiers) في لوحة التحكم (الصفحة 4: Academic Risk Console):
  1. 🔴 **Critical Risk (خطر حرج):** احتمالية التعثر $\ge 70\%$ ⬅️ يتطلب اتصالاً هاتفياً وتدخلاً إلزامياً.
  2. 🟡 **Moderate Risk (خطر متوسط):** احتمالية التعثر بين $40\%$ و $69\%$ ⬅️ إرسال بريد دعم وتوصيات إرشادية.
  3. 🟢 **Safe (آمن):** احتمالية التعثر $< 40\%$ ⬅️ متابعة روتينية دورية.
- تصدير التوقعات مع أهم 3 عوامل مساهمة في الخطر (Top SHAP Contributors) لربطها ببطاقات الطلاب.

---

### 6.4 العقد التقني مع مصطفى (Mostafa Elsonny — Team Leader 🔴)
- اعتماد رسمي لمخرجات Day 2 (المواصفات، الكود، والتحقق الآلي).
- الالتزام بنجم الشمال (North Star Metric): تحقيق **Recall للطلاب المتعثرين $\ge 70.0\%$** عند عتبة $\tau = 0.40$ مع **AUC-ROC $\ge 0.75$**.

---

## 7. 🧪 التحقق والاعتماد البرمجي (Programmatic Validation & Verification)

تم تضمين فحص برمجي صارم داخل بيئة العمل للتحقق الآلي من البنود التالية:
1. **فحص الختم الزمني (Temporal Timestamp Assertion):** التحقق من عدم وجود أي سجل أو عمود يحمل قيمة زمنية $> 28$.
2. **فحص حظر تسرب الهدف (Label Leakage Prohibition):** التحقق من غياب `date_unregistration` من مصفوفة التدريب تماماً.
3. **فحص دقة الـ Target الثنائي (Target Verification):** مطابقة مجموع الحالات: 17,208 متعثر (52.80%) مقابل 15,385 ناجح (47.20%).
4. **فحص عزل الطلاب في الـ Cross-Validation (Group Separation):** اختبار خلو التدريب والتحقق من أي تداخل في معرفات الطلاب (`id_student`).

---

## 8. 🏁 قائمة التحقق ومعايير القبول (Acceptance Criteria & Sign-off)

- [x] اعتماد تعريف الـ Target الثنائي رسمياً: `Fail + Withdrawn = 1 (At-Risk)` و `Pass + Distinction = 0 (Successful)`.
- [x] تثبيت نقطة التنبؤ المبكر رسمياً عند اليوم 28 من بداية المقرر ($t \le 28$).
- [x] إقرار وتوثيق ميثاق منع تسرب البيانات (Zero Data Leakage Policy) بضوابطه الخمسة.
- [x] اعتماد القاموس الشامل للميزات المسموح بها (29 خاصية).
- [x] اعتماد عقد التكامل وعرض الـ SQL `vw_ML_StudentFeatures_Day28` مع منذر.
- [x] اعتماد مستويات الخطورة الثلاثة مع روڤان في Power BI.
- [x] جاهزية سكربت بايثون المعياري وحزمة الاختبارات الآلية.
