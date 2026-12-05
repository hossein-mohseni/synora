<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · [فارسی](README.fa.md) · **العربية**

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.1-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.1)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>مكدس تحسين AI لوكلاء البرمجة. سياق أسرع، رموز أقل، سير عمل أذكى.</em>

</div>

## ما هو Synora؟

Synora أداة تثبيت بسطر الأوامر تجهّز وكلاء البرمجة بالذكاء الاصطناعي لديك (Cursor وClaude Code وCodex وGemini CLI وCopilot وAntigravity وWindsurf وCline) بعدة أدوات مشتركة وطريقة عمل موحّدة.

- **أدوات** تمنح الوكيل سياقًا رخيصًا ودقيقًا: رسم معرفي للشيفرة، بحث دلالي، مخرجات أوامر أقصر، ومتصفح حقيقي لفحص الواجهة.
- **قواعد** تحدد كيف يعمل الوكيل: يفهم الطلب أولًا، يعرض الخطة، يعيد استخدام الشيفرة الموجودة، يكتب أقل شيفرة ممكنة، يجيب باختصار، ويتحقق قبل أن يعلن الإنجاز.
- **Hooks** (في Claude Code) تفرض هذه القواعد بدل الاكتفاء بطلبها.

أمر واحد يثبّت كل شيء، و`synora upgrade` يبقيه محدّثًا، وإعادة التشغيل آمنة دائمًا.

## البدء السريع

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.1 synora bootstrap
```

شغّله داخل مجلد المشروع (أو مرّر `--path <المشروع>`). سيقوم بما يلي:

1. يكتشف وكلاء CLI المثبّتين ويتيح لك اختيار ما تستخدمه.
2. يثبّت الأدوات (codebase-memory-mcp وgraphify وsemble وrtk وagent-browser) ويفهرس الشيفرة.
3. يسجّل خوادم MCP في إعدادات MCP الخاصة بوكلائك.
4. يكتب ملفات القواعد التي يقرؤها كل وكيل (انظر «الوكلاء المدعومون»).
5. يسجّل التثبيت في `.ai-stack/manifest.json` ويشغّل `synora verify`.

بعد ذلك **أعد تحميل لوحة MCP في الوكيل** (Cursor: Settings → MCP، وClaude Code: `/mcp`) لتظهر الخوادم الجديدة.

يتطلب [uv](https://docs.astral.sh/uv/) وPython 3.10+؛ ويحتاج agent-browser وhooks الخاصة بـ Claude Code إلى Node.js 18+.

### الأوامر

| الأمر | ما يفعله |
|-------|----------|
| `synora bootstrap` | يثبّت الأدوات ويهيّئ الوكلاء |
| `synora upgrade` | يرقّي الأدوات لأحدث إصدار ويحدّث الإعدادات |
| `synora verify` | يفحص الأدوات وخوادم MCP والقواعد وmanifest |
| `synora detect` | يسرد وكلاء CLI الموجودين على هذا الجهاز |
| `synora mcp-health` | يشغّل كل خادم MCP وينفّذ مصافحة initialize |
| `synora skills-check` | يتأكد من اكتمال ملفات القواعد/السياسة |
| `synora claude-init` | يكتب (من جديد) مجلد `.claude/` الخاص بـ Claude Code فقط |

خيارات شائعة لـ `bootstrap`:

```bash
synora bootstrap --agents cursor,claude-code   # تخطي المنتقي؛ المعرّفات في الجدول أدناه، و"all" = كل الوكلاء المكتشفين
synora bootstrap --no-interactive              # CI / سكربتات
synora bootstrap --skip-tools                  # كتابة الإعدادات فقط دون تثبيت أدوات
synora bootstrap --dry-run                     # عرض الخطة دون كتابة
synora bootstrap --globals                     # اكتب أيضًا ملاحظات على مستوى المستخدم (~/.claude و~/.codex و~/.gemini) لوكلائك
```

تفضّل أن يقوم وكيلك بذلك؟ افتح [INSTALL.md](INSTALL.md) في الوكيل وقل: **«اتبع INSTALL.md وهيّئ مساحة العمل هذه.»** ينفّذ الخطوات نفسها، وفي الجلسات اللاحقة يقرأ manifest بدل إعادة التثبيت.

## الوكلاء المدعومون

اختر الوكلاء الذين تستخدمهم، وسيكتب Synora الملفات التي يقرؤها كل منهم. المعرّفات في الجدول هي قيم `--agents`.

| الوكيل (المعرّف) | القواعد / السياسة | خوادم MCP |
|------------------|--------------------|-----------|
| Cursor (`cursor`) | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code (`claude-code`) | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI (`codex`) | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI (`gemini`) | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot (`copilot`) | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity (`antigravity`) | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf (`windsurf`) | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo (`cline`) | `.clinerules` | — |

ملاحظات:

- المسارات التي تبدأ بـ `~` ملفات على مستوى المستخدم لأن ذلك الوكيل ليس لديه إعداد MCP على مستوى المشروع.
- تُدمج خوادم MCP بالاسم في الملف الموجود، فتبقى الخوادم التي أضفتها بنفسك.
- يحصل كل مشروع أيضًا على `.ai-stack/manifest.json` و`ai-stack-orchestrator.js` وبعض الأسطر في `.gitignore` / `.sembleignore` / `.env.example`.
- لإضافة وكيل لاحقًا شغّل `bootstrap --agents` من جديد بالقائمة الجديدة.

## كيف يعمل

### التثبيت

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["Detect agent CLIs"]
  detect --> pick["Pick agents (or --agents)"]
  pick --> tools["Install tools: codebase-memory-mcp, graphify, semble, rtk, agent-browser"]
  tools --> index["Index code and build graphs"]
  index --> mcp["Register MCP servers in each agent's config"]
  mcp --> rules["Write rules / policy for each agent"]
  rules --> manifest["Write manifest, then verify"]
```

