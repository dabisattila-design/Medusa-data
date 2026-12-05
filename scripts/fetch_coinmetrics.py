#!/usr/bin/env python3
"""Medusa K-006 – Coin Metrics Community API (kulcs nélkül), napi on-chain metrikák BTC-re és ETH-ra.

Végpont: GET https://community-api.coinmetrics.io/v4/timeseries/asset-metrics
  ?assets=<btc|eth>&metrics=<lista>&frequency=1d&status=all&paging_from=start&page_size=10000[&start_time=YYYY-MM-DD]
  (A dokumentáció a kulcs nélküli közösségi hozzáférés gyökérvégpontjaként a https://api.coinmetrics.io/v4 címet
  nevezi meg; a K-006-ban megadott community-api.coinmetrics.io/v4 élőben működik, ezt használjuk.)
  Dokumentáció: https://kb.talostrading.com/coinmetrics/api-reference/timeseries/asset-metrics.md
  Lapozás: next_page_url (page_size legfeljebb 10000). Rate limit (közösségi): 10 kérés / 6 másodperc IP-nként –
  a szkript kérésenként legalább 0,7 s-ot vár.
Metrikák: AdrActCnt, CapMVRVCur, FlowInExNtv, FlowOutExNtv, SplyExNtv, CapMrktCurUSD, TxCnt.
  Élő ellenőrzés (2026-12-05): mind a hét elérhető ingyenesen BTC-re és ETH-ra is; nincs kihagyott metrika.
Státusz: a `status` paraméter (all | flash | reviewed | revised, alapérték all) csak a „reviewable” metrikákra
  vonatkozik. Élőben a tőzsdei áramlás-metrikák (FlowInExNtv, FlowOutExNtv, SplyExNtv) adnak
  `<metrika>-status` (flash / reviewed) és `<metrika>-status-time` mezőt; a többi metrikánál ez üres.
  A „flash” érték később felülvizsgálható és módosulhat.

Két kimenet (hosszú formátum, metrikánként egy sor):
  1) data/coinmetrics/<asset>.csv – az ELSŐ általunk látott érték napokra és metrikákra; a meglévő sort soha nem írjuk
     felül. Oszlopok: time_utc, ts_s, date, metric, value, status, status_time, first_seen_utc, backfill.
     Megjegyzés: a visszamenőleges sorok (backfill=1) a letöltéskori, esetleg már felülvizsgált értékek, nem az
     eredetileg közölt flash értékek.
  2) data/coinmetrics/vintages/<asset>.csv – minden futás az utolsó 14 napot újra lekéri, és csak a változott
     (érték vagy státusz) sorokat fűzi hozzá. Oszlopok: date, time_utc, ts_s, metric, value, status, status_time,
     fetched_utc. (A K-006 által kért date, metric, value, status, fetched_utc mezők bővítve a kötelező időoszlopokkal
     és a forrás status-time mezőjével.)
Közzétételi késés: a napi érték a nap lezárása után, jellemzően a következő napon jelenik meg (flash), a felülvizsgálat
  később; a pontos időpontot a status_time mező mutatja a reviewable metrikáknál.
Licenc: CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/), forrásmegjelölés: „Source: Coin Metrics Community Data”.
Kilépési kód: 1, ha bármelyik fő lekérés meghiúsult.
"""
import csv, datetime as dt, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, base_args, out_root, utcnow, iso, parse_iso

API = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
ASSETS = ["btc", "eth"]
METRICS = ["AdrActCnt", "CapMVRVCur", "FlowInExNtv", "FlowOutExNtv", "SplyExNtv", "CapMrktCurUSD", "TxCnt"]
VINTAGE_DAYS = 14
VCOLS = ["date", "time_utc", "ts_s", "metric", "value", "status", "status_time", "fetched_utc"]


def fetch_all(http, asset, start):
    params = {"assets": asset, "metrics": ",".join(METRICS), "frequency": "1d", "status": "all",
              "paging_from": "start", "page_size": 10000}
    if start:
        params["start_time"] = start
    url = f"{API}?{urllib.parse.urlencode(params)}"
    out = []
    while url:
        j = http.json(url)
        if "error" in j:
            raise RuntimeError(j["error"])
        out += j.get("data", [])
        url = j.get("next_page_url")
    return out


def main():
    p = base_args("Coin Metrics Community API (K-006, 3.7)")
    args = p.parse_args()
    root = out_root(args, "coinmetrics")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    http = Http(min_interval=0.7)
    log = ErrorLog(root, args.dry_run)
    today = utcnow().date()
    vstart = (today - dt.timedelta(days=VINTAGE_DAYS)).isoformat()
    for asset in ASSETS:
        ts = lambda r: int(r["ts_s"])  # noqa: E731
        t = Table(os.path.join(root, f"{asset}.csv"),
                  ["time_utc", "ts_s", "date", "metric", "value", "status", "status_time"], ["date", "metric"],
                  lambda r: (int(r["ts_s"]), r["metric"]), ts, 3 * 86400, stamp)
        dates = sorted({k[0] for k in t.keys()})
        start = min(vstart, dates[-1]) if dates else None
        try:
            data = fetch_all(http, asset, start)
        except Exception as e:  # noqa: BLE001
            log.add(f"asset-metrics {asset}", e)
            t.summary(f"Coin Metrics {asset}")
            continue
        fresh = []
        for x in data:
            s = parse_iso(x["time"])
            d = iso(s)[:10]
            for m in METRICS:
                if x.get(m) is None:
                    continue
                row = {"time_utc": iso(s), "ts_s": s, "date": d, "metric": m, "value": x[m],
                       "status": x.get(f"{m}-status", ""), "status_time": x.get(f"{m}-status-time", "")}
                t.add(row)
                if d >= vstart:
                    fresh.append(row)
        t.save(args.dry_run)
        t.summary(f"Coin Metrics {asset}")

        # vintages: csak a változott értékek hozzáfűzése
        vpath = os.path.join(root, "vintages", f"{asset}.csv")
        latest = {}
        if os.path.exists(vpath):
            with open(vpath, newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    latest[(r["date"], r["metric"])] = (r["value"], r["status"])
        add = []
        for r in sorted(fresh, key=lambda r: (r["ts_s"], r["metric"])):
            if latest.get((r["date"], r["metric"])) != (str(r["value"]), str(r["status"])):
                add.append({**r, "fetched_utc": stamp})
        print(f"[Coin Metrics {asset} vintages] {vpath}: új változat {len(add)} sor "
              f"({vstart}-tól; oszlopok: {','.join(VCOLS)})")
        if add and not args.dry_run:
            os.makedirs(os.path.dirname(vpath), exist_ok=True)
            new = not os.path.exists(vpath)
            with open(vpath, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=VCOLS, extrasaction="ignore")
                if new:
                    w.writeheader()
                w.writerows(add)
    print(f"Kérések: {http.requests}")
    log.flush()
    return 1 if log.items else 0


if __name__ == "__main__":
    sys.exit(main())
