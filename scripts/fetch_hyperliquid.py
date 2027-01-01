#!/usr/bin/env python3
"""Medusa D-013 – Hyperliquid-pillanatképek gyűjtése (csak gyűjtés, elemzés nélkül).

Kulcs nélküli, csak olvasó végpontok:
  POST https://api.hyperliquid.xyz/info  {"type": "clearinghouseState", "user": "0x…"}   (pozíciók; súly: 2)
  POST https://api.hyperliquid.xyz/info  {"type": "metaAndAssetCtxs"}                     (markár; súly: 20)
  GET  https://stats-data.hyperliquid.xyz/Mainnet/leaderboard                             (ranglista; NEM dokumentált végpont)
Korlát a dokumentáció szerint: IP-címenként 1200 súly/perc; 100 tárca + 1 markár = 220 súly.

Tárcalista: ha data/hyperliquid/watchlist.csv még nincs, a ranglista számlaérték szerinti első 100 tárcájából egyszer létrejön
(address, account_value_usd, rank, fetched_utc), a teljes SHA-256-ja a watchlist.sha256 fájlba kerül. Utána nem módosul:
minden futás ellenőrzi az ujjlenyomatot, eltérésnél leáll.

Pillanatkép: tárcánként csak a BTC és ETH perpetual pozíciók (az alap perp-dexen) -> data/hyperliquid/positions/YYYY-MM.csv.
  - fetched_utc a pillanatkép közös kezdőideje (a lekérések kb. fél percen belül követik);
  - mark_px: a clearinghouseState nem adja, ezért a pillanatkép elején lekért metaAndAssetCtxs markára; ha az a hívás
    sikertelen, position_value_usd / |szi|;
  - pozíció nélküli tárcához nincs sor; hogy a tárca lekérése sikeres volt-e, a snapshots.csv mutatja
    (fetched_utc, wallets_ok, wallets_failed, failed_addresses, positions, duration_s). Ha egy tárca sem sikerült, nincs pillanatkép.
  - Hibák: data/hyperliquid/errors.log; egy sikertelen tárca nem állítja le a többit.

A Hyperliquid feltételei az adat közzétételéről nem rendelkeznek egyértelműen, ezért mentéshez kötelező a --root <privát mappa>
(a gyűjtés a privát Medusa-data-private tárolóban fut). Hozamot, utólagos ármozgást ez a szkript nem számol.

Használat:
  python scripts/fetch_hyperliquid.py --root <privát>/data     pillanatkép (szükség esetén előbb a tárcalista)
  python scripts/fetch_hyperliquid.py --dry-run                ellenőrzés mentés nélkül, címek kiírása nélkül
Kilépési kód: 1, ha a tárcalista nem áll rendelkezésre vagy egyetlen tárca sem kérhető le; 2: hiányzó --root.
"""
import csv, hashlib, json, os, re, sys, time, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from k006_common import UA, ErrorLog, Deadline, Http, base_args, out_root, utcnow

INFO = "https://api.hyperliquid.xyz/info"
LEADERBOARD = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
COINS = ("BTC", "ETH")
TOP_N = 100
INTERVAL = 0.2  # s két hívás között: legfeljebb 300 hívás = 600 súly/perc
ADDR = re.compile(r"^0x[0-9a-f]{40}$")
WATCH_COLS = ["address", "account_value_usd", "rank", "fetched_utc"]
POS_COLS = ["fetched_utc", "address", "coin", "szi", "entry_px", "mark_px", "position_value_usd", "leverage_type",
            "leverage_value", "liquidation_px", "unrealized_pnl", "account_value_usd"]
SNAP_COLS = ["fetched_utc", "wallets_ok", "wallets_failed", "failed_addresses", "positions", "duration_s"]
_last = [0.0]


