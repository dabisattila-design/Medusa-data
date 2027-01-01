#!/usr/bin/env python3
"""Medusa D-013 – heti állapotjelentés a Hyperliquid-gyűjtésről. Ár-, pozícióérték- és hozamadatot nem tartalmaz.

Tartalom: pillanatképek száma, kimaradt UTC-órák, sikertelen tárcalekérések, hibanapló-sorok, események száma eszközönként és
irányonként, hetente (ISO-hét) és összesen. A „kimaradt óra” az első pillanatkép órája és az utolsó lezárt óra közötti olyan
UTC-óra, amelyben nincs pillanatkép.

Használat: python scripts/medusa_d013_status.py --folder <privát>/data/hyperliquid --out <privát>/reference/d013-allapot.md
"""
import argparse, csv, datetime as dt, os, sys

TARGET_EVENTS, EVAL_DATE = 30, "2027-06-30"


def read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def hour(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).replace(minute=0, second=0, microsecond=0)


def week(t):
    y, w, _ = t.isocalendar()
    return f"{y}-W{w:02d}"


def build(snaps, events, errors, now):
    L = ["# D-013 – a Hyperliquid-gyűjtés állapota", "",
         f"Készült: {now:%Y-%m-%dT%H:%MZ}. Csak a gyűjtés állapota; ár- vagy hozamadatot nem tartalmaz, elemzés nem készült.", ""]
    if not snaps:
        return "\n".join(L + ["Még nincs pillanatkép.", ""])
    have = {hour(s["fetched_utc"]) for s in snaps}
    end = now.replace(minute=0, second=0, microsecond=0)  # az aktuális, még nyitott óra nem számít kimaradtnak
    exp, h = [], min(have)
    while h < end:
        exp.append(h)
        h += dt.timedelta(hours=1)
    missed = [h for h in exp if h not in have]
    kinds = [(c, d) for c in ("BTC", "ETH") for d in ("long", "short")]
    ev = lambda rows: " | ".join(str(sum(e["coin"] == c and e["direction"] == d for e in rows)) for c, d in kinds)  # noqa: E731
    L += [f"- Első pillanatkép: {snaps[0]['fetched_utc']}; utolsó: {snaps[-1]['fetched_utc']}",
          f"- Események összesen: {len(events)} (az egyetlen értékelés {TARGET_EVENTS} esemény után vagy {EVAL_DATE}-án)", "",
          "| Hét (ISO) | Pillanatképek | Kimaradt órák | Sikertelen tárcalekérések | Hibanapló-sorok | " +
          " | ".join(f"{c} {d}" for c, d in kinds) + " | Kimaradt óra utáni esemény |", "|---" * (len(kinds) + 6) + "|"]
    weeks = sorted({week(h) for h in exp} | {week(hour(s["fetched_utc"])) for s in snaps})
    for w in weeks + ["Összesen"]:
        f = (lambda x: True) if w == "Összesen" else (lambda x, w=w: week(x) == w)
        ss = [s for s in snaps if f(hour(s["fetched_utc"]))]
        ee = [e for e in events if f(hour(e["detected_utc"]))]
        L.append(f"| {w} | {len(ss)} | {sum(map(f, missed))} | {sum(int(s['wallets_failed']) for s in ss)} | "
                 f"{sum(f(hour(x)) for x in errors)} | {ev(ee)} | {sum(int(e['gap_hours']) > 0 for e in ee)} |")
    return "\n".join(L + [""])


def main():
    ap = argparse.ArgumentParser(description="D-013 heti állapotjelentés")
    ap.add_argument("--folder", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    log, errors = os.path.join(a.folder, "errors.log"), []
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            errors = [x.split(" ", 1)[0] for x in f if x[:2] == "20" and x[19:20] == "Z"]
    text = build(read(os.path.join(a.folder, "snapshots.csv")), read(os.path.join(a.folder, "events.csv")), errors,
                 dt.datetime.now(dt.timezone.utc))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