إعادة التشغيل آمنة: تُستبدل الكتل المُدارة (علامات `AI-STACK v4`) في مكانها وتُدمج إدخالات MCP بالاسم، فالتشغيل الثاني يحدّث ولا يكرّر.

### كيف يعمل الوكيل مع Synora (Prompt Master)

يمرّ كل طلب بدورة الحياة نفسها:

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

1. **التصنيف**: نوع الطلب وتعقيده ومخاطره، وهل يمسّ الواجهة.
2. **التحقيق**: فهم قاعدة الشيفرة بالأدوات أدناه والبحث عن شيفرة موجودة يمكن إعادة استخدامها.
3. **الصقل**: تحويل الطلب إلى موجّه دقيق و**معاينة** الخطة.
4. **التنفيذ**: إذا كان الطلب واضحًا يتابع الوكيل بنفسه؛ ويسأل عند غموض جوهري ويتوقف لطلب الموافقة قبل أي إجراء مدمّر.
5. **التحقق** باختبارات المشروع وlint وفحص الأنواع والبناء، وباستخدام agent-browser لأعمال الواجهة.
6. **Pre-mortem** مرة واحدة في النهاية: مخاطر Critical/High تمنع الإكمال، وMedium تُسجَّل، وInformational تُذكر فقط.

