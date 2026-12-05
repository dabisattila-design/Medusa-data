#!/usr/bin/env python3
"""Medusa K-006 – Deribit nyilvános API (kulcs nélkül): DVOL implikált volatilitási index és perpetual finanszírozási ráta.

Forrás: Deribit JSON-RPC over HTTP, https://www.deribit.com/api/v2/public/ (nyilvános, hitelesítés nélkül).

1) DVOL – `get_volatility_index_data`
   Paraméterek: currency = BTC | ETH, resolution = 1D | 3600, start_timestamp, end_timestamp (ms).
   Válasz: result.data = [[ts_ms, open, high, low, close], ...] (legfeljebb 1000 sor, a legújabbak), és
   result.continuation = a következő (korábbi) lap end_timestamp-je, vagy null, ha nincs több.
   Élő ellenőrzés (2026-12-05): napi és órás adat BTC-re és ETH-ra is 2021-03-24 00:00 UTC-től
   (a K-006-ban várt 2021-03-24-es kezdet egyezik, ETH-ra is).
   Kimenet: data/deribit/dvol_1d/<BTC|ETH>.csv, data/deribit/dvol_1h/<BTC|ETH>.csv
   Oszlopok: ts_ms, time_utc (a gyertya kezdete), open, high, low, close, first_seen_utc, backfill.
   Csak lezárt gyertyát ment (ts + felbontás <= lekérés ideje), így a sor utólag nem változik.

2) Perpetual finanszírozás – `get_funding_rate_history`
   Paraméterek: instrument_name = BTC-PERPETUAL | ETH-PERPETUAL, start_timestamp, end_timestamp (ms).
   Mezők: timestamp (ms), interest_1h, interest_8h, index_price, prev_index_price.
   Egy hívás legfeljebb 744 órás sort (31 nap) ad vissza, az ablak legújabb részéből; ezért 30 napos
   ablakokban, visszafelé lapozva tölt le, amíg üres ablakot nem kap (élő ellenőrzés: kb. 2019-05-től van adat).
   Kimenet: data/deribit/funding_1h/<BTC|ETH>.csv

Közzétételi késés: valós idejű (az órás sor az óra végén lezárul).
Felhasználási feltétel: a Deribit Exchange Membership Terms (Deribit FZE) 2.10. pontja a piaci és származtatott adat
közzétételét írásos engedélyhez köti (D-012 tervezet, 6. pont). Ezért a szkript a nyilvános tároló data/ mappájába
NEM ír: mentéshez kötelező a --root <helyi vagy privát mappa>; --dry-run módban (PR-ellenőrzés) nem ment semmit.
Az external-data munkafolyamat csak PR-ellenőrzésként futtatja; a gyűjtés a privát dabisattila-design/Medusa-data-private
tárolóban fut (felhasználói döntés, 2026-12-05). Nyilvános közlés csak a Deribit írásos engedélyével.
Állapot: data/deribit/state.json (melyik fájl visszamenőleges letöltése teljes).
Kilépési kód: 1, ha bármelyik fő lekérés meghiúsult (a sikeres részek ekkor is mentésre kerülnek).
"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import (Http, ErrorLog, Table, Deadline, base_args, out_root, utcnow, iso, load_json, save_json)

API = "https://www.deribit.com/api/v2/public/"
CURRENCIES = ["BTC", "ETH"]
RES = {"1D": ("dvol_1d", 86400), "3600": ("dvol_1h", 3600)}
INSTR = {"BTC": "BTC-PERPETUAL", "ETH": "ETH-PERPETUAL"}
WINDOW_MS = 30 * 86400 * 1000
LIVE_LAG = 3 * 86400


def dvol(http, cur, res, table, now_ms, state, skey, deadline):
    folder_sec = RES[res][1]
    keys = {int(k[0]) for k in table.keys()}
    newest = max(keys) if keys else None
    oldest = min(keys) if keys else None
    complete = state.get(skey, False)

    def page_down(end_ms, stop_ms):
        """end_ms-től visszafelé lapoz stop_ms-ig (vagy amíg van adat)."""
        while end_ms is not None and not deadline.over():
            j = http.json(f"{API}get_volatility_index_data?currency={cur}&resolution={res}"
                          f"&start_timestamp={stop_ms}&end_timestamp={end_ms}")
            r = j["result"]
            data = r.get("data") or []
            for ts, o, h, l, c in data:
                if ts + folder_sec * 1000 > now_ms:
                    continue  # nyitott gyertya
                table.add({"ts_ms": ts, "time_utc": iso(ts // 1000), "open": o, "high": h, "low": l, "close": c})
            if not data:
                return True
            nxt = r.get("continuation")
            if nxt is None or nxt < stop_ms:
                return True
            end_ms = nxt
        return False

    # 1) friss rész: most -> legújabb meglévő
    page_down(now_ms, (newest - folder_sec * 1000) if newest else 0)
    # 2) visszamenőleges rész, ha még nem teljes
    if not complete:
        start_end = oldest if oldest else now_ms
        if page_down(start_end, 0):
            state[skey] = True


def funding(http, cur, table, now_ms, state, skey, deadline):
    inst = INSTR[cur]
    keys = {int(k[0]) for k in table.keys()}
    newest = max(keys) if keys else None
    oldest = min(keys) if keys else None

    def fetch_window(s, e):
        rows = http.json(f"{API}get_funding_rate_history?instrument_name={inst}&start_timestamp={s}&end_timestamp={e}")["result"]
        for x in rows:
            ts = int(x["timestamp"])
            if ts > now_ms:
                continue
            table.add({"ts_ms": ts, "time_utc": iso(ts // 1000), "interest_1h": x.get("interest_1h"),
                       "interest_8h": x.get("interest_8h"), "index_price": x.get("index_price"),
                       "prev_index_price": x.get("prev_index_price")})
        return rows

    # friss rész
    end = now_ms
    stop = newest if newest else None
    while not deadline.over():
        s = max(end - WINDOW_MS, stop) if stop else end - WINDOW_MS
        rows = fetch_window(s, end)
        if stop is not None and s <= stop:
            break
        if not rows and stop is None:
            state[skey] = True  # üres ablak: elértük a történet elejét
            return
        end = s
    # visszamenőleges rész
    if not state.get(skey) and oldest is not None:
        end = oldest
        while not deadline.over():
            rows = fetch_window(end - WINDOW_MS, end)
            if not rows:
                state[skey] = True
                return
            end -= WINDOW_MS


def main():
    p = base_args("Deribit DVOL és perpetual funding letöltése (K-006, 3.1)")
    args = p.parse_args()
    if not args.root and not args.dry_run:
        print("A Deribit-adat nem kerülhet a nyilvános tárolóba (tagsági feltételek 2.10.): "
              "mentéshez adj meg --root <helyi/privát mappa> kapcsolót, vagy használd a --dry-run módot.", file=sys.stderr)
        return 2
    root = out_root(args, "deribit")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    now_ms = int(time.time() * 1000)
    http = Http(min_interval=0.12)
    log = ErrorLog(root, args.dry_run)
    deadline = Deadline(args.time_limit or 25 * 60)
    state_path = os.path.join(root, "state.json")
    state = load_json(state_path, {})
    tables = []
    ms_time = lambda r: int(r["ts_ms"]) // 1000  # noqa: E731
    for cur in CURRENCIES:
        for res, (folder, _sec) in RES.items():
            t = Table(os.path.join(root, folder, f"{cur}.csv"), ["ts_ms", "time_utc", "open", "high", "low", "close"],
                      "ts_ms", lambda r: int(r["ts_ms"]), ms_time, LIVE_LAG, stamp)
            try:
                dvol(http, cur, res, t, now_ms, state, f"{folder}/{cur}", deadline)
            except Exception as e:  # noqa: BLE001
                log.add(f"DVOL {cur} {res}", e)
            tables.append((f"DVOL {cur} {res}", t))
        t = Table(os.path.join(root, "funding_1h", f"{cur}.csv"),
                  ["ts_ms", "time_utc", "interest_1h", "interest_8h", "index_price", "prev_index_price"],
                  "ts_ms", lambda r: int(r["ts_ms"]), ms_time, LIVE_LAG, stamp)
        try:
            funding(http, cur, t, now_ms, state, f"funding_1h/{cur}", deadline)
        except Exception as e:  # noqa: BLE001
            log.add(f"funding {INSTR[cur]}", e)
        tables.append((f"funding {INSTR[cur]}", t))
    for label, t in tables:
        t.save(args.dry_run)
        t.summary(label)
    save_json(state_path, state, args.dry_run)
    if deadline.over():
        print("Időkorlát: a visszamenőleges letöltést a következő futás folytatja.")
    print(f"Kérések: {http.requests}; állapot: {state}")
    log.flush()
    return 1 if log.items else 0


if __name__ == "__main__":
    sys.exit(main())
