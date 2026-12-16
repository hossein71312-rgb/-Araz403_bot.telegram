#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Animated Persian daily-calendar Telegram video sticker (transparent VP9 WebM)."""
from __future__ import annotations

import json
import math
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime
import requests
from hijridate import Gregorian
from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "daily_sticker.webm"
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip() or "@MobileAsia1389"
TZ = ZoneInfo("Asia/Tehran")
W = H = 512
FPS = 20
DURATION = 3
FRAMES = FPS * DURATION
PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
          "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
GREGORIAN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def fa(value):
    return str(value).translate(PERSIAN_DIGITS)


def get_font(size, bold=False):
    candidates = [ROOT / "font.ttf",
                  Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
                       else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    layout = ImageFont.Layout.RAQM if features.check("raqm") else ImageFont.Layout.BASIC
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size, layout_engine=layout)
            except Exception:
                continue
    return ImageFont.load_default()


def shape(text):
    if features.check("raqm"):
        return text
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        return get_display(arabic_reshaper.reshape(text))
    except ImportError:
        return text


def centered(draw, text, y, font, fill, anchor="mm", x=W // 2, **kwargs):
    draw.text((x, y), shape(str(text)), font=font, fill=fill, anchor=anchor, **kwargs)


def leaf_layer(frame, t):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Individual leaves drift down and sway gently; all stay inside the sticker.
    leaves = [(42, 30, 0.13, 0.0), (467, 58, 0.17, 1.4),
              (28, 255, 0.11, 2.2), (484, 300, 0.15, 3.5),
              (85, 480, 0.10, 4.3), (430, 470, 0.12, 5.2)]
    for i, (x, y, speed, phase) in enumerate(leaves):
        yy = 26 + ((y + t * 105 * speed * 8) % 475)
        xx = x + math.sin(t * 2.4 + phase) * 11
        angle = math.sin(t * 2 + phase) * 22
        size = 17 + (i % 3) * 3
        leaf = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
        ld = ImageDraw.Draw(leaf)
        color = [(232, 116, 44, 230), (246, 184, 67, 230),
                 (185, 73, 42, 225)][i % 3]
        ld.ellipse((size * .35, size * .72, size * 2.65, size * 2.2), fill=color)
        ld.line((size * .65, size * 1.75, size * 2.35, size * 1.05),
                fill=(255, 225, 160, 220), width=2)
        leaf = leaf.rotate(angle, resample=Image.Resampling.BICUBIC)
        layer.alpha_composite(leaf, (int(xx - leaf.width / 2), int(yy - leaf.height / 2)))
    return layer


def make_frame(now, frame_no):
    t = frame_no / FPS
    pulse = (math.sin(t * math.tau / 1.7) + 1) / 2
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # Warm autumn card with a deep plum-to-brown gradient.
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pix = card.load()
    top, bottom = (64, 30, 37), (126, 54, 35)
    for y in range(H):
        q = y / (H - 1)
        c = tuple(round(top[k] * (1-q) + bottom[k] * q) for k in range(3)) + (255,)
        for x in range(W):
            pix[x, y] = c
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((10, 10, 502, 502), radius=76, fill=255)
    im.alpha_composite(Image.composite(card, Image.new("RGBA", (W, H)), mask))
    d = ImageDraw.Draw(im)

    # Double ornamental frame with a breathing golden highlight.
    glow = int(145 + pulse * 85)
    d.rounded_rectangle((20, 20, 492, 492), radius=65,
                        outline=(255, 194, 91, glow), width=5)
    d.rounded_rectangle((31, 31, 481, 481), radius=55,
                        outline=(255, 226, 164, 175), width=2)
    # Small corner ornaments.
    for cx, cy in [(58, 58), (454, 58), (58, 454), (454, 454)]:
        r = 5 + pulse * 2
        d.ellipse((cx-r, cy-r, cx+r, cy+r), fill=(255, 210, 115, 245))

    # Header and central date.
    centered(d, "تقویم روز", 78, get_font(29, True), (255, 218, 145, 255))
    d.line((125, 111, 387, 111), fill=(255, 205, 124, 180), width=2)
    centered(d, WEEKDAYS[now.weekday()], 151, get_font(42, True),
             (255, 247, 224, 255))

    jalali = jdatetime.date.fromgregorian(date=now.date())
    day_size = int(126 + pulse * 5)
    centered(d, fa(jalali.day), 270, get_font(day_size, True),
             (255, 205, 103, 255), stroke_width=2, stroke_fill=(91, 39, 31, 255))
    centered(d, MONTHS[jalali.month - 1] + " " + fa(jalali.year), 354,
             get_font(32, True), (255, 245, 220, 255))

    # Gregorian and Hijri dates in two neat lower ribbons.
    greg = f"{now.day:02d} {GREGORIAN_MONTHS[now.month-1]} {now.year}"
    hijri = Gregorian(now.year, now.month, now.day).to_hijri()
    hijri_text = f"{fa(hijri.day)} {hijri.month_name('ar')} {fa(hijri.year)}"
    d.rounded_rectangle((58, 389, 454, 425), radius=17,
                        fill=(42, 25, 30, 225), outline=(238, 170, 83, 180), width=1)
    centered(d, greg, 407, get_font(19, True), (255, 224, 174, 255))
    d.rounded_rectangle((58, 433, 454, 469), radius=17,
                        fill=(42, 25, 30, 225), outline=(238, 170, 83, 180), width=1)
    centered(d, "قمری  " + hijri_text, 451, get_font(18, True),
             (255, 224, 174, 255))

    im.alpha_composite(leaf_layer(im, t))
    # A small traveling sparkle on the frame.
    sx = 256 + math.cos(t * math.tau / DURATION) * 216
    sy = 256 + math.sin(t * math.tau / DURATION) * 216
    sd = ImageDraw.Draw(im)
    sr = 3 + pulse * 3
    sd.ellipse((sx-sr, sy-sr, sx+sr, sy+sr), fill=(255, 239, 177, 235))
    return im


def make_sticker(now=None):
    now = now or datetime.now(TZ)
    ffmpeg = os.getenv("FFMPEG", "ffmpeg")
    last_error = ""
    for crf in (32, 36, 40, 44, 48):
        cmd = [ffmpeg, "-y", "-f", "rawvideo", "-pix_fmt", "rgba",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
               "-an", "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p",
               "-b:v", "0", "-crf", str(crf), "-deadline", "good",
               "-cpu-used", "4", "-auto-alt-ref", "0",
               "-t", str(DURATION), "-metadata:s:v:0", "alpha_mode=1",
               str(OUT)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for i in range(FRAMES):
                proc.stdin.write(make_frame(now, i).tobytes())
            proc.stdin.close()
            last_error = proc.stderr.read().decode("utf-8", "replace")
            code = proc.wait()
        except Exception:
            proc.kill()
            raise
        if code != 0:
            raise RuntimeError("ساخت ویدیوی WEBM ناموفق بود: " + last_error[-2500:])
        if OUT.exists() and OUT.stat().st_size <= 256 * 1024:
            break
    if not OUT.exists() or OUT.stat().st_size == 0:
        raise RuntimeError("فایل استیکر ساخته نشد.")
    if OUT.stat().st_size > 256 * 1024:
        raise RuntimeError("حجم استیکر پس از فشرده‌سازی هنوز بیشتر از سقف 256 کیلوبایت تلگرام است.")
    return OUT


def send_sticker(path):
    if not TOKEN:
        raise RuntimeError("GitHub Secret با نام TELEGRAM_TOKEN تنظیم نشده است.")
    url = f"https://api.telegram.org/bot{TOKEN}/sendSticker"
    with path.open("rb") as sticker:
        response = requests.post(url, data={"chat_id": CHAT_ID},
                                 files={"sticker": ("asia_day.webm", sticker, "video/webm")},
                                 timeout=90)
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(f"پاسخ نامعتبر تلگرام: HTTP {response.status_code}") from exc
    if not response.ok or not payload.get("ok"):
        raise RuntimeError("ارسال استیکر ناموفق بود: " + json.dumps(payload, ensure_ascii=False))
    return payload["result"]


def main():
    sticker = make_sticker()
    print(f"استیکر متحرک ساخته شد: {sticker} ({sticker.stat().st_size} bytes)")
    if os.getenv("DRY_RUN", "").lower() in {"1", "true", "yes"}:
        print("حالت آزمایشی: ارسال به تلگرام انجام نشد.")
        return
    result = send_sticker(sticker)
    print("استیکر متحرک با موفقیت ارسال شد. message_id =", result.get("message_id"))


if __name__ == "__main__":
    main()
