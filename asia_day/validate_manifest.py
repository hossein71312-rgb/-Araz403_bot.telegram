#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate generated calendar manifest continuity and supported date range."""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
import json

import jdatetime

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "data" / "calendar_1405_1406.json"


def main() -> None:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rows = data["records"]
    assert rows, "manifest must not be empty"
    assert data["count"] == len(rows), "count does not match records"
    assert rows[0]["jalali"] == "1405-09-25", rows[0]["jalali"]
    assert rows[-1]["jalali_year"] == 1406, rows[-1]["jalali"]
    assert len({r["jalali"] for r in rows}) == len(rows), "duplicate Jalali dates"
    assert len({r["gregorian"] for r in rows}) == len(rows), "duplicate Gregorian dates"
    for i, row in enumerate(rows):
        greg = date.fromisoformat(row["gregorian"])
        jd = jdatetime.date.fromgregorian(date=greg)
        expected = f"{jd.year:04d}-{jd.month:02d}-{jd.day:02d}"
        assert row["jalali"] == expected, (row["jalali"], expected)
        assert row["weekday"] in ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
        if i:
            prev = date.fromisoformat(rows[i - 1]["gregorian"])
            assert greg == prev + timedelta(days=1), f"date gap before {row['jalali']}"
        assert row["sticker_path"].endswith(f"/{jd.day:02d}.webm")
    print(f"PASS: {len(rows)} consecutive dates; {rows[0]['jalali']} .. {rows[-1]['jalali']}")


if __name__ == "__main__":
    main()
