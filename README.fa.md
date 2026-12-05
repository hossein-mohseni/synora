<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · **فارسی** · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.0-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.0)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>پشته بهینه‌سازی AI برای عامل‌های کدنویسی. زمینه سریع‌تر، توکن کمتر، گردش‌کار هوشمندتر.</em>

</div>

## Synora چیست؟

Synora یک **لایه بهینه‌سازی مستقل از مدل و توانی** برای عامل‌های کدنویسی AI است. ابزارهای پشته را یک‌بار نصب می‌کند (حافظه پایدار کد، جستجوی معنایی، گراف دانش، کاهش توکن، تست مرورگر) و **فقط فایل‌های عامل‌هایی را می‌نویسد که انتخاب کرده‌اید** — Cursor، Claude Code، Codex، Gemini، Copilot، Antigravity، Windsurf یا Cline؛ برای عامل‌هایی که استفاده نمی‌کنید چیزی نوشته نمی‌شود. روی آن، چرخه اجباری درخواست (Prompt Master)، دروازه‌های کیفیت مبتنی بر شواهد و — در Claude Code — ارکستراسیون اجباری با hook قرار دارد.

## شروع سریع

### نصب خودکار (uv) — پیشنهادی برای ترمینال

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora bootstrap
```

عامل‌های AI نصب‌شده روی دستگاه را تشخیص می‌دهد و اجازه انتخاب می‌دهد. **فقط عامل‌های انتخاب‌شده فایل و پیکربندی می‌گیرند** و بقیه دست‌نخورده می‌مانند؛ با `--agents cursor,claude-code` (هر شناسه پشتیبانی‌شده یا `all` = همه عامل‌های شناسایی‌شده) انتخابگر را رد کنید. اگر هیچ عاملی انتخاب نشود فقط ابزارها نصب می‌شوند. برای ارتقای پشته از `synora upgrade` استفاده کنید.

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.0 synora verify
```

