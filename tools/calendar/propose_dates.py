"""Propose the dates of the 24 sekki and the 72 kō for a year, offline (Le calendrier d'Akane).

Each kō starts when the Sun's apparent ecliptic longitude reaches a multiple of 5 degrees (the sekki at every 15
degrees), the convention of modern almanacs; the date is the day in Japan Standard Time. The printed times of the
sekki are checked by hand against the NAOJ's 暦要項 (https://eco.mtk.nao.ac.jp/koyomi/yoko/) before the dates go
into backend/content/calendrier.json, as tiers.csv is checked: nothing is computed at runtime.

    python -m venv /tmp/astro && /tmp/astro/bin/pip install ephem==4.2
    /tmp/astro/bin/python tools/calendar/propose_dates.py 2026 2027

Prints one line per kō: number, longitude, JST time, and a mark when the time is within 30 minutes of midnight (the
day could flip: check it in a published almanac)."""
import math
import sys
from datetime import datetime, timedelta, timezone

import ephem

JST = timezone(timedelta(hours=9))
# PyEphem's apparent longitude comes about 6 minutes early against the NAOJ's times (aberration and the time scale):
# with this correction the 48 sekki of 2026 and 2027 and 冬至 2025 fall within a minute of the 暦要項.
OFFSET = timedelta(minutes=6)


def longitude(t: ephem.Date) -> float:
    sun = ephem.Sun(t)
    # Apparent geocentric ecliptic longitude of date.
    ecl = ephem.Ecliptic(sun, epoch=t)
    return math.degrees(ecl.lon) % 360


def crossing(target: float, start: ephem.Date) -> ephem.Date:
    """The first moment after `start` when the longitude reaches `target` degrees (bisection, about a second)."""
    t0 = start
    t1 = ephem.Date(t0 + 20)
    def diff(t):
        return (longitude(t) - target + 180) % 360 - 180
    # Walk forward a day at a time until the sign changes.
    t = t0
    while True:
        n = ephem.Date(t + 1)
        if diff(t) < 0 <= diff(n):
            t0, t1 = t, n
            break
        t = n
    for _ in range(40):
        mid = ephem.Date((t0 + t1) / 2)
        if diff(mid) < 0:
            t0 = mid
        else:
            t1 = mid
    return ephem.Date(t1)


def ko_of_year(year: int):
    """The 72 kō starting in `year`, from 小寒 (285°) to the last kō of 冬至 (265° + ... = 280°)."""
    out = []
    t = ephem.Date(f"{year}/1/1")
    for k in range(72):
        lon = (285 + 5 * k) % 360
        t = crossing(lon, t)
        when = t.datetime().replace(tzinfo=timezone.utc).astimezone(JST) + OFFSET
        out.append((lon, when))
        t = ephem.Date(t + 3)
    return out


def ko_number(lon: int) -> int:
    """1 (東風解凍, 315 degrees) to 72 (鶏始乳, 310 degrees)."""
    return (lon - 315) % 360 // 5 + 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--json"]:
        # The `ko_dates` of calendrier.json: [date, kō number], from 冬至 of the year before the first one.
        import json
        years = list(map(int, sys.argv[2:]))
        rows = [(w, lon) for lon, w in ko_of_year(years[0] - 1)[-3:]]
        for y in years:
            rows += [(w, lon) for lon, w in ko_of_year(y)]
        print(json.dumps([[f"{w:%Y-%m-%d}", ko_number(lon)] for w, lon in rows]))
        sys.exit(0)
    for year in map(int, sys.argv[1:] or ["2026"]):
        for lon, when in ko_of_year(year):
            midnight = min(when.hour * 60 + when.minute, 24 * 60 - (when.hour * 60 + when.minute))
            mark = "  CHECK (near midnight)" if midnight < 30 else ""
            sekki = " sekki" if lon % 15 == 0 else ""
            print(f"{year} {lon:3d} {when:%Y-%m-%d %H:%M}{sekki}{mark}")
