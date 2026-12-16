# Asia Day — استیکر روزشمار

این بخش مستقل از ربات‌های قبلی مخزن است و هر روز یک استیکر ثابت WebP با تاریخ شمسی تهران می‌سازد و در کانال منتشر می‌کند.

## تنظیمات موردنیاز

در مخزن GitHub از مسیر **Settings → Secrets and variables → Actions**:

- Secret با نام `TELEGRAM_TOKEN`: توکن ربات تلگرام (این نام از قبل در ورک‌فلوهای فعلی مخزن استفاده شده است).
- در صورت نیاز، Repository variable با نام `TELEGRAM_CHAT_ID`: آیدی کانال، مانند `@YourPublicChannel`. اگر تعریف نشود، مقدار پیش‌فرض کد `@MobileAsia1389` است.

ربات باید مدیر کانال باشد و اجازه ارسال پیام داشته باشد.

## اجرا

از تب Actions، ورک‌فلو **Asia Day Sticker** را با گزینه Run workflow اجرا کنید. اجرای زمان‌بندی‌شده روزانه نیز فعال است.

## تست بدون ارسال

در محیط پایتون، وابستگی‌ها را نصب و سپس اجرا کنید:

```bash
pip install -r asia_day/requirements.txt
DRY_RUN=1 python asia_day/sticker_bot.py
```

خروجی در `asia_day/daily_sticker.webp` ساخته می‌شود.
