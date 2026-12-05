<div dir="rtl">

<div align="center">

<img src="assets/logo.png" alt="Synora" width="300" />

<br />

[English](README.md) · [中文](README.zh.md) · **فارسی** · [العربية](README.ar.md)

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/badge/release-v4.2.1-green.svg)](https://github.com/hossein-mohseni/synora/releases/tag/v4.2.1)
[![Stack](https://img.shields.io/badge/stack-4.2-orange.svg)](INSTALL.md)

<br /><br />

<h3>
  <img src="assets/icon-48.png" alt="" width="28" height="28" style="vertical-align: middle;" />
  &nbsp;Synora
</h3>

<em>پشته بهینه‌سازی AI برای عامل‌های کدنویسی. زمینه سریع‌تر، توکن کمتر، گردش‌کار هوشمندتر.</em>

</div>

## Synora چیست؟

Synora یک نصب‌کننده خط فرمان است که عامل‌های کدنویسی AI شما (Cursor، Claude Code، Codex، Gemini CLI، Copilot، Antigravity، Windsurf، Cline) را با یک جعبه‌ابزار مشترک و یک شیوه کار مشترک راه‌اندازی می‌کند.

- **ابزارها** که زمینه ارزان و دقیق به عامل می‌دهند: گراف دانش کد، جستجوی معنایی، خروجی کوتاه‌تر دستورها و یک مرورگر واقعی برای بررسی UI.
- **قوانین** که به عامل می‌گویند چطور کار کند: اول درخواست را بفهمد، طرح را نشان بدهد، از کد موجود استفاده کند، کمترین کد را بنویسد، کوتاه جواب بدهد و قبل از اعلام پایان راستی‌آزمایی کند.
- **Hookها** (در Claude Code) که این قوانین را اجباری می‌کنند، نه اینکه فقط درخواست کنند.

یک دستور نصب می‌کند، `synora upgrade` به‌روزش نگه می‌دارد و اجرای دوباره همیشه بی‌خطر است.

## شروع سریع

```bash
uvx --from git+https://github.com/hossein-mohseni/synora@v4.2.1 synora bootstrap
```

آن را در پوشه پروژه اجرا کنید (یا با `--path <پروژه>`). این دستور:

1. عامل‌های نصب‌شده را تشخیص می‌دهد و اجازه می‌دهد آن‌هایی را که استفاده می‌کنید انتخاب کنید.
2. ابزارها (codebase-memory-mcp، graphify، semble، rtk، agent-browser) را نصب و کد شما را ایندکس می‌کند.
3. سرورهای MCP را در پیکربندی MCP عامل‌ها ثبت می‌کند.
4. فایل‌های قوانینی را که هر عامل می‌خواند می‌نویسد (بخش «عامل‌های پشتیبانی‌شده»).
5. نصب را در `.ai-stack/manifest.json` ثبت و `synora verify` را اجرا می‌کند.

بعد از آن **پنل MCP عامل را دوباره بارگذاری کنید** (Cursor: Settings → MCP، Claude Code: ‏`/mcp`) تا سرورهای جدید ظاهر شوند.

به [uv](https://docs.astral.sh/uv/) و Python 3.10+ نیاز دارد؛ agent-browser و hookهای Claude Code به Node.js 18+ هم نیاز دارند.

### دستورها

| دستور | کار |
|-------|-----|
| `synora bootstrap` | ابزارها را نصب و عامل‌ها را پیکربندی می‌کند |
| `synora upgrade` | ابزارها را به آخرین نسخه می‌برد و پیکربندی را تازه می‌کند |
| `synora verify` | ابزارها، سرورهای MCP، قوانین و manifest را بررسی می‌کند |
| `synora detect` | عامل‌های موجود روی این دستگاه را فهرست می‌کند |
| `synora mcp-health` | هر سرور MCP را اجرا و handshake مربوط به initialize را انجام می‌دهد |
| `synora skills-check` | کامل بودن فایل‌های قوانین/سیاست را بررسی می‌کند |
| `synora claude-init` | فقط پوشه `.claude/` مربوط به Claude Code را (دوباره) می‌نویسد |

گزینه‌های پرکاربرد `bootstrap`:

```bash
synora bootstrap --agents cursor,claude-code   # رد کردن انتخابگر؛ شناسه‌ها در جدول زیر، "all" = همه عامل‌های شناسایی‌شده
synora bootstrap --no-interactive              # CI / اسکریپت
synora bootstrap --skip-tools                  # فقط پیکربندی، بدون نصب ابزار
synora bootstrap --dry-run                     # فقط نمایش برنامه، بدون نوشتن
synora bootstrap --globals                     # یادداشت‌های سطح کاربر (~/.claude، ~/.codex، ~/.gemini) را هم برای عامل‌هایتان بنویس
```

ترجیح می‌دهید عامل خودتان این کار را بکند؟ [INSTALL.md](INSTALL.md) را در عامل باز کنید و بگویید: **«طبق INSTALL.md این workspace را راه‌اندازی کن.»** همان مراحل را انجام می‌دهد و در جلسه‌های بعدی به‌جای نصب دوباره، manifest را می‌خواند.

## عامل‌های پشتیبانی‌شده

عامل‌هایی را که استفاده می‌کنید انتخاب کنید؛ Synora فایل‌هایی را که هر کدام می‌خواند می‌نویسد. شناسه‌های جدول همان مقادیر `--agents` هستند.

| عامل (شناسه) | قوانین / سیاست | سرورهای MCP |
|--------------|-----------------|--------------|
| Cursor ‏(`cursor`) | `.cursor/rules/*.mdc` | `.cursor/mcp.json` |
| Claude Code ‏(`claude-code`) | `CLAUDE.md` + `.claude/` | `.mcp.json` |
| Codex CLI ‏(`codex`) | `AGENTS.md` | `~/.codex/config.toml` |
| Gemini CLI ‏(`gemini`) | `GEMINI.md` | `.gemini/settings.json` |
| GitHub Copilot ‏(`copilot`) | `.github/copilot-instructions.md` | `.vscode/mcp.json` |
| Antigravity ‏(`antigravity`) | `AGENTS.md` | `.ai-stack/mcp.antigravity.json` |
| Windsurf ‏(`windsurf`) | `.windsurf/rules/*.md` | `~/.codeium/windsurf/mcp_config.json` |
| Cline / Roo ‏(`cline`) | `.clinerules` | — |

نکته‌ها:

- مسیرهای شروع‌شده با `~` فایل سطح کاربر هستند، چون آن عامل پیکربندی MCP در سطح پروژه ندارد.
- سرورهای MCP بر اساس نام در فایل موجود ادغام می‌شوند؛ سرورهایی که خودتان اضافه کرده‌اید می‌مانند.
- هر پروژه `.ai-stack/manifest.json`، `ai-stack-orchestrator.js` و چند ورودی در `.gitignore` / `.sembleignore` / `.env.example` هم می‌گیرد.
- برای افزودن عامل در آینده، `bootstrap --agents` را با فهرست جدید دوباره اجرا کنید.

## نحوه کار

### نصب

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

اجرای دوباره بی‌خطر است: بلوک‌های مدیریت‌شده (نشانگر `AI-STACK v4`) در جا جایگزین می‌شوند و ورودی‌های MCP بر اساس نام ادغام می‌شوند، پس اجرای دوم به‌روز می‌کند و تکراری نمی‌سازد.

### عامل چگونه با Synora کار می‌کند (Prompt Master)

هر درخواست از یک چرخه ثابت می‌گذرد:

```mermaid
flowchart LR
  received --> classified --> investigating --> refined --> previewed --> executing --> validating --> completed
  classified -. "trivial (--light)" .-> executing
  previewed -. "complex only" .-> grill["Grill Me"]
  executing -. "UI task" .-> browser["agent-browser"]
  validating --> premortem["final Pre-mortem: Critical/High block"] --> completed
```

1. **دسته‌بندی** درخواست (نوع، پیچیدگی، ریسک، و اینکه UI را لمس می‌کند یا نه).
2. **بررسی** کدبیس با ابزارهای زیر و جست‌وجوی کد موجود برای استفاده دوباره.
3. **پالایش** درخواست به یک پرامپت دقیق و **پیش‌نمایش** طرح.
4. **اجرا.** اگر درخواست روشن باشد عامل خودش ادامه می‌دهد؛ در ابهام اساسی می‌پرسد و پیش از کارهای مخرب برای تأیید می‌ایستد.
5. **اعتبارسنجی** با تست، lint، بررسی نوع و build پروژه، و با agent-browser برای کارهای UI.
6. **Pre-mortem** یک‌بار در پایان: ریسک‌های Critical/High مانع تکمیل می‌شوند، Medium ثبت می‌شود و Informational فقط گزارش می‌شود.

Grill Me (مرور طرح با پرسش‌های یکی‌یکی) فقط برای کارهای پیچیده است. UI با [agent-browser](https://github.com/vercel-labs/agent-browser) تست می‌شود؛ هر چیزی که نتواند بررسی کند به یک سند تست دستی در `.synora/manual-tests/` با `Status: PENDING` تبدیل می‌شود و «در انتظار» یعنی «انجام‌نشده».

در Claude Code این مراحل با hook اجباری می‌شوند. در عامل‌های دیگر قوانینی هستند که عامل از آن‌ها پیروی می‌کند.

## جعبه‌ابزار

| ابزار | نوع | کاربرد |
|-------|-----|--------|
| [codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp) | سرور MCP | گراف دانش پایدار کد: «چه کسی X را صدا می‌زند»، معماری، کد مرده |
| [graphify](https://github.com/safishamsi/graphify) | CLI + MCP | گراف دانش برای هر پوشه که عامل می‌تواند از آن پرس‌وجو کند |
| [semble](https://github.com/MinishLab/semble) | سرور MCP | جستجوی معنایی کد که دقیقاً همان قطعه را برمی‌گرداند |
| [rtk](https://github.com/rtk-ai/rtk) | CLI | خروجی شلوغ دستورها را قبل از رسیدن به عامل فشرده می‌کند |
| [agent-browser](https://github.com/vercel-labs/agent-browser) | CLI | اتوماسیون مرورگر واقعی برای تست UI |
| [prompt-master](https://github.com/nidhinjs/prompt-master) | قانون | پایه چرخه درخواست بالا |
| [ponytail](https://github.com/DietrichGebert/ponytail) | قانون | عادت کمترین کد: اول استفاده دوباره، فقط آنچه لازم است |
| [caveman ultra](https://github.com/JuliusBrussee/caveman) | قانون | پاسخ‌های کوتاه و مستقیم |
| [grill-me](https://github.com/bradford-marais/grill-me) | قانون | محک زدن طرح با پرسش‌های یکی‌یکی |
| [pre-mortem](https://github.com/AndyShaman/premortem) | قانون | پیش از پایان بپرسد «این چطور شکست می‌خورد؟» |

عامل ابزارهای زمینه را وقتی کار لازم داشته باشد استفاده می‌کند؛ روی هر درخواست اجرا نمی‌شوند. [سپاس ویژه](#سپاس-ویژه) را ببینید.

## ارتقا

```bash
synora upgrade
```

`synora upgrade` برای هر ابزار نصب‌شده نسخه فعلی را با آخرین نسخه بالادست مقایسه می‌کند، عقب‌مانده‌ها را ارتقا می‌دهد و آن‌هایی را که دیگر اجرا نمی‌شوند (مثلاً محیط خراب `uv tool`) تعمیر می‌کند. سپس ثبت MCP و قوانین عامل‌های انتخابی شما را تازه می‌کند و نسخه‌های جدید را در manifest می‌نویسد.

| ابزار | آخرین نسخه از | روش ارتقا |
|-------|----------------|-----------|
| codebase-memory-mcp | GitHub releases، PyPI | `uv tool upgrade` (یا نصب مجدد)؛ برای باینری بومی `install.sh` خودش |
| graphify | PyPI ‏(`graphifyy`) | `uv tool upgrade` |
| semble | PyPI | `uv tool upgrade` |
| rtk | GitHub releases | اگر با cargo نصب شده `cargo install`، وگرنه `install.sh` یا npm |
| agent-browser | npm | `agent-browser upgrade` و بعد `agent-browser install` |

```bash
synora upgrade --check            # فقط گزارش؛ اگر چیزی قدیمی یا خراب باشد کد خروج 1
synora upgrade --install-missing  # ابزارهای نصب‌نشده را هم نصب کن
synora upgrade --skip-configs     # ابزارها را ارتقا بده، فایل‌های عامل را دست نزن
```

اگر شبکه در دسترس نباشد آخرین نسخه `?` نشان داده می‌شود و آن ابزار همان‌طور می‌ماند. خود Synora خودکار به‌روز نمی‌شود: وقتی تگ جدیدتری باشد، `upgrade` دستور `uvx` لازم برای اجرای آن را چاپ می‌کند.

## یکپارچگی با Claude Code

انتخاب `claude-code` پوشه `.claude/` را نصب می‌کند: hook برای ۷ رویداد، قوانین، شش زیرعامل و پنج مهارت.

- **دروازه چرخه حیات:** تا رسیدن کار به `executing`، ویرایش و دستورهای تغییردهنده shell مسدودند؛ دستورهای مخرب و راه‌دور (مثل `git push`) تأیید می‌خواهند؛ فریم‌ورک‌های قدیمی تست مرورگر رد می‌شوند.
- **مدل به‌ازای هر نقش:** Opus برای architect و reviewer، Sonnet برای implementer، investigator و ui-tester، Haiku برای ویرایش‌های مکانیکی. کارهای مستقل موازی و کارهای وابسته پشت‌سرهم اجرا می‌شوند.
- **زیرعامل‌ها از همین قوانین پیروی می‌کنند** (هنگام شروع هر کدام یک خلاصه کوتاه سیاست تزریق می‌شود).
- **شواهد پیش از «تمام شد»:** تست، lint، نوع، build و بررسی UI با `task.mjs gate` اجرا و ثبت می‌شوند. ویرایش پس از آخرین اجرا، آن شواهد را کهنه می‌کند.
- **بررسی حساب GitHub:** `requiredGithubAccount` را در `.claude/synora.config.json` بگذارید؛ اگر با حساب دیگری وارد شده باشید `git push` تأیید می‌خواهد.
- **تغییرات تشخیص داده می‌شوند، نه خوداظهاری:** در شروع هر تسک یک baseline از پوشه کاری ثبت می‌شود و در هر تصمیم مقایسه می‌شود (git status و HEAD؛ بیرون از git با هش فایل‌ها). تغییر از طریق Bash، Python یا هر ابزار دیگر مثل ابزار Edit باید از دروازه‌ها عبور کند؛ تغییرهای قبل از شروع تسک به آن نسبت داده نمی‌شوند. اگر تغییرها قابل راستی‌آزمایی نباشند، تسکی که کد را تغییر می‌دهد همچنان دروازه‌ها را لازم دارد.
- **دروازه UI = اجرای واقعی agent-browser:** هنگام اجرای `gate ui` هر فراخوانی `agent-browser` ثبت می‌شود (آرگومان‌ها، کد خروج، مسیر و هش اسکرین‌شات). فقط وقتی عبور می‌کند که agent-browser واقعاً اجرا و موفق شده باشد، `open`، `snapshot` و دست‌کم یک assertion اجرا شده باشد و یک اسکرین‌شات معتبر و دست‌نخورده با خود agent-browser گرفته شده باشد. کامنت، PNG ساختگی یا اسکرین‌شات تسک دیگر مدرک نیست. اگر agent-browser در دسترس نباشد دروازه **حل‌نشده** می‌ماند و سند تست دستی ساخته می‌شود؛ بازگشت به Playwright وجود ندارد.
- **state جدا برای هر تسک:** هر تسک پوشه خودش را در `.claude/state/tasks/<id>/` دارد و هر session اشاره‌گر خودش را؛ تسک جدید یا session دوم مدارک ناتمام را بازنویسی نمی‌کند. `task.mjs list` / `adopt` / `archive` (فقط جابه‌جا می‌کند، حذف نمی‌کند). state مشترک v4.2.0 در اولین استفاده کپی می‌شود، نه حذف.
- **تشخیص مدل:** فقط نام مستعار و شناسه دقیق؛ `opusplan` ترکیبی است (Opus فقط در plan mode، هنگام اجرا Sonnet) و به `synora-architect` (Opus) ارجاع می‌دهد؛ مدل ناشناخته یا نامشخص تشخیص قابل‌مشاهده می‌دهد.
- **سیاست خطا:** سه رویداد الزام‌آور (`UserPromptSubmit`، `PreToolUse`، `Stop`) اگر نتوانند ارزیابی کنند **بسته می‌مانند** (از جمله خرابی بارگذاری موتور) و راه بازیابی را چاپ می‌کنند؛ رویدادهای تشخیصی باز می‌گذرند. فقط شما می‌توانید دور زدن را مجاز کنید: `! node .claude/synora/task.mjs override --reason "…"` (فقط همین تسک، در هر گزارش دیده می‌شود) یا `SYNORA_HOOK_FAILURE=allow` در shell خودتان.
- **نگهبان merge (CI):** `merge-guard.yml` با هر push و با هر review ثبت‌شده یا لغوشده اجرا می‌شود. تأییدکنندگان و checkهای لازم از شاخه **base** خوانده می‌شوند (`.github/synora-approvers.json`). checkهای CI لازم باید روی commit سرِ PR موفق باشند؛ برای تست دستی یا تصمیم کاربر روی یافته‌ها، یک review گیت‌هاب از تأییدکننده مجاز روی **همان commit** لازم است (نوشتن `Status: APPROVED` در Markdown کافی نیست؛ تأییدهای قدیمی، لغوشده یا مربوط به commit دیگر نادیده گرفته می‌شوند)؛ یافته Critical/High باز merge را مسدود می‌کند. وارد کردن `.github/rulesets/main.json` در گیت‌هاب با خود شماست و فایل به‌تنهایی چیزی را اعمال نمی‌کند. محدودیت: گیت‌هاب اجازه نمی‌دهد نویسنده PR آن را تأیید کند؛ برای نگهدارنده تنها یک تأییدکننده دوم لازم است.

دستورهای دروازه در `.claude/synora.config.json` هستند؛ Synora فقط یک‌بار آن را می‌سازد و هرگز بازنویسی نمی‌کند. خطاها در `.claude/state/hook-errors.log` ثبت می‌شوند و `task.mjs doctor` وضعیت را بررسی می‌کند. محدودیت: عاملی که دسترسی آزاد به shell دارد هنوز می‌تواند آنچه روی دیسک محلی است را جعل کند؛ نگهبان CI، ruleset و بازبینی انسانی خط دفاع آخر هستند. دو session روی یک پوشه کاری تغییرهای هم را می‌بینند (برای هر session از `git worktree` استفاده کنید).

## روش‌های دیگر نصب

```bash
# کلون کنید و INSTALL.md را در عامل باز کنید
git clone git@github-hossein:hossein-mohseni/synora.git

# یا فقط INSTALL.md را در یک نسخه مشخص بگیرید
curl -fsSL https://raw.githubusercontent.com/hossein-mohseni/synora/v4.2.1/INSTALL.md -o INSTALL.md
```

## نسخه‌گذاری

تگ‌های Git از semver پیروی می‌کنند و با نسخه پشته در `.ai-stack/manifest.json` متناظرند.

| تگ مخزن | پشته | نکات |
|---------|------|------|
| `v4.2.1` | `4.2` | تقویت امنیتی: تشخیص تغییر مستقل از ابزار، allow-list برای shell، ثبت اجرای واقعی agent-browser، state جدا برای هر تسک، تأیید merge قابل‌اعتماد |
| `v4.2.0` | `4.2` | نصب به‌ازای عامل، `synora upgrade`، چرخه درخواست، hookهای Claude Code؛ ابزار فشرده‌سازی زمینه حذف شد |
| `v4.1.3` | `4.1` | MCP health، skills-check، ponytail، لینک همه ابزارها |
| `v4.1.2` | `4.1` | انتخابگر ACLI و پولیش پشته |
| `v4.1.0` | `4.1` | نصب خودکار CLI با uv |

جزئیات در [CHANGELOG.fa.md](CHANGELOG.fa.md).

## پیش‌نیازها

| نیازمندی | برای |
|----------|------|
| Python 3.10+ و **uv** (یا pipx) | اجرای `synora`؛ نصب codebase-memory-mcp، graphify، semble |
| **git** | کشف workspace |
| Node.js 18+ و npm | agent-browser، مسیر npm برای rtk، hookهای Claude Code |

`$HOME/.local/bin` به PATH پردازه‌های فرزند اضافه می‌شود، و اگر `~/.bashrc` / `~/.zshrc` وجود داشته باشند در آن‌ها هم.

## عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| ابزاری `broken` نشان داده می‌شود | `synora upgrade` را اجرا کنید؛ محیط خراب `uv tool` را دوباره نصب می‌کند |
| سرورهای MCP در عامل دیده نمی‌شوند | پنل MCP عامل را دوباره بارگذاری کنید؛ `synora mcp-health` را اجرا کنید |
| ابزار پیدا نمی‌شود | مطمئن شوید `$HOME/.local/bin` در PATH است و ترمینال را دوباره باز کنید |
| عامل هر جلسه دوباره نصب می‌کند | در `.ai-stack/manifest.json` باید `"version": "4.2"` باشد |
| graphify روی مخزن بزرگ حافظه کم می‌آورد | نصب‌کننده خودکار با `--no-cluster` دوباره تلاش می‌کند |
| semble دستور `index` ندارد | با `semble search . --top-k 1` گرم کنید |
| pip روی Python سیستم مسدود است | نصب‌کننده به ترتیب `uv`، `pipx` و `pip --break-system-packages` را امتحان می‌کند |

## پرسش‌های متداول

**اجرای دوباره bootstrap بی‌خطر است؟**
بله. بلوک‌های مدیریت‌شده در جا جایگزین و ورودی‌های MCP بر اساس نام ادغام می‌شوند؛ چیزی تکراری نمی‌شود.

**می‌توانم چند عامل را روی یک مخزن داشته باشم؟**
بله: `--agents cursor,claude-code`. ابزارها یک‌بار نصب می‌شوند و هر عامل فایل‌های خودش را می‌گیرد.

**بعداً چطور عامل اضافه یا عوض کنم؟**
`synora bootstrap --agents <فهرست جدید>` را دوباره اجرا کنید. فایل‌های نوشته‌شده قبلی حذف نمی‌شوند.

**چطور ارتقا بدهم؟**
`synora upgrade`. برای رفتن به نسخه جدیدتر Synora آن را با `uvx --from git+https://github.com/hossein-mohseni/synora@<tag> synora upgrade` اجرا کنید.

**از 4.1 می‌آیید؟**
ابزار فشرده‌سازی زمینه حذف شد و ورودی‌های MCP آن از فایل‌هایی که Synora مدیریت می‌کند پاک می‌شود. فایل‌های عامل اکنون فقط برای عامل‌هایی که انتخاب می‌کنید نوشته می‌شوند و `.ai-stack/rules` و `.github/instructions` دیگر ساخته نمی‌شوند. یک‌بار `synora bootstrap --agents <ids>` را اجرا کنید.

**همه ابزارها لازم‌اند؟**
codebase-memory و semble هسته‌اند. rtk اختیاری است؛ بدون آن دستورها فقط بدون فیلتر اجرا می‌شوند.

## ساختار پروژه

```
synora/
├── INSTALL.md            نسخه قابل‌اجرا توسط عامل از bootstrap
├── pyproject.toml        بسته Python (CLI به نام synora)
├── synora/               CLI: bootstrap، verify، upgrade، نگاشت فایل هر عامل (surfaces.py)
│   └── payload/claude/   آنچه به .claude/ کپی می‌شود (hook، قوانین، زیرعامل‌ها، مهارت‌ها)
├── tests/                تست‌های واحد و بررسی UI با agent-browser
├── .github/              CI، گردش‌کار merge-guard، ruleset و CODEOWNERS
├── README*.md، CHANGELOG*.md
└── LICENSE
```

در پروژه خودتان، Synora پوشه `.ai-stack/` (manifest، کش) و فایل‌های فهرست‌شده در «عامل‌های پشتیبانی‌شده» را اضافه می‌کند.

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
