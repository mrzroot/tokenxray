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