نیاز: [uv](https://docs.astral.sh/uv/) و Python 3.10+.

### نصب دستی (راه‌اندازی عامل)

1. [INSTALL.md](INSTALL.md) را در عامل AI باز کنید.
2. بگویید: **«Follow INSTALL.md and bootstrap this workspace.»**
3. عامل فازهای A–18 را یک‌بار اجرا می‌کند.
4. جلسات بعدی از manifest **فعال** می‌شوند بدون نصب مجدد.

## نحوه کار

Synora دو جریان دارد: **bootstrap** (یک‌بار برای هر پروژه) و **چرخه حیات درخواست** (هر درخواست).

### جریان نصب bootstrap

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

### چرخه حیات درخواست (Prompt Master)

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

- **Prompt Master** هر درخواست را دسته‌بندی، بررسی و به یک پرامپت پالایش‌شده تبدیل می‌کند، پیش‌نمایش نشان می‌دهد و بعد اجرا می‌کند. اگر درخواست روشن باشد خودکار ادامه می‌دهد، در ابهام اساسی می‌پرسد و برای کارهای مخرب تأیید می‌گیرد. در Claude Code با hookها اجباری می‌شود؛ در بقیه یک قاعده است که عامل از آن پیروی می‌کند.
- **ابزارهای زمینه** (codebase-memory، graphify، semble، rtk) در صورت نیاز استفاده می‌شوند، نه به‌صورت خط لوله همیشه‌روشن.
- **Grill Me** فقط برای کارهای پیچیده است. **Pre-mortem** یک‌بار در پایان اجرا می‌شود؛ یافته‌های Critical/High مانع تکمیل می‌شوند، Medium ثبت می‌شود و Informational فقط گزارش می‌شود.
- **تست UI** فقط با [agent-browser](https://github.com/vercel-labs/agent-browser) انجام می‌شود — بدون Playwright و بدون جایگزین پنهان. آنچه قابل بررسی نباشد به سند تست دستی تبدیل می‌شود (`Status: PENDING` یعنی تمام‌نشده).

## محتوای پشته

| ابزار | نوع | نقش |
|-------|-----|-----|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | سرور MCP | گراف دانش پایدار، ~۱۲۰× توکن کمتر نسبت به grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI | گراف دانش دامنه‌ای برای هر ریشه منبع |
| [semble](https://github.com/MinishLab/semble) | سرور MCP | جستجوی معنایی کد (~۹۸٪ توکن کمتر) |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | پروکسی کاهش توکن (۶۰–۹۰٪ صرفه‌جویی) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | خودکارسازی مرورگر واقعی |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قانون رفتاری | طبقه‌بندی وظیفه قبل از اجرا (۹ حالت) |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قانون رفتاری | نردبان کد توسعه‌دهنده ارشد تنبل (~۵۴٪ کد کمتر، همیشه فعال) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قانون رفتاری | خروجی حداقلی (~۶۵٪ کاهش توکن) |
| [grill-me](https://github.com/bradford-marais/grill-me) | قانون رفتاری | آزمون استرس طرح (یک سؤال در هر بار) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قانون رفتاری | تحلیل ریسک با فرض شکست (ببر / فیل) |

قوانین رفتاری در فایل قوانین/سیاست هر عامل انتخاب‌شده نوشته می‌شوند. Synora مهارت‌های بالادستی را سازگار می‌کند — [سپاس ویژه](#سپاس-ویژه).

## نصب بر اساس عامل

هر عامل **دقیقاً** همین فایل‌ها را می‌گیرد و چیز دیگری نه (`synora/surfaces.py` تنها منبع حقیقت است):

| عامل | سیاست / قوانین | سرورهای MCP |
|------|-----------------|--------------|
| Cursor | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo | `.clinerules` | — |

همیشه نوشته می‌شود (مستقل از عامل): `.ai-stack/manifest.json`، `ai-stack-orchestrator.js` و ورودی‌های `.gitignore` / `.sembleignore` / `.env.example`.

```bash
synora bootstrap --agents cursor
synora bootstrap --agents cursor,claude-code
```

- سرورهای MCP (`codebase-memory`، `semble`، `graphify`) بر اساس کلید در این پیکربندی‌ها ادغام می‌شوند و سرورهای دیگر شما حفظ می‌شوند.
- اجرای دوباره با انتخاب متفاوت، فایل‌های نوشته‌شده قبلی را حذف نمی‌کند.
- `--globals` فقط برای عامل‌های انتخاب‌شده اشاره‌گر سطح کاربر می‌نویسد.

## ارتقای پشته

```bash
synora upgrade                     # detect -> upstream -> upgrade/repair -> re-sync selected agents
synora upgrade --check             # report only; exit 1 if outdated/broken
synora upgrade --install-missing
synora upgrade --skip-configs
```

- فقط ابزارهای نصب‌شده بررسی می‌شوند؛ ابزاری که روی `PATH` هست اما کار نمی‌کند (مثلاً محیط خراب `uv tool`) **broken** گزارش و با نصب مجدد تعمیر می‌شود.
- آفلاین یا محدودشده؟ بالادست `?` نشان داده می‌شود، ابزار دست‌نخورده می‌ماند و برنامه خراب نمی‌شود.
- سپس ثبت MCP و سیاست/قوانین فقط برای **عامل‌های انتخاب‌شده** تازه می‌شود و نسخه ابزارها در manifest ثبت می‌شود.
- نسخه خود Synora با تگ‌های Git مقایسه و با دستور `uvx` گزارش می‌شود؛ هرگز خودش را جایگزین نمی‌کند.
- منبع نسخه‌ها: codebase-memory-mcp (GitHub/PyPI)، graphify و semble (PyPI)، rtk (GitHub)، agent-browser (npm).

## Claude Code: ارکستراسیون اجباری

`synora bootstrap --agents claude-code` (یا `synora claude-init`) پوشه `.claude/` را نصب می‌کند: hook برای ۷ رویداد، قوانین، ۶ زیرعامل و ۵ مهارت.

- **hookها چرخه حیات را اجباری می‌کنند:** تا رسیدن به `executing` ویرایش و دستورهای تغییردهنده shell رد می‌شوند؛ دستورهای مخرب و `git push` ابتدا می‌پرسند؛ فریم‌ورک‌های قدیمی مرورگر رد می‌شوند.
- **مدل هر عامل صریح است:** Opus برای architect/reviewer، Sonnet برای implementer/investigator/ui-tester، Haiku برای mechanic؛ `opusplan` استفاده نمی‌شود.
- **همه زیرعامل‌ها سیاست را به ارث می‌برند** (تزریق خلاصه در `SubagentStart`).
- **تکمیل به شواهد نیاز دارد:** دروازه‌های تست/lint/نوع/build/UI با `task.mjs gate` اجرا و ثبت می‌شوند؛ ویرایش پس از آخرین اجرا شواهد را باطل می‌کند.
- **نگهبان حساب GitHub:** `requiredGithubAccount` را در `.claude/synora.config.json` تنظیم کنید؛ اگر حساب متفاوت باشد `git push` می‌پرسد.
- hookها در خطای داخلی **fail-open** هستند (لاگ در `.claude/state/hook-errors.log`).

دستورهای دروازه را در `.claude/synora.config.json` تنظیم کنید؛ Synora آن را بازنویسی نمی‌کند.

## گزینه‌های پیشرفته نصب

**کلون سپس راه‌اندازی:**

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
```

**دریافت INSTALL.md بدون کلون:**

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.0/INSTALL.md -o INSTALL.md
```

## نسخه‌گذاری و انتشار

Synora از **برچسب‌های Git معنایی** هم‌تراز با **نسخه پشته** در `.ai-stack/manifest.json` استفاده می‌کند.

| برچسب مخزن | نسخه پشته | معنی |
|------------|-----------|------|
| `v4.2.0` | `4.2` | فعلی — نصب محدود به عامل‌های انتخاب‌شده، `synora upgrade`، چرخه Prompt Master، اجبار با hook در Claude؛ ابزار فشرده‌سازی زمینه حذف شد |
| `v4.1.3` | `4.1` | MCP health، skills-check، ponytail، لینک همه ابزارها |
| `v4.1.2` | `4.1` | انتخابگر ACLI و پولیش پشته |
| `v4.1.0` | `4.1` | نصب خودکار CLI با uv |
| `v4.0.0` | `4.0` | مستندات و نصب‌کننده عمومی اول |

تاریخچه انتشار: [CHANGELOG.fa.md](CHANGELOG.fa.md).

## پیش‌نیازها

| نیاز | استفاده |
|------|---------|
| **git** | کلون، manifest، کشف workspace |
| **Node.js 18+** و **npm** | rtk، agent-browser |
| **Python 3.10+** | codebase-memory-mcp، graphify، semble |
| **uv** (پیشنهادی) یا **pipx** | نصب ابزارهای Python |

## تأیید نصب

```bash
cat .ai-stack/manifest.json | grep '"version"'
codebase-memory-mcp --version
graphify --version
rtk --version
synora verify
```

فاز ۱۷ در [INSTALL.md](INSTALL.md) چک‌لیست کامل را خودکار اجرا می‌کند.

## عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| نصب مجدد هر جلسه | `.ai-stack/manifest.json` — `"version"` باید `"4.2"` باشد |
| سرورهای MCP تکراری | راه‌اندازی مجدد؛ ادغام با کلید |
| graphify OOM | بازگشت خودکار به `--no-cluster` |
| semble بدون `index` | `semble search . --top-k 1` |
| ابزار در PATH نیست | `$HOME/.local/bin` را به shell اضافه کنید |

## پرسش‌های متداول

**اجرای دوباره INSTALL.md امن است؟** بله — Synora توانی است: بررسی manifest، جایگزینی بلوک مدیریت‌شده و ادغام MCP بر اساس کلید از تکرار جلوگیری می‌کنند.

**چند عامل روی یک مخزن؟** بله — چند عامل انتخاب کنید (`--agents cursor,claude-code`)؛ هر کدام فایل‌ها و پیکربندی MCP خودش را می‌گیرد و ابزارهای مشترک یک‌بار نصب می‌شوند. عامل‌های انتخاب‌نشده دست‌نخورده می‌مانند.

**ارتقای ابزارها؟** `synora upgrade` را اجرا کنید (بخش «ارتقای پشته»).

**آیا همه ابزارها لازم‌اند؟** اگر rtk نباشد به دستورهای ساده برمی‌گردد. سرورهای MCP یعنی codebase-memory و semble هسته هستند.

## ساختار پروژه

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.fa.md / …
├── LICENSE
└── .ai-stack/
```

پس از bootstrap فقط فایل‌های عامل‌های انتخاب‌شده ساخته می‌شوند (بخش «نصب بر اساس عامل»).

## سپاس ویژه

| پروژه | مخزن | نقش در Synora |
|-------|------|---------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | سرور MCP گراف دانش |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | گراف‌های دانش دامنه‌ای |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | جستجوی معنایی MCP |
| rtk | [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | پروکسی کاهش توکن |
| agent-browser | [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser) | خودکارسازی مرورگر |
| prompt-master | [nidhinjs/prompt-master](https://github.com/nidhinjs/prompt-master) | الهام طبقه‌بندی حالت وظیفه |
| ponytail | [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | حداقل‌کد ارشد تنبل (همیشه فعال) |
| caveman | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | خروجی مختصر / caveman ultra |
| grill-me | [bradford-marais/grill-me](https://github.com/bradford-marais/grill-me) | آزمون استرس طرح |
| pre-mortem | [AndyShaman/premortem](https://github.com/AndyShaman/premortem) | تحلیل ریسک با فرض شکست |

همچنین: [mattpocock/skills](https://github.com/mattpocock/skills).

اگر نگهدارنده یکی از این پروژه‌ها هستید و می‌خواهید قدردانی اصلاح شود، issue باز کنید.

## مجوز

[Apache License 2.0](LICENSE)

</div>
