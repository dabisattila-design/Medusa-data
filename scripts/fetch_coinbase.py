#!/usr/bin/env python3
"""Medusa K-006 – Coinbase Exchange órás gyertyák (BTC-USD, ETH-USD) és Kraken spot USDT/USD (a Coinbase-prémium
USDT-korrekciójához). Kulcs nélkül.

1) Coinbase Exchange – GET https://api.exchange.coinbase.com/products/{BTC-USD|ETH-USD}/candles
   ?granularity=3600&start=<ISO>&end=<ISO>
   Egy hívás legfeljebb 300 gyertya (start és end is beleszámít, ezért 299 órás ablakot kérünk); nyilvános limit
   kb. 10 kérés/másodperc – a szkript kérésenként legalább 0,2 s-ot vár.
   Válasz (élő ellenőrzés 2026-12-05): csökkenő időrendben [time, low, high, open, close, volume], time = unix s,
   a gyertya kezdete. A CSV-be a szokásos sorrendben írjuk: open, high, low, close, volume.
   A gyertya nélküli (kereskedés nélküli) órák kimaradnak a válaszból – NEM pótoljuk őket.
   Élő ellenőrzés: BTC-USD első órás gyertyája 2015-07-20 00:00 UTC; ETH-USD 2016-05 eleje. A szkript mindkettőt
   2015-07-20-tól kéri, az üres ablakokat átugorja. Csak lezárt órát ment (time + 3600 <= most − 120 s).
   Kimenet: data/coinbase/1h/<BTC-USD|ETH-USD>.csv

2) Kraken spot USDTUSD – GET https://api.kraken.com/0/public/OHLC?pair=USDTUSD&interval=60|1440
   A Kraken OHLC végpont csak a legutóbbi 720 gyertyát adja (órásnál kb. 30 nap, napinál kb. 2 év), korábbra nem
   lehet visszamenni; ezért a történet a gyűjtés kezdetétől (illetve a 720 gyertyás ablaktól) épül.
   A fetch_kraken.py-t nem módosítjuk; ez külön gyűjtés. Kimenet: data/kraken_usdt/USDTUSD_1h.csv, USDTUSD_1d.csv
   Oszlopok: ts_s, time_utc, open, high, low, close, vwap, volume, count. Csak lezárt gyertya.

Közzétételi késés: valós idejű.
Felhasználási feltétel: a Coinbase és a Kraken feltételei miatt a nyers adat nem kerül nyilvános tárolóba (felhasználói
döntés, 2026-12-05). Mentéshez kötelező a --root <helyi/privát mappa>; a gyűjtés a privát
dabisattila-design/Medusa-data-private tárolóban fut.
Kilépési kód: 1, ha bármelyik fő lekérés meghiúsult (a sikeres részek ekkor is mentésre kerülnek).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, Deadline, base_args, out_root, utcnow, iso

CB = "https://api.exchange.coinbase.com/products/"
PRODUCTS = ["BTC-USD", "ETH-USD"]
START = 1437350400  # 2015-07-20T00:00:00Z
STEP = 300 * 3600
KR = "https://api.kraken.com/0/public/OHLC?pair=USDTUSD&interval="
LIVE_LAG = 3 * 86400


def coinbase(http, prod, table, now, deadline):
    keys = [int(k[0]) for k in table.keys()]
    s = (max(keys) + 3600) if keys else START
    while s + 3600 <= now - 120 and not deadline.over():
        e = s + STEP - 3600
        j = http.json(f"{CB}{prod}/candles?granularity=3600&start={iso(s)}&end={iso(e)}")
        if not isinstance(j, list):
            raise RuntimeError(f"váratlan válasz: {str(j)[:200]}")
        for t, low, high, op, cl, vol in j:
            t = int(t)
            if t + 3600 > now - 120:
                continue
            table.add({"ts_s": t, "time_utc": iso(t), "open": op, "high": high, "low": low, "close": cl, "volume": vol})
        s += STEP


def main():
    p = base_args("Coinbase órás gyertyák és Kraken USDTUSD (K-006, 3.4)")
    args = p.parse_args()
    if not args.root and not args.dry_run:
        print("Ez a forrás a felhasználási feltételei miatt nem kerülhet a nyilvános tárolóba: mentéshez adj meg "
              "--root <helyi/privát mappa> kapcsolót (a gyűjtés a privát Medusa-data-private tárolóban fut), "
              "vagy használd a --dry-run módot.", file=sys.stderr)
        return 2
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    now = int(time.time())
    deadline = Deadline(args.time_limit or 20 * 60)
    tables = []
    ts = lambda r: int(r["ts_s"])  # noqa: E731

    root_cb = out_root(args, "coinbase")
    log_cb = ErrorLog(root_cb, args.dry_run)
    http = Http(min_interval=0.2)
    for prod in PRODUCTS:
        t = Table(os.path.join(root_cb, "1h", f"{prod}.csv"), ["ts_s", "time_utc", "open", "high", "low", "close", "volume"],
                  "ts_s", ts, ts, LIVE_LAG, stamp)
        try:
            coinbase(http, prod, t, now, deadline)
        except Exception as e:  # noqa: BLE001
            log_cb.add(f"candles {prod}", e)
        tables.append((f"Coinbase {prod} 1h", t))

    root_kr = out_root(args, "kraken_usdt")
    log_kr = ErrorLog(root_kr, args.dry_run)
    for interval, tag in [(60, "1h"), (1440, "1d")]:
        t = Table(os.path.join(root_kr, f"USDTUSD_{tag}.csv"),
                  ["ts_s", "time_utc", "open", "high", "low", "close", "vwap", "volume", "count"],
                  "ts_s", ts, ts, LIVE_LAG, stamp)
        try:
            j = http.json(KR + str(interval))
            if j.get("error"):
                raise RuntimeError(";".join(j["error"]))
            key = [k for k in j["result"] if k != "last"][0]
            for c in j["result"][key]:
                t0 = int(c[0])
                if t0 + interval * 60 > now:
                    continue  # nyitott gyertya
                t.add({"ts_s": t0, "time_utc": iso(t0), "open": c[1], "high": c[2], "low": c[3], "close": c[4],
                       "vwap": c[5], "volume": c[6], "count": c[7]})
        except Exception as e:  # noqa: BLE001
            log_kr.add(f"OHLC USDTUSD {interval}", e)
        tables.append((f"Kraken USDTUSD {tag}", t))

    for label, t in tables:
        t.save(args.dry_run)
        t.summary(label)
    if deadline.over():
        print("Időkorlát: a visszamenőleges letöltést a következő futás folytatja.")
    print(f"Kérések: {http.requests}")
    log_cb.flush()
    log_kr.flush()
    return 1 if (log_cb.items or log_kr.items) else 0


if __name__ == "__main__":
    sys.exit(main())