def info(payload, timeout=20):
    """POST /info, 3 próbálkozással és a hívások közötti szünettel."""
    last = None
    for attempt in range(3):
        wait = INTERVAL - (time.monotonic() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.monotonic()
        try:
            req = urllib.request.Request(INFO, data=json.dumps(payload).encode(), headers={**UA, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            if 400 <= e.code < 500 and e.code != 408:
                break
        except Exception as e:  # noqa: BLE001
            last = repr(e)
        time.sleep(1 + attempt)
    raise RuntimeError(last)


def top_wallets(stamp):
    raw = Http(timeout=120).get(LEADERBOARD)
    rows = json.loads(raw)["leaderboardRows"]
    best = {}
    for r in rows:
        a, v = str(r["ethAddress"]).lower(), float(r["accountValue"])
        if ADDR.match(a):
            best[a] = max(v, best.get(a, float("-inf")))
    top = sorted(best.items(), key=lambda x: (-x[1], x[0]))[:TOP_N]
    print(f"Ranglista: {len(raw) / 1e6:.1f} MB, {len(rows)} sor, {len(best)} érvényes cím; kiválasztva {len(top)}")
    if len(top) < TOP_N:
        raise RuntimeError(f"csak {len(top)} tárca a ranglistán")
    return [{"address": a, "account_value_usd": f"{v:.2f}", "rank": i, "fetched_utc": stamp} for i, (a, v) in enumerate(top, 1)]


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_watchlist(folder):
    path, pin = os.path.join(folder, "watchlist.csv"), os.path.join(folder, "watchlist.sha256")
    sha = sha256(path)
    with open(pin, encoding="utf-8") as f:
        if f.read().split()[0] != sha:
            raise RuntimeError("a watchlist.csv ujjlenyomata eltér a rögzítettől – a lista nem módosítható")
    print(f"Tárcalista sha256[:16]: {sha[:16]}")
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def append_csv(path, cols, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def mark_prices(log):
    try:
        meta, ctxs = info({"type": "metaAndAssetCtxs"})
        return {u["name"]: c["markPx"] for u, c in zip(meta["universe"], ctxs) if u["name"] in COINS and c.get("markPx")}
    except Exception as e:  # noqa: BLE001
        log.add("metaAndAssetCtxs", e)
        return {}


def position_rows(state, address, stamp, marks):
    account = state["marginSummary"]["accountValue"]
    out = []
    for ap in state["assetPositions"]:
        p = ap["position"]
        szi = float(p["szi"])
        if p["coin"] not in COINS or szi == 0:
            continue
        mark = p.get("markPx") or marks.get(p["coin"]) or f"{float(p['positionValue']) / abs(szi):.8g}"
        out.append({"fetched_utc": stamp, "address": address, "coin": p["coin"], "szi": p["szi"], "entry_px": p.get("entryPx"),
                    "mark_px": mark, "position_value_usd": p["positionValue"], "leverage_type": p["leverage"]["type"],
                    "leverage_value": p["leverage"]["value"], "liquidation_px": p.get("liquidationPx"),
                    "unrealized_pnl": p["unrealizedPnl"], "account_value_usd": account})
    return out


def main():
    args = base_args("Hyperliquid-pillanatkép (D-013)").parse_args()
    if not args.root and not args.dry_run:
        print("Mentéshez add meg a --root <privát mappa> kapcsolót (a gyűjtés a privát tárolóban fut), vagy használd a --dry-run módot.",
              file=sys.stderr)
        return 2
    folder = out_root(args, "hyperliquid")
    log = ErrorLog(folder, args.dry_run)
    stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        if args.dry_run and not args.root:
            wallets = top_wallets(stamp)
        else:
            path = os.path.join(folder, "watchlist.csv")
            if not os.path.exists(path):
                rows = top_wallets(stamp)
                append_csv(path, WATCH_COLS, rows)
                with open(os.path.join(folder, "watchlist.sha256"), "w", encoding="utf-8") as f:
                    f.write(f"{sha256(path)}  watchlist.csv\n")
                stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
            wallets = load_watchlist(folder)
    except Exception as e:  # noqa: BLE001
        log.add("tárcalista", e)
        log.flush()
        return 1

    t0 = time.monotonic()
    deadline = Deadline(args.time_limit or 360)
    marks = mark_prices(log)
    rows, failed = [], []
    for w in wallets:
        a = w["address"]
        try:
            if deadline.over():
                raise RuntimeError("időkorlát")
            rows += position_rows(info({"type": "clearinghouseState", "user": a}), a, stamp, marks)
        except Exception as e:  # noqa: BLE001
            failed.append(a)
            log.add(a if not args.dry_run else "tárca", e)
    dur = time.monotonic() - t0
    ok = len(wallets) - len(failed)
    print(f"Pillanatkép {stamp}: {ok}/{len(wallets)} tárca, {len(rows)} BTC/ETH pozíció, {dur:.1f} s, markár: {'igen' if marks else 'nem'}")
    if ok and not args.dry_run:
        append_csv(os.path.join(folder, "positions", f"{stamp[:7]}.csv"), POS_COLS, rows)
        append_csv(os.path.join(folder, "snapshots.csv"), SNAP_COLS, [{
            "fetched_utc": stamp, "wallets_ok": ok, "wallets_failed": len(failed), "failed_addresses": ";".join(failed),
            "positions": len(rows), "duration_s": f"{dur:.1f}"}])
    log.flush()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
