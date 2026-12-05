#!/usr/bin/env python3
"""Medusa K-006 – Crypto Fear & Greed Index (alternative.me), napi érték, kulcs nélkül.

Végpont: GET https://api.alternative.me/fng/?limit=0&format=json (a teljes történet; limit=0 = minden sor).
Mezők: value (0–100), value_classification (Extreme Fear … Extreme Greed), timestamp (unix s, a nap 00:00 UTC),
a legfrissebb sorban time_until_update is (ezt nem tároljuk).
Élő ellenőrzés (2026-12-05): 3226 sor, 2018-02-01-től.
Kimenet: data/fng/fng_daily.csv – oszlopok: time_utc, ts_s, value, value_classification, first_seen_utc, backfill.
Pont-időbeliség: a már tárolt napot soha nem írjuk felül. Ha a forrás egy napra később más értéket közöl,
az a futás kimenetében „eltérő újraközlés”-ként jelenik meg, de a tárolt érték marad.
Közzétételi késés: az index naponta egyszer frissül (a pontos időpontot a forrás a time_until_update mezőben jelzi).
Felhasználási feltétel: a forrás forrásmegjelölést kér – „Crypto Fear & Greed Index by alternative.me” (lásd README).
Kilépési kód: 1, ha a lekérés meghiúsult.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, base_args, out_root, utcnow, iso

URL = "https://api.alternative.me/fng/?limit=0&format=json"


def main():
    p = base_args("Fear & Greed index (K-006, 3.6)")
    args = p.parse_args()
    root = out_root(args, "fng")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    log = ErrorLog(root, args.dry_run)
    ts = lambda r: int(r["ts_s"])  # noqa: E731
    t = Table(os.path.join(root, "fng_daily.csv"), ["time_utc", "ts_s", "value", "value_classification"],
              "ts_s", ts, ts, 3 * 86400, stamp)
    try:
        j = Http().json(URL)
        md = j.get("metadata") or {}
        if md.get("error"):
            raise RuntimeError(md["error"])
        for x in j["data"]:
            s = int(x["timestamp"])
            t.add({"time_utc": iso(s), "ts_s": s, "value": x["value"], "value_classification": x["value_classification"]})
    except Exception as e:  # noqa: BLE001
        log.add("fng", e)
    t.save(args.dry_run)
    t.summary("Fear & Greed")
    log.flush()
    return 1 if log.items else 0


if __name__ == "__main__":
    sys.exit(main())
