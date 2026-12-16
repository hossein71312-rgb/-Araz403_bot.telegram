#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a deterministic Jalali/Gregorian/Hijri date manifest for Asia Day."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import jdatetime
from hijridate import Gregorian

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "data" / "calendar_1405_1406.json"
TZ_NAME = "Asia/Tehran"
WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
          "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def jalali_start(year: int, month: int, day: int) -> date:
    return jdatetime.date(year, month, day).togregorian()


def build_records() -> list[dict]:
    # Start on 25 Azar 1405, matching the project kickoff date.
    start = jalali_start(1405, 9, 25)
    # End on the day before 1 Farvardin 1407, avoiding assumptions about leap years.
    end = jalali_start(1407, 1, 1) - timedelta(days=1)
    records: list[dict] = []
    current = start
    while current <= end:
        jd = jdatetime.date.fromgregorian(date=current)
        hd = Gregorian(current.year, current.month, current.day).to_hijri()
        records.append({
            "gregorian": current.isoformat(),
            "jalali": f"{jd.year:04d}-{jd.month:02d}-{jd.day:02d}",
            "jalali_year": jd.year,
            "jalali_month": jd.month,
            "jalali_day": jd.day,
            "weekday": WEEKDAYS[current.weekday()],
            "jalali_month_name": MONTHS[jd.month - 1],
            "hijri": {
                "year": hd.year,
                "month": hd.month,
                "day": hd.day,
                "month_name_ar": hd.month_name("ar"),
            },
            "sticker_path": f"stickers/{jd.year}/{jd.month:02d}/{jd.day:02d}.webm",
        })
        current += timedelta(days=1)
    return records


def main() -> None:
    records = build_records()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "timezone": TZ_NAME,
        "range": {"jalali_start": "1405-09-25", "jalali_end": "1406-12-29"},
        "count": len(records),
        "records": records,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} calendar dates to {OUTPUT}")


if __name__ == "__main__":
    main()
