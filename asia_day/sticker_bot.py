#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ساخت و انتشار استیکر روزانه تاریخ شمسی در کانال تلگرام."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime
import requests
from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "daily_sticker.webp"
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip() or "@MobileAsia1389"
TZ = ZoneInfo("Asia/Tehran")

W = H = 512
PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]


def fa_digits(value: object) -> str:
    return str(value).translate(PERSIAN_DIGITS)


def font(size: int, bold: bool = False):
    candidates = [
        ROOT / "font.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    layout = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    for candidate in candidates:
        if candidate.exists():
            try:
                return ImageFont.truetype(str(candidate), size, layout_engine=layout)
            except Exception:
                pass
    return ImageFont.load_default()


def rtl(text: str) -> str:
    # Pillow's RAQM handles Persian shaping and RTL natively.
    if features.check("raqm"):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except ImportError:
        return text


def centered(draw: ImageDraw.ImageDraw, text: str, y: int, f, fill, stroke_width=0):
    text = rtl(text)
    box = draw.textbbox((0, 0), text, font=f, stroke_width=stroke_width)
    x = (W - (box[2] - box[0])) // 2 - box[0]
    draw.text((x, y), text, font=f, fill=fill, stroke_width=stroke_width,
              stroke_fill=(8, 29, 47, 255))


def make_sticker(now: datetime | None = None) -> Path:
    now = now or datetime.now(TZ)
    jalali = jdatetime.date.fromgregorian(date=now.date())

    # Transparent outer canvas; rounded jewel-toned card inside.
    image = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = card.load()
    top = (12, 48, 67)
    bottom = (20, 111, 111)
    for y in range(H):
        t = y / (H - 1)
        color = tuple(round(top[i] * (1 - t) + bottom[i] * t) for i in range(3)) + (255,)
        for x in range(W):
            px[x, y] = color
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((12, 12, 500, 500), radius=62, fill=255)
    image.alpha_composite(Image.composite(card, Image.new("RGBA", (W, H)), mask))

    draw = ImageDraw.Draw(image)
    gold = (246, 207, 123, 255)
    cream = (255, 250, 235, 255)
    muted = (197, 226, 220, 255)

    # Decorative frame and small stars.
    draw.rounded_rectangle((29, 29, 483, 483), radius=48, outline=(246, 207, 123, 170), width=3)
    for x, y, r in [(75, 88, 4), (435, 92, 5), (83, 420, 4), (427, 414, 4)]:
        draw.ellipse((x-r, y-r, x+r, y+r), fill=gold)

    centered(draw, "تقویم امروز", 68, font(31), gold)
    draw.line((112, 122, 400, 122), fill=(246, 207, 123, 150), width=2)
    centered(draw, WEEKDAYS[now.weekday()], 151, font(55, True), cream)

    day = fa_digits(jalali.day)
    centered(draw, day, 218, font(112, True), gold)
    centered(draw, MONTHS[jalali.month - 1], 350, font(42, True), cream)
    centered(draw, fa_digits(jalali.year), 410, font(27), muted)

    # Save as a Telegram-compatible static WebP sticker.
    image.save(OUT, "WEBP", lossless=True, quality=100, method=6)
    if OUT.stat().st_size > 512 * 1024:
        image.save(OUT, "WEBP", lossless=False, quality=92, method=6)
    return OUT


def send_sticker(path: Path) -> dict:
    if not TOKEN:
        raise RuntimeError("GitHub Secret با نام TELEGRAM_TOKEN تنظیم نشده است.")
    if not CHAT_ID:
        raise RuntimeError("شناسه کانال تنظیم نشده است.")

    url = f"https://api.telegram.org/bot{TOKEN}/sendSticker"
    with path.open("rb") as sticker:
        response = requests.post(
            url,
            data={"chat_id": CHAT_ID},
            files={"sticker": ("asia_day.webp", sticker, "image/webp")},
            timeout=60,
        )
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(f"پاسخ نامعتبر تلگرام: HTTP {response.status_code}") from exc
    if not response.ok or not payload.get("ok"):
        raise RuntimeError("ارسال استیکر ناموفق بود: " + json.dumps(payload, ensure_ascii=False))
    return payload["result"]


def main():
    sticker = make_sticker()
    print(f"استیکر ساخته شد: {sticker} ({sticker.stat().st_size} bytes)")
    if os.getenv("DRY_RUN", "").lower() in {"1", "true", "yes"}:
        print("حالت آزمایشی: ارسال به تلگرام انجام نشد.")
        return
    result = send_sticker(sticker)
    print("استیکر با موفقیت به کانال ارسال شد. message_id =", result.get("message_id"))


if __name__ == "__main__":
    main()
