#!/usr/bin/env python3
"""Medusa K-006 – CFTC Commitments of Traders, Traders in Financial Futures (TFF), csak határidős (Futures Only).

Forrás: CFTC Public Reporting Environment (Socrata), kulcs nélkül:
  https://publicreporting.cftc.gov/resource/gpe5-46if.json
  Oszloplista: https://publicreporting.cftc.gov/api/views/gpe5-46if.json (90 mező; a Socrata a null mezőket a
  JSON-sorból kihagyja, ezért a fejlécet a metaadatból vesszük, és minden mezőt tárolunk – így megvan a
  szereplőtípusonkénti bontás: dealer, asset manager, leveraged funds, other reportables, nonreportables).
Szűrés a `cftc_contract_market_code` mezőre. Élő ellenőrzés (2026-12-05, `market_and_exchange_names` alapján):
  133741  BITCOIN - CHICAGO MERCANTILE EXCHANGE            (2018-04-10-től)
  146021  ETHER CASH SETTLED - CHICAGO MERCANTILE EXCHANGE (2021-04-06-tól)
  133742  MICRO BITCOIN - CHICAGO MERCANTILE EXCHANGE      (2021-05-04-től)
  146022  MICRO ETHER  - CHICAGO MERCANTILE EXCHANGE       (2021-12-14-től)
Lapozás: $order=report_date_as_yyyy_mm_dd,id, $limit=1000, $offset; csak a legutolsó tárolt riportdátum utáni
sorokat kéri le.
Kimenet: data/cftc/tff/<kód>.csv; kulcs: report_date_as_yyyy_mm_dd. Kiegészítő oszlopok: time_utc (a riport
referencianapja, kedd 00:00Z), ts_s.
Közzétételi késés: a riport a keddi állapotot pénteken 15:30 ET-kor (keleti idő) közli (ünnepnap esetén később);
az adatot nem revideálják. A pont-időbeli felhasználásnál ezért a péntek 15:30 ET utáni időpont számít.
Licenc: amerikai szövetségi kormányzati adat (lásd README, PR).
Kilépési kód: 1, ha bármelyik fő lekérés meghiúsult.
"""
import os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, base_args, out_root, utcnow, iso, parse_iso

RES = "https://publicreporting.cftc.gov/resource/gpe5-46if.json"
META = "https://publicreporting.cftc.gov/api/views/gpe5-46if.json"
CODES = ["133741", "146021", "133742", "146022"]
LIVE_LAG = 14 * 86400


def main():
    p = base_args("CFTC COT TFF (K-006, 3.5)")
    args = p.parse_args()
    root = out_root(args, "cftc")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    http = Http(min_interval=0.3)
    log = ErrorLog(root, args.dry_run)
    tables = []
    try:
        cols = [c["fieldName"] for c in http.json(META)["columns"] if not c["fieldName"].startswith(":")]
    except Exception as e:  # noqa: BLE001
        log.add("metaadat", e)
        log.flush()
        return 1
    for code in CODES:
        t = Table(os.path.join(root, "tff", f"{code}.csv"), ["report_date_as_yyyy_mm_dd", "time_utc", "ts_s"] +
                  [c for c in cols if c != "report_date_as_yyyy_mm_dd"], "report_date_as_yyyy_mm_dd",
                  lambda r: r["report_date_as_yyyy_mm_dd"], lambda r: int(r["ts_s"]), LIVE_LAG, stamp)
        last = max((k[0] for k in t.keys()), default=None)
        where = f"cftc_contract_market_code='{code}'" + (f" AND report_date_as_yyyy_mm_dd > '{last}'" if last else "")
        offset = 0
        try:
            while True:
                q = urllib.parse.urlencode({"$where": where, "$order": "report_date_as_yyyy_mm_dd,id",
                                            "$limit": 1000, "$offset": offset})
                rows = http.json(f"{RES}?{q}")
                for r in rows:
                    ts = parse_iso(r["report_date_as_yyyy_mm_dd"])
                    r["ts_s"], r["time_utc"] = ts, iso(ts)
                    t.add(r)
                if len(rows) < 1000:
                    break
                offset += 1000
        except Exception as e:  # noqa: BLE001
            log.add(f"TFF {code}", e)
        tables.append((f"CFTC TFF {code}", t))
    for label, t in tables:
        t.save(args.dry_run)
        t.summary(label)
    print(f"Kérések: {http.requests}")
    log.flush()
    return 1 if log.items else 0


if __name__ == "__main__":
    sys.exit(main())
