#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
کارت تاریخ روزانه - نسخه نستعلیق
تاریخ بزرگ + نام کانال، با انیمیشن نرم
"""

import json
import os
import shutil
import subprocess
import datetime
import requests
from io import BytesIO

import jdatetime
import arabic_reshaper
from bidi.algorithm import get_display
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

# ==================== تنظیمات ====================
TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "@MobileAsia1389")
BASE = "https://api.telegram.org/bot%s/" % TOKEN
CHANNEL_NAME = "@MobileAsia1389"   # نام کانال که روی ویدیو نمایش داده می‌شود

# اندازه عمودی مثل ویدیوی نمونه
W, H = 720, 1280
FPS = 16
DURATION = 7.5
FRAMES = int(FPS * DURATION)  # ~120 frames, takes 1-2 min to build once a day

# رنگ‌ها
GOLD = (198, 161, 91)
SOFT_GOLD = (220, 190, 130)
RED_ELEGANT = (190, 40, 50)
WHITE_SOFT = (250, 245, 240)
CREAM = (255, 248, 235)

# فونت کنار همین فایل (font.ttf در مخزن)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FONT_FILE = os.path.join(BASE_DIR, "font.ttf")
FONT_BOLD = FONT_REG = FONT_SEMI = FONT_FILE
FONT_FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# مسیر پس‌زمینه (اگر نباشد از اینترنت دانلود می‌شود)
BG_PATH = "bg_tulips.jpg"
BG_URL = "https://images.pexels.com/photos/33210266/pexels-photo-33210266.jpeg?auto=compress&cs=tinysrgb&w=720&h=1280&fit=crop"

WEEKDAY_FA = {
    0: "دوشنبه", 1: "سه‌شنبه", 2: "چهارشنبه",
    3: "پنجشنبه", 4: "جمعه", 5: "شنبه", 6: "یکشنبه"
}
SHAMSI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"
]


from PIL import features
HAS_RAQM = features.check("raqm")
# اگر raqm باشد خودش شکل‌دهی و RTL را انجام می‌دهد (لازم برای نستعلیق)
RTL_KW = {"direction": "rtl", "language": "fa"} if HAS_RAQM else {}


def shape(text: str) -> str:
    """بدون raqm: شکل‌دهی دستی + RTL. با raqm: متن خام."""
    if HAS_RAQM:
        return text
    return get_display(arabic_reshaper.reshape(text))


def ensure_background():
    """دانلود یا آماده‌سازی پس‌زمینه"""
    if os.path.exists(BG_PATH):
        return BG_PATH
    try:
        print("در حال دانلود پس‌زمینه...")
        r = requests.get(BG_URL, timeout=30)
        r.raise_for_status()
        with open(BG_PATH, "wb") as f:
            f.write(r.content)
        return BG_PATH
    except Exception as e:
        print("خطا در دانلود پس‌زمینه:", e)
        # ساخت پس‌زمینه ساده به عنوان جایگزین
        img = Image.new("RGB", (W, H), (25, 20, 30))
        d = ImageDraw.Draw(img)
        for i in range(H):
            alpha = i / H
            c = int(25 + alpha * 40)
            d.line([(0, i), (W, i)], fill=(c, c - 5, c + 10))
        img.save(BG_PATH)
        return BG_PATH


def get_font(path, size, bold=False):
    engine = ImageFont.Layout.RAQM if HAS_RAQM else ImageFont.Layout.BASIC
    try:
        f = ImageFont.truetype(path, size, layout_engine=engine)
        if bold:
            try:
                f.set_variation_by_axes([700])
            except Exception:
                pass
        return f
    except Exception:
        return ImageFont.truetype(FONT_FALLBACK, size)


def build_texts():
    now = datetime.datetime.now()
    wd = now.weekday()
    j = jdatetime.date.fromgregorian(date=now.date())
    return {
        "main": shape(f"{WEEKDAY_FA[wd]} {j.day} {SHAMSI_MONTHS[j.month - 1]}"),
        "year": shape(f"{j.year}"),
        "channel": CHANNEL_NAME,
    }


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return 3 * t**2 - 2 * t**3 if t < 1 else 1


def draw_centered(d, text, font, y_center, fill, a, offset_y=0, kw=None, shadow_alpha=150):
    """متن وسط‌چین (افقی و عمودی) با سایه و محو شدن"""
    kw = kw or {}
    l, t, r, b = d.textbbox((0, 0), text, font=font, **kw)
    x = (W - (r - l)) // 2 - l
    y = y_center - (t + b) // 2 + offset_y
    d.text((x + 3, y + 3), text, font=font, fill=(0, 0, 0, int(shadow_alpha * a)), **kw)
    d.text((x, y), text, font=font, fill=(*fill, int(255 * a)), **kw)


def draw_frame(idx, texts, bg_img):
    t = idx / FRAMES

    base = bg_img.copy().convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(0, 950):
        od.line([(0, y), (W, y)], fill=(0, 0, 0, int(120 * (1 - y / 950))))
    base = Image.alpha_composite(base, overlay)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    font_main = get_font(FONT_BOLD, 120, bold=True)
    font_year = get_font(FONT_REG, 64)
    font_channel = get_font(FONT_LATIN, 54)

    # تاریخ بزرگ
    if t > 0.05:
        a = ease_out_cubic(min(1.0, (t - 0.05) / 0.30))
        draw_centered(d, texts["main"], font_main, 430, RED_ELEGANT, a,
                      int((1 - a) * 40), RTL_KW)

    # سال
    if t > 0.22:
        a = ease_out_cubic(min(1.0, (t - 0.22) / 0.22))
        draw_centered(d, texts["year"], font_year, 570, SOFT_GOLD, a,
                      int((1 - a) * 25), RTL_KW)

    # نام کانال
    if t > 0.45:
        a = ease_out_cubic(min(1.0, (t - 0.45) / 0.25))
        draw_centered(d, texts["channel"], font_channel, 720, WHITE_SOFT, a,
                      int((1 - a) * 25))

    return Image.alpha_composite(base, layer).convert("RGB")


def build_video():
    texts = build_texts()
    bg_path = ensure_background()
    bg = Image.open(bg_path).convert("RGB").resize((W, H), Image.LANCZOS)

    # کمی نرم کردن پس‌زمینه برای حس رویایی
    bg = bg.filter(ImageFilter.GaussianBlur(radius=0.8))
    enhancer = ImageEnhance.Brightness(bg)
    bg = enhancer.enhance(0.92)
    enhancer = ImageEnhance.Contrast(bg)
    bg = enhancer.enhance(1.05)

    tmp = "frames_tmp"
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)

    print(f"در حال ساخت {FRAMES} فریم...")
    for i in range(FRAMES):
        frame = draw_frame(i, texts, bg)
        frame.save(os.path.join(tmp, f"f{i:04d}.png"), optimize=True)
        if i % 24 == 0:
            print(f"  فریم {i}/{FRAMES}")

    out = "calendar.mp4"
    if os.path.exists(out):
        os.remove(out)

    # ساخت ویدیو با کیفیت خوب
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(tmp, "f%04d.png"),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-preset", "medium",
        "-movflags", "+faststart",
        "-vf", "format=yuv420p",
        out
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(tmp)
    print("ویدیو ساخته شد:", out)
    return out


def api(method, data=None, files=None):
    r = requests.post(BASE + method, data=data or {}, files=files, timeout=120)
    j = r.json()
    if not j.get("ok"):
        raise SystemExit("خطای تلگرام در %s: %s" % (method, json.dumps(j, ensure_ascii=False)[:400]))
    return j.get("result", {})


def main():
    if not TOKEN:
        print("هشدار: TELEGRAM_TOKEN تنظیم نشده — فقط ویدیو ساخته می‌شود")
        video = build_video()
        print("ویدیو آماده است:", video)
        return

    video = build_video()
    with open(video, "rb") as f:
        api("sendAnimation", {"chat_id": CHAT, "caption": "📅 کارت تاریخ امروز"},
            {"animation": ("calendar.mp4", f, "video/mp4")})
    print("کارت تاریخ امروز با موفقیت ارسال شد ✨")


if __name__ == "__main__":
    main()
