#!/usr/bin/env python3
"""Medusa D-012 – javítja-e az implikált volatilitás (Deribit DVOL) a HAR-előrejelzést? 1–2. szakasz (egyszeri futás).

Hiteles leírás: a D-012 (jóváhagyva 2026-12-05, napló: E-029). Ez a szkript a definíciókat változtatás nélkül valósítja meg;
a futás előtt rögzítve (a commit ideje a PR-ban látszik), az eredmény megtekintése előtt.

Definíciók
  - RV, érvényes nap (>= 22 órás gyertya), HAR-bemenetek (RV1, RV7, RV30), cél (h = 1: RV(t+1); h = 7: t+1..t+7 átlaga,
    >= 5 érvényes nap): a scripts/medusa_vol_har.py load_hourly, daily_rv, valid_rv, har_inputs, target függvényei.
  - IV a t. napon: a t. UTC-nap 23:00-kor kezdődő órás gyertyájának záróértéke (DVOL: Deribit, BVOL: Binance Vision
    órás összesítés 'close'); hiányzó gyertya -> a nap érvénytelen. IV_t = (index / 100)² / 365.
  - M0 : D-006 befagyasztott HAR (scripts/medusa_d006_params.json, har_forecast), változatlanul.
  - M0': log RV_cél = c0 + c1 log RV1 + c2 log RV7 + c3 log RV30, OLS a tanulómintán.
  - M1 : M0' + c4 log IV_t, OLS a tanulómintán.
  - M2 : (M0' előrejelzés + IV_t) / 2.
  - Visszaalakítás: exp(illesztett + s²/2), s² = RSS / (n − paraméterszám).
  - h = 1 és h = 7 külön becslés; egyszeri becslés, utána rögzített paraméterek.
  - Veszteség: QLIKE (elsődleges) és MSE a varianciára; DM: d = L(viszonyítási) − L(vizsgált), egyoldali,
    Newey–West-késleltetés h − 1 (medusa_vol_har.dm_test).

Szakaszok
  1. Tanulóminta: a D-006 'fit'-jéhez hasonlóan az órás adat 2018-01-01..2024-10-31 közé szűrve; origónap t az első
     érvényes IV-naptól (DVOL: 2021-03-24, BVOL: 2023-06-20), amíg t + h <= 2024-10-31.
  2. Mintán kívül: a D-006 'evaluate'-jéhez hasonlóan a teljes órás adatból; t = 2024-10-31-től, amíg t + h <= 2026-11-30.

Megvalósítási pontosítások (az eredmény megtekintése előtt rögzítve):
  - Egy (eszköz, h) páron belül minden modell ugyanazon a mintán értékelődik: azok az origónapok, ahol a HAR-bemenet,
    a cél és az IV_t is érvényes (így a DM-párok azonosak). A tanulómintán M0' és M1 ugyanazon a mintán becsülődik
    (ahol IV_t is érvényes).
  - Holm-korrekció a két elsődleges (BTC h = 7, ETH h = 7; M1 vs. M0'; QLIKE) egyoldali p-re:
    p(1)·2, max(p(1)·2, p(2)), 1-gyel felülről korlátozva.
  - Döntés (továbblépés a 3. szakaszra): (a) mindkét elsődlegesnél kisebb az M1 QLIKE-átlaga, mint az M0'-é, és
    (b) legalább az egyik Holm-p < 0,05 (a másik azonos irányát az (a) biztosítja).
  - A BVOL-futás feltáró, nem döntő; ugyanez a kód, BVOL-lal.

Kimenetek
  - privát (--private-out, pl. Medusa-data-private/d012): params.json (M0', M1 [BVOL: M0'_bvol, M1_bvol]),
    stage2_daily.csv (napi előrejelzések és veszteségek), sources.json (DVOL/BVOL-fájlok SHA-256-ja, lekérési idő).
  - nyilvános (--public-out, reference/d012-2-szakasz.md): csak összesített statisztika (n, átlagos QLIKE/MSE, DM, p,
    Holm-p, döntés), ujjlenyomatok. Idősort, napi értéket, paramétert nem.

Használat (numpy kell):
  python scripts/medusa_d012_iv.py --private-root <Medusa-data-private checkout> --private-out <...>/d012 \
      --public-out reference/d012-2-szakasz.md [--public-root .]
"""
import argparse, csv, datetime as dt, hashlib, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from medusa_vol_har import load_hourly, daily_rv, valid_rv, har_inputs, target, har_forecast, qlike, dm_test, shift  # noqa: E402

