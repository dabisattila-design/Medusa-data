#!/usr/bin/env python3
"""Medusa D-014 – pozicionálási blokk (nyitott pozíció, funding, prémium, long/short arányok, taker-arány), 1–2. szakasz.

Hiteles leírás: a D-014 (jóváhagyva 2027-01-01, a Code-prompt A feladata). Egyszeri futás; ez a szkript a futás előtt
commitolva, az eredmény megtekintése előtt. Egyik jellemző sem vételi vagy eladási jel.

Kérdések
  V: javítja-e a P1…P6 blokk a HAR 1 és 7 napos realizált volatilitás-előrejelzését (M0′ vs. MP)?
  T: javítja-e a „7 napon belül legalább 10%-os esés a mai záróhoz képest” esemény előrejelzését (B0 vs. BP)?
  R (másodlagos): javítja-e az 1 és 7 napos hozam előrejelzését, díj után is (R0 vs. RP)?

Jellemzők (t = origónap; a jellemző napja d = t − 1, mert a Binance Vision napi fájljai másnap délelőtt jelennek meg)
  P1 = ln(sum_open_interest a d. nap 23:00 UTC-s sorában / ugyanez a d − 1. nap 23:00 UTC-s sorában)
  P2 = a d. napon elszámolt last_funding_rate értékek átlaga
  P3 = a d. nap órás prémium-close értékeinek átlaga
  P4 = a d. nap órás ln(sum_toptrader_long_short_ratio) átlaga
  P5 = a d. nap órás ln(count_long_short_ratio) átlaga
  P6 = a d. nap órás ln(sum_taker_long_short_vol_ratio) átlaga
  L1 = ln(1 + a t. napi Kraken Futures liquidation-volume) (privát; a saját jellemzőnapja d = t)
  Napi átlag (P3–P6) csak legalább 20 meglévő órából. Standardizálás: (x_d − átlag) / szórás, a d − 90 … d − 1 napok
  érvényes értékeiből, legalább 60 érvényes nappal.

Célok és modellek
  V: log RV, h = 1 és 7, a scripts/medusa_vol_har.py load_hourly, daily_rv, valid_rv, har_inputs, target függvényeivel.
     M0′: konstans + log RV1 + log RV7 + log RV30 (OLS); MP: M0′ + P1…P6 (OLS).
     Visszaalakítás exp(illesztett + s²/2), s² = RSS/(n − paraméterszám). Veszteség: QLIKE (elsődleges), MSE.
  T: I[min(napi záró t+1…t+7) ≤ 0,90 · napi záró t]. B0: logit(konstans + log RV7 + A + B); BP: B0 + P1…P6. Brier.
     A = I(28 napos hozam > 0), B = I(napi záró > 20 napos egyszerű mozgóátlag).
  R: y = ln(C[t+h]/C[t]), h = 1 és 7. R0: a becslési minta átlaga; RP: OLS, konstans + P1…P6 + A + B.

Szakaszok
  1. Tanulóminta: BTC t ≥ 2020-12-01, ETH t ≥ 2022-03-01 (illetve az első érvényes naptól), cél vége ≤ 2024-10-31.
  2. Mintán kívül: célnapok 2024-11-01 – 2026-12-31, walk-forward, havi újrabecslés, bővülő ablak.

Tesztek: egyoldali Diebold–Mariano (medusa_vol_har.dm_test), d = L(viszonyítási) − L(vizsgált); Newey–West: V h − 1, T 6.
  Elsődleges család (Holm, m = 4): V h = 7 BTC, ETH (QLIKE); T BTC, ETH (Brier).
  Továbblépés: kisebb átlagos veszteség ÉS Holm-p < 0,05.
  Másodlagos család (Holm, nem döntő): V h = 1 BTC, ETH; R h = 1 és 7 BTC, ETH (négyzetes hiba).
  Likvidációs család (feltáró, külön Holm): MP+L1 vs. MP (V h = 1, 7), BP+L1 vs. BP (T); BTC, ETH; t ≥ 2022-04-01.
  Leíró: P1…P6 egyenkénti kihagyása (csak veszteségátlag).

Megvalósítási pontosítások (a futás előtt, az eredmény ismerete nélkül rögzítve): lásd PRECISIONS, a nyilvános
jelentésbe is szó szerint bekerülnek.

Kimenetek
  - privát (--private-out, Medusa-data-private/d014): params_monthly.json, stage2_daily_{V,T,R}.csv, stage2_results.json,
    sources.json; a likvidációs család napi sorai: stage2_daily_{V,T}_L1.csv.
  - nyilvános (--public-out, reference/d014-2-szakasz.md): csak összesített statisztika és ujjlenyomatok.

Használat (numpy kell):
  python scripts/medusa_d014_positioning.py --private-root <Medusa-data-private checkout> \
      --private-out <...>/d014 --public-out reference/d014-2-szakasz.md [--public-root .]
"""
import argparse, csv, datetime as dt, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from medusa_vol_har import load_hourly, daily_rv, valid_rv, har_inputs, target, qlike, dm_test, shift  # noqa: E402
from medusa_d012_iv import sha256, git_head, ols, lin_forecast, holm, fmt  # noqa: E402

