#!/usr/bin/env python3
"""Medusa F-004 – napon belüli érintési valószínűség (BTC/EUR, Kraken), előre rögzített módszer (2026-12-15).

Kérdés: P(a Kraken BTC/EUR ára az ablakban (T0 – 2026-12-15 23:00 UTC) legalább egyszer ≤ B).
Csak standard könyvtár; a D-006 kódját (medusa_vol_har.py) és befagyasztott paramétereit változatlanul használja.

Lépések (a protokoll B. pontja szerint, hangolás nélkül):
  1. T0 = a futás ideje (UTC), H0 = a T0-t tartalmazó UTC-óra; S = Kraken Ticker 'c' (utolsó ár) T0-kor.
     Tárgytalan, ha a mai (12-15-i) perces vagy órás minimum ≤ B, vagy az ablakból < 2 óra maradt.
  2. σ_d = √(D-006 HAR h=1, kraken, BTC, origin_day = T0 napja − 1) a data/d006/forecasts.csv-ből; ha hiányzik,
     helyben számolva a vol_forecast_daily.py eljárásával (jelölve).
  3. a_T0 = a napi RV (órás log-hozamok négyzetösszege) H0..22 órákra eső hányadának napi átlaga;
     Binance BTCUSDT 1h, 2024-11-01..2026-11-30, érvényes nap: ≥ 22 órás gyertya.  σ_rem = σ_d·√a_T0.
  4. A modell: P_A = 2·Φ(ln(B/S)/σ_rem).
  5. B modell (elsődleges, szűrt történeti szimuláció): minden érvényes d napra σ_d^hist = HAR h=1 (origó d−1, Binance),
     S_d = a H0 óra nyitóára, m_d = min ln(low_h/S_d) a H0..22 órákon, z_d = m_d/(σ_d^hist·√a_T0);
     P_B = arány(z_d ≤ ln(B/S)/σ_rem). 95%-os intervallum: mozgóblokk-bootstrap (blokk 10 nap, 2000 ismétlés,
     seed 20261215), percentilis.
  6. Érzékenység: P_A a Binance BVOL utolsó, T0 előtt lezárt órás záróértékével (σ_napi = BVOL/100/√365).
     Opcionálisan (--dvol FÁJL) ugyanez Deribit DVOL-lal – ez CSAK a privát tárolóba kerülhet.
  Feltétel nélküli viszonyítás (értékeléshez): arány(m_d ≤ ln(B/S)).

Használat: python scripts/medusa_f004_intraday.py [--dvol <privát dvol_1h CSV>] [--out <json>]
"""
import csv, datetime as dt, hashlib, json, math, os, random, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import medusa_vol_har as m  # noqa: E402

ROOT = os.path.join(HERE, "..")
B = 40000.0
WINDOW_END = dt.datetime(2026, 12, 15, 23, 0, tzinfo=dt.timezone.utc)
SAMPLE = ("2024-11-01", "2026-11-30")
LAST_HOUR = 22
BLOCK, NBOOT, SEED = 10, 2000, 20261215
F_PARAMS = os.path.join(HERE, "medusa_d006_params.json")
F_FC = os.path.join(ROOT, "data", "d006", "forecasts.csv")
F_BIN = os.path.join(ROOT, "data", "binance", "1h", "BTCUSDT.csv")
F_K60 = os.path.join(ROOT, "data", "ohlc", "60", "XBTEUR.csv")
F_K1440 = os.path.join(ROOT, "data", "ohlc", "1440", "XBTEUR.csv")
F_BVOL = os.path.join(ROOT, "data", "binance_options", "bvol_1h", "BTCBVOLUSDT.csv")


def sha16(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]


def Phi(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def kraken(method, **q):
    url = f"https://api.kraken.com/0/public/{method}?" + "&".join(f"{k}={v}" for k, v in q.items())
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "medusa-f004"}), timeout=20) as r:
        raw = r.read()
    j = json.loads(raw)
    if j.get("error"):
        raise RuntimeError(f"Kraken {method}: {j['error']}")
    return j["result"], hashlib.sha256(raw).hexdigest()[:16]


def load_binance(path):
    rows = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            rows.append((r["time_utc"], float(r["open"]), float(r["low"]), float(r["close"])))
    rows.sort()
    return rows