VERSION = "D-012 v1.0 (2026-12-05)"
T0, T1 = "2018-01-01", "2024-10-31"
E_FIRST, E_LAST = "2024-11-01", "2026-11-30"
H = (1, 7)
ASSETS = ("BTC", "ETH")
MODELS = ("M0", "M0p", "M1", "M2")
MODEL_LABEL = {"M0": "M0 (D-006)", "M0p": "M0′", "M1": "M1 (+IV)", "M2": "M2 ((M0′+IV)/2)"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git_head(root, rel=None):
    cmd = ["git", "-C", root, "log", "-1", "--format=%H %cI"] + (["--", rel] if rel else [])
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return None


def load_iv(path):
    """{nap: IV_t}: a nap 23:00-kor kezdődő órás gyertyájának záróértéke -> (x/100)²/365."""
    out = {}
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            t = r["time_utc"]
            if t[11:19] == "23:00:00" and r.get("close") not in (None, ""):
                x = float(r["close"])
                if x > 0:
                    out[t[:10]] = (x / 100.0) ** 2 / 365.0
    return out


def ols(X, Y, np):
    X, Y = np.array(X), np.array(Y)
    coef, *_ = np.linalg.lstsq(X, Y, rcond=None)
    resid = Y - X @ coef
    s2 = float(resid @ resid / (len(Y) - X.shape[1]))
    return [float(c) for c in coef], s2, int(len(Y))


def lin_forecast(coef, s2, z):
    return math.exp(sum(c * x for c, x in zip(coef, z)) + 0.5 * s2)


def regressors(x, iv=None):
    z = [1.0, math.log(x[0]), math.log(x[1]), math.log(x[2])]
    return z + [math.log(iv)] if iv is not None else z


def fit_stage1(rv_train, iv, first_iv_day, np):
    out = {}
    for h in H:
        Z0, Z1, Y, keys = [], [], [], []
        for t in sorted(rv_train):
            if t < first_iv_day or shift(t, h) > T1 or t not in iv:
                continue
            x = har_inputs(rv_train, t)
            y = target(rv_train, t, h)
            if x is None or y is None:
                continue
            Z0.append(regressors(x))
            Z1.append(regressors(x, iv[t]))
            Y.append(math.log(y))
            keys.append(t)
        c0, s0, n0 = ols(Z0, Y, np)
        c1, s1, n1 = ols(Z1, Y, np)
        out[str(h)] = {"M0p": {"coef": c0, "s2": s0, "n": n0}, "M1": {"coef": c1, "s2": s1, "n": n1},
                       "first_origin": keys[0], "last_origin": keys[-1]}
    return out


def stage2(rv, iv, p_d006, p_new, asset):
    """{h: [(t, y, {modell: előrejelzés})]}"""
    out = {}
    for h in H:
        rows = []
        t = shift(E_FIRST, -1)
        m0 = p_d006["har"][asset][str(h)]
        m0p, m1 = p_new[str(h)]["M0p"], p_new[str(h)]["M1"]
        while shift(t, h) <= E_LAST:
            x = har_inputs(rv, t)
            y = target(rv, t, h)
            if x is not None and y is not None and t in iv:
                f0p = lin_forecast(m0p["coef"], m0p["s2"], regressors(x))
                fc = {"M0": har_forecast(m0["coef"], m0["s2"], x), "M0p": f0p,
                      "M1": lin_forecast(m1["coef"], m1["s2"], regressors(x, iv[t])), "M2": (f0p + iv[t]) / 2.0}
                rows.append((t, y, fc))
            t = shift(t, 1)
        out[h] = rows
    return out


def summarize(rows, h):
    L = {m: [qlike(y, fc[m]) for _, y, fc in rows] for m in MODELS}
    M = {m: [(y - fc[m]) ** 2 for _, y, fc in rows] for m in MODELS}
    res = {"n": len(rows), "qlike": {m: sum(v) / len(v) for m, v in L.items()},
           "mse": {m: sum(v) / len(v) for m, v in M.items()}, "dm": {}}
    for test, ref in (("M1", "M0p"), ("M1", "M0"), ("M2", "M0p")):
        for lname, LL in (("qlike", L), ("mse", M)):
            d = [a - b for a, b in zip(LL[ref], LL[test])]
            stat, p, n = dm_test(d, h - 1)
            res["dm"][f"{test}_vs_{ref}_{lname}"] = {"stat": stat, "p": p, "n": n}
    return res


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - k) * ps[i]))
        adj[i] = run
    return adj