VERSION = "D-014 v1.0 (2027-01-01)"
ASSETS = ("BTC", "ETH")
START = {"BTC": "2020-12-01", "ETH": "2022-03-01"}
L_START = "2022-04-01"
E_FIRST, E_LAST = "2024-11-01", "2026-12-31"
H = (1, 7)
T_H, T_DROP, T_LAG = 7, 0.90, 6
P = ("P1", "P2", "P3", "P4", "P5", "P6")
STD_WIN, STD_MIN, HOURS_MIN, DAY_MIN = 90, 60, 20, 22
MOM, SMA = 28, 20
FEE = 0.008
KRAKEN = {"BTC": "PF_XBTUSD", "ETH": "PF_ETHUSD"}

PRECISIONS = [
    "A walk-forward „hónapja” az előrejelzés készítésének napja, azaz t + 1 (a t. nap zárása utáni nap, egyben az első "
    "célnap) szerinti naptári hónap. Becslés: minden t′ ≥ kezdőnap megfigyelés, amelyre t′ + h a hónap első napja előtt van.",
    "Minden összevetésben (eszköz, feladat, h) a két modell azonos mintán becsült és azonos origónapokon értékelt: csak az "
    "a nap számít, ahol mindkét modell összes bemenete és a cél is érvényes. Az egyenkénti kihagyás ugyanezen a mintán fut.",
    "A standardizálás szórása n − 1 nevezőjű (mintaszórás). Nulla vagy üres arány hiányzó órának számít.",
    "Napi záró csak érvényes napra (≥ 22 órás gyertya) létezik; A-hoz a t. és a t − 28. nap, B-hez a t − 19 … t napok "
    "mindegyike, T-hez a t … t + 7 napok mindegyike, R-hez a t. és a t + h. nap legyen érvényes.",
    "Logit: maximum likelihood (Newton–Raphson), büntetőtag nélkül; ha nem konvergál, a futás hibával megáll.",
    "R: Newey–West-késleltetés h − 1. Találati arány: az előrejelzett és a tényleges hozam előjele (> 0) megegyezik.",
    "R, gazdasági mérőszám: lépések t = 2024-10-31-től h naponként; díj (0,80%) csak pozícióváltáskor, a végén nyitott "
    "pozíció zárása is díjköteles; érvénytelen előrejelzésű napon a pozíció nem változik. „A és B”: long, ha A = 1 és "
    "B = 1, különben készpénz. Buy-and-hold: egy belépés, egy kilépés.",
    "A másodlagos család egyetlen, hattagú Holm-család (V h = 1: 2, R: 4 teszt); a likvidációs család szintén hattagú.",
    "A likvidációs családban MP és BP is a t ≥ 2022-04-01, L1-gyel is érvényes közös mintán újrabecsült.",
]


# ---------- adat ----------
def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def mean(v):
    return sum(v) / len(v)


def read_rows(path):
    with open(path, newline="") as f:
        yield from csv.DictReader(f)


