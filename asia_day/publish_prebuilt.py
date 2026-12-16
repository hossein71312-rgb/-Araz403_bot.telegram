#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Publish a previously rendered date sticker; never renders artwork here."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime
import requests

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
MANIFEST = DATA / "calendar_1405_1406.json"
FILE_IDS = DATA / "file_ids.json"
TZ = ZoneInfo("Asia/Tehran")
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
DRY_RUN = os.getenv("DRY_RUN", "").lower() in {"1", "true", "yes"}


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def today_record(now: datetime | None = None) -> dict:
    now = now or datetime.now(TZ)
    jalali = jdatetime.date.fromgregorian(date=now.date())
    key = f"{jalali.year:04d}-{jalali.month:02d}-{jalali.day:02d}"
    for record in load_json(MANIFEST, {}).get("records", []):
        if record.get("jalali") == key:
            return record
    raise RuntimeError(f"تاریخ {key} در نمایه تقویم نیست؛ ابتدا نمایه سال‌ها را بسازید.")


def telegram(method: str, *, data: dict, file_path: Path | None = None) -> dict:
    if not TOKEN:
        raise RuntimeError("GitHub Secret با نام TELEGRAM_TOKEN تنظیم نشده است.")
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    if file_path:
        with file_path.open("rb") as f:
            response = requests.post(url, data=data,
                files={"sticker": (file_path.name, f, "video/webm")}, timeout=120)
    else:
        response = requests.post(url, data=data, timeout=60)
    payload = response.json()
    if not response.ok or not payload.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {payload}")
    return payload["result"]


def main() -> None:
    if not CHAT_ID:
        raise RuntimeError("Repository variable با نام TELEGRAM_CHAT_ID تنظیم نشده است.")
    record = today_record()
    jalali = record["jalali"]
    sticker_path = ROOT / record["sticker_path"]
    file_ids = load_json(FILE_IDS, {})
    cached_id = file_ids.get(jalali)

    if cached_id:
        if DRY_RUN:
            print(f"DRY_RUN: would send cached sticker for {jalali} to {CHAT_ID}")
            return
        result = telegram("sendSticker", data={"chat_id": CHAT_ID, "sticker": cached_id})
    else:
        if not sticker_path.is_file():
            raise FileNotFoundError(
                f"استیکر ازپیش‌ساخته برای {jalali} پیدا نشد: {sticker_path}. "
                "ابتدا بسته استیکر را تولید و در مخزن قرار دهید."
            )
        if DRY_RUN:
            print(f"DRY_RUN: would upload {sticker_path} to {CHAT_ID}")
            return
        result = telegram("sendSticker", data={"chat_id": CHAT_ID}, file_path=sticker_path)
        file_ids[jalali] = result["sticker"]["file_id"]
        DATA.mkdir(parents=True, exist_ok=True)
        FILE_IDS.write_text(json.dumps(file_ids, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        print(f"Saved Telegram file_id for {jalali}")
    print(f"Published {jalali}; message_id={result.get('message_id')}")


if __name__ == "__main__":
    main()
