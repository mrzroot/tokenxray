<p align="center"><a href="https://mrzroot.github.io/showcase/tokenxray/"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/assets/mrz-banner-dark.svg"><img src=".github/assets/mrz-banner-light.svg" alt="tokenxray (توکن‌اکس‌ری): Context-window profiler" width="100%"></picture></a></p>

<p align="center">
  <a href="https://github.com/mrzroot/tokenxray/releases"><img alt="آخرین نسخه" src="https://img.shields.io/github/v/release/mrzroot/tokenxray?style=flat-square"></a>
  <a href="LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/github/license/mrzroot/tokenxray?style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square">
  <img alt="بدون وابستگی" src="https://img.shields.io/badge/dependencies-none-brightgreen?style=flat-square">
  <a href="https://github.com/mrzroot/tokenxray/commits"><img alt="آخرین کمیت" src="https://img.shields.io/github/last-commit/mrzroot/tokenxray?style=flat-square"></a>
</p>

<p align="center"><a href="https://mrzroot.github.io/tokenxray/?lang=fa">سایت معرفی</a> · <a href="README.md">English README</a> · <a href="CHANGELOG.md">تغییرات</a> · <a href="LICENSE">مجوز</a></p>

# tokenxray (توکن‌اکس‌ری)

> **پروفایلر پنجره کانتکست، تحلیل‌گر اتلاف توکن و تشخیص‌دهنده Context Rot در لاگ ایجنت‌های کدنویسی**

[English](README.md) · [دموی تعاملی و مستندات](https://mrzroot.github.io/tokenxray/?lang=fa)

در سشن‌های طولانی کدنویسی با AI، قبل از پر شدن کامل کانتکست، کیفیت پاسخ‌ها افت می‌کند (**Context Rot**): خواندن تکراری یک فایل، حلقه‌های خطای متوالی و خروجی‌های حجیم فایل‌های lock یا لاگ‌ها بخش بزرگی از حافظه مدل را می‌بلعند.

`tokenxray` فایل‌های لاگ Claude Code، Codex، Gemini CLI و JSONL استاندارد را کاملاً آفلاین تحلیل می‌کند، سهم هر بخش را نشان می‌دهد، نقطه شروع فرسایش کانتکست را مشخص می‌کند و قواعد بهینه‌سازی `.claudeignore` / `.cursorignore` را پیشنهاد می‌دهد.

## شروع سریع

```bash
# تحلیل لاگ با پنجره ۲۰۰ هزار توکنی و ساخت گزارش HTML
tokenxray analyze session.jsonl --window 200000 --html report.html

# خروجی ساخت‌یافته JSON
tokenxray analyze session.jsonl --json

# دریافت پیشنهادهای فشرده‌سازی و ignore
tokenxray compact-rules session.jsonl
```

## مجوز

[MIT](LICENSE)
