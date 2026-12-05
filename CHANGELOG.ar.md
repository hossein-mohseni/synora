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

## [4.2.1] - 2026-12-05

### أُصلح

- تجاوز بوابات الإكمال عبر تعديلات Bash/Python/shell: تُكتشف التغييرات الآن بمقارنة شجرة العمل بخط أساس عند بدء المهمة (git أو تجزئة الملفات) بغضّ النظر عن الأداة؛ التعديلات السابقة لا تُنسب للمهمة؛ الحذف وإعادة التسمية والملفات المولَّدة تُحتسب؛ وإذا تعذّر التحقق تبقى البوابات مطلوبة
- استثناء الأوامر كان يطابق `/task\.mjs|agent-browser/` كسلسلة جزئية: استُبدل بمحلّل رموز وقائمة سماح لكل مقطع؛ لا يُسمح قبل `executing` إلا بأوامر القراءة فقط، ويُعرَّف `task.mjs` بالمسار المحلول و`agent-browser` باسم الملف التنفيذي المجرد
- كان يمكن تزوير دليل بوابة الواجهة بتعليق وملف PNG: يسجّل `gate ui` الآن استدعاءات `agent-browser` الحقيقية (رمز الخروج ومسار اللقطة وتجزئتها ووقتها) ويشترط في نفس التشغيل open وsnapshot وتحققًا ولقطة صالحة غير معدّلة التقطها agent-browser، ويربط الدليل بالمهمة والتشغيل
- عدم توفر agent-browser يُبقي بوابة الواجهة غير محسومة وتُنشأ وثيقة اختبار يدوي؛ بلا بديل
- كان يمكن لعمل الواجهة تخطي بوابتها: صارت category وتغيير حالة المستودع وتغيير الواجهة والحاجة للتحقق منها منفصلة؛ ملفات الواجهة تتطلب دائمًا بوابة `ui`
- كان الطلب الجديد يحذف أدلة المهمة السابقة وكانت الجلسات تتشارك مجلد حالة واحدًا: الحالة الآن لكل مهمة ولكل جلسة، والمهمة غير المكتملة تُوسَم superseded ولا تُستبدل؛ الحالة القديمة تُنسخ ولا تُحذف
- كان `opusplan` يُعدّ Opus بمطابقة جزئية: أسماء ومعرّفات دقيقة فقط، و`opusplan` يُبلَّغ عنه كهجين، والبيانات المجهولة أو المفقودة تعطي تشخيصًا ظاهرًا
- كان `premortem add` المتزامن قد يفقد نتائج: القراءة-التعديل-الكتابة مقفلة الآن
- كان hook الذي يفشل تحميله يخرج برمز غير صفري (خطأ غير مانع): `hook.mjs` الآن مُشغِّل يُغلق عند الفشل لـ `UserPromptSubmit` و`PreToolUse` و`Stop`؛ ويُرفض التعديل إذا تعذّرت الكتابة في مجلد الحالة

### أُضيف

- حالة لكل مهمة وأوامر `task.mjs list|adopt|archive|model|doctor|override`؛ `waive` و`override` بإذن المستخدم فقط وتظهر في كل تقرير
- حارس الدمج يتحقق من review على GitHub من معتمِد مخوَّل على الـ commit الدقيق، وفحوص CI المطلوبة على ذلك الـ commit، ونتائج Critical/High المفتوحة؛ ويُعاد تشغيل `merge-guard.yml` عند أحداث المراجعة ويقرأ السياسة من الفرع الأساسي (`.github/synora-approvers.json`)
- اختبارات انحدار: كشف التغييرات وسياسة shell وبوابة الواجهة والتصنيف والحالة والنماذج وسياسة الفشل وحارس الدمج واتساق الـ workflows

### تغيّر

- أصبحت `require_last_push_approval` مساوية `true` في `.github/rulesets/main.json` (ما زال على المالك استيراد الـ ruleset في GitHub)

## [4.2.0] - 2026-12-05

### أُضيف

- `synora upgrade` (`--check` و`--install-missing` و`--skip-configs`): يكتشف الأدوات المثبّتة ويقارنها بالمصدر الأصلي (PyPI / npm / GitHub) ويرقّيها أو يصلحها (بما في ذلك بيئات `uv tool` التالفة) ويعيد مزامنة الإعدادات للوكلاء المختارين فقط
- أسطح تثبيت لكل وكيل (`synora/surfaces.py`): كل وكيل يحصل على سياسته/قواعده وإعداد MCP الخاص به فقط
- دورة Prompt Master (received → … → completed) مع مصنِّف ومعاينة وبوابة تنفيذ
- حمولة Claude Code في `.claude/` (`synora claude-init`): hooks لـ 7 أحداث و6 وكلاء فرعيين بنماذج صريحة وقواعد ومهارات وبوابات جودة قائمة على الأدلة وpre-mortem نهائي ومستندات اختبار يدوي وحارس حساب GitHub
- بوابة واجهة عبر agent-browser (`tests/ui/ui_check.py`)؛ بلا Playwright وبلا بديل صامت

### تغيّر

- `synora bootstrap` يكتب إعدادات MCP والسياسة والقواعد للوكلاء المختارين فقط؛ `--agents` يقبل أي معرّف مدعوم؛ بلا اختيار تُثبَّت الأدوات فقط
- `synora verify` و`synora skills-check` يفحصان الوكلاء المختارين فقط
- Gemini وCopilot وCline يحصلون على ملف سياسة مستقل؛ وCursor وWindsurf يستخدمان مجلد القواعد الأصلي
- أدوات السياق (codebase-memory وgraphify وsemble وrtk) تُستخدم عند الحاجة لا كخط أنابيب دائم
- المكدس 4.2؛ تثبيت CLI والوثائق على `@v4.2.0`

### أُزيل

- headroom: المثبّت وإدخال خادم MCP (يُنظَّف من الإعدادات المُدارة) والـ hooks والوثائق
- الكتابة للوكلاء غير المختارين: `AGENTS.md` و`CLAUDE.md` و`GEMINI.md` و`.windsurfrules` و`.clinerules` و`.ai-stack/rules` و`.github/instructions` و`~/.cursor/mcp.json` العام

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