def run_index(name, iv_paths, first_iv_day, hourly, p_d006, np):
    params, results, daily = {}, {}, []
    for asset in ASSETS:
        iv = load_iv(iv_paths[asset])
        first = max(first_iv_day, min(iv)) if iv else first_iv_day
        rv_train = valid_rv(daily_rv([x for x in hourly[asset] if T0 <= x[0][:10] <= T1]))
        params[asset] = fit_stage1(rv_train, iv, first, np)
        rv_full = valid_rv(daily_rv(hourly[asset]))
        s2 = stage2(rv_full, iv, p_d006, params[asset], asset)
        for h in H:
            results[f"{asset} h={h}"] = summarize(s2[h], h)
            for t, y, fc in s2[h]:
                daily.append([name, t, asset, h, f"{y:.6e}"] + [f"{fc[m]:.6e}" for m in MODELS]
                             + [f"{qlike(y, fc[m]):.6e}" for m in MODELS] + [f"{(y - fc[m]) ** 2:.6e}" for m in MODELS])
    prim = [results["BTC h=7"]["dm"]["M1_vs_M0p_qlike"]["p"], results["ETH h=7"]["dm"]["M1_vs_M0p_qlike"]["p"]]
    hp = holm(prim)
    better = [results[k]["qlike"]["M1"] < results[k]["qlike"]["M0p"] for k in ("BTC h=7", "ETH h=7")]
    decision = all(better) and min(hp) < 0.05
    return params, results, daily, {"holm_p": {"BTC h=7": hp[0], "ETH h=7": hp[1]}, "m1_better": better,
                                    "proceed": decision}


def fmt(x):
    return f"{x:.4g}" if abs(x) >= 1e-3 else f"{x:.3e}"


