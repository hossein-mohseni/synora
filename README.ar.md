<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · [فارسی](README.fa.md) · **العربية**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.0-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.0)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>مكدس تحسين AI لوكلاء البرمجة. سياق أسرع، رموز أقل، سير عمل أذكى.</em>

</div>

## ما هو Synora؟

Synora **طبقة تحسين مستقلة عن النموذج وقابلة للتكرار بأمان** لوكلاء البرمجة بالذكاء الاصطناعي. تثبّت أدوات المكدس مرة واحدة (ذاكرة كود دائمة، بحث دلالي، رسوم معرفية، تقليل الرموز، اختبار المتصفح) وتكتب **ملفات الوكلاء الذين تختارهم فقط** — Cursor وClaude Code وCodex وGemini وCopilot وAntigravity وWindsurf وCline؛ ولا تكتب شيئًا للوكلاء الذين لا تستخدمهم. فوقها دورة طلب إلزامية (Prompt Master) وبوابات جودة قائمة على الأدلة، وفي Claude Code تنسيق تفرضه الـ hooks.

## البدء السريع

### التثبيت التلقائي (uv) — موصى به للطرفية

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora bootstrap
```

يكتشف وكلاء AI على جهازك ويتيح لك الاختيار. **الوكلاء المختارون فقط يحصلون على ملفات وإعدادات** ولا يُمسّ غيرهم؛ استخدم `--agents cursor,claude-code` (أي معرّف مدعوم أو `all` = كل الوكلاء المكتشفين) لتخطي المنتقي. إن لم يُختر وكيل فتُثبَّت الأدوات فقط. لترقية المكدس استخدم `synora upgrade`.

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora verify
```

