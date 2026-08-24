<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · **فارسی** · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.1.3-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3)
[![Stack](https://img.shields.io/badge/stack-4.1-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>پشته بهینه‌سازی AI برای عامل‌های کدنویسی. زمینه سریع‌تر، توکن کمتر، گردش‌کار هوشمندتر.</em>

</div>

## Synora چیست؟

Synora یک **لایه بهینه‌سازی مستقل از مدل و توانی** برای عامل‌های کدنویسی AI است. [INSTALL.md](INSTALL.md) را در هر پروژه قرار دهید، به عامل بگویید آن را دنبال کند، و Synora خط لوله کامل را راه‌اندازی می‌کند: حافظه پایدار کد، جستجوی معنایی، گراف‌های دانش، فشرده‌سازی زمینه، کاهش توکن و قوانین رفتاری — یک‌بار برای **همه** عامل‌های پشتیبانی‌شده از طریق یک `AGENTS.md` واحد.

## شروع سریع

### نصب خودکار (uv) — پیشنهادی برای ترمینال

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora bootstrap
```

عامل AI را تشخیص می‌دهد، ابزارها را نصب می‌کند و manifest پشته ۴.۱ را می‌سازد.

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora detect
uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.3 synora verify
```

نیاز: [uv](https://docs.astral.sh/uv/) و Python 3.10+.

### نصب دستی (راه‌اندازی عامل)

1. [INSTALL.md](INSTALL.md) را در عامل AI باز کنید.
2. بگویید: **«Follow INSTALL.md and bootstrap this workspace.»**
3. عامل فازهای A–18 را یک‌بار اجرا می‌کند.
4. جلسات بعدی از manifest **فعال** می‌شوند بدون نصب مجدد.

## خط لوله پشته

Synora دو جریان دارد: **bootstrap** (یک‌بار برای هر پروژه) و **زمان اجرا** (هر درخواست عامل).

### جریان نصب bootstrap

```mermaid
flowchart TB
  start["synora bootstrap"] --> detect["شناسایی ACLI روی دستگاه"]
  detect --> pick["انتخابگر تعاملی"]
  pick --> p2["فاز ۲: scaffold"]
  p2 --> p3["فاز ۳: codebase-memory-mcp + index"]
  p3 --> p4["فاز ۴: graphify + گراف هر ریشه"]
  p4 --> p5["فاز ۵: semble + warmup"]
  p5 --> p6["فاز ۶: headroom"]
  p6 --> p7["فاز ۷: rtk"]
  p7 --> p8["فاز ۸: agent-browser"]
  p8 --> p9["فاز ۹: ادغام MCP همه عامل‌ها"]
  p9 --> p10["فاز ۱۰-۱۲: AGENTS.md + قوانین"]
  p10 --> p13["فاز ۱۳-۱۴: orchestrator"]
  p13 --> p18["فاز ۱۸: manifest.json"]
```

### جریان درخواست زمان اجرا (هر جلسه، هر درخواست)

مطابق ترتیب استاندارد در [INSTALL.md](INSTALL.md) و `AGENTS.md`:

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
  exec -->|UI_مرورگر| browser["agent-browser"]
  exec -->|قبل_تصمیم| grill["grill-me"]
  exec -->|بعد_تصمیم| premortem["pre-mortem"]
```

**ترتیب زمان اجرا:** codebase-memory-mcp → graphify → semble → rtk → headroom → prompt-master → **ponytail** → caveman ultra → اجرا؛ در صورت نیاز agent-browser / grill-me / pre-mortem.

## محتوای پشته

| ابزار | نوع | نقش |
|-------|-----|-----|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | سرور MCP | گراف دانش پایدار، ~۱۲۰× توکن کمتر نسبت به grep/read |
| [graphify](https://github.com/safishamsi/graphify) | CLI | گراف دانش دامنه‌ای برای هر ریشه منبع |
| [semble](https://github.com/MinishLab/semble) | سرور MCP | جستجوی معنایی کد (~۹۸٪ توکن کمتر) |
| [headroom](https://github.com/chopratejas/headroom) | npm | فشرده‌سازی زمینه (۶۰–۹۵٪) |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | پروکسی کاهش توکن (۶۰–۹۰٪ صرفه‌جویی) |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | خودکارسازی مرورگر واقعی |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قانون رفتاری | طبقه‌بندی وظیفه قبل از اجرا (۹ حالت) |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قانون رفتاری | نردبان کد توسعه‌دهنده ارشد تنبل (~۵۴٪ کد کمتر، همیشه فعال) |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قانون رفتاری | خروجی حداقلی (~۶۵٪ کاهش توکن) |
| [grill-me](https://github.com/bradford-marais/grill-me) | قانون رفتاری | آزمون استرس طرح (یک سؤال در هر بار) |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قانون رفتاری | تحلیل ریسک با فرض شکست (ببر / فیل) |

قوانین رفتاری در `AGENTS.md` و پیکربندی عامل هستند. Synora مهارت‌های بالادستی را سازگار می‌کند — [سپاس ویژه](#سپاس-ویژه).

## نصب بر اساس عامل

### Cursor

1. این مخزن را کلون یا کپی کنید (یا فقط [INSTALL.md](INSTALL.md) را اضافه کنید).
2. پروژه را در Cursor باز کنید و چت عامل را شروع کنید.
3. [INSTALL.md](INSTALL.md) را ضمیمه کنید و بگویید: *Follow INSTALL.md and bootstrap this workspace.*
4. پس از راه‌اندازی تأیید کنید:
   - `.ai-stack/manifest.json` مقدار `"version": "4.0"` را نشان دهد
   - `AGENTS.md` یک بلوک مدیریت‌شده `AI-STACK v4` داشته باشد
   - MCP در `~/.cursor/mcp.json` ادغام شده باشد
   - `.cursor/rules/*.mdc` از قوانین مشترک آینه شده باشد

### Claude Code

1. [INSTALL.md](INSTALL.md) را در ریشه پروژه قرار دهید.
2. Claude Code را در آن پوشه اجرا کنید.
3. درخواست: *Follow INSTALL.md and bootstrap this workspace.*
4. پس از راه‌اندازی: `./.mcp.json`، `CLAUDE.md` → `AGENTS.md`، manifest نسخه `4.0`.

### Codex CLI (ChatGPT)

1. [INSTALL.md](INSTALL.md) را در ریشه پروژه قرار دهید.
2. `codex` را از آن پوشه اجرا کنید.
3. درخواست: *Follow INSTALL.md and bootstrap this workspace.*
4. پس از راه‌اندازی: `~/.codex/config.toml` و `AGENTS.md` را بررسی کنید.

### سایر عامل‌های پشتیبانی‌شده

| عامل | فایل ورودی | مسیر MCP | یادداشت |
|------|------------|----------|---------|
| GitHub Copilot | `.github/copilot-instructions.md` | `.vscode/mcp.json` | `AGENTS.md` را هم می‌خواند |
| Antigravity | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` | Antigravity را به MCP پروژه متصل کنید |
| Gemini CLI | `GEMINI.md` | `~/.gemini/settings.json` | اشاره‌گر نازک → `AGENTS.md` |
| Windsurf | `.windsurfrules` | — | قوانین در `.windsurf/rules/` |
| Cline / Roo | `.clinerules` | — | اشاره‌گر نازک → `AGENTS.md` |

## گزینه‌های پیشرفته نصب

**کلون سپس راه‌اندازی:**

```bash
git clone git@github-hossein:hossein-mohseni/synora.git
cd synora
```

**دریافت INSTALL.md بدون کلون:**

```bash
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.1.3/INSTALL.md -o INSTALL.md
```

## نسخه‌گذاری و انتشار

Synora از **برچسب‌های Git معنایی** هم‌تراز با **نسخه پشته** در `.ai-stack/manifest.json` استفاده می‌کند.

| برچسب مخزن | نسخه پشته | معنی |
|------------|-----------|------|
| `v4.1.3` | `4.1` | انتشار فعلی — MCP health، skills-check، ponytail، لینک همه ابزارها |
| `v4.1.2` | `4.1` | انتخابگر ACLI و پولیش پشته |
| `v4.1.0` | `4.1` | نصب خودکار CLI با uv |
| `v4.0.0` | `4.0` | مستندات و نصب‌کننده عمومی اول |

تاریخچه انتشار: [CHANGELOG.fa.md](CHANGELOG.fa.md).

## پیش‌نیازها

| نیاز | استفاده |
|------|---------|
| **git** | کلون، manifest، کشف workspace |
| **Node.js 18+** و **npm** | headroom، rtk، agent-browser |
| **Python 3.10+** | codebase-memory-mcp، graphify، semble |
| **uv** (پیشنهادی) یا **pipx** | نصب ابزارهای Python |

## تأیید نصب

```bash
cat .ai-stack/manifest.json | grep '"version"'
codebase-memory-mcp --version
graphify --version
rtk --version
grep -c 'AI-STACK v4' AGENTS.md
```

فاز ۱۷ در [INSTALL.md](INSTALL.md) چک‌لیست کامل را خودکار اجرا می‌کند.

## عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| نصب مجدد هر جلسه | `.ai-stack/manifest.json` — `"version"` باید `"4.0"` باشد |
| سرورهای MCP تکراری | راه‌اندازی مجدد؛ ادغام با کلید |
| graphify OOM | بازگشت خودکار به `--no-cluster` |
| semble بدون `index` | `semble search . --top-k 1` |
| ابزار در PATH نیست | `$HOME/.local/bin` را به shell اضافه کنید |

## پرسش‌های متداول

**اجرای مجدد INSTALL.md امن است؟** بله — Synora توانی است.

**چند عامل روی یک مخزن؟** بله — یک `AGENTS.md`، اشاره‌گرهای نازک، MCP مشترک.

**ارتقا از ۴.۰ به ۴.۱؟** برچسب Git منطبق را checkout کنید و [INSTALL.md](INSTALL.md) را دوباره باز کنید.

## ساختار پروژه

```
synora/
├── README.md / README.zh.md / README.fa.md / README.ar.md
├── INSTALL.md
├── CHANGELOG.md / CHANGELOG.fa.md / …
├── LICENSE
└── .ai-stack/
```

## سپاس ویژه

| پروژه | مخزن | نقش در Synora |
|-------|------|---------------|
| codebase-memory-mcp | [DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | سرور MCP گراف دانش |
| graphify | [safishamsi/graphify](https://github.com/safishamsi/graphify) | گراف‌های دانش دامنه‌ای |
| semble | [MinishLab/semble](https://github.com/MinishLab/semble) | جستجوی معنایی MCP |
| headroom | [chopratejas/headroom](https://github.com/chopratejas/headroom) | فشرده‌سازی زمینه |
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
