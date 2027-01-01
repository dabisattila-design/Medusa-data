#!/usr/bin/env python3
"""Medusa D-013 – eseményfelismerés a Hyperliquid-pillanatképekből (csak a pillanatképekből, hozam és utólagos ármozgás nélkül).

Esemény, ha ugyanazon tárca–eszköz pár két egymást követő (mindkettőben sikeresen lekért) pillanatképe között a pozíció
  open      0-ról nyílt,
  flip      irányt váltott, vagy
  increase  azonos irányban nőtt,
és az új pozíció (open, flip), illetve a növekmény (increase) |szi| × markár értéke >= 10 000 000 USD.
Egy tárca–eszköz párra 7 napon belül legfeljebb egy esemény. Az első pillanatképben már meglévő pozíció nem esemény.
Ha közben órák maradtak ki (vagy a tárca lekérése sikertelen volt), a változás a következő meglévő pillanatképhez kerül, és
gap_hours mutatja a közbenső, pillanatkép nélküli UTC-órák számát.

Kimenet: data/hyperliquid/events.csv: event_id, detected_utc, address, coin, type, direction, notional_usd, leverage,
liq_distance_pct (|likvidációs ár − markár| / markár × 100; üres, ha nincs likvidációs ár), prev_snapshot_utc, gap_hours.
Minden futás a teljes előzményből számol; a már rögzített eseménysoroknak változatlanul elő kell állniuk, különben hibával leáll.

Használat: python scripts/medusa_d013_events.py --folder <privát>/data/hyperliquid
"""
import argparse, csv, datetime as dt, glob, io, os, sys

COINS = ("BTC", "ETH")
THRESHOLD = 10_000_000
COOLDOWN = dt.timedelta(days=7)
COLS = ["event_id", "detected_utc", "address", "coin", "type", "direction", "notional_usd", "leverage", "liq_distance_pct",
        "prev_snapshot_utc", "gap_hours"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def gap_hours(a, b):
    h = lambda s: ts(s).replace(minute=0, second=0)  # noqa: E731
    return max(0, int((h(b) - h(a)).total_seconds() // 3600) - 1)


def classify(old, new, mark):
    """(típus, névérték USD) vagy None; old, new: előjeles méret."""
    if new == 0:
        return None
    if old == 0:
        kind, size = "open", abs(new)
    elif old * new < 0:
        kind, size = "flip", abs(new)
    elif abs(new) > abs(old):
        kind, size = "increase", abs(new) - abs(old)
    else:
        return None
    return (kind, size * mark) if size * mark >= THRESHOLD else None


def detect(addresses, snapshots, positions):
    by = {}
    for p in positions:
        by.setdefault(p["fetched_utc"], {})[(p["address"], p["coin"])] = p
    prev, last_event, out = {}, {}, []
    for s in sorted(snapshots, key=lambda r: r["fetched_utc"]):
        t = s["fetched_utc"]
        failed = set(filter(None, s["failed_addresses"].split(";")))
        for a in addresses:
            if a in failed:
                continue
            for c in COINS:
                p = by.get(t, {}).get((a, c))
                new = float(p["szi"]) if p else 0.0
                if (a, c) in prev and p:
                    t0, old = prev[(a, c)]
                    mark = float(p["mark_px"])
                    hit = classify(old, new, mark)
                    if hit and ((a, c) not in last_event or ts(t) - last_event[(a, c)] >= COOLDOWN):
                        last_event[(a, c)] = ts(t)
                        liq = p["liquidation_px"]
                        out.append({"event_id": f"{t[:16].replace('-', '').replace(':', '')}-{a[2:10]}-{c}", "detected_utc": t,
                                    "address": a, "coin": c, "type": hit[0], "direction": "long" if new > 0 else "short",
                                    "notional_usd": f"{hit[1]:.0f}", "leverage": p["leverage_value"],
                                    "liq_distance_pct": f"{abs(float(liq) - mark) / mark * 100:.2f}" if liq else "",
                                    "prev_snapshot_utc": t0, "gap_hours": gap_hours(t0, t)})
                prev[(a, c)] = (t, new)
    return out


def main():
    ap = argparse.ArgumentParser(description="D-013 eseményfelismerés")
    ap.add_argument("--folder", required=True)
    f = ap.parse_args().folder
    positions = [r for p in sorted(glob.glob(os.path.join(f, "positions", "*.csv"))) for r in read(p)]
    events = detect([r["address"] for r in read(os.path.join(f, "watchlist.csv"))], read(os.path.join(f, "snapshots.csv")), positions)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLS, lineterminator="\n")
    w.writeheader()
    w.writerows(events)
    path, new = os.path.join(f, "events.csv"), buf.getvalue()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as h:
            if not new.startswith(h.read()):
                print("HIBA: a korábban rögzített események nem állnak elő változatlanul; az events.csv nem íródott felül.", file=sys.stderr)
                return 1
    with open(path, "w", encoding="utf-8") as h:
        h.write(new)
    print(f"Események összesen: {len(events)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
