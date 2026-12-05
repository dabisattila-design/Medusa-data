#!/usr/bin/env python3
"""Medusa K-006 – Kraken Futures nyilvános végpontok (kulcs nélkül): finanszírozási ráta és piaci analitika.

1) Finanszírozás – GET https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol=<SYMBOL>
   Szimbólumok: PF_XBTUSD, PF_ETHUSD (multi-collateral perpetual).
   Mezők: timestamp (ISO 8601), fundingRate (abszolút, USD/szerződés), relativeFundingRate (relatív, óránkénti).
   Élő ellenőrzés (2026-12-05): a végpont csak kb. az utolsó egy évet adja (8805 órás sor, 2025-12-03-tól),
   ezért folyamatosan gyűjtjük, és a régi sorokat megtartjuk (a kiesett sorokat nem töröljük).
   Kimenet: data/kraken_futures/funding/<SYMBOL>.csv

2) Analitika – GET https://futures.kraken.com/api/charts/v1/analytics/{symbol}/{type}?since=<s>&interval=<s>[&to=<s>]
   Dokumentáció: https://docs.kraken.com/api-reference/analytics/market-analytics
   (interval: 60, 300, 900, 1800, 3600, 14400, 43200, 86400, 604800; since kötelező, unix másodperc).
   Típusok: open-interest (adat: [open, high, low, close] szerződésben), liquidation-volume (egy érték),
   future-basis ({"basis": [...]}), long-short-ratio (egy érték).
   Egy válasz legfeljebb 2000 pontot ad; "more": true esetén since = utolsó + interval lapozással folytatjuk.
   Ha a since túl korai, a válasz üres, de "more": true – ekkor 2000 intervallumot ugrunk előre.
   Intervallum: 86400 (napi) és 3600 (órás). Élő ellenőrzés: napi open-interest 2023-03-07-től, liquidation-volume
   és future-basis 2022-03-22/23-tól, long-short-ratio 2023-05-31-től; az órás sorok ugyanettől lapozhatók.
   Csak lezárt időszakot ment (ts + interval <= lekérés ideje).
   Kimenet: data/kraken_futures/<type>/<SYMBOL>_<1d|1h>.csv

Közzétételi késés: valós idejű.
Felhasználási feltétel: Kraken Global Terms 8–9. pont („only for your own benefit”; nem tehető hozzáférhetővé harmadik
félnek) – a nyers adat ezért nem kerül nyilvános tárolóba (felhasználói döntés, 2026-12-05). Mentéshez kötelező a
--root <helyi/privát mappa>; a gyűjtés a privát dabisattila-design/Medusa-data-private tárolóban fut.
Kilépési kód: 1, ha bármelyik fő lekérés meghiúsult (a sikeres részek ekkor is mentésre kerülnek).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, Deadline, base_args, out_root, utcnow, iso, parse_iso

FUND = "https://futures.kraken.com/derivatives/api/v3/historical-funding-rates?symbol="
ANA = "https://futures.kraken.com/api/charts/v1/analytics/"
SYMBOLS = ["PF_XBTUSD", "PF_ETHUSD"]
TYPES = ["open-interest", "liquidation-volume", "future-basis", "long-short-ratio"]
INTERVALS = {86400: "1d", 3600: "1h"}
LIVE_LAG = 3 * 86400


def value_cols(typ):
    return ["oi_open", "oi_high", "oi_low", "oi_close"] if typ == "open-interest" else \
        ["basis"] if typ == "future-basis" else ["value"]


def rows_from(typ, res):
    ts = res.get("timestamp") or []
    data = res.get("data")
    out = []
    for i, t in enumerate(ts):
        if typ == "open-interest":
            o, h, l, c = data[i]
            vals = {"oi_open": o, "oi_high": h, "oi_low": l, "oi_close": c}
        elif typ == "future-basis":
            vals = {"basis": data["basis"][i]}
        else:
            vals = {"value": data[i]}
        out.append((int(t), vals))
    return out


def analytics(http, sym, typ, interval, table, now, first_hint, deadline):
    keys = [int(k[0]) for k in table.keys()]
    since = (max(keys) + interval) if keys else (first_hint if first_hint is not None else 0)
    while since <= now and not deadline.over():
        j = http.json(f"{ANA}{sym}/{typ}?since={since}&interval={interval}")
        if j.get("errors"):
            raise RuntimeError(j["errors"])
        res = j["result"]
        rows = rows_from(typ, res)
        for t, vals in rows:
            if t + interval > now:
                continue
            table.add({"ts_s": t, "time_utc": iso(t), **vals})
        if rows:
            since = rows[-1][0] + interval
        elif res.get("more"):
            since += 2000 * interval
        else:
            break
        if not res.get("more"):
            break
    return [int(k[0]) for k in table.keys()]


def main():
    p = base_args("Kraken Futures funding és analitika (K-006, 3.3)")
    args = p.parse_args()
    if not args.root and not args.dry_run:
        print("Ez a forrás a felhasználási feltételei miatt nem kerülhet a nyilvános tárolóba: mentéshez adj meg "
              "--root <helyi/privát mappa> kapcsolót (a gyűjtés a privát Medusa-data-private tárolóban fut), "
              "vagy használd a --dry-run módot.", file=sys.stderr)
        return 2
    root = out_root(args, "kraken_futures")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    now = int(time.time())
    http = Http(min_interval=0.25)
    log = ErrorLog(root, args.dry_run)
    deadline = Deadline(args.time_limit or 20 * 60)
    tables = []
    fund_fail = 0
    for sym in SYMBOLS:
        t = Table(os.path.join(root, "funding", f"{sym}.csv"),
                  ["ts_s", "time_utc", "fundingRate", "relativeFundingRate"], "ts_s",
                  lambda r: int(r["ts_s"]), lambda r: int(r["ts_s"]), LIVE_LAG, stamp)
        try:
            j = http.json(FUND + sym)
            if j.get("result") != "success":
                raise RuntimeError(f"result={j.get('result')} {j.get('error')}")
            for x in j.get("rates", []):
                ts = parse_iso(x["timestamp"])
                if ts > now:
                    continue
                t.add({"ts_s": ts, "time_utc": iso(ts), "fundingRate": x.get("fundingRate"),
                       "relativeFundingRate": x.get("relativeFundingRate")})
        except Exception as e:  # noqa: BLE001
            fund_fail += 1
            log.add(f"funding {sym}", e)
        tables.append((f"funding {sym}", t))

        for typ in TYPES:
            first_daily = None
            for interval, tag in INTERVALS.items():  # előbb napi: annak első időpontjától lapozzuk az órásat
                cols = ["ts_s", "time_utc"] + value_cols(typ)
                t = Table(os.path.join(root, typ, f"{sym}_{tag}.csv"), cols, "ts_s",
                          lambda r: int(r["ts_s"]), lambda r: int(r["ts_s"]), LIVE_LAG, stamp)
                try:
                    ks = analytics(http, sym, typ, interval, t, now, first_daily, deadline)
                    if interval == 86400 and ks:
                        first_daily = min(ks) - 86400
                except Exception as e:  # noqa: BLE001
                    log.add(f"{typ} {sym} {tag}", e)
                tables.append((f"{typ} {sym} {tag}", t))
    for label, t in tables:
        t.save(args.dry_run)
        t.summary(label)
    if deadline.over():
        print("Időkorlát: a következő futás folytatja.")
    print(f"Kérések: {http.requests}")
    log.flush()
    return 1 if log.items else 0


if __name__ == "__main__":
    sys.exit(main())