def report(path, dv, bv, prov):
    L = ["# D-012 – 2. szakasz (történeti, mintán kívüli) eredménye", "",
         f"Futtatva: {prov['run_utc']} · szkript: `scripts/medusa_d012_iv.py` (`{prov['script_sha']}`) · {VERSION}",
         "", "Csak összesített statisztika. Idősor, napi érték és becsült paraméter a privát tárolóban "
         "(`Medusa-data-private/d012/`), mert a DVOL-ból származik (Deribit-feltételek 2.10.).", "",
         f"Tanulóminta: az első érvényes IV-naptól, cél <= {T1}. Mintán kívüli célnapok: {E_FIRST} – {E_LAST}. "
         "Minden modell (eszköz, h) páronként azonos mintán.", ""]

    def block(title, res, dec, primary):
        nonlocal L
        L.append(f"## {title}")
        L.append("")
        if primary:
            L += ["### Elsődleges teszt (M1 vs. M0′, QLIKE, h = 7, Holm-korrekció)", "",
                  "| Eszköz | n | QLIKE M0′ | QLIKE M1 | DM-stat | p (egyoldali) | Holm-p |", "|---|---|---|---|---|---|---|"]
            for a in ASSETS:
                r = res[f"{a} h=7"]
                d = r["dm"]["M1_vs_M0p_qlike"]
                L.append(f"| {a} | {r['n']} | {fmt(r['qlike']['M0p'])} | {fmt(r['qlike']['M1'])} | {d['stat']:.3f} | "
                         f"{d['p']:.4f} | {dec['holm_p'][f'{a} h=7']:.4f} |")
            L += ["", f"**Döntés:** (a) M1 QLIKE-átlaga kisebb mindkettőnél: {'igen' if all(dec['m1_better']) else 'nem'}"
                  f" ({', '.join(f'{a}: ' + ('igen' if b else 'nem') for a, b in zip(ASSETS, dec['m1_better']))}); "
                  f"(b) legalább egy Holm-p < 0,05: {'igen' if min(dec['holm_p'].values()) < 0.05 else 'nem'}. "
                  f"**Továbblépés a 3. szakaszra: {'IGEN' if dec['proceed'] else 'NEM'}.**", ""]
        else:
            L += [f"Az elsődleges szabály szerinti (feltáró) kimenet: {'teljesülne' if dec['proceed'] else 'nem teljesülne'}"
                  f" (Holm-p: BTC {dec['holm_p']['BTC h=7']:.4f}, ETH {dec['holm_p']['ETH h=7']:.4f}).", ""]
        L += ["### Átlagos veszteség", "", "| Eszköz, h | n | " + " | ".join(f"QLIKE {MODEL_LABEL[m]}" for m in MODELS)
              + " | " + " | ".join(f"MSE {MODEL_LABEL[m]}" for m in MODELS) + " |", "|---" * (2 + 2 * len(MODELS)) + "|"]
        for a in ASSETS:
            for h in H:
                r = res[f"{a} h={h}"]
                L.append(f"| {a}, h={h} | {r['n']} | " + " | ".join(fmt(r["qlike"][m]) for m in MODELS) + " | "
                         + " | ".join(fmt(r["mse"][m]) for m in MODELS) + " |")
        L += ["", "### Diebold–Mariano (egyoldali, d = L(viszonyítási) − L(vizsgált), Newey–West h − 1)", "",
              "| Eszköz, h | Összevetés | Veszteség | DM-stat | p |", "|---|---|---|---|---|"]
        for a in ASSETS:
            for h in H:
                for k, d in res[f"{a} h={h}"]["dm"].items():
                    test, _, ref, lname = k.split("_")
                    L.append(f"| {a}, h={h} | {MODEL_LABEL[test]} vs. {MODEL_LABEL[ref]} | {lname.upper()} | "
                             f"{d['stat']:.3f} | {d['p']:.4f} |")
        L.append("")

    block("DVOL (Deribit) – döntő teszt", dv[1], dv[3], True)
    L.append("A másodlagos eredmények (h = 1; M1 vs. M0; M2 vs. M0′; MSE) nem döntők, csak közöljük.")
    L.append("")
    block("BVOL (Binance Vision) – FELTÁRÓ, NEM DÖNTŐ", bv[1], bv[3], False)
    L += ["## Ujjlenyomatok és adatforrás", ""]
    for k, v in prov["sources"].items():
        L.append(f"- `{k}`: sha256 `{v['sha256']}`" + (f" ({v['note']})" if v.get("note") else ""))
    for k, v in prov["commits"].items():
        L.append(f"- {k}: `{v}`")
    L.append("")
    with open(path, "w") as f:
        f.write("\n".join(L))


