#!/usr/bin/env python3
"""Medusa D-012 – 3. szakasz: napi, előre szóló előrejelzés-naplózás (csak standard könyvtár).

A 2. szakasz továbblépési feltétele teljesült (reference/d012-2-szakasz.md). Minden futás pótolja a hiányzó sorokat
2026-12-05-ös első origónaptól a tegnapi (lezárt) UTC-napig:
  - M0  : D-006 befagyasztott HAR (scripts/medusa_d006_params.json, har_forecast);
  - M0′ : log-HAR, a D-012 1. szakaszában becsült rögzített paraméterekkel;
  - M1  : M0′ + log IV_t, rögzített paraméterekkel;
  h = 1 és h = 7. Paraméterek: <privát>/d012/params.json ("DVOL" ág).
Bemenet: a nyilvános tároló Kraken EUR órás adata (data/ohlc/60/XBTEUR.csv, ETHEUR.csv) és a privát DVOL
(data/deribit/dvol_1h/<BTC|ETH>.csv; IV_t = a t. nap 23:00-kor kezdődő órás gyertyájának záróértéke, (x/100)²/365).
Pont-időbeliség: az órás adatot a t. nap végéig vágjuk; IV_t a t. nap 23:00-s gyertyája (00:00 UTC-kor ismert).
Kimenet: <privát>/d012/forecasts.csv (hozzáfűzés): origin_day, asset, h, M0, M0p, M1, created_utc, late.
late = 1, ha a sor a t+1. UTC-nap után készült (pótolt sor; a D-006 vol_forecast_daily.py szabálya szerint).
Ha a t. nap érvénytelen (kevesebb mint 22 órás gyertya, hiányzó HAR-bemenet vagy DVOL), a sor kimarad, és egy későbbi
futás pótolja (akkor late = 1 lehet). Értékelés csak egyszer, 120 érvényes origónap után (legkorábban 2027-04-12).

Használat: python scripts/medusa_d012_daily.py --public-root <Medusa-data> --private-root <Medusa-data-private>
"""
import argparse, csv, datetime as dt, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import medusa_vol_har as m  # noqa: E402

START = "2026-12-05"
HDR = ["origin_day", "asset", "h", "M0", "M0p", "M1", "created_utc", "late"]
KRAKEN = {"BTC": "data/ohlc/60/XBTEUR.csv", "ETH": "data/ohlc/60/ETHEUR.csv"}


def load_iv(path):
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            t = r["time_utc"]
            if t[11:19] == "23:00:00" and r.get("close"):
                x = float(r["close"])
                if x > 0:
                    out[t[:10]] = (x / 100.0) ** 2 / 365.0
    return out


def lin(coef, s2, z):
    import math
    return math.exp(sum(c * x for c, x in zip(coef, z)) + 0.5 * s2)


def main():
    import math
    ap = argparse.ArgumentParser(description="D-012 3. szakasz – napi előrejelzés-naplózás")
    ap.add_argument("--public-root", required=True)
    ap.add_argument("--private-root", required=True)
    ap.add_argument("--out", help="kimeneti CSV (alapérték: <privát>/d012/forecasts.csv)")
    ap.add_argument("--today", help="csak próbához: a futás napja (YYYY-MM-DD)")
    ap.add_argument("--start", default=START, help="csak próbához: első origónap")
    a = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc)
    today = a.today or now.date().isoformat()
    yesterday = m.shift(today, -1)
    out = a.out or os.path.join(a.private_root, "d012", "forecasts.csv")
    p006 = json.load(open(os.path.join(a.public_root, "scripts", "medusa_d006_params.json")))
    p012 = json.load(open(os.path.join(a.private_root, "d012", "params.json")))["DVOL"]
    done = set()
    if os.path.exists(out):
        with open(out, newline="") as f:
            done = {(r["origin_day"], r["asset"], r["h"]) for r in csv.DictReader(f)}
    rows = []
    for asset, rel in KRAKEN.items():
        hourly_all = m.load_hourly(os.path.join(a.public_root, rel))
        iv = load_iv(os.path.join(a.private_root, "data", "deribit", "dvol_1h", f"{asset}.csv"))
        t = a.start
        while t <= yesterday:
            if all((t, asset, str(h)) in done for h in m.H):
                t = m.shift(t, 1)
                continue
            rv = m.valid_rv(m.daily_rv([x for x in hourly_all if x[0][:10] <= t]))
            x = m.har_inputs(rv, t)
            if x is None or t not in iv:
                print(f"{asset} {t}: nincs elég érvényes adat ({'HAR-bemenet' if x is None else 'DVOL'}) – kihagyva",
                      file=sys.stderr)
                t = m.shift(t, 1)
                continue
            z0 = [1.0, math.log(x[0]), math.log(x[1]), math.log(x[2])]
            late = int(today > m.shift(t, 1))
            for h in m.H:
                if (t, asset, str(h)) in done:
                    continue
                q = p012[asset][str(h)]
                f0 = m.har_forecast(p006["har"][asset][str(h)]["coef"], p006["har"][asset][str(h)]["s2"], x)
                f0p = lin(q["M0p"]["coef"], q["M0p"]["s2"], z0)
                f1 = lin(q["M1"]["coef"], q["M1"]["s2"], z0 + [math.log(iv[t])])
                rows.append([t, asset, h, f"{f0:.6e}", f"{f0p:.6e}", f"{f1:.6e}", now.strftime("%Y-%m-%dT%H:%M:%SZ"), late])
            t = m.shift(t, 1)
    if rows:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        new = not os.path.exists(out)
        rows.sort()
        with open(out, "a", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(HDR)
            w.writerows(rows)
    print(f"{len(rows)} új előrejelzés-sor (origónapok {a.start}..{yesterday})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
