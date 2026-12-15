import json, os, shutil, subprocess, datetime
import requests
import jdatetime
import arabic_reshaper
from PIL import Image, ImageDraw, ImageFont

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "@MobileAsia1389")
BASE = "https://api.telegram.org/bot%s/" % TOKEN

FONT_PATH = "font.ttf"
W, H = 720, 720
FPS = 20
DURATION = 3.0
FRAMES = int(FPS * DURATION)
GOLD = (198, 161, 91)

WEEKDAY_FA = {0: "دوشنبه", 1: "سه‌شنبه", 2: "چهارشنبه", 3: "پنجشنبه", 4: "جمعه", 5: "شنبه", 6: "یکشنبه"}
WEEKDAY_EN = {0: "Monday", 1: "Tuesday", 2: "Wednesday", 3: "Thursday", 4: "Friday", 5: "Saturday", 6: "Sunday"}
SHAMSI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                 "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
GREG_MONTHS = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]


def shape(text):
    # only join the Persian letters into their connected forms; we build the
    # final left-to-right visual order ourselves, so no bidi reordering here
    return arabic_reshaper.reshape(text)


def api(method, data=None, files=None):
    r = requests.post(BASE + method, data=data or {}, files=files, timeout=120)
    j = r.json()
    if not j.get("ok"):
        raise SystemExit("خطای تلگرام در %s: %s" % (method, json.dumps(j, ensure_ascii=False)[:400]))
    return j.get("result", {})


def build_texts(channel):
    now = datetime.datetime.now()
    wd = now.weekday()
    greg = "%d %s %d" % (now.day, GREG_MONTHS[now.month - 1], now.year)
    j = jdatetime.date.fromgregorian(date=now.date())
    shamsi = "%d %s %d" % (j.day, shape(SHAMSI_MONTHS[j.month - 1]), j.year)
    weekday_line = "%s | %s" % (shape(WEEKDAY_FA[wd]), WEEKDAY_EN[wd])
    return [weekday_line, greg, shamsi, channel]


def ease(t):
    return 1 - (1 - t) ** 3


def draw_frame(idx, texts):
    base = Image.new("RGB", (W, H), (10, 10, 10))
    d = ImageDraw.Draw(base)
    d.rectangle([20, 20, W - 20, H - 20], outline=GOLD, width=4)
    fonts = [ImageFont.truetype(FONT_PATH, 46), ImageFont.truetype(FONT_PATH, 38),
             ImageFont.truetype(FONT_PATH, 38), ImageFont.truetype(FONT_PATH, 26)]
    y_positions = [160, 280, 360, H - 90]
    starts = [0.0, 0.15, 0.3, 0.45]
    t = idx / FRAMES
    img = base.convert("RGBA")
    for i, (text, y, font, st) in enumerate(zip(texts, y_positions, fonts, starts)):
        local_t = max(0.0, min(1.0, (t - st) / 0.25))
        if local_t <= 0:
            continue
        a = ease(local_t)
        offset = int((1 - a) * 30)
        bbox = ImageDraw.Draw(img).textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (W - tw) // 2
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        color = (235, 235, 235) if i == 1 else GOLD
        ld.text((x, y + offset), text, font=font, fill=color + (int(255 * a),))
        img = Image.alpha_composite(img, layer)
    return img.convert("RGB")


def build_video(channel):
    texts = build_texts(channel)
    tmp = "frames"
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    for i in range(FRAMES):
        draw_frame(i, texts).save(os.path.join(tmp, "f%03d.png" % i))
    out = "calendar.mp4"
    if os.path.exists(out):
        os.remove(out)
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%03d.png"),
                     "-vf", "format=yuv420p", "-movflags", "+faststart", out], check=True)
    shutil.rmtree(tmp)
    return out


def main():
    if not TOKEN:
        raise SystemExit("TELEGRAM_TOKEN تنظیم نشده")
    video = build_video(CHAT)
    with open(video, "rb") as f:
        api("sendAnimation", {"chat_id": CHAT}, {"animation": ("calendar.mp4", f, "video/mp4")})
    print("کارت تاریخ امروز ارسال شد")


if __name__ == "__main__":
    main()