def main():
    ap = argparse.ArgumentParser(description="D-012 1–2. szakasz (egyszeri futás)")
    ap.add_argument("--public-root", default=os.path.dirname(HERE))
    ap.add_argument("--private-root", required=True)
    ap.add_argument("--private-out", required=True)
    ap.add_argument("--public-out", required=True)
    a = ap.parse_args()
    import numpy as np

    pub, prv = a.public_root, a.private_root
    hourly_p = {"BTC": os.path.join(pub, "data/binance/1h/BTCUSDT.csv"), "ETH": os.path.join(pub, "data/binance/1h/ETHUSDT.csv")}
    dvol_p = {x: os.path.join(prv, f"data/deribit/dvol_1h/{x}.csv") for x in ASSETS}
    bvol_p = {x: os.path.join(pub, f"data/binance_options/bvol_1h/{x}BVOLUSDT.csv") for x in ASSETS}
    p_d006 = json.load(open(os.path.join(pub, "scripts/medusa_d006_params.json")))
    hourly = {x: load_hourly(hourly_p[x]) for x in ASSETS}

    dv = run_index("DVOL", dvol_p, "2021-03-24", hourly, p_d006, np)
    bv = run_index("BVOL", bvol_p, "2023-06-20", hourly, p_d006, np)

    def first_seen_range(path):
        with open(path, newline="") as f:
            fs = [r["first_seen_utc"] for r in csv.DictReader(f)]
        return f"{min(fs)} – {max(fs)}" if fs else ""

    prov = {"run_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "script_sha": sha256(os.path.abspath(__file__))[:16], "sources": {}, "commits": {
                "nyilvános tároló HEAD": git_head(pub), "data/binance/1h utolsó commit": git_head(pub, "data/binance/1h"),
                "data/binance_options utolsó commit": git_head(pub, "data/binance_options"),
                "privát tároló HEAD (DVOL)": git_head(prv), "data/deribit/dvol_1h utolsó commit": git_head(prv, "data/deribit/dvol_1h")}}
    for x in ASSETS:
        prov["sources"][f"data/binance/1h/{x}USDT.csv"] = {"sha256": sha256(hourly_p[x])}
        prov["sources"][f"data/binance_options/bvol_1h/{x}BVOLUSDT.csv"] = {"sha256": sha256(bvol_p[x])}
        prov["sources"][f"privát: data/deribit/dvol_1h/{x}.csv"] = {
            "sha256": sha256(dvol_p[x]), "note": f"lekérés (first_seen_utc): {first_seen_range(dvol_p[x])}"}
    prov["sources"]["scripts/medusa_d006_params.json"] = {"sha256": sha256(os.path.join(pub, "scripts/medusa_d006_params.json"))}
    prov["sources"]["scripts/medusa_vol_har.py"] = {"sha256": sha256(os.path.join(HERE, "medusa_vol_har.py"))}

    os.makedirs(a.private_out, exist_ok=True)
    with open(os.path.join(a.private_out, "params.json"), "w") as f:
        json.dump({"version": VERSION, "training_end": T1, "DVOL": dv[0], "BVOL_feltaro": bv[0]}, f, indent=2, ensure_ascii=False)
    with open(os.path.join(a.private_out, "stage2_daily.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index", "origin_day", "asset", "h", "rv_target"] + [f"f_{m}" for m in MODELS]
                   + [f"qlike_{m}" for m in MODELS] + [f"se_{m}" for m in MODELS])
        w.writerows(dv[2] + bv[2])
    with open(os.path.join(a.private_out, "sources.json"), "w") as f:
        json.dump(prov, f, indent=2, ensure_ascii=False)
    with open(os.path.join(a.private_out, "stage2_results.json"), "w") as f:
        json.dump({"DVOL": {"results": dv[1], "decision": dv[3]}, "BVOL_feltaro": {"results": bv[1], "decision": bv[3]}},
                  f, indent=2, ensure_ascii=False)
    report(a.public_out, dv, bv, prov)
    print(f"Kész. Döntés (DVOL): továbblépés = {dv[3]['proceed']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
