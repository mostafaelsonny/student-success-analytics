# 🔄 02_ETL_SSIS (Aya)

## 📌 المسار الفني والمسؤولة
- **المهندسة المسؤولة:** آية (Aya)
- **الدور:** مهندسة خطوط أنابيب البيانات و SSIS (SSIS & ETL Pipeline Engineer)
- **لون التتبع في Trello:** 🟠 برتقالي (Orange)

---

## 🗂️ هيكل المجلد
- `Packages/`: ملفات حزم الـ SSIS (.dtsx) وملف الـ Solution (`.sln`).
- `Staging/`: سكربتات إنشاء جداول الـ Staging المؤقتة لتسريع الاستيراد.
- `Config/`: قوالب إعدادات الاتصال ومعايير الـ Buffering.
- `Documentation/`: دليل معمارية تدفق البيانات ونظام تسجيل الأخطاء (Logging).

---

## 🚀 قواعد هندسية صارمة لـ Aya:
1. **استخدام Fast Load دائماً:** في وجهة OLE DB Destination عند تحميل `studentVle.csv`.
2. **Buffer Tuning:** ضبط `DefaultBufferMaxRows = 100,000` و `DefaultBufferSize = 52,428,800` (50MB).
3. **معالجة الـ Nulls:** استخدام Derived Column لتبديل أي Null في تاريخ التسجيل بقيم افتراضية لتفادي فشل الحزمة.
4. **Idempotency:** التأكد من تفريغ جداول الـ Staging (TRUNCATE) قبل كل تشغيل لمنع تكرار البيانات.