يتطلب [uv](https://docs.astral.sh/uv/) وPython 3.10+.

### التثبيت اليدوي (إقلاع الوكيل)

1. افتح [INSTALL.md](INSTALL.md) في وكيل AI.
2. قل: **«Follow INSTALL.md and bootstrap this workspace.»**
3. ينفّذ الوكيل المراحل A–18 مرة واحدة.
4. الجلسات اللاحقة **تُفعّل** من manifest دون إعادة تثبيت.

## كيف يعمل

لـ Synora مساران: **bootstrap** (مرة لكل مشروع) و**دورة حياة الطلب** (كل طلب).

### مسار تثبيت bootstrap

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect agents on device"]
  detect --> pick["Pick agents (or --agents)"]
  pick --> p2["Phase 2: scaffold (no agent dirs)"]
  p2 --> p37["Phase 3-7: codebase-memory-mcp, graphify, semble, rtk, agent-browser"]
  p37 --> p9["Phase 9: MCP into the selected agents' configs only"]
  p9 --> p10["Phase 10-12: policy / rules for the selected agents only"]
  p10 --> p13["Phase 13-14: orchestrator"]
  p13 --> p18["Phase 18: manifest.json"]
```

### دورة حياة الطلب (Prompt Master)

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

- **Prompt Master** يصنّف كل طلب ويحقق فيه ويصقله إلى موجّه ثم يعرض معاينة قبل التنفيذ. يتابع تلقائيًا إذا كان الطلب واضحًا، ويسأل عند غموض جوهري، ويطلب موافقة للإجراءات المدمّرة. في Claude Code تفرضه الـ hooks؛ وفي غيره هو قاعدة يتبعها الوكيل.
- **أدوات السياق** (codebase-memory وgraphify وsemble وrtk) تُستخدم عند الحاجة، لا كخط أنابيب دائم.
- **Grill Me** للمهام المعقدة فقط. و**Pre-mortem** مرة واحدة في النهاية؛ نتائج Critical/High تمنع الإكمال، وMedium تُسجَّل، وInformational تُذكر فقط.
- **اختبار الواجهة** عبر [agent-browser](https://github.com/vercel-labs/agent-browser) فقط — بلا Playwright وبلا بديل صامت. ما لا يمكن فحصه يصبح مستند اختبار يدوي (`Status: PENDING` ليس مكتملًا).

## محتويات المكدس

| الأداة | النوع | الغرض |
|--------|-------|-------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | خادم MCP | رسم معرفي دائم، ~120× رموز أقل من grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI | رسوم معرفية لكل جذر مصدر |
| [semble](https://github.com/MinishLab/semble) | خادم MCP | بحث دلالي في الكود (~98% رموز أقل) |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | وكيل تقليل الرموز (60–90% توفير) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | أتمتة متصفح حقيقي |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قاعدة سلوكية | تصنيف المهام قبل التنفيذ (9 أوضاع) |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قاعدة سلوكية | سلم الكود للمطور الكسول (~54% أقل كوداً، دائماً مفعّل) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قاعدة سلوكية | مخرجات minimal (~65% تقليل) |
| [grill-me](https://github.com/bradford-marais/grill-me) | قاعدة سلوكية | اختبار ضغط الخطة (سؤال واحد في كل مرة) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قاعدة سلوكية | تحليل مخاطر بافتراض الفشل |

تُكتب القواعد السلوكية في ملف القواعد/السياسة الخاص بكل وكيل مختار. Synora تكيّف المهارات الأصلية — انظر الشكر أدناه.

## التثبيت حسب الوكيل

كل وكيل يحصل على هذه الملفات **فقط** ولا شيء غيرها (`synora/surfaces.py` هو المصدر الوحيد للحقيقة):

| الوكيل | السياسة / القواعد | خوادم MCP |
|--------|--------------------|-----------|
| Cursor | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo | `.clinerules` | — |

يُكتب دائمًا (مستقلًا عن الوكيل): `.ai-stack/manifest.json` و`ai-stack-orchestrator.js` وإدخالات `.gitignore` / `.sembleignore` / `.env.example`.

```bash
synora bootstrap --agents cursor
synora bootstrap --agents cursor,claude-code
```

- تُدمج خوادم MCP (`codebase-memory` و`semble` و`graphify`) بالمفتاح في هذه الإعدادات وتبقى خوادمك الأخرى.
- إعادة التشغيل باختيار مختلف لا تحذف الملفات المكتوبة سابقًا.
- `--globals` يكتب مؤشرات على مستوى المستخدم للوكلاء المختارين فقط.

## ترقية المكدس

```bash
synora upgrade                     # detect -> upstream -> upgrade/repair -> re-sync selected agents
synora upgrade --check             # report only; exit 1 if outdated/broken
synora upgrade --install-missing
synora upgrade --skip-configs
```

- تُعالَج الأدوات المثبّتة فقط؛ الأداة الموجودة في `PATH` لكنها لا تعمل (مثل بيئة `uv tool` تالفة) تُعلَّم **broken** وتُصلَح بإعادة التثبيت.
- دون اتصال أو عند تقييد المعدل؟ يظهر المصدر `?` وتُترك الأداة كما هي دون انهيار.
- بعدها يُحدَّث تسجيل MCP والسياسة/القواعد لـ**الوكلاء المختارين فقط** وتُسجَّل إصدارات الأدوات في manifest.
- يُقارَن إصدار Synora نفسه بوسوم Git ويُعرض أمر `uvx`؛ ولا يستبدل نفسه أبدًا.
- مصادر الإصدارات: codebase-memory-mcp (GitHub/PyPI) وgraphify وsemble (PyPI) وrtk (GitHub) وagent-browser (npm).

## Claude Code: تنسيق مفروض

`synora bootstrap --agents claude-code` (أو `synora claude-init`) يثبّت `.claude/`: hooks لـ 7 أحداث وقواعد و6 وكلاء فرعيين و5 مهارات.

- **الـ hooks تفرض دورة الحياة:** يُرفض التعديل وأوامر shell المغيّرة قبل الوصول إلى `executing`؛ الأوامر المدمّرة و`git push` تسأل أولًا؛ وتُرفض أطر المتصفح القديمة.
- **النموذج صريح لكل وكيل:** Opus للـ architect/reviewer وSonnet للـ implementer/investigator/ui-tester وHaiku للـ mechanic؛ ولا يُستخدم `opusplan`.
- **كل الوكلاء الفرعيين يرثون السياسة** (حقن ملخص عند `SubagentStart`).
- **الإكمال يتطلب أدلة:** بوابات الاختبار/lint/الأنواع/البناء/الواجهة تُشغَّل عبر `task.mjs gate` وتُسجَّل؛ والتعديل بعد آخر تشغيل يبطل الدليل.
- **حارس حساب GitHub:** اضبط `requiredGithubAccount` في `.claude/synora.config.json`؛ يسأل `git push` إذا اختلف الحساب.
- الـ hooks **تفشل بالسماح** عند خطأ داخلي (تُسجَّل في `.claude/state/hook-errors.log`).

اضبط أوامر البوابات في `.claude/synora.config.json`؛ Synora لا يستبدله.

## خيارات تثبيت متقدمة

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
```

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.0/INSTALL.md -o INSTALL.md
```

## الإصدارات والنشر

| وسم المستودع | إصدار المكدس | المعنى |
|--------------|--------------|--------|
| `v4.2.0` | `4.2` | الحالي — تثبيت مقيّد بالوكلاء المختارين و`synora upgrade` ودورة Prompt Master وفرض عبر hooks في Claude؛ أُزيلت أداة ضغط السياق |
| `v4.1.3` | `4.1` | صحة MCP وskills-check وponytail وروابط الأدوات |
| `v4.1.2` | `4.1` | منتقي ACLI وصقل المكدس |
| `v4.1.0` | `4.1` | تثبيت CLI تلقائي عبر uv |
| `v4.0.0` | `4.0` | أول نشر عام للوثائق والمثبت |

- **إصدار المستودع** (`v4.2.0`) — ما تستنسخه أو تنزّله أو `uvx`.
- **إصدار المكدس** (`4.2` في manifest) — ما يتحقق منه المثبّت عند بدء الجلسة.

السجل: [CHANGELOG.ar.md](CHANGELOG.ar.md).

## المتطلبات الأساسية

| المتطلب | يُستخدم لـ |
|---------|------------|
| **git** | الاستنساخ، manifest، اكتشاف مساحة العمل |
| **Node.js 18+** و **npm** | rtk، agent-browser |
| **Python 3.10+** | codebase-memory-mcp، graphify، semble |
| **uv** (موصى به) أو **pipx** | تثبيت أدوات Python |

## التحقق من التثبيت

```bash
cat .ai-stack/manifest.json | grep '"version"'
codebase-memory-mcp --version
graphify --version
rtk --version
synora verify
```

المرحلة 17 في [INSTALL.md](INSTALL.md) تشغّل قائمة تحقق كاملة تلقائيًا.

## استكشاف الأخطاء

| المشكلة | الحل |
|---------|------|
| إعادة تثبيت كل جلسة | تحقق من `"version": "4.0"` في manifest |
| خوادم MCP مكررة | أعد الإقلاع؛ الدمج بالمفتاح |
| graphify نفاد ذاكرة | `--no-cluster` تلقائيًا |
| semble بلا `index` | `semble search . --top-k 1` |
| الأداة ليست في PATH | أضف `$HOME/.local/bin` |

## الأسئلة الشائعة

**هل إعادة تشغيل INSTALL.md آمنة؟** نعم — Synora قابلة للتكرار: فحص manifest واستبدال الكتلة المُدارة ودمج MCP بالمفتاح تمنع التكرار.

**عدة وكلاء على نفس المستودع؟** نعم — اختر عدة وكلاء (`--agents cursor,claude-code`)؛ كل واحد يحصل على ملفاته وإعداد MCP الخاص به وتُثبَّت الأدوات المشتركة مرة واحدة. الوكلاء غير المختارين لا يُمسّون.

**كيف أرقّي الأدوات؟** شغّل `synora upgrade` (قسم «ترقية المكدس»).

**هل أحتاج كل الأدوات؟** إن غاب rtk تُستخدم الأوامر العادية. خادما MCP، codebase-memory وsemble، أساسيان.

## هيكل المشروع

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.ar.md / …
├── LICENSE
└── .ai-stack/
```

بعد bootstrap تُنشأ ملفات الوكلاء المختارين فقط (قسم «التثبيت حسب الوكيل»).

## شكر خاص

| المشروع | المستودع | الدور في Synora |
|---------|----------|-----------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | خادم MCP للرسم المعرفي |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | رسوم معرفية |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | بحث دلالي MCP |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | وكيل تقليل الرموز |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | أتمتة المتصفح |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | إلهام تصنيف أوضاع المهام |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | الحد الأدنى من الكود (دائماً مفعّل) |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | مخرجات موجزة / caveman ultra |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | اختبار ضغط الخطة |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | تحليل مخاطر بافتراض الفشل |

أيضاً: [mattpocock/skills](https://github.com/mattpocock/skills).

إذا كنت من maintainers أحد هذه المشاريع وتريد تعديل الإسناد، افتح issue.

## الترخيص

[Apache License 2.0](LICENSE)

</div>
