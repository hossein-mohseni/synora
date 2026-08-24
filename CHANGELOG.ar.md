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

## [غير منشور]

## [4.1.3] - 2026-08-24

### أُضيف

- قاعدة سلوكية دائماً مفعّلة **ponytail** ([DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail))
- صحة MCP: `synora mcp-health`؛ اختبار دخان المرحلة 9
- فحص المهارات: `synora skills-check`
- روابط الأدوات السلوكية: [prompt-master](https://github.com/nidhinjs/prompt-master)، [caveman](https://github.com/JuliusBrussee/caveman)، [grill-me](https://github.com/bradford-marais/grill-me)، [pre-mortem](https://github.com/AndyShaman/premortem)

### تغيّر

- تثبيت الوثائق والـ CLI على **`@v4.1.3`**؛ شكر خاص يسرد كل أدوات المكدس

## [4.1.2] - 2026-06-25

### تغيّر

- تقدّم تثبيت حيّ للمراحل 3–8
- مخططات خط الأنابيب: تثبيت مقابل وقت التشغيل

## [4.1.1] - 2026-06-25

### أُضيف

- منتقي ACLI تفاعلي (questionary)
- اكتشاف متعدد الطبقات لجميع وكلاء AI على الجهاز
- حقل `selectedAgents` في manifest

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

[غير منشور]: https://github.com/hossein-mohseni/synora/compare/v4.1.3...HEAD
[4.1.3]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3
[4.1.2]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.2
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0

</div>