def sigma_d_kraken(params, origin):
    """D-006 HAR h=1, kraken, BTC, adott origóra: a forecasts.csv-ből, vagy helyben (a vol_forecast_daily.py eljárása)."""
    with open(F_FC, newline="") as f:
        for r in csv.DictReader(f):
            if r["source"] == "kraken" and r["asset"] == "BTC" and r["origin_day"] == origin and r["h"] == "1":
                return math.sqrt(float(r["HAR"])), "data/d006/forecasts.csv (munkafolyamat)", float(r["HAR"])
    hourly = [x for x in m.load_hourly(F_K60) if x[0][:10] <= origin]
    rv = m.valid_rv(m.daily_rv(hourly))
    closes = {d: c for d, c in m.daily_closes_from_daily(F_K1440).items() if d <= origin}
    gf = m.garch_filter(params["garch"]["BTC"], m.daily_returns_pct(closes))
    fc = m.forecasts(params, "BTC", rv, gf, origin)
    if fc is None:
        raise RuntimeError("A Kraken HAR helyben sem számolható")
    return math.sqrt(fc[1]["HAR"]), "helyben számolva (a munkafolyamat nem írta meg)", fc[1]["HAR"]


def main(argv):
    dvol_path = argv[argv.index("--dvol") + 1] if "--dvol" in argv else None
    out_path = argv[argv.index("--out") + 1] if "--out" in argv else None
    params = json.load(open(F_PARAMS))

    # 1. T0, S, tárgytalanság
    tk, tk_sha = kraken("Ticker", pair="XBTEUR")
    T0 = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    S = float(next(iter(tk.values()))["c"][0])
    H0 = T0.hour
    day0 = T0.date().isoformat()
    origin = (T0.date() - dt.timedelta(days=1)).isoformat()
    res = {"T0_utc": T0.strftime("%Y-%m-%dT%H:%M:%SZ"), "H0": H0, "S": S, "B": B, "ticker_sha16": tk_sha}
    since = int(dt.datetime.fromisoformat(day0 + "T00:00:00+00:00").timestamp()) - 60
    ohlc1, o1_sha = kraken("OHLC", pair="XBTEUR", interval=1, since=since)
    mins = [c for c in next(v for k, v in ohlc1.items() if k != "last") if int(c[0]) >= since + 60]
    min1 = min(float(c[3]) for c in mins) if mins else None
    first1 = dt.datetime.fromtimestamp(int(mins[0][0]), dt.timezone.utc).strftime("%H:%M") if mins else None
    k60 = [r for r in csv.DictReader(open(F_K60, newline="")) if r["time_utc"][:10] == day0]
    min60 = min((float(r["low"]) for r in k60), default=None)
    res.update({"min_1m_today": min1, "min_1m_first": first1, "min_1m_n": len(mins), "ohlc1_sha16": o1_sha,
                "min_60m_today": min60})
    left_h = (WINDOW_END - T0).total_seconds() / 3600
    res["window_hours"] = left_h
    if (min1 is not None and min1 <= B) or (min60 is not None and min60 <= B):
        res["status"] = "tárgytalan: a mai minimum már ≤ B"
    elif left_h < 2:
        res["status"] = "tárgytalan: az ablakból < 2 óra maradt"
    if "status" in res:
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    # 2. σ_d
    sd, sd_src, har = sigma_d_kraken(params, origin)
    res.update({"origin_day": origin, "HAR_h1": har, "sigma_d": sd, "sigma_d_source": sd_src})

    # 3. a_T0 (Binance, D-006 mintán kívüli szakasz)
    bin_rows = load_binance(F_BIN)
    hourly = [(t, c) for t, _, _, c in bin_rows]
    per_day = {}
    prev = None
    for t, c in hourly:
        d = t[:10]
        e = per_day.setdefault(d, {})
        if prev is not None and prev > 0 and c > 0:
            e[int(t[11:13])] = math.log(c / prev) ** 2
        else:
            e[int(t[11:13])] = 0.0
        prev = c
    cnt = {}
    for t, _ in hourly:
        cnt[t[:10]] = cnt.get(t[:10], 0) + 1
    days = sorted(d for d in per_day if SAMPLE[0] <= d <= SAMPLE[1] and cnt[d] >= 22 and sum(per_day[d].values()) > 0)
    shares = [sum(v for h, v in per_day[d].items() if H0 <= h <= LAST_HOUR) / sum(per_day[d].values()) for d in days]
    a = sum(shares) / len(shares)
    s_rem = sd * math.sqrt(a)
    x = math.log(B / S) / s_rem
    PA = 2 * Phi(x)
    res.update({"a_T0": a, "a_days": len(days), "sigma_rem": s_rem, "ln_B_S": math.log(B / S), "x_threshold": x, "P_A": PA})

    # 5. B modell
    rv = m.valid_rv(m.daily_rv(hourly))
    gf = m.garch_filter(params["garch"]["BTC"], m.daily_returns_pct(m.daily_closes_from_hourly(hourly)))
    byday = {}
    for t, o, lo, c in bin_rows:
        byday.setdefault(t[:10], {})[int(t[11:13])] = (o, lo)
    zs, ms = [], []
    skipped = 0
    for d in days:
        fc = m.forecasts(params, "BTC", rv, gf, m.shift(d, -1))
        hrs = byday.get(d, {})
        if fc is None or H0 not in hrs:
            skipped += 1
            continue
        Sd = hrs[H0][0]
        md = min(math.log(hrs[h][1] / Sd) for h in range(H0, LAST_HOUR + 1) if h in hrs)
        zs.append(md / (math.sqrt(fc[1]["HAR"]) * math.sqrt(a)))
        ms.append(md)
    n = len(zs)
    hit = [1 if z <= x else 0 for z in zs]
    PB = sum(hit) / n
    PU = sum(1 for v in ms if v <= math.log(B / S)) / n
    rng = random.Random(SEED)
    boots = []
    for _ in range(NBOOT):
        s = 0
        k = 0
        while k < n:
            st = rng.randrange(0, n - BLOCK + 1)
            take = min(BLOCK, n - k)
            s += sum(hit[st:st + take])
            k += take
        boots.append(s / n)
    boots.sort()
    lo, hi = boots[int(0.025 * NBOOT)], boots[int(0.975 * NBOOT) - 1]
    res.update({"P_B": PB, "P_B_ci95": [lo, hi], "B_days": n, "B_skipped": skipped, "P_uncond": PU})

    # 6. BVOL-érzékenység (utolsó, T0 előtt lezárt óra)
    bv = [r for r in csv.DictReader(open(F_BVOL, newline=""))
          if dt.datetime.fromisoformat(r["time_utc"].replace("Z", "+00:00")) + dt.timedelta(hours=1) <= T0]
    bvl = bv[-1]
    s_bv = float(bvl["close"]) / 100 / math.sqrt(365) * math.sqrt(a)
    res.update({"BVOL_time": bvl["time_utc"], "BVOL_close": float(bvl["close"]), "sigma_rem_BVOL": s_bv,
                "P_A_BVOL": 2 * Phi(math.log(B / S) / s_bv)})

    files = {"scripts/medusa_f004_intraday.py": os.path.abspath(__file__), "scripts/medusa_vol_har.py": os.path.join(HERE, "medusa_vol_har.py"),
             "scripts/medusa_d006_params.json": F_PARAMS, "data/d006/forecasts.csv": F_FC, "data/binance/1h/BTCUSDT.csv": F_BIN,
             "data/ohlc/60/XBTEUR.csv": F_K60, "data/ohlc/1440/XBTEUR.csv": F_K1440,
             "data/binance_options/bvol_1h/BTCBVOLUSDT.csv": F_BVOL}
    res["sha16"] = {k: sha16(v) for k, v in files.items()}

    pub = json.dumps(res, indent=2, ensure_ascii=False)
    print(pub)
    if out_path:
        open(out_path, "w").write(pub)

    # DVOL (privát) – csak külön kimenetre, a nyilvános eredménybe nem kerül
    if dvol_path:
        rows = [r for r in csv.DictReader(open(dvol_path, newline=""))]
        tcol = "time_utc" if "time_utc" in rows[0] else next(c for c in rows[0] if "time" in c)
        ok = [r for r in rows if dt.datetime.fromisoformat(r[tcol].replace("Z", "+00:00")) + dt.timedelta(hours=1) <= T0]
        r = ok[-1]
        s_dv = float(r["close"]) / 100 / math.sqrt(365) * math.sqrt(a)
        priv = {"DVOL_time": r[tcol], "DVOL_close": float(r["close"]), "sigma_rem_DVOL": s_dv,
                "P_A_DVOL": 2 * Phi(math.log(B / S) / s_dv), "dvol_sha16": sha16(dvol_path)}
        print("PRIVÁT (DVOL):", json.dumps(priv, ensure_ascii=False), file=sys.stderr)
        if out_path:
            open(out_path + ".private", "w").write(json.dumps(priv, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
