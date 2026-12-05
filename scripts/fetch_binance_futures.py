#!/usr/bin/env python3
"""Medusa K-006 – Binance Vision nyilvános archívum (data.binance.vision): USD-M futures (funding, prémiumindex, metrics)
és opciós volatilitási index (BVOLIndex).

NEM a Binance REST API (az USA-beli IP-ről tiltott), hanem a statikus archívum. Kulcs nem kell.
Szimbólumok: BTCUSDT, ETHUSDT. A tényleges fájlokat a bucket listázásával veszi
(https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=...), és a
https://data.binance.vision/data/futures/um/... címről tölti le; minden zip-et a .CHECKSUM (SHA-256) alapján ellenőriz,
eltérésnél nem ment. Manifest: data/binance_futures/manifest.csv (file, sha256, rows = a fájlból tárolt – órás
összesítésnél órás – sorok száma, fetched_utc) – a már feldolgozott
fájlokat kihagyja, így az ismételt futtatás biztonságos, a visszamenőleges letöltés darabolva folytatódik
(--max-files, --time-limit).

1) fundingRate – havi fájlok: monthly/fundingRate/<SYM>/<SYM>-fundingRate-YYYY-MM.zip
   Élő ellenőrzés (2026-12-05): mindkét szimbólumra 2020-01-től. Fájloszlopok: calc_time (ms), funding_interval_hours,
   last_funding_rate. Napi fundingRate fájl NINCS: a folyó hónap csak a hónap lezárása után jelenik meg, ezért
   valós idejű Binance-funding ebből nem lesz – ezt a Deribit (fetch_deribit.py) és a Kraken Futures
   (fetch_kraken_futures.py) pótolja.
   Kimenet: data/binance_futures/funding/<SYM>.csv

2) premiumIndexKlines 1h – lezárt hónapra havi fájl, ha az még nincs közzétéve, illetve a folyó hónapra napi fájlok.
   Élő ellenőrzés: havi fájl 2020-01-től (napi fájl már 2019-12-24-től is van, de a K-006 2020-01-es kezdetét tartjuk).
   Fájloszlopok: open_time, open, high, low, close, volume, close_time, quote_volume, count, taker_buy_volume,
   taker_buy_quote_volume, ignore (a régebbi fájlokban nincs fejléc). A prémiumindexre a volume-jellegű oszlopok
   értelmetlenek (0), ezért ezeket nem tároljuk: open_time, close_time, open, high, low, close, count.
   Kimenet: data/binance_futures/premium_1h/<SYM>.csv

3) metrics – napi fájlok: daily/metrics/<SYM>/<SYM>-metrics-YYYY-MM-DD.zip, 5 perces sorokkal.
   Élő ellenőrzés: BTCUSDT 2020-09-01-től, ETHUSDT csak 2021-12-01-től (eltérés a K-006 várakozásától).
   Fájloszlopok (fejlécből): create_time, symbol, sum_open_interest, sum_open_interest_value,
   count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio, count_long_short_ratio,
   sum_taker_long_short_vol_ratio.
   Méret miatt órás összesítés: minden UTC-óra (create_time szerint) UTOLSÓ rekordja, változatlan értékekkel.
   Ez az óra végén ismert állapot. A create_time pontos jelentését (mérés vagy közzététel ideje) a forrás nem
   dokumentálja; UTC-nek vesszük. A teljes 5 perces adat a manifestben rögzített SHA-256-tal bármikor reprodukálható.
   Kimenet: data/binance_futures/metrics_1h/<SYM>.csv
   Oszlopok: ts_s (az óra kezdete), time_utc (az óra kezdete), create_time_utc (a megtartott rekord ideje), metrikák.

4) BVOLIndex (opciós implikált volatilitási index) – napi fájlok:
   data/option/daily/BVOLIndex/<BTCBVOLUSDT|ETHBVOLUSDT>/<SYM>-BVOLIndex-YYYY-MM-DD.zip
   Élő ellenőrzés (2026-12-05): mindkettő 2023-06-20-tól, 1238 napi fájl; hiányzó napok (mindkét szimbólumra azonosak):
   2023-09-25, 2023-10-24, 2024-06-11–12, 2024-06-30, 2025-12-15 – 2026-01-04. Havi fájl nincs.
   Fájloszlopok (fejlécből): calc_time (ms), symbol, base_asset, quote_asset, index_value; kb. másodpercenként egy sor
   (napi kb. 85 000 sor, zip kb. 0,5 MB).
   Méret miatt órás összesítés (UTC-óra, calc_time szerint): open = az óra első, close = az óra utolsó rekordjának
   értéke (változatlanul), high/low az órán belüli szélsőérték, n_obs a sorok száma, last_calc_time_ms az utolsó rekord
   ideje. Ez az óra végén ismert állapot. A teljes másodperces adat a manifestben rögzített SHA-256-tal reprodukálható.
   Kimenet: data/binance_options/bvol_1h/<BTCBVOLUSDT|ETHBVOLUSDT>.csv (a manifest közös:
   data/binance_futures/manifest.csv, a fájlnév „option/daily/BVOLIndex/...” előtaggal).

Közzétételi késés: a napi fájlok kb. 07:30–10:00 UTC között jelennek meg a következő napon; a havi fájlok
a hónap lezárása után néhány nappal.
Licenc: CC BY-NC-SA 4.0 (Binance Vision Dataset Terms), forrásmegjelölés: „Data source: Binance Vision (data.binance.vision)”.
A feltételek 4.3. pontja tiltja a „host” tevékenységet – nyitott felhasználói döntés (lásd README, PR).
Kilépési kód: 1, ha a listázás vagy bármelyik fájl feldolgozása meghiúsult (a sikeres részek ekkor is mentésre kerülnek).
"""
import csv, datetime as dt, hashlib, io, os, sys, urllib.parse, xml.etree.ElementTree as ET, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import Http, ErrorLog, Table, Deadline, base_args, out_root, utcnow, iso, parse_iso

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
BASE = "https://data.binance.vision/"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
BVOL_SYMBOLS = {"BTCUSDT": "BTCBVOLUSDT", "ETHUSDT": "ETHBVOLUSDT"}
START_MONTH = "2020-01"
METRIC_COLS = ["create_time", "symbol", "sum_open_interest", "sum_open_interest_value",
               "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
               "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]


def list_keys(http, prefix):
    keys, marker = [], ""
    ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
    while True:
        q = urllib.parse.urlencode({"prefix": prefix, "marker": marker})
        root = ET.fromstring(http.get(f"{LIST}?{q}"))
        batch = [c.find("s3:Key", ns).text for c in root.findall("s3:Contents", ns)]
        keys += batch
        if root.findtext("s3:IsTruncated", default="false", namespaces=ns) != "true" or not batch:
            break
        marker = batch[-1]
    return [k for k in keys if k.endswith(".zip")]


def get_verified(http, key):
    data = http.get(BASE + key)
    chk = http.get(BASE + key + ".CHECKSUM")
    expected = chk.decode().split()[0].lower()
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise RuntimeError(f"SHA-256 eltérés ({actual} != {expected})")
    return data, actual


def csv_rows(zbytes):
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        for name in z.namelist():
            if name.endswith(".csv"):
                yield from csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8"))


def to_ms(x):
    v = int(float(x))
    return v // 1000 if v > 10**14 else v


def parse_funding(zb):
    out = []
    for r in csv_rows(zb):
        if not r or not r[0].strip().isdigit():
            continue
        ms = to_ms(r[0])
        out.append({"calc_time_ms": ms, "time_utc": iso(ms // 1000), "funding_interval_hours": r[1],
                    "last_funding_rate": r[2]})
    return out


def parse_premium(zb):
    out = []
    for r in csv_rows(zb):
        if not r or not r[0].strip().isdigit():
            continue
        ms = to_ms(r[0])
        out.append({"open_time_ms": ms, "time_utc": iso(ms // 1000), "close_time_ms": to_ms(r[6]),
                    "open": r[1], "high": r[2], "low": r[3], "close": r[4], "count": r[8]})
    return out


def parse_metrics(zb):
    rows, header = [], None
    for r in csv_rows(zb):
        if not r:
            continue
        if r[0] == "create_time":
            header = r
            continue
        h = header or METRIC_COLS
        rows.append(dict(zip(h, r)))
    last = {}
    for i, r in enumerate(rows):  # óránként az utolsó (legkésőbbi create_time) rekord; azonos időnél a fájlbeli utolsó
        t = parse_iso(r["create_time"].replace(" ", "T"))
        hour = t - t % 3600
        if hour not in last or (t, i) >= last[hour][0]:
            last[hour] = ((t, i), t, r)
    out = []
    for hour, (_o, t, r) in last.items():
        row = {"ts_s": hour, "time_utc": iso(hour), "create_time_utc": iso(t)}
        for c in r:
            if c not in ("create_time",):
                row[c] = r[c]
        out.append(row)
    return out, (header or METRIC_COLS)


def parse_bvol(zb):
    """Másodperces BVOL-indexsorok -> UTC-órás összesítés (open/high/low/close az óra sorai calc_time szerint)."""
    hours = {}
    for r in csv_rows(zb):
        if not r or not r[0].strip().isdigit():
            continue  # fejléc
        ms = to_ms(r[0])
        v = r[4]
        fv = float(v)
        hour = ms // 1000 - (ms // 1000) % 3600
        h = hours.get(hour)
        if h is None:
            hours[hour] = {"first": (ms, v), "last": (ms, v), "high": (fv, v), "low": (fv, v), "n": 1, "sym": r[1]}
            continue
        if ms < h["first"][0]:
            h["first"] = (ms, v)
        if ms >= h["last"][0]:
            h["last"] = (ms, v)
        if fv > h["high"][0]:
            h["high"] = (fv, v)
        if fv < h["low"][0]:
            h["low"] = (fv, v)
        h["n"] += 1
    out = []
    for hour, h in hours.items():
        out.append({"ts_s": hour, "time_utc": iso(hour), "last_calc_time_ms": h["last"][0], "symbol": h["sym"],
                    "open": h["first"][1], "high": h["high"][1], "low": h["low"][1], "close": h["last"][1],
                    "n_obs": h["n"]})
    return out


def main():
    p = base_args("Binance Vision USD-M futures archívum (K-006, 3.2)")
    p.add_argument("--max-files", type=int, default=0, help="legfeljebb ennyi új zip-et dolgoz fel (0 = korlátlan)")
    p.add_argument("--sample", type=int, default=0,
                   help="ellenőrzéshez: típusonként és szimbólumonként csak a legújabb N fájl (a PR-ellenőrzés --dry-run módban használja)")
    args = p.parse_args()
    root = out_root(args, "binance_futures")
    root_opt = out_root(args, "binance_options")
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    http = Http(min_interval=0.05)
    log = ErrorLog(root, args.dry_run)
    deadline = Deadline(args.time_limit or 38 * 60)
    man_path = os.path.join(root, "manifest.csv")
    done = set()
    if os.path.exists(man_path):
        with open(man_path, newline="", encoding="utf-8") as f:
            done = {r["file"] for r in csv.DictReader(f)}
    new_manifest = []
    processed = 0
    today = utcnow().date()
    tables = []
    jobs_f, jobs_p, jobs_m, jobs_b = [], [], [], []

    def budget_ok():
        return not deadline.over() and (args.max_files <= 0 or processed < args.max_files)

    for sym in SYMBOLS:
        sec = lambda c: (lambda r: int(r[c]) // 1000)  # noqa: E731
        t_f = Table(os.path.join(root, "funding", f"{sym}.csv"),
                    ["calc_time_ms", "time_utc", "funding_interval_hours", "last_funding_rate"],
                    "calc_time_ms", lambda r: int(r["calc_time_ms"]), sec("calc_time_ms"), 40 * 86400, stamp)
        t_p = Table(os.path.join(root, "premium_1h", f"{sym}.csv"),
                    ["open_time_ms", "time_utc", "close_time_ms", "open", "high", "low", "close", "count"],
                    "open_time_ms", lambda r: int(r["open_time_ms"]), sec("open_time_ms"), 40 * 86400, stamp)
        t_m = Table(os.path.join(root, "metrics_1h", f"{sym}.csv"),
                    ["ts_s", "time_utc", "create_time_utc", "symbol", "sum_open_interest", "sum_open_interest_value",
                     "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
                     "count_long_short_ratio", "sum_taker_long_short_vol_ratio"],
                    "ts_s", lambda r: int(r["ts_s"]), lambda r: int(r["ts_s"]), 3 * 86400, stamp)
        tables += [(f"funding {sym}", t_f), (f"premium_1h {sym}", t_p), (f"metrics_1h {sym}", t_m)]

        # opciós volatilitási index (BVOL) – külön kimeneti mappa: data/binance_options/bvol_1h/
        bsym = BVOL_SYMBOLS[sym]
        t_b = Table(os.path.join(root_opt, "bvol_1h", f"{bsym}.csv"),
                    ["ts_s", "time_utc", "last_calc_time_ms", "symbol", "open", "high", "low", "close", "n_obs"],
                    "ts_s", lambda r: int(r["ts_s"]), lambda r: int(r["ts_s"]), 3 * 86400, stamp)
        tables.append((f"bvol_1h {bsym}", t_b))
        try:
            b_keys = [k for k in list_keys(http, f"data/option/daily/BVOLIndex/{bsym}/") if k[-14:-4] < today.isoformat()]
            print(f"{bsym}: listázva BVOLIndex {len(b_keys)} napi fájl")
            if args.sample > 0:
                b_keys = sorted(b_keys)[-args.sample:]
            jobs_b += [(k, t_b, "b") for k in b_keys]
        except Exception as e:  # noqa: BLE001
            log.add(f"listázás {bsym}", e)

        try:
            f_keys = [k for k in list_keys(http, f"data/futures/um/monthly/fundingRate/{sym}/")
                      if k[-11:-4] >= START_MONTH]
            pm_keys = [k for k in list_keys(http, f"data/futures/um/monthly/premiumIndexKlines/{sym}/1h/")
                       if k[-11:-4] >= START_MONTH]
            pd_keys = list_keys(http, f"data/futures/um/daily/premiumIndexKlines/{sym}/1h/")
            m_keys = list_keys(http, f"data/futures/um/daily/metrics/{sym}/")
        except Exception as e:  # noqa: BLE001
            log.add(f"listázás {sym}", e)
            continue
        # napi prémium-fájl csak olyan hónapra kell, amelyhez még nincs havi fájl
        months_with_monthly = {k[-11:-4] for k in pm_keys}
        pd_keys = [k for k in pd_keys if k[-14:-7] >= START_MONTH and k[-14:-7] not in months_with_monthly]
        m_keys = [k for k in m_keys if k[-14:-4] < today.isoformat()]
        print(f"{sym}: listázva funding {len(f_keys)}, prémium havi {len(pm_keys)} + napi {len(pd_keys)}, metrics {len(m_keys)} fájl")

        if args.sample > 0:
            n = args.sample
            f_keys, m_keys = sorted(f_keys)[-n:], sorted(m_keys)[-n:]
            pm_keys, pd_keys = sorted(pm_keys)[-n:], sorted(pd_keys)[-n:]
        jobs_f += [(k, t_f, "f") for k in f_keys]
        jobs_p += [(k, t_p, "p") for k in pm_keys + pd_keys]
        jobs_m += [(k, t_m, "m") for k in m_keys]

    # sorrend: funding (mindkét szimbólum), prémium, majd metrics a legújabb naptól visszafelé,
    # hogy darabolt visszamenőleges letöltés közben is a friss adat kerüljön be először
    # a napi metrics- és BVOL-fájlok együtt, dátum szerint a legújabbtól visszafelé
    jobs_d = sorted(jobs_m + jobs_b, key=lambda j: j[0][-14:-4], reverse=True)
    for key, table, kind in jobs_f + jobs_p + jobs_d:
        rel = key.replace("data/futures/um/", "") if key.startswith("data/futures/um/") else key[len("data/"):]
        if rel in done:
            continue
        if not budget_ok():
            break
        try:
            data, sha = get_verified(http, key)
            if kind == "f":
                rows = parse_funding(data)
            elif kind == "p":
                rows = parse_premium(data)
            elif kind == "b":
                rows = parse_bvol(data)
            else:
                rows, hdr = parse_metrics(data)
                if hdr != METRIC_COLS:
                    log.add(key, f"figyelem: eltérő fejléc {hdr}")
            for r in rows:
                table.add(r)
            new_manifest.append([rel, sha, len(rows), stamp])
            done.add(rel)
            processed += 1
        except Exception as e:  # noqa: BLE001
            log.add(key, e)

    for label, t in tables:
        t.save(args.dry_run)
        t.summary(label)
    if new_manifest and not args.dry_run:
        os.makedirs(root, exist_ok=True)
        new = not os.path.exists(man_path)
        with open(man_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["file", "sha256", "rows", "fetched_utc"])
            w.writerows(new_manifest)
    print(f"Feldolgozott új fájlok: {processed}; kérések: {http.requests}")
    if not budget_ok():
        print("Korlát (--max-files vagy --time-limit): a következő futás folytatja.")
    log.flush()
    return 1 if [e for e in log.items if "figyelem" not in e] else 0


if __name__ == "__main__":
    sys.exit(main())
