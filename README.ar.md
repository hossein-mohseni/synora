<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · [فارسی](README.fa.md) · **العربية**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.1.3-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3)
[![Stack](https://img.shields.io/badge/stack-4.1-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>مكدس تحسين AI لوكلاء البرمجة. سياق أسرع، رموز أقل، سير عمل أذكى.</em>

</div>

## ما هو Synora؟

Synora **طبقة تحسين مستقلة عن النموذج وقابلة للتكرار بأمان** لوكلاء البرمجة بالذكاء الاصطناعي. ضع [INSTALL.md](INSTALL.md) في أي مشروع، اطلب من الوكيل اتباعه، فيُقلّع خط أنابيب كامل: ذاكرة كود دائمة، بحث دلالي، رسوم معرفية، ضغط سياق، تقليل الرموز وقواعد سلوكية — مُهيّأ مرة واحدة لـ **كل** الوكلاء المدعومين عبر `AGENTS.md` واحد.

## البدء السريع

### التثبيت التلقائي (uv) — موصى به للطرفية

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap
```

يكتشف وكيل AI ويثبّت الأدوات ويكتب الإعدادات وينشئ manifest للمكدس 4.1.

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora verify
```

يتطلب [uv](https://docs.astral.sh/uv/) وPython 3.10+.

### التثبيت اليدوي (إقلاع الوكيل)

1. افتح [INSTALL.md](INSTALL.md) في وكيل AI.
2. قل: **«Follow INSTALL.md and bootstrap this workspace.»**
3. ينفّذ الوكيل المراحل A–18 مرة واحدة.
4. الجلسات اللاحقة **تُفعّل** من manifest دون إعادة تثبيت.

## خط أنابيب المكدس

لدى Synora مساران: **bootstrap** (مرة لكل مشروع) و**وقت التشغيل** (كل طلب وكيل).

### مسار تثبيت bootstrap

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["اكتشاف ACLI على الجهاز"]
  detect --> pick["مُنتقي تفاعلي"]
  pick --> p2["المرحلة 2: scaffold"]
  p2 --> p3["المرحلة 3: codebase-memory-mcp + index"]
  p3 --> p4["المرحلة 4: graphify + رسوم لكل جذر"]
  p4 --> p5["المرحلة 5: semble + warmup"]
  p5 --> p6["المرحلة 6: headroom"]
  p6 --> p7["المرحلة 7: rtk"]
  p7 --> p8["المرحلة 8: agent-browser"]
  p8 --> p9["المرحلة 9: دمج MCP لكل الوكلاء"]
  p9 --> p10["المرحلة 10-12: AGENTS.md + قواعد"]
  p10 --> p13["المرحلة 13-14: orchestrator"]
  p13 --> p18["المرحلة 18: manifest.json"]
```

### مسار طلب وقت التشغيل (كل جلسة، كل طلب)

يطابق الترتيب القياسي في [INSTALL.md](INSTALL.md) و`AGENTS.md`:

```mermaid
flowchart TB
  input[INPUT] --> s1["1 codebase-memory-mcp"]
  s1 --> s2["2 graphify"]
  s2 --> s3["3 semble"]
  s3 --> s4["4 rtk"]
  s4 --> s5["5 headroom"]
  s5 --> s6["6 prompt-master"]
  s6 --> s7["7 ponytail"]
  s7 --> s8["8 caveman ultra"]
  s8 --> exec[EXECUTE]
  exec -->|واجهة_المتصفح| browser["agent-browser"]
  exec -->|قبل_القرار| grill["grill-me"]
  exec -->|بعد_القرار| premortem["pre-mortem"]
```

**ترتيب وقت التشغيل:** codebase-memory-mcp → graphify → semble → rtk → headroom → prompt-master → **ponytail** → caveman ultra → تنفيذ؛ مع agent-browser / grill-me / pre-mortem عند الحاجة.

## محتويات المكدس

| الأداة | النوع | الغرض |
|--------|-------|-------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | خادم MCP | رسم معرفي دائم، ~120× رموز أقل من grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI | رسوم معرفية لكل جذر مصدر |
| [semble](https://github.com/MinishLab/semble) | خادم MCP | بحث دلالي في الكود (~98% رموز أقل) |
| [headroom](https://github.com/chopratejas/headroom) | npm | ضغط السياق (60–95%) |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | وكيل تقليل الرموز (60–90% توفير) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | أتمتة متصفح حقيقي |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قاعدة سلوكية | تصنيف المهام قبل التنفيذ (9 أوضاع) |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قاعدة سلوكية | سلم الكود للمطور الكسول (~54% أقل كوداً، دائماً مفعّل) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قاعدة سلوكية | مخرجات minimal (~65% تقليل) |
| [grill-me](https://github.com/bradford-marais/grill-me) | قاعدة سلوكية | اختبار ضغط الخطة (سؤال واحد في كل مرة) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قاعدة سلوكية | تحليل مخاطر بافتراض الفشل |

القواعد السلوكية في `AGENTS.md` وإعدادات الوكيل. Synora تكيّف المهارات الأصلية — انظر الشكر أدناه.

## التثبيت حسب الوكيل

### Cursor

1. استنسخ المستودع أو انسخ [INSTALL.md](INSTALL.md) فقط.
2. افتح المشروع في Cursor وابدأ محادثة الوكيل.
3. أرفق [INSTALL.md](INSTALL.md) وقل: *Follow INSTALL.md and bootstrap this workspace.*
4. بعد الإقلاع تحقق من: manifest `"4.0"`، `AGENTS.md`، `~/.cursor/mcp.json`، `.cursor/rules/`.

### Claude Code

1. ضع [INSTALL.md](INSTALL.md) في جذر المشروع.
2. شغّل Claude Code من ذلك المجلد.
3. *Follow INSTALL.md and bootstrap this workspace.*
4. تحقق من: `./.mcp.json`، `CLAUDE.md` → `AGENTS.md`.

### Codex CLI (ChatGPT)

1. ضع [INSTALL.md](INSTALL.md) في جذر المشروع.
2. شغّل `codex` من ذلك المجلد.
3. *Follow INSTALL.md and bootstrap this workspace.*
4. تحقق من: `~/.codex/config.toml` و`AGENTS.md`.

### وكلاء مدعومون آخرون

| الوكيل | ملف الدخول | مسار MCP | ملاحظات |
|--------|------------|----------|---------|
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` | يقرأ `AGENTS.md` أيضًا |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` | وجّه Antigravity إلى MCP المشروع |
| Gemini CLI | `GEMINI.md` | `~/.gemini/settings.json` | مؤشر رفيع → `AGENTS.md` |
| Windsurf | `.windsurfrules` | — | قواعد في `.windsurf/rules/` |
| Cline / Roo | `.clinerules` | — | مؤشر رفيع → `AGENTS.md` |

## خيارات تثبيت متقدمة

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
```

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.1.3/INSTALL.md -o INSTALL.md
```

## الإصدارات والنشر

| وسم المستودع | إصدار المكدس | المعنى |
|--------------|--------------|--------|
| `v4.1.3` | `4.1` | الإصدار الحالي — صحة MCP وskills-check وponytail وروابط الأدوات |
| `v4.1.2` | `4.1` | منتقي ACLI وصقل المكدس |
| `v4.1.0` | `4.1` | تثبيت CLI تلقائي عبر uv |
| `v4.0.0` | `4.0` | أول نشر عام للوثائق والمثبت |

- **إصدار المستودع** (`v4.1.3`) — ما تستنسخه أو تنزّله أو `uvx`.
- **إصدار المكدس** (`4.1` في manifest) — ما يتحقق منه المثبّت عند بدء الجلسة.

السجل: [CHANGELOG.ar.md](CHANGELOG.ar.md).

## المتطلبات الأساسية

| المتطلب | يُستخدم لـ |
|---------|------------|
| **git** | الاستنساخ، manifest، اكتشاف مساحة العمل |
| **Node.js 18+** و **npm** | headroom، rtk، agent-browser |
| **Python 3.10+** | codebase-memory-mcp، graphify، semble |
| **uv** (موصى به) أو **pipx** | تثبيت أدوات Python |

## التحقق من التثبيت

```bash
cat .ai-stack/manifest.json | grep '"version"'
codebase-memory-mcp --version
graphify --version
rtk --version
grep -c 'AI-STACK v4' AGENTS.md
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

**هل إعادة تشغيل INSTALL.md آمنة؟** نعم — Synora idempotent.

**عدة وكلاء على نفس المستودع؟** نعم — `AGENTS.md` واحد وMCP مشترك.

**الترقية من 4.0 إلى 4.1؟** checkout الوسم المناسب وأعد فتح [INSTALL.md](INSTALL.md).

## هيكل المشروع

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.ar.md / …
├── LICENSE
└── .ai-stack/
```

## شكر خاص

| المشروع | المستودع | الدور في Synora |
|---------|----------|-----------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | خادم MCP للرسم المعرفي |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | رسوم معرفية |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | بحث دلالي MCP |
| headroom | [chopratejas/headroom](https://github.com/chopratejas/headroom) | ضغط السياق |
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
