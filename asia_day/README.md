# Asia Day — استیکر متحرک روزشمار

این بخش مستقل از ربات‌های قبلی مخزن است. هر روز یک استیکر ویدیویی متحرک و شفاف با فرمت WEBM/VP9 می‌سازد و تاریخ شمسی، میلادی و قمری تهران را در کانال منتشر می‌کند.

## تنظیمات

در GitHub → Settings → Secrets and variables → Actions:

- Secret با نام `TELEGRAM_TOKEN`: توکن ربات (همان Secret موجود).
- در صورت نیاز، Repository variable با نام `TELEGRAM_CHAT_ID`: شناسه کانال مانند `@YourPublicChannel`. مقدار پیش‌فرض کد `@MobileAsia1389` است.

ربات باید مدیر کانال و دارای مجوز ارسال پیام باشد.

## اجرا و آزمایش

از تب Actions، ورک‌فلو **Asia Day Sticker** را با گزینه Run workflow اجرا کنید. زمان‌بندی روزانه 07:15 به وقت تهران است.

خروجی ویدیویی 512×512، سه‌ثانیه‌ای و VP9 است. فایل موقت `asia_day/daily_sticker.webm` در اجرای GitHub Actions ساخته می‌شود.