def raw_features(metrics_p, funding_p, premium_p):
    """{jellemző: {nap d: nyers érték}} – a d. nap adatából (a késleltetés a mintaépítésben: d = t − 1)."""
    oi23, hr = {}, {"P4": {}, "P5": {}, "P6": {}}
    col = {"P4": "sum_toptrader_long_short_ratio", "P5": "count_long_short_ratio", "P6": "sum_taker_long_short_vol_ratio"}
    for r in read_rows(metrics_p):
        d, hh = r["time_utc"][:10], r["time_utc"][11:13]
        oi = fnum(r["sum_open_interest"])
        if hh == "23" and oi is not None and oi > 0:
            oi23[d] = oi
        for k, c in col.items():
            v = fnum(r[c])
            if v is not None and v > 0:
                hr[k].setdefault(d, []).append(math.log(v))
    out = {"P1": {d: math.log(v / oi23[shift(d, -1)]) for d, v in oi23.items() if shift(d, -1) in oi23}}
    fund = {}
    for r in read_rows(funding_p):
        v = fnum(r["last_funding_rate"])
        if v is not None:
            fund.setdefault(r["time_utc"][:10], []).append(v)
    out["P2"] = {d: mean(v) for d, v in fund.items()}
    prem = {}
    for r in read_rows(premium_p):
        v = fnum(r["close"])
        if v is not None:
            prem.setdefault(r["time_utc"][:10], []).append(v)
    out["P3"] = {d: mean(v) for d, v in prem.items() if len(v) >= HOURS_MIN}
    for k in col:
        out[k] = {d: mean(v) for d, v in hr[k].items() if len(v) >= HOURS_MIN}
    return out


def raw_liquidation(path):
    out = {}
    for r in read_rows(path):
        v = fnum(r["value"])
        if v is not None and v >= 0:
            out[r["time_utc"][:10]] = math.log(1 + v)
    return out


def standardize(x):
    """{nap d: z} – átlag és szórás a d − 90 … d − 1 napok érvényes értékeiből (legalább 60)."""
    out = {}
    for d, v in x.items():
        w = [x[k] for k in (shift(d, -i) for i in range(1, STD_WIN + 1)) if k in x]
        if len(w) < STD_MIN:
            continue
        m = mean(w)
        sd = math.sqrt(sum((a - m) ** 2 for a in w) / (len(w) - 1))
        if sd > 0:
            out[d] = (v - m) / sd
    return out


def valid_closes(hourly, rvd):
    c = {}
    for t, x in hourly:
        c[t[:10]] = x  # rendezett: a nap utolsó órás gyertyájának záróára
    return {d: x for d, x in c.items() if rvd[d][1] >= DAY_MIN and x > 0}


def ab_signals(close, t):
    """(A, B) 0/1-ként, vagy None."""
    if t not in close or shift(t, -MOM) not in close:
        return None
    w = [close.get(shift(t, -k)) for k in range(SMA)]
    if any(x is None for x in w):
        return None
    return (1.0 if close[t] / close[shift(t, -MOM)] - 1 > 0 else 0.0, 1.0 if close[t] > mean(w) else 0.0)


def drop_event(close, t):
    w = [close.get(shift(t, k)) for k in range(0, T_H + 1)]
    if any(x is None for x in w):
        return None
    return 1.0 if min(w[1:]) <= T_DROP * w[0] else 0.0


def log_return(close, t, h):
    a, b = close.get(t), close.get(shift(t, h))
    return math.log(b / a) if a is not None and b is not None else None


def load_asset(pub, prv, asset):
    sym = f"{asset}USDT"
    f = {"spot": os.path.join(pub, f"data/binance/1h/{sym}.csv"),
         "metrics": os.path.join(pub, f"data/binance_futures/metrics_1h/{sym}.csv"),
         "funding": os.path.join(pub, f"data/binance_futures/funding/{sym}.csv"),
         "premium": os.path.join(pub, f"data/binance_futures/premium_1h/{sym}.csv"),
         "liq": os.path.join(prv, f"data/kraken_futures/liquidation-volume/{KRAKEN[asset]}_1d.csv")}
    hourly = load_hourly(f["spot"])
    rvd = daily_rv(hourly)
    z = {k: standardize(v) for k, v in raw_features(f["metrics"], f["funding"], f["premium"]).items()}
    return {"files": f, "rv": valid_rv(rvd), "close": valid_closes(hourly, rvd), "z": z,
            "zl": standardize(raw_liquidation(f["liq"]))}


# ---------- minta ----------
def features_at(D, t, with_l=False):
    """P1…P6 (és L1) a t. origónapon: P a t − 1., L1 a t. napról; None, ha bármelyik hiányzik."""
    d = shift(t, -1)
    x = {k: D["z"][k].get(d) for k in P}
    if with_l:
        x["L1"] = D["zl"].get(t)
    return None if any(v is None for v in x.values()) else x


