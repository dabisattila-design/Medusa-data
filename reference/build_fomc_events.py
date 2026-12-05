#!/usr/bin/env python3
"""Medusa K-006 – FOMC-döntések időpontjainak összegyűjtése hivatalos forrásból (federalreserve.gov) a
reference/macro_events.csv-hez. Egyszeri / kézzel indított segédszkript, NEM része a munkafolyamatoknak.

Forrás: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (2021–2027) és
        https://www.federalreserve.gov/monetarypolicy/fomchistoricalYYYY.htm (2018–2020).
Módszer: minden ülésblokkból (ütemezett és rendkívüli) a döntési közlemény linkje
(/newsevents/pressreleases/monetaryYYYYMMDDa.htm); a közlemény oldaláról a megjelenés dátuma
(`article__time`) és a kiadási idő („For release at 2:00 p.m. EST/EDT”). Ebből számoljuk az UTC időt
(EST = UTC−5, EDT = UTC−4; a közlemény maga jelzi, melyik érvényes).
Ha egy ülésnek még nincs közleménye (jövőbeli ülés), a dátum az ülés utolsó napja a naptár szerint, az idő a
Fed szokásos 14:00 ET közlési ideje; ezt a `verified` oszlop 0-val jelöli (a kiadási idő a közleményig nem
ellenőrizhető), az időzónát a zoneinfo America/New_York szabálya adja.
Kihagyva: törölt (cancelled) ülések és „notation vote” döntések (nincs ülésközlemény-mintájuk).
Használat: python3 reference/build_fomc_events.py > /tmp/fomc.csv
"""
import csv, datetime as dt, html, re, sys, time, urllib.request
from zoneinfo import ZoneInfo

UA = {"User-Agent": "medusa-research-data/1.0 (academic, public endpoints only)"}
FED = "https://www.federalreserve.gov"
NY = ZoneInfo("America/New_York")
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}


def get(url):
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (a + 1))
    raise RuntimeError(f"{url}: {last}")


def blocks_calendar(page):
    """2021–2027: évenkénti panelek, bennük hónap + dátum divek."""
    out = []
    for ym in re.finditer(r"(\d{4}) FOMC Meetings", page):
        year = int(ym.group(1))
        end = page.find("FOMC Meetings", ym.end())
        seg = page[ym.end(): end if end > 0 else len(page)]
        parts = re.split(r'(?=<div class="(?:fomc-meeting--shaded )?fomc-meeting__month)', seg)
        for p in parts[1:]:
            mo = re.search(r"<strong>([^<]+)</strong>", p).group(1).strip()
            dd = re.search(r'fomc-meeting__date[^>]*>([^<]+)<', p).group(1).strip()
            out.append((year, mo, dd, p, f"{FED}/monetarypolicy/fomccalendars.htm"))
    return out


def blocks_hist(year):
    url = f"{FED}/monetarypolicy/fomchistorical{year}.htm"
    page = get(url)
    out = []
    parts = re.split(r'(?=<h5 class="panel-heading)', page)
    for p in parts[1:]:
        h = html.unescape(re.search(r"<h5[^>]*>([^<]+)</h5>", p).group(1))
        m = re.match(r"([A-Za-z]+)(?:/[A-Za-z]+)? ([\d\-/ ]+?)\s*(\([^)]*\))?\s*(Meeting)?\s*-\s*(\d{4})", h.strip())
        if not m:
            continue
        out.append((year, m.group(1), (m.group(2) + " " + (m.group(3) or "")).strip(), p, url))
    return out


def main():
    rows = []
    cal = get(f"{FED}/monetarypolicy/fomccalendars.htm")
    blocks = []
    for y in (2018, 2019, 2020):
        blocks += blocks_hist(y)
    blocks += blocks_calendar(cal)
    seen = set()
    for year, mo, dd, body, src in blocks:
        low = dd.lower()
        if "cancel" in low or "notation" in low:
            continue
        link = re.search(r'/newsevents/pressreleases/monetary(\d{8})a\.htm', body)
        if link:
            pr = f"{FED}{link.group(0)}"
            t = get(pr)
            rel = re.search(r"For release at\s*(\d{1,2}):(\d{2})\s*([ap])\.m\.\s*(EST|EDT)", t)
            day = re.search(r'article__time">\s*([A-Za-z]+ \d{1,2}, \d{4})', t)
            if not rel or not day:
                print(f"nem értelmezhető: {pr}", file=sys.stderr)
                continue
            d = dt.datetime.strptime(day.group(1), "%B %d, %Y").date()
            hh = int(rel.group(1)) % 12 + (12 if rel.group(3) == "p" else 0)
            mm = int(rel.group(2))
            tz = rel.group(4)
            off = -5 if tz == "EST" else -4
            utc = dt.datetime(d.year, d.month, d.day, hh, mm) - dt.timedelta(hours=off)
            if (d, "FOMC") in seen:
                continue
            seen.add((d, "FOMC"))
            note = "rendkívüli ülés" if "unscheduled" in low else ""
            rows.append(["FOMC", d.isoformat(), f"{hh:02d}:{mm:02d}", tz, utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                         pr, "1", note])
        else:
            last_day = int(re.findall(r"\d+", dd.split("(")[0])[-1])
            mon = mo.split("/")[-1]
            m = MONTHS[mon]
            d = dt.date(year, m, last_day)
            if d <= dt.date.today():
                print(f"múltbeli ülés közlemény nélkül, kihagyva: {year} {mo} {dd}", file=sys.stderr)
                continue
            loc = dt.datetime(d.year, d.month, d.day, 14, 0, tzinfo=NY)
            tz = loc.tzname()
            extra = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body))).strip()
            label = "Monetary Policy Strategy Meeting" if "Strategy" in extra else ""
            note = "ütemezett ülés (a Fed szerint ideiglenes, amíg az előző ülés meg nem erősíti); " \
                   "a kiadási idő a közleményig nem ellenőrizhető" + (f"; a naptárban: {label}" if label else "")
            rows.append(["FOMC", d.isoformat(), "14:00", tz,
                         loc.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), src, "0", note])
    rows.sort(key=lambda r: r[4])
    w = csv.writer(sys.stdout)
    w.writerow(["event_type", "date", "time_local", "timezone", "time_utc", "source_url", "verified", "note"])
    w.writerows(rows)


if __name__ == "__main__":
    main()
