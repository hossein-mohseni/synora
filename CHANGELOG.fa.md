<div dir="rtl">

# گزارش تغییرات

<div align="center">

<img src="assets/icon-48.png" alt="Synora" width="40" />

<br />

[English](CHANGELOG.md) · [中文](CHANGELOG.zh.md) · **فارسی** · [العربية](CHANGELOG.ar.md)

</div>

تمام تغییرات مهم Synora در اینجا مستند شده است.

قالب بر اساس [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) است
و این پروژه از [نسخه‌گذاری معنایی](https://semver.org/spec/v2.0.0.html) پیروی می‌کند.

## [منتشرنشده]

## [4.2.1] - 2026-12-05

### رفع‌شده

- دور زدن دروازه‌های تکمیل با ویرایش از طریق Bash/Python/shell: اکنون تغییرها با مقایسه پوشه کاری با baseline ابتدای تسک (git یا هش فایل‌ها) و مستقل از ابزار تشخیص داده می‌شوند؛ تغییرهای قبلی به تسک نسبت داده نمی‌شوند؛ حذف، تغییر نام و فایل‌های تولیدشده حساب می‌شوند؛ در صورت عدم امکان راستی‌آزمایی دروازه‌ها همچنان لازم‌اند
- استثنای دستور با تطبیق زیررشته `/task\.mjs|agent-browser/`: با tokenizer و allow-list برای هر بخش جایگزین شد؛ پیش از `executing` فقط دستورهای فقط‌خواندنی مجازند، `task.mjs` با مسیر resolve‌شده و `agent-browser` با نام خالی اجرایی شناسایی می‌شود
- مدرک دروازه UI با یک کامنت و یک PNG قابل جعل بود: `gate ui` اکنون فراخوانی‌های واقعی `agent-browser` را ثبت می‌کند (کد خروج، مسیر/هش/زمان اسکرین‌شات) و در همان اجرا open، snapshot، یک assertion و اسکرین‌شات معتبر و دست‌نخورده‌ای که خود agent-browser گرفته را می‌خواهد و مدرک را به تسک و اجرا گره می‌زند
- نبود agent-browser دروازه UI را حل‌نشده نگه می‌دارد و سند تست دستی می‌سازد؛ بدون fallback
- کار UI می‌توانست دروازه UI را رد کند: category، تغییر وضعیت repo، تغییر UI و نیاز به اعتبارسنجی UI اکنون جدا هستند؛ فایل‌های UI همیشه دروازه `ui` را لازم دارند
- prompt جدید مدرک تسک قبلی را حذف می‌کرد و sessionها یک پوشه state مشترک داشتند: state اکنون برای هر تسک و هر session جداست، تسک ناتمام superseded می‌شود نه بازنویسی؛ state قدیمی کپی می‌شود نه حذف
- `opusplan` با زیررشته Opus فرض می‌شد: فقط نام و شناسه دقیق، `opusplan` ترکیبی گزارش می‌شود و فراداده ناشناخته/نامشخص تشخیص قابل‌مشاهده می‌دهد
- `premortem add` همزمان می‌توانست یافته‌ها را گم کند: خواندن-تغییر-نوشتن اکنون قفل دارد
- hookی که بارگذاری نمی‌شد با کد غیرصفر خارج می‌شد (خطای غیرمسدودکننده): `hook.mjs` اکنون launcher است و برای `UserPromptSubmit`، `PreToolUse` و `Stop` بسته می‌ماند؛ اگر پوشه state قابل نوشتن نباشد تغییر رد می‌شود

### افزوده‌شده

- state جدا برای هر تسک و دستورهای `task.mjs list|adopt|archive|model|doctor|override`؛ `waive` و `override` فقط با مجوز کاربر و ثبت در هر گزارش
- نگهبان merge: review گیت‌هاب از تأییدکننده مجاز روی commit دقیق سر، check runهای CI لازم روی همان commit و یافته‌های Critical/High باز pre-mortem؛ `merge-guard.yml` روی رویدادهای review دوباره اجرا می‌شود و سیاست را از شاخه base می‌خواند (`.github/synora-approvers.json`)
- تست‌های رگرسیون: تشخیص تغییر، سیاست shell، دروازه UI، طبقه‌بندی، state، مدل‌ها، سیاست خطا، نگهبان merge، سازگاری workflowها

### تغییر یافته

- `require_last_push_approval` در `.github/rulesets/main.json` اکنون `true` است (مالک هنوز باید ruleset را در گیت‌هاب وارد کند)

## [4.2.0] - 2026-12-05

### افزوده‌شده

- `synora upgrade` (`--check`، `--install-missing`، `--skip-configs`): ابزارهای نصب‌شده را تشخیص می‌دهد، با بالادست (PyPI / npm / GitHub) مقایسه می‌کند، ارتقا یا تعمیر می‌کند (از جمله محیط خراب `uv tool`) و پیکربندی را فقط برای عامل‌های انتخاب‌شده دوباره همگام می‌کند
- سطح نصب به‌ازای هر عامل (`synora/surfaces.py`): هر عامل فقط سیاست/قوانین و پیکربندی MCP خودش را می‌گیرد
- چرخه Prompt Master (received → … → completed) با دسته‌بند، پیش‌نمایش و دروازه اجرا
- بار Claude Code در `.claude/` (`synora claude-init`): hook برای ۷ رویداد، ۶ زیرعامل با مدل صریح، قوانین، مهارت‌ها، دروازه‌های کیفیت مبتنی بر شواهد، pre-mortem نهایی، اسناد تست دستی، نگهبان حساب GitHub
- دروازه UI با agent-browser (`tests/ui/ui_check.py`)؛ بدون Playwright و بدون جایگزین پنهان

### تغییر یافته

- `synora bootstrap` پیکربندی MCP، سیاست و قوانین را فقط برای عامل‌های انتخاب‌شده می‌نویسد؛ `--agents` هر شناسه پشتیبانی‌شده را می‌پذیرد؛ بدون انتخاب فقط ابزارها نصب می‌شوند
- `synora verify` و `synora skills-check` فقط عامل‌های انتخاب‌شده را بررسی می‌کنند
- Gemini، Copilot و Cline فایل سیاست مستقل می‌گیرند؛ Cursor و Windsurf از پوشه قوانین بومی خود استفاده می‌کنند
- ابزارهای زمینه (codebase-memory، graphify، semble، rtk) در صورت نیاز استفاده می‌شوند، نه خط لوله همیشه‌روشن
- پشته 4.2؛ CLI و مستندات روی `@v4.2.0` پین شدند

### حذف‌شده

- headroom: نصب‌کننده، ورودی سرور MCP (از پیکربندی‌های مدیریت‌شده پاک می‌شود)، hookها و مستندات
- نوشتن برای عامل‌های انتخاب‌نشده: `AGENTS.md`، `CLAUDE.md`، `GEMINI.md`، `.windsurfrules`، `.clinerules`، `.ai-stack/rules`، `.github/instructions` و `~/.cursor/mcp.json` سراسری

## [4.1.3] - 2026-08-24

### افزوده‌شده

- قانون رفتاری همیشه-فعال **ponytail** ([DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail))
- سلامت MCP: `synora mcp-health`؛ تست دود فاز ۹ bootstrap
- بررسی مهارت‌ها: `synora skills-check`
- لینک بالادستی ابزارهای رفتاری: [prompt-master](https://github.com/nidhinjs/prompt-master)، [caveman](https://github.com/JuliusBrussee/caveman)، [grill-me](https://github.com/bradford-marais/grill-me)، [pre-mortem](https://github.com/AndyShaman/premortem)

### تغییر یافته

- پین مستندات و CLI به **`@v4.1.3`**؛ سپاس ویژه همه ابزارهای پشته را فهرست می‌کند

## [4.1.2] - 2026-06-25

### تغییر یافته

- پیشرفت نصب زنده فازهای ۳–۸ bootstrap
- نمودار خط لوله README: نصب vs زمان اجرا

## [4.1.1] - 2026-06-25

### افزوده‌شده

- انتخابگر تعاملی ACLI با questionary
- تشخیص چندلایه ACLI روی macOS/Windows/Linux
- فیلد `selectedAgents` در manifest

## [4.1.0] - 2026-06-25

### افزوده‌شده

- **CLI نصب خودکار uv**: `synora bootstrap`، `synora verify`، `synora detect`
- فراخوانی با `uvx --from git+https://github.com/hossein-mohseni/synora@v4.1.0 synora bootstrap`
- بسته Python در `synora/` — پیاده‌سازی فازهای 0–18
- تشخیص خودکار عامل میزبان
- نسخه پشته **4.1** در manifest
- بخش AUTO INSTALL VIA UV در INSTALL.md
- README با دو مسیر نصب (uv + دستی)

### تغییر یافته

- نسخه پشته INSTALL.md از 4.0 به 4.1

## [4.0.0] - 2026-06-25

### افزوده‌شده

- README عمومی با شروع سریع، نمودار خط لوله پشته، و جدول مرجع ابزارها
- راهنمای نصب لایه‌ای برای عامل‌های AI (Cursor، Claude Code، Codex با جزئیات؛ سایرین در جدول)
- [INSTALL.md](INSTALL.md) — تغییر نام از `UNIVERSAL_AI_STACK.md`، مشخصات راه‌انداز با برند Synora (پشته v4.0)
- مستندات نسخه‌گذاری و انتشار (برچسب مخزن ↔ نسخه manifest پشته)
- پیش‌نیازها، مراحل تأیید، عیب‌یابی و پرسش‌های متداول
- بخش سپاس ویژه برای وابستگی‌های متن‌باز بالادستی
- پاورقی قدردانی در INSTALL.md با پیوند به مخازن بالادستی
- ترجمه README به چینی، فارسی و عربی با سوئیچ زبان در مرکز صفحه

### تغییر یافته

- ارجاعات خودی سند نصب از `UNIVERSAL_AI_STACK.md` به `INSTALL.md` به‌روزرسانی شد

[منتشرنشده]: https://github.com/hossein-mohseni/synora/compare/v4.1.3...HEAD
[4.1.3]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.3
[4.1.2]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.2
[4.1.1]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.1
[4.1.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.1.0
[4.0.0]: https://github.com/hossein-mohseni/synora/releases/tag/v4.0.0

</div>