def days(a, b):
    while a <= b:
        yield a
        a = shift(a, 1)


def sample(D, task, h, start, with_l=False):
    """Érvényes megfigyelések: [(t, alap-regresszorok, {P…}, y)], t + h <= E_LAST."""
    out = []
    for t in days(start, shift(E_LAST, -h)):
        x = features_at(D, t, with_l)
        if x is None:
            continue
        if task == "V":
            b, y = har_inputs(D["rv"], t), target(D["rv"], t, h)
            if b is None or y is None:
                continue
            base = [1.0, math.log(b[0]), math.log(b[1]), math.log(b[2])]
        else:
            ab = ab_signals(D["close"], t)
            y = drop_event(D["close"], t) if task == "T" else log_return(D["close"], t, h)
            if ab is None or y is None:
                continue
            if task == "T":
                b = har_inputs(D["rv"], t)
                if b is None:
                    continue
                base = [1.0, math.log(b[1]), ab[0], ab[1]]
            else:
                base = [1.0, ab[0], ab[1]]
        out.append((t, base, x, y))
    return out


def months():
    m = dt.date.fromisoformat(E_FIRST)
    while m.isoformat() <= E_LAST:
        yield m.isoformat()
        m = (m.replace(day=28) + dt.timedelta(days=4)).replace(day=1)


# ---------- becslés ----------
def logit_fit(X, Y, np, tol=1e-10, maxit=200):
    X, Y = np.asarray(X, float), np.asarray(Y, float)

    def ll(b):
        e = X @ b
        return float(np.sum(Y * e - np.logaddexp(0, e)))

    b = np.zeros(X.shape[1])
    cur = ll(b)
    for _ in range(maxit):
        p = 1 / (1 + np.exp(-(X @ b)))
        g = X.T @ (Y - p)
        step = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), g)
        k = 1.0
        while ll(b + k * step) < cur - 1e-12 and k > 1e-8:
            k /= 2
        b = b + k * step
        new = ll(b)
        if float(np.max(np.abs(k * step))) < 1e-8 and abs(new - cur) < tol * (1 + abs(cur)):
            return [float(x) for x in b], new
        cur = new
    raise RuntimeError("a logit nem konvergált")


def logit_p(b, z):
    e = sum(c * x for c, x in zip(b, z))
    return 1 / (1 + math.exp(-e)) if e >= 0 else math.exp(e) / (1 + math.exp(e))


def design(obs, cols):
    return [b + [x[c] for c in cols] for _, b, x, _ in obs]


def walk_forward(obs, h, models, kind, np):
    """models: {név: jellemzőoszlopok tuple-je | None (R0: csak átlag)}; kind: 'V' | 'T' | 'R'.
    -> [(t, y, {név: előrejelzés})], {hónap: {n_train, modell: paraméterek}}"""
    rows, params = [], {}
    for first in months():
        train = [o for o in obs if shift(o[0], h) < first]
        test = [o for o in obs if shift(o[0], 1)[:7] == first[:7]]
        Y = [o[3] for o in train]
        fit = {"n_train": len(train), "first_origin": train[0][0], "last_origin": train[-1][0]}
        if kind == "T":
            fit["events_train"] = int(sum(Y))
        pred = {}
        for name, cols in models.items():
            if cols is None:
                fit[name] = {"mean": mean(Y)}
                pred[name] = [fit[name]["mean"]] * len(test)
                continue
            X, Z = design(train, cols), design(test, cols)
            if kind == "V":
                c, s2, _ = ols(X, [math.log(y) for y in Y], np)
                fit[name] = {"coef": c, "s2": s2}
                pred[name] = [lin_forecast(c, s2, z) for z in Z]
            elif kind == "R":
                c, s2, _ = ols(X, Y, np)
                fit[name] = {"coef": c, "s2": s2}
                pred[name] = [sum(a * b for a, b in zip(c, z)) for z in Z]
            else:
                c, llv = logit_fit(X, Y, np)
                fit[name] = {"coef": c, "loglik": llv}
                pred[name] = [logit_p(c, z) for z in Z]
        params[first[:7]] = fit
        for i, o in enumerate(test):
            rows.append((o[0], o[3], {m: pred[m][i] for m in models}))
    return rows, params


def loss(kind, y, f):
    return qlike(y, f) if kind == "V" else (y - f) ** 2


