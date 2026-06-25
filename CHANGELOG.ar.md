<div dir="rtl">

# سجل التغييرات

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

[English](CHANGELOG.md) · [中文](CHANGELOG.zh.md) · [فارسی](CHANGELOG.fa.md) · **العربية**

</div>

يتم توثيق جميع التغييرات المهمة في Synora هنا.

يعتمد التنسيق على [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)،
ويتبع هذا المشروع [الإصدار الدلالي](https://semver.org/spec/v2.0.0.html).

## [4.1.0] - 2026-06-25

### أُضيف

- **CLI التثبيت التلقائي عبر uv**: `synora bootstrap`، `synora verify`، `synora detect`
- الاستدعاء: `uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora bootstrap`
- حزمة Python في `synora/` تنفّذ مراحل INSTALL.md 0–18
- اكتشاف تلقائي لوكيل AI المضيف
- إصدار المكدس **4.1** في manifest
- قسم AUTO INSTALL VIA UV في INSTALL.md
- README بمسارين (uv + يدوي)

### تغيّر

- إصدار المكدس في INSTALL.md من 4.0 إلى 4.1

## [4.1.1] - 2026-06-25

### أُضيف

- منتقي ACLI تفاعلي (questionary)
- اكتشاف متعدد الطبقات لجميع وكلاء AI على الجهاز
- حقل `selectedAgents` في manifest

## [4.0.0] - 2026-06-25

### أُضيف

- README عام مع بدء سريع ومخطط خط الأنابيب وجدول مرجعي للأدوات
- أدلة تثبيت متدرجة لكل وكيل AI (تفاصيل لـ Cursor وClaude Code وCodex؛ البقية في جدول)
- [INSTALL.md](INSTALL.md) — أُعيدت تسميته من `UNIVERSAL_AI_STACK.md`، مواصفات الإقلاع بعلامة Synora (المكدس v4.0)
- توثيق الإصدارات والنشر (وسوم المستودع ↔ إصدار manifest للمكدس)
- المتطلبات الأساسية وخطوات التحقق واستكشاف الأخطاء والأسئلة الشائعة
- قسم شكر خاص للاعتماد على المشاريع مفتوحة المصدر العلوية
- تذييل شكر في INSTALL.md مع روابط للمستودعات العلوية
- ترجمات README بالصينية والفارسية والعربية مع مبدّل لغة في المنتصف

### تغيّر

- تم تحديث الإشارات الذاتية في مستند التثبيت من `UNIVERSAL_AI_STACK.md` إلى `INSTALL.md`

[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0

</div>
