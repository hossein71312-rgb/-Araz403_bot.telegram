#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
کارت تاریخ روزانه - نسخه زیبا و سینمایی
شبیه ویدیوهای گل و منظره بارانی با انیمیشن نرم متن فارسی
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


def shape(text: str) -> str:
    """شکل‌دهی حروف فارسی + ترتیب درست RTL"""
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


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


def get_font(path, size):
    # موتور BASIC اجباری است چون شکل‌دهی و RTL را خودمان انجام می‌دهیم
    # (در غیر این صورت raqm دوباره bidi می‌زند و متن وارونه می‌شود)
    try:
        return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.BASIC)
    except Exception:
        return ImageFont.truetype(FONT_FALLBACK, size, layout_engine=ImageFont.Layout.BASIC)


def build_texts():
    now = datetime.datetime.now()
    wd = now.weekday()
    j = jdatetime.date.fromgregorian(date=now.date())

    # خط اصلی تاریخ
    main_date = f"{WEEKDAY_FA[wd]} {j.day} {SHAMSI_MONTHS[j.month - 1]}"
    # خط دوم (اختیاری سال)
    year_line = f"{j.year}"

    # متن‌های دعاگونه (می‌تونی عوض کنی)
    line1 = "با شروع روز زیبای امروز براتون دعا می‌کنم"
    line2 = "عالیه ریشا براتون رقم بخوره و زندگیتون غرق"
    line3 = "خیر و برکت و آرامش و خوشی باشه"
    line4 = "با قلبت بنویس: الهی به امید تو"

    return {
        "main": shape(main_date),
        "year": shape(year_line),
        "l1": shape(line1),
        "l2": shape(line2),
        "l3": shape(line3),
        "l4": shape(line4),
    }


def ease_out_cubic(t):
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return 3 * t**2 - 2 * t**3 if t < 1 else 1


def draw_text_with_shadow(draw, pos, text, font, fill, shadow_color=(0, 0, 0, 160), offset=3):
    x, y = pos
    # سایه نرم
    draw.text((x + offset, y + offset), text, font=font, fill=shadow_color)
    draw.text((x, y), text, font=font, fill=fill)


def draw_frame(idx, texts, bg_img):
    """کشیدن یک فریم با انیمیشن نرم"""
    t = idx / FRAMES  # 0 → 1

    # کپی از پس‌زمینه و کمی تیره کردن برای خوانایی متن
    base = bg_img.copy().convert("RGBA")
    # لایه تیره ملایم بالا
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # گرادیان تیره از بالا برای متن
    for y in range(0, 550):
        alpha = int(90 * (1 - y / 550))
        od.line([(0, y), (W, y)], fill=(0, 0, 0, alpha))
    base = Image.alpha_composite(base, overlay)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # فونت‌ها
    font_main = get_font(FONT_BOLD, 58)
    font_body = get_font(FONT_SEMI, 34)
    font_small = get_font(FONT_REG, 30)
    font_year = get_font(FONT_REG, 28)

    # ---------- انیمیشن‌ها ----------
    # تاریخ اصلی: از 0.05 تا 0.35
    if t > 0.05:
        local = min(1.0, (t - 0.05) / 0.28)
        a = ease_out_cubic(local)
        offset_y = int((1 - a) * 40)
        alpha = int(255 * a)

        # محاسبه عرض برای وسط‌چین
        bbox = d.textbbox((0, 0), texts["main"], font=font_main)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = 180 + offset_y

        # رنگ قرمز زیبا با شفافیت
        color = (*RED_ELEGANT, alpha)
        shadow = (0, 0, 0, int(140 * a))
        d.text((x + 3, y + 3), texts["main"], font=font_main, fill=shadow)
        d.text((x, y), texts["main"], font=font_main, fill=color)

    # سال (کوچک زیر تاریخ)
    if t > 0.18:
        local = min(1.0, (t - 0.18) / 0.22)
        a = ease_out_cubic(local)
        offset_y = int((1 - a) * 25)
        alpha = int(220 * a)
        bbox = d.textbbox((0, 0), texts["year"], font=font_year)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = 260 + offset_y
        d.text((x + 2, y + 2), texts["year"], font=font_year, fill=(0, 0, 0, int(100 * a)))
        d.text((x, y), texts["year"], font=font_year, fill=(*SOFT_GOLD, alpha))

    # خطوط دعا
    body_lines = [
        (texts["l1"], 0.32, 380),
        (texts["l2"], 0.42, 450),
        (texts["l3"], 0.52, 520),
    ]

    for text, start, y_base in body_lines:
        if t > start:
            local = min(1.0, (t - start) / 0.25)
            a = ease_out_cubic(local)
            offset_y = int((1 - a) * 30)
            alpha = int(245 * a)
            bbox = d.textbbox((0, 0), text, font=font_body)
            tw = bbox[2] - bbox[0]
            x = (W - tw) // 2
            y = y_base + offset_y
            # سایه
            d.text((x + 2, y + 2), text, font=font_body, fill=(0, 0, 0, int(120 * a)))
            d.text((x, y), text, font=font_body, fill=(*WHITE_SOFT, alpha))

    # خط آخر (الهی به امید تو)
    if t > 0.65:
        local = min(1.0, (t - 0.65) / 0.22)
        a = ease_out_cubic(local)
        offset_y = int((1 - a) * 25)
        alpha = int(255 * a)
        bbox = d.textbbox((0, 0), texts["l4"], font=font_small)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        y = 620 + offset_y
        d.text((x + 2, y + 2), texts["l4"], font=font_small, fill=(0, 0, 0, int(130 * a)))
        d.text((x, y), texts["l4"], font=font_small, fill=(*RED_ELEGANT, alpha))

    # ترکیب نهایی
    out = Image.alpha_composite(base, layer)
    return out.convert("RGB")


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