def compare(rows, kind, ref, test, lag):
    a = [loss(kind, y, f[ref]) for _, y, f in rows]
    b = [loss(kind, y, f[test]) for _, y, f in rows]
    stat, p, n = dm_test([x - z for x, z in zip(a, b)], lag)
    return {"n": n, "loss_ref": mean(a), "loss_test": mean(b), "stat": stat, "p": p}


def trade(close, signal, h):
    """Nem átfedő lépések t0 = 2024-10-31-től; signal(t) -> True/False/None (None: a pozíció nem változik)."""
    t, pos, eq, sw, n, nl = shift(E_FIRST, -1), False, 1.0, 0, 0, 0
    while shift(t, h) <= E_LAST:
        s = signal(t)
        want = pos if s is None else s
        if want != pos:
            eq *= 1 - FEE
            sw += 1
            pos = want
        if pos:
            eq *= close[shift(t, h)] / close[t]
            nl += 1
        n += 1
        t = shift(t, h)
    if pos:
        eq *= 1 - FEE
        sw += 1
    return {"net_return": eq - 1, "sides": sw, "steps": n, "long_share": nl / n, "last_day": t}


# ---------- futás ----------
def run(D, np):
    res, params, daily = {"V": {}, "T": {}, "R": {}, "L": {}}, {}, {"V": [], "T": [], "R": [], "V_L1": [], "T_L1": []}
    drop = {f"-{k}": tuple(c for c in P if c != k) for k in P}
    for a in ASSETS:
        for h in H:  # V
            key = f"{a} h={h}"
            rows, par = walk_forward(sample(D[a], "V", h, START[a]), h,
                                     {"M0p": (), "MP": P, **{f"MP{k}": c for k, c in drop.items()}}, "V", np)
            r = compare(rows, "V", "M0p", "MP", h - 1)
            r["mse"] = {m: mean([(y - f[m]) ** 2 for _, y, f in rows]) for m in ("M0p", "MP")}
            r["loo"] = {k: mean([qlike(y, f[f"MP-{k}"]) for _, y, f in rows]) for k in P}
            r["train"] = {"first": par["2024-11"]["first_origin"], "n_first": par["2024-11"]["n_train"], "n_last": par["2026-12"]["n_train"]}
            res["V"][key], params[f"V {key}"] = r, par
            daily["V"] += [[a, h, t, y, f["M0p"], f["MP"], qlike(y, f["M0p"]), qlike(y, f["MP"])] for t, y, f in rows]
        # T
        rows, par = walk_forward(sample(D[a], "T", T_H, START[a]), T_H,
                                 {"B0": (), "BP": P, **{f"BP{k}": c for k, c in drop.items()}}, "T", np)
        r = compare(rows, "T", "B0", "BP", T_LAG)
        ev = [y for _, y, _ in rows]
        r["events"] = int(sum(ev))
        r["episodes"] = sum(1 for i, y in enumerate(ev) if y and (i == 0 or not ev[i - 1] or shift(rows[i - 1][0], 1) != rows[i][0]))
        r["mean_p"] = {m: mean([f[m] for _, _, f in rows]) for m in ("B0", "BP")}
        r["loo"] = {k: mean([(y - f[f"BP-{k}"]) ** 2 for _, y, f in rows]) for k in P}
        r["train"] = {"first": par["2024-11"]["first_origin"], "n_first": par["2024-11"]["n_train"], "n_last": par["2026-12"]["n_train"],
                      "events_first": par["2024-11"]["events_train"]}
        res["T"][a], params[f"T {a}"] = r, par
        daily["T"] += [[a, T_H, t, int(y), f["B0"], f["BP"], (y - f["B0"]) ** 2, (y - f["BP"]) ** 2] for t, y, f in rows]
        # R
        for h in H:
            key = f"{a} h={h}"
            rows, par = walk_forward(sample(D[a], "R", h, START[a]), h, {"R0": None, "RP": P}, "R", np)
            r = compare(rows, "R", "R0", "RP", h - 1)
            r["r2_oos"] = 1 - r["loss_test"] / r["loss_ref"]
            r["hit"] = mean([1.0 if (f["RP"] > 0) == (y > 0) else 0.0 for _, y, f in rows])
            r["up_share"] = mean([1.0 if y > 0 else 0.0 for _, y, _ in rows])
            fc = {t: f["RP"] for t, _, f in rows}
            C = D[a]["close"]

            def ab(t, C=C):
                s = ab_signals(C, t)
                return None if s is None else bool(s[0] and s[1])

            r["econ"] = {"RP": trade(C, lambda t, fc=fc: (fc[t] > 0) if t in fc else None, h),
                         "AB": trade(C, ab, h), "BH": trade(C, lambda t: True, h)}
            res["R"][key], params[f"R {key}"] = r, par
            daily["R"] += [[a, h, t, y, f["R0"], f["RP"], (y - f["R0"]) ** 2, (y - f["RP"]) ** 2] for t, y, f in rows]
        # likvidációs család
        PL = P + ("L1",)
        for h in H:
            rows, par = walk_forward(sample(D[a], "V", h, L_START, True), h, {"MP": P, "MPL": PL}, "V", np)
            res["L"][f"V {a} h={h}"], params[f"L V {a} h={h}"] = compare(rows, "V", "MP", "MPL", h - 1), par
            daily["V_L1"] += [[a, h, t, y, f["MP"], f["MPL"], qlike(y, f["MP"]), qlike(y, f["MPL"])] for t, y, f in rows]
        rows, par = walk_forward(sample(D[a], "T", T_H, L_START, True), T_H, {"BP": P, "BPL": PL}, "T", np)
        res["L"][f"T {a}"], params[f"L T {a}"] = compare(rows, "T", "BP", "BPL", T_LAG), par
        daily["T_L1"] += [[a, T_H, t, int(y), f["BP"], f["BPL"], (y - f["BP"]) ** 2, (y - f["BPL"]) ** 2] for t, y, f in rows]
    # Holm
    prim = [res["V"]["BTC h=7"], res["V"]["ETH h=7"], res["T"]["BTC"], res["T"]["ETH"]]
    sec = [res["V"]["BTC h=1"], res["V"]["ETH h=1"]] + [res["R"][f"{a} h={h}"] for h in H for a in ASSETS]
    liq = [res["L"][k] for k in res["L"]]
    for fam in (prim, sec, liq):
        for r, hp in zip(fam, holm([r["p"] for r in fam])):
            r["holm_p"] = hp
    for r in prim:
        r["proceed"] = bool(r["loss_test"] < r["loss_ref"] and r["holm_p"] < 0.05)
    return res, params, daily