Grill Me (مراجعة الخطة بسؤال واحد في كل مرة) للمهام المعقدة فقط. وتُختبر الواجهة عبر [agent-browser](https://github.com/vercel-labs/agent-browser)؛ وما لا يستطيع فحصه يصبح مستند اختبار يدوي في `.synora/manual-tests/` بحالة `Status: PENDING`، و«قيد الانتظار» لا تعني «مكتمل».

في Claude Code تفرض الـ hooks هذه الخطوات. وفي بقية الوكلاء هي قواعد يتبعها الوكيل.

## الأدوات

| الأداة | النوع | الاستخدام |
|--------|-------|-----------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | خادم MCP | رسم معرفي دائم للشيفرة: «من يستدعي X»، البنية، الشيفرة الميتة |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | رسوم معرفية لكل مجلد يستطيع الوكيل الاستعلام عنها |
| [semble](https://github.com/MinishLab/semble) | خادم MCP | بحث دلالي في الشيفرة يعيد المقطع المطلوب بالضبط |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | يضغط مخرجات الأوامر المزدحمة قبل وصولها إلى الوكيل |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | أتمتة متصفح حقيقي لاختبار الواجهة |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قاعدة | أساس دورة الطلب أعلاه |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قاعدة | عادات أقل شيفرة: أعد الاستخدام أولًا، واكتب الضروري فقط |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قاعدة | إجابات قصيرة ومباشرة |
| [grill-me](https://github.com/bradford-marais/grill-me) | قاعدة | اختبار الخطة بسؤال واحد في كل مرة |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قاعدة | اسأل «كيف سيفشل هذا؟» قبل الانتهاء |

يستخدم الوكيل أدوات السياق عندما تحتاجها المهمة؛ ولا تعمل مع كل طلب. انظر [شكر خاص](#شكر-خاص).

## الترقية

```bash
synora upgrade
```

لكل أداة مثبّتة يقارن `synora upgrade` الإصدار الحالي بأحدث إصدار في المصدر الأصلي، ويرقّي المتأخر منها، ويصلح ما لم يعد يعمل (مثل بيئة `uv tool` التالفة). ثم يحدّث تسجيل MCP والقواعد للوكلاء الذين اخترتهم ويسجّل الإصدارات الجديدة في manifest.

| الأداة | أحدث إصدار من | طريقة الترقية |
|--------|----------------|----------------|
| codebase-memory-mcp | GitHub releases وPyPI | `uv tool upgrade` (أو إعادة التثبيت)؛ و`install.sh` الخاص به للملف التنفيذي الأصلي |
| graphify | PyPI (`graphifyy`) | `uv tool upgrade` |
| semble | PyPI | `uv tool upgrade` |
| rtk | GitHub releases | `cargo install` إن ثُبّت عبر cargo، وإلا `install.sh` أو npm |
| agent-browser | npm | `agent-browser upgrade` ثم `agent-browser install` |

```bash
synora upgrade --check            # تقرير فقط؛ رمز الخروج 1 إن وُجد قديم أو معطوب
synora upgrade --install-missing  # ثبّت أيضًا الأدوات غير المثبّتة
synora upgrade --skip-configs     # رقِّ الأدوات دون لمس ملفات الوكلاء
```

إذا تعذّر الاتصال بالشبكة يظهر أحدث إصدار كـ `?` وتُترك الأداة كما هي. ولا يحدّث Synora نفسه تلقائيًا: عند وجود وسم أحدث يطبع `upgrade` أمر `uvx` اللازم لتشغيله.

## التكامل مع Claude Code

اختيار `claude-code` يثبّت `.claude/` وفيه hooks لـ 7 أحداث وقواعد وستة وكلاء فرعيين وخمس مهارات.

- **بوابة دورة الحياة**: يُمنع التعديل وأوامر shell المغيّرة للحالة حتى تصل المهمة إلى `executing`؛ والأوامر المدمّرة والبعيدة (مثل `git push`) تطلب موافقة؛ وتُرفض أطر اختبار المتصفح القديمة.
- **نموذج لكل دور**: Opus للـ architect والـ reviewer، وSonnet للـ implementer والـ investigator والـ ui-tester، وHaiku للتعديلات الآلية. يُنفَّذ العمل المستقل بالتوازي والمعتمد بالتتابع.
- **الوكلاء الفرعيون يلتزمون بالقواعد نفسها** (يُحقن ملخص قصير للسياسة عند بدء كل منهم).
- **أدلة قبل «تم»**: تُشغَّل الاختبارات وlint والأنواع والبناء وفحوص الواجهة عبر `task.mjs gate` وتُسجَّل. والتعديل بعد آخر تشغيل يجعل ذلك الدليل قديمًا.
- **فحص حساب GitHub**: اضبط `requiredGithubAccount` في `.claude/synora.config.json` فيطلب `git push` تأكيدًا إن كنت مسجّلًا بحساب آخر.
- **التغييرات تُكتشف ولا يُبلَّغ عنها**: يُسجَّل خط أساس لشجرة العمل عند بدء المهمة ويُقارَن عند كل قرار (git status وHEAD، أو تجزئة الملفات خارج git). أي تعديل عبر Bash أو Python أو أي أداة أخرى يتطلب نفس البوابات كأداة Edit، والتعديلات السابقة لبدء المهمة لا تُنسب إليها. إذا تعذّر التحقق من التغييرات تبقى البوابات مطلوبة للمهام المعدِّلة.
- **بوابة الواجهة = تشغيل حقيقي لـ agent-browser**: عند تشغيل `gate ui` تُسجَّل كل استدعاءات `agent-browser` (المعاملات ورمز الخروج ومسار لقطة الشاشة وتجزئتها). لا تنجح البوابة إلا إذا شُغّل agent-browser فعلًا ونجح، ونُفّذت `open` و`snapshot` وتحقق واحد على الأقل، والتُقطت لقطة صالحة غير معدّلة بواسطة agent-browser نفسه. التعليق أو ملف PNG مصطنع أو لقطة مهمة أخرى ليست دليلًا. إذا لم يتوفر agent-browser تبقى البوابة **غير محسومة** وتُنشأ وثيقة اختبار يدوي، ولا يوجد رجوع إلى Playwright.
- **حالة مستقلة لكل مهمة**: لكل مهمة مجلد في `.claude/state/tasks/<id>/` ولكل جلسة مؤشرها الخاص؛ المهمة الجديدة أو الجلسة الثانية لا تستبدل أدلة غير مكتملة. الأوامر `task.mjs list` / `adopt` / `archive` (ينقل ولا يحذف). تُنسخ الحالة المشتركة من v4.2.0 عند أول استخدام ولا تُحذف.
- **تحديد النموذج**: أسماء مستعارة ومعرّفات دقيقة فقط؛ `opusplan` وضع هجين (Opus في وضع التخطيط فقط وSonnet أثناء التنفيذ) مع إحالة إلى `synora-architect` (Opus)؛ النموذج المجهول أو المفقود يعطي تشخيصًا ظاهرًا.
- **سياسة الفشل**: الأحداث الإلزامية الثلاثة (`UserPromptSubmit` و`PreToolUse` و`Stop`) **تُغلق** عند تعذّر التقييم (بما في ذلك فشل تحميل المحرك) وتطبع طريقة الاسترداد؛ أحداث التشخيص تسمح بالمرور. وحدك تأذن بالتجاوز: `! node .claude/synora/task.mjs override --reason "…"` (لهذه المهمة فقط ويظهر في كل تقرير) أو `SYNORA_HOOK_FAILURE=allow` في الـ shell الخاص بك.
- **حارس الدمج (CI)**: يعمل `merge-guard.yml` عند كل دفع وعند كل مراجعة تُرسَل أو تُلغى. يُقرأ المعتمِدون والفحوص المطلوبة من الفرع **الأساسي** (`.github/synora-approvers.json`). يجب أن تنجح فحوص CI المطلوبة على commit رأس الـ PR؛ وعند وجود اختبار يدوي أو قرار مستخدم يلزم review على GitHub من معتمِد مخوَّل على **ذلك الـ commit** (كتابة `Status: APPROVED` في Markdown لا تكفي؛ الموافقات القديمة أو الملغاة أو الخاصة بـ commit آخر تُتجاهل)؛ وأي نتيجة Critical/High مفتوحة تمنع الدمج. استيراد `.github/rulesets/main.json` في GitHub يقع عليك والملف وحده لا يفرض شيئًا. قيد معروف: لا يسمح GitHub لكاتب الـ PR بالموافقة عليه، فيلزم معتمِد ثانٍ للمشرف الوحيد.

أوامر البوابات في `.claude/synora.config.json`؛ ينشئه Synora مرة واحدة ولا يستبدله أبدًا. تُسجَّل الأخطاء في `.claude/state/hook-errors.log` ويفحص `task.mjs doctor` الحالة. قيد: الوكيل الذي يملك وصولًا حرًّا إلى الـ shell ما زال قادرًا على تزوير ما يوجد على القرص المحلي؛ حارس CI والـ ruleset والمراجعة البشرية خط الدفاع الأخير. جلستان على نفس شجرة العمل تريان تغييرات بعضهما (استخدم `git worktree` لكل جلسة).

## طرق تثبيت أخرى

```bash
# استنسخ ثم افتح INSTALL.md في الوكيل
git clone git@github-hossein:hossein-mohseni/synora.git

# أو اجلب INSTALL.md فقط من إصدار محدد
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.1/INSTALL.md -o INSTALL.md
```

## الإصدارات

تتبع وسوم Git نظام semver وتقابل إصدار المكدس في `.ai-stack/manifest.json`.

| وسم المستودع | المكدس | أبرز ما فيه |
|--------------|--------|-------------|
| `v4.2.1` | `4.2` | تحصين: كشف تغييرات مستقل عن الأداة، قائمة سماح لـ shell، تسجيل تشغيل agent-browser الحقيقي، حالة لكل مهمة، موافقة دمج موثوقة |
| `v4.2.0` | `4.2` | تثبيت لكل وكيل، و`synora upgrade`، ودورة الطلب، وhooks لـ Claude Code؛ وأُزيلت أداة ضغط السياق |
| `v4.1.3` | `4.1` | صحة MCP وskills-check وponytail وروابط الأدوات |
| `v4.1.2` | `4.1` | منتقي ACLI وصقل المكدس |
| `v4.1.0` | `4.1` | تثبيت CLI تلقائي عبر uv |

التفاصيل في [CHANGELOG.ar.md](CHANGELOG.ar.md).

## المتطلبات الأساسية

| المتطلب | الاستخدام |
|---------|-----------|
| Python 3.10+ و**uv** (أو pipx) | تشغيل `synora`؛ وتثبيت codebase-memory-mcp وgraphify وsemble |
| **git** | اكتشاف مساحة العمل |
| Node.js 18+ وnpm | agent-browser، ومسار npm لـ rtk، وhooks الخاصة بـ Claude Code |

يُضاف `$HOME/.local/bin` إلى PATH للعمليات الفرعية، وإلى `~/.bashrc` / `~/.zshrc` إن وُجدا.

## استكشاف الأخطاء

| المشكلة | الحل |
|---------|------|
| أداة تظهر `broken` | شغّل `synora upgrade`؛ فهو يعيد تثبيت بيئة `uv tool` التالفة |
| لا تظهر خوادم MCP في الوكيل | أعد تحميل لوحة MCP؛ وشغّل `synora mcp-health` |
| الأداة غير موجودة | تأكد أن `$HOME/.local/bin` في PATH وأعد فتح الطرفية |
| الوكيل يعيد التثبيت في كل جلسة | يجب أن يحوي `.ai-stack/manifest.json` على `"version": "4.2"` |
| graphify ينفد من الذاكرة في مستودع كبير | يعيد المثبّت المحاولة تلقائيًا بـ `--no-cluster` |
| semble بلا أمر `index` | سخّنه بـ `semble search . --top-k 1` |
| pip محجوب على Python النظام | يجرّب المثبّت `uv` ثم `pipx` ثم `pip --break-system-packages` |

## الأسئلة الشائعة

**هل إعادة تشغيل bootstrap آمنة؟**
نعم. تُستبدل الكتل المُدارة في مكانها وتُدمج إدخالات MCP بالاسم، فلا شيء يتكرر.

**هل يمكن استخدام عدة وكلاء على مستودع واحد؟**
نعم: `--agents cursor,claude-code`. تُثبَّت الأدوات مرة واحدة ويحصل كل وكيل على ملفاته.

**كيف أضيف وكيلًا أو أغيّره لاحقًا؟**
شغّل `synora bootstrap --agents <القائمة الجديدة>` من جديد. الملفات المكتوبة سابقًا لا تُحذف.

**كيف أرقّي؟**
`synora upgrade`. وللانتقال إلى إصدار أحدث من Synora شغّله عبر `uvx --from git+https://github.com/hossein-mohseni/synora@<tag> synora upgrade`.

**قادم من 4.1؟**
أُزيلت أداة ضغط السياق ويُنظَّف إدخال MCP الخاص بها من الملفات التي يديرها Synora. وصارت ملفات الوكلاء تُكتب للوكلاء الذين تختارهم فقط، ولم يعد يُنشأ `.ai-stack/rules` ولا `.github/instructions`. شغّل `synora bootstrap --agents <ids>` مرة واحدة.

**هل أحتاج كل الأدوات؟**
codebase-memory وsemble هما الأساس. وrtk اختياري؛ بدونه تعمل الأوامر دون تصفية.

## هيكل المشروع

```
synora/
├── INSTALL.md            نسخة قابلة للتنفيذ بواسطة الوكيل من bootstrap
├── pyproject.toml        حزمة Python (أمر synora)
├── synora/               CLI: bootstrap وverify وupgrade وخريطة ملفات كل وكيل (surfaces.py)
│   └── payload/claude/   ما يُنسخ إلى .claude/ (hooks وقواعد ووكلاء فرعيون ومهارات)
├── tests/                اختبارات الوحدة وفحص الواجهة عبر agent-browser
├── .github/              CI وسير عمل merge-guard وruleset وCODEOWNERS
├── README*.md وCHANGELOG*.md
└── LICENSE
```

في مشروعك الخاص يضيف Synora المجلد `.ai-stack/` (manifest وذاكرة مؤقتة) والملفات المذكورة في «الوكلاء المدعومون».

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
