# 📊 03_PowerBI_Dashboard (Rovan)

## 📌 المسار الفني والمسؤولة
- **المهندسة المسؤولة:** روڤان (Rovan)
- **الدور:** مطورة لوحات Power BI وخبيرة الـ DAX (Power BI Developer & DAX Specialist)
- **لون التتبع في Trello:** 🟡 أصفر (Yellow)

---

## 🗂️ هيكل المجلد
- `DAX_Measures/`: معادلات الـ DAX المقسمة حسب الصفحات (KPIs, VLE, Assessments, Predictions).
- `Templates/`: ملف الثيم المعتمد `visual_theme_palette.json` بألوان موحدة للجامعة.
- `Screenshots/`: لقطات الشاشة عالية الدقة (1080p) للصفحات الأربع لتضمينها في التقرير النهائي.
- ملف المشروع النهائي: `StudentSuccess_BI_Final.pbix`.

---

## 📑 هيكل الصفحات الأربع الإلزامية:
1. **Page 1 (Executive KPI & Cohort Performance):** نظرة قيادية على إجمالي الطلاب، معدل الرسوب العام (52.8%)، والتوزيع الديموغرافي والجغرافي.
2. **Page 2 (Academic Performance & Assessment Milestones):** درجات التقييمات (TMA / CMA / Exam)، التسليم المتأخر، ومقارنة المواد السهلة بالصعبة.
3. **Page 3 (VLE Digital Engagement & Drop-off Trends):** تحليل سلوك الطلاب الرقمي، النقرات، وأنواع المواد الأكثر تفاعلاً (Quiz, Forum, Resource).
4. **Page 4 (Predictive Risk & Early Warning Intervention Console):** لوحة تحكم تشغيلية للمرشد الأكاديمي ترتب الطلاب حسب احتمالية الخطورة (`risk_probability` / `risk_score`) ومبررات الـ SHAP.