# ---------- jelentés ----------
def report(path, res, prov):
    yn = lambda b: "igen" if b else "nem"  # noqa: E731
    pc = lambda x: f"{100 * x:.1f}%".replace(".", ",")  # noqa: E731
    L = ["# D-014 – pozicionálási blokk, 2. szakasz (történeti, mintán kívüli) eredménye", "",
         f"Futtatva: {prov['run_utc']} · szkript: `scripts/medusa_d014_positioning.py` (`{prov['script_sha']}`) · {VERSION}", "",
         "Csak összesített statisztika; a napi előrejelzések, veszteségek és a havonta becsült paraméterek a privát tárolóban "
         "vannak (`Medusa-data-private/d014/`). Egyik jellemző sem vételi vagy eladási jel.", "",
         f"Mintán kívüli célnapok: {E_FIRST} – {E_LAST}; walk-forward, havi újrabecslés, bővülő ablak; a P1…P6 jellemzők egy nap "
         "késleltetéssel (t − 1. nap). DM: egyoldali Diebold–Mariano, d = L(viszonyítási) − L(vizsgált); pozitív érték a vizsgált "
         "modellnek kedvez.", "",
         "## Elsődleges család (Holm, m = 4) – döntő", "",
         "| Feladat | Eszköz | n | Események (T) | Veszteség, viszonyítási | Veszteség, vizsgált | DM-stat | p | Holm-p | Továbblépés |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for a in ASSETS:
        r = res["V"][f"{a} h=7"]
        L.append(f"| V, h = 7 (QLIKE, M0′ → MP) | {a} | {r['n']} | – | {fmt(r['loss_ref'])} | {fmt(r['loss_test'])} | {r['stat']:.3f} | "
                 f"{r['p']:.4f} | {r['holm_p']:.4f} | **{yn(r['proceed'])}** |")
    for a in ASSETS:
        r = res["T"][a]
        L.append(f"| T (Brier, B0 → BP) | {a} | {r['n']} | {r['events']} ({r['episodes']} epizód) | {fmt(r['loss_ref'])} | {fmt(r['loss_test'])} | "
                 f"{r['stat']:.3f} | {r['p']:.4f} | {r['holm_p']:.4f} | **{yn(r['proceed'])}** |")
    v = [a for a in ASSETS if res["V"][f"{a} h=7"]["proceed"]]
    t = [a for a in ASSETS if res["T"][a]["proceed"]]
    L += ["", "Döntési szabály (feladat–eszköz páronként): a vizsgált modell átlagos vesztesége kisebb ÉS Holm-p < 0,05. "
          f"**V: {', '.join(v) if v else 'egyik eszközön sem teljesül'}. T: {', '.join(t) if t else 'egyik eszközön sem teljesül'}.** "
          "Az „epizód” az egymást követő eseménynapok összefüggő sorozata (átfedő 7 napos ablakok).", "",
          "## Másodlagos család (Holm, m = 6) – nem döntő", "",
          "| Feladat | Eszköz | n | Veszteség, viszonyítási | Veszteség, vizsgált | DM-stat | p | Holm-p |", "|---|---|---|---|---|---|---|---|"]
    for a in ASSETS:
        r = res["V"][f"{a} h=1"]
        L.append(f"| V, h = 1 (QLIKE, M0′ → MP) | {a} | {r['n']} | {fmt(r['loss_ref'])} | {fmt(r['loss_test'])} | {r['stat']:.3f} | {r['p']:.4f} | {r['holm_p']:.4f} |")
    for h in H:
        for a in ASSETS:
            r = res["R"][f"{a} h={h}"]
            L.append(f"| R, h = {h} (négyzetes hiba, R0 → RP) | {a} | {r['n']} | {fmt(r['loss_ref'])} | {fmt(r['loss_test'])} | {r['stat']:.3f} | {r['p']:.4f} | {r['holm_p']:.4f} |")
    L += ["", "### R – mintán kívüli R², találati arány, nettó hozam", "",
          "| Eszköz, h | n | Mintán kívüli R² | Találati arány (RP) | Emelkedő célok aránya | Nettó hozam: RP > 0 | Nettó hozam: A és B | Nettó hozam: buy-and-hold | Díjas oldalak (RP / A és B) | Long lépések aránya (RP / A és B) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for a in ASSETS:
        for h in H:
            r = res["R"][f"{a} h={h}"]
            e = r["econ"]
            L.append(f"| {a}, h = {h} | {r['n']} | {r['r2_oos']:.4f} | {pc(r['hit'])} | {pc(r['up_share'])} | {pc(e['RP']['net_return'])} | "
                     f"{pc(e['AB']['net_return'])} | {pc(e['BH']['net_return'])} | {e['RP']['sides']} / {e['AB']['sides']} | "
                     f"{pc(e['RP']['long_share'])} / {pc(e['AB']['long_share'])} |")
    e0 = res["R"]["BTC h=1"]["econ"]["BH"]
    L += ["", f"A nettó hozam a teljes időszakra szól (2024-10-31 – {e0['last_day']}), 0,80% díj oldalanként.", "",
          "### V – MSE (leíró)", "", "| Eszköz, h | MSE M0′ | MSE MP |", "|---|---|---|"]
    for a in ASSETS:
        for h in H:
            m = res["V"][f"{a} h={h}"]["mse"]
            L.append(f"| {a}, h = {h} | {fmt(m['M0p'])} | {fmt(m['MP'])} |")
    L += ["", "## Egyenkénti kihagyás (leíró, csak veszteségátlag)", "",
          "| Feladat, eszköz | Teljes blokk | " + " | ".join(f"{k} nélkül" for k in P) + " | Viszonyítási |", "|---" * (len(P) + 3) + "|"]
    for lab, r in [(f"V h = {h}, {a} (QLIKE)", res["V"][f"{a} h={h}"]) for h in H for a in ASSETS] + [(f"T, {a} (Brier)", res["T"][a]) for a in ASSETS]:
        L.append(f"| {lab} | {fmt(r['loss_test'])} | " + " | ".join(fmt(r["loo"][k]) for k in P) + f" | {fmt(r['loss_ref'])} |")
    L += ["", "## Likvidációs család (feltáró, külön Holm, m = 6) – nem döntő", "",
          "L1 = ln(1 + napi Kraken Futures `liquidation-volume`), privát forrás; itt csak összesített statisztika.", "",
          "| Feladat | n | Veszteség L1 nélkül | Veszteség L1-gyel | DM-stat | p | Holm-p |", "|---|---|---|---|---|---|---|"]
    for k, r in res["L"].items():
        L.append(f"| {k} | {r['n']} | {fmt(r['loss_ref'])} | {fmt(r['loss_test'])} | {r['stat']:.3f} | {r['p']:.4f} | {r['holm_p']:.4f} |")
    L += ["", "## Becslési minták", "",
          "| Feladat, eszköz | Első érvényes origónap | n az első becslésnél (2024-11) | n az utolsó becslésnél (2026-12) | Események az első becslési mintában |", "|---|---|---|---|---|"]
    for lab, r in [(f"V h = {h}, {a}", res["V"][f"{a} h={h}"]) for h in H for a in ASSETS] + [(f"T, {a}", res["T"][a]) for a in ASSETS]:
        q = r["train"]
        L.append(f"| {lab} | {q['first']} | {q['n_first']} | {q['n_last']} | {q.get('events_first', '–')} |")
    L += ["", "## Megvalósítási pontosítások (a futás előtt rögzítve)", ""] + [f"{i}. {x}" for i, x in enumerate(PRECISIONS, 1)]
    L += ["", "## Ujjlenyomatok és adatforrás", ""]
    L += [f"- `{k}`: sha256[:16] `{v[:16]}`" for k, v in prov["sources"].items()]
    L += [f"- {k}: `{v}`" for k, v in prov["commits"].items()]
    L.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description="D-014 1–2. szakasz (egyszeri futás)")
    ap.add_argument("--public-root", default=os.path.dirname(HERE))
    ap.add_argument("--private-root", required=True)
    ap.add_argument("--private-out", required=True)
    ap.add_argument("--public-out", required=True)
    a = ap.parse_args()
    import numpy as np

    pub, prv = a.public_root, a.private_root
    D = {x: load_asset(pub, prv, x) for x in ASSETS}
    res, params, daily = run(D, np)

    prov = {"run_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "numpy": np.__version__,
            "script_sha": sha256(os.path.abspath(__file__))[:16], "sources": {}, "commits": {
                "nyilvános tároló HEAD": git_head(pub), "data/binance/1h utolsó commit": git_head(pub, "data/binance/1h"),
                "data/binance_futures utolsó commit": git_head(pub, "data/binance_futures"),
                "privát tároló HEAD": git_head(prv),
                "privát data/kraken_futures utolsó commit": git_head(prv, "data/kraken_futures")}}
    for x in ASSETS:
        for k, p in D[x]["files"].items():
            prov["sources"][("privát: " if k == "liq" else "") + os.path.relpath(p, prv if k == "liq" else pub)] = sha256(p)
    for s in ("medusa_vol_har.py", "medusa_d012_iv.py"):
        prov["sources"][f"scripts/{s}"] = sha256(os.path.join(HERE, s))

    os.makedirs(a.private_out, exist_ok=True)
    out = lambda n: os.path.join(a.private_out, n)  # noqa: E731
    for name, obj in (("params_monthly.json", {"version": VERSION, "columns": {
            "V": ["const", "logRV1", "logRV7", "logRV30", *P, "L1"], "T": ["const", "logRV7", "A", "B", *P, "L1"],
            "R": ["const", "A", "B", *P]}, "params": params}), ("stage2_results.json", res), ("sources.json", prov)):
        with open(out(name), "w", encoding="utf-8") as f:
            json.dump(obj, f, indent=1, ensure_ascii=False)
    head = {"V": ["rv_target", "f_M0p", "f_MP", "qlike_M0p", "qlike_MP"], "T": ["event", "p_B0", "p_BP", "brier_B0", "brier_BP"],
            "R": ["logret", "f_R0", "f_RP", "se_R0", "se_RP"], "V_L1": ["rv_target", "f_MP", "f_MPL", "qlike_MP", "qlike_MPL"],
            "T_L1": ["event", "p_BP", "p_BPL", "brier_BP", "brier_BPL"]}
    for k, rows in daily.items():
        with open(out(f"stage2_daily_{k}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["asset", "h", "origin_day"] + head[k])
            w.writerows([r[:3] + [x if isinstance(x, int) else f"{x:.6e}" for x in r[3:]] for r in rows])
    report(a.public_out, res, prov)
    print("Kész.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
