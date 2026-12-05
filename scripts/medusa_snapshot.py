#!/usr/bin/env python3
"""Medusa – tájékoztató pillanatkép az új (K-006) indikátorokról. LEÍRÓ, NEM JEL.

Mit csinál: minden adatsorra kiírja az utolsó értéket és időbélyegét (UTC és Europe/Budapest), az adat korát,
a percentilist a saját utolsó 365 napjához képest, és az 1 és 7 napos változást, valamint adatminőségi jelzéseket
(hézag, késés, Coin Metrics „flash” státusz).

Mit NEM csinál (szándékosan): nem számol kapcsolatot egyetlen indikátor és a jövőbeli hozam vagy volatilitás között,
nem hangol küszöböt, nem ad jelet vagy vételi javaslatot. A „szélső” jelölés tisztán leíró (percentilis <= 5 vagy >= 95).

Definíciók
  - Időbélyeg (ts): a forrás saját időbélyege (gyertyánál a gyertya kezdete).
  - Ismertté válás (known): gyertyánál a gyertya vége; eseménynél (finanszírozás) az esemény ideje; Coin Metrics napi
    értéknél a következő UTC-nap 00:00 (legkorábban); CFTC-nél a jelentés napja (kedd) + 3 nap 20:30 UTC (péntek
    15:30 ET, téli idő; közelítés).
  - Kor = a futás ideje − known.
  - Percentilis: a (ts_utolsó − 365 nap, ts_utolsó] ablak megfigyelései között középrangos (kisebb + ½·egyenlő) / n · 100.
  - Változás 1 / 7 nap: utolsó érték − a ts_utolsó − 1 (7) napnál nem későbbi utolsó megfigyelés értéke.
  - Hézag: szabályos gyakoriságú sornál a 365 napos ablakban várt és meglévő időpontok különbsége, és a leghosszabb
    kimaradás.

Kimenet: Markdown. A --public-only kapcsolóval csak a nyilvános forrásokat dolgozza fel (a privát tároló nem kell),
így a kimenet a nyilvános tárolóba is kerülhet. A szkript adatot nem tartalmaz; csak standard könyvtár.

Használat:
  python scripts/medusa_snapshot.py --public-root <Medusa-data> --private-root <Medusa-data-private> --out <fájl.md>
  python scripts/medusa_snapshot.py --public-root <Medusa-data> --public-only --out <fájl.md>
"""
import argparse, csv, datetime as dt, hashlib, os, subprocess
from zoneinfo import ZoneInfo

UTC = dt.timezone.utc
BUD = ZoneInfo("Europe/Budapest")
DAY = dt.timedelta(days=1)
HOUR = dt.timedelta(hours=1)
VERSION = "medusa_snapshot v1.0 (2026-12-05)"


def p_time(s):
    s = s.strip().replace("Z", "+00:00")
    if len(s) == 10:
        s += "T00:00:00+00:00"
    t = dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def rows(path):
    with open(path, newline="") as f:
        yield from csv.DictReader(f)


def fnum(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v else None


class Series:
    """Egy adatsor: [(ts, known, érték)], időrendben, ts szerint egyedi."""

    def __init__(self, key, label, asset, source, private, unit, freq, obs, note="", extra=None):
        d = {}
        for ts, kn, v in obs:
            if v is not None:
                d[ts] = (ts, kn, v)
        self.obs = [d[k] for k in sorted(d)]
        self.key, self.label, self.asset, self.source = key, label, asset, source
        self.private, self.unit, self.freq, self.note = private, unit, freq, note
        self.extra = extra or {}


# ---------------------------------------------------------------- betöltők
def bar_series(path, tcol, vcol, interval, **kw):
    obs = []
    for r in rows(path):
        ts = p_time(r[tcol])
        obs.append((ts, ts + interval, fnum(r[vcol])))
    return Series(obs=obs, **kw)


def event_series(path, tcol, vcol, **kw):
    obs = []
    for r in rows(path):
        ts = p_time(r[tcol])
        obs.append((ts, ts, fnum(r[vcol])))
    return Series(obs=obs, **kw)


def load_public(root):
    S = []
    j = lambda *p: os.path.join(root, *p)  # noqa: E731
    for a, sym in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
        src = "Binance Vision (USD-M futures)"
        S.append(event_series(j("data/binance_futures/funding", f"{sym}.csv"), "time_utc", "last_funding_rate",
                              key=f"bnf_funding_{a}", label="Binance finanszírozási ráta (8 órás)", asset=a, source=src,
                              private=False, unit="arány / 8 óra", freq=8 * HOUR,
                              note="havi fájlokból; a folyó hónap a következő hónap elején jelenik meg"))
        obs_oi, obs_oiv = [], []
        for r in rows(j("data/binance_futures/metrics_1h", f"{sym}.csv")):
            ts, kn = p_time(r["time_utc"]), p_time(r["create_time_utc"])
            obs_oi.append((ts, kn, fnum(r["sum_open_interest"])))
            obs_oiv.append((ts, kn, fnum(r["sum_open_interest_value"])))
        S.append(Series(key=f"bnf_oi_{a}", label="Binance nyitott pozíciók (darab)", asset=a, source=src, private=False,
                        unit=a, freq=HOUR, obs=obs_oi, note="órás minta (az óra utolsó 5 perces rekordja)"))
        S.append(Series(key=f"bnf_oiv_{a}", label="Binance nyitott pozíciók (USD-érték)", asset=a, source=src,
                        private=False, unit="USD", freq=HOUR, obs=obs_oiv, note="árfolyamhatást is tartalmaz"))
        S.append(bar_series(j("data/binance_futures/premium_1h", f"{sym}.csv"), "time_utc", "close", HOUR,
                            key=f"bnf_premium_{a}", label="Binance prémiumindex (órás záró)", asset=a, source=src,
                            private=False, unit="arány", freq=HOUR, note="napi fájlokból"))
    for a in ("BTC", "ETH"):
        obs = []
        for r in rows(j("data/binance_options/bvol_1h", f"{a}BVOLUSDT.csv")):
            ts = p_time(r["time_utc"])
            kn = dt.datetime.fromtimestamp(int(r["last_calc_time_ms"]) / 1000, UTC)
            obs.append((ts, kn, fnum(r["close"])))
        S.append(Series(key=f"bvol_{a}", label="BVOL (Binance volatilitási index, órás záró)", asset=a,
                        source="Binance Vision (BVOLIndex)", private=False, unit="index (évesített %)", freq=HOUR,
                        obs=obs, note="napi fájlokból; ismert hiányzó napok, lásd k006-atadas.md"))
    obs = []
    for r in rows(j("data/fng/fng_daily.csv")):
        ts = p_time(r["time_utc"])
        obs.append((ts, ts, fnum(r["value"])))
    S.append(Series(key="fng", label="Fear & Greed index", asset="piac", source="alternative.me", private=False,
                    unit="0–100", freq=DAY, obs=obs))
    for code, a, name in (("133741", "BTC", "CME Bitcoin"), ("146021", "ETH", "CME Ether")):
        lev, am, oi = [], [], []
        for r in rows(j("data/cftc/tff", f"{code}.csv")):
            ts = p_time(r["time_utc"])
            kn = ts + dt.timedelta(days=3, hours=20, minutes=30)
            L = lambda c: fnum(r.get(c))  # noqa: E731
            if L("lev_money_positions_long") is not None and L("lev_money_positions_short") is not None:
                lev.append((ts, kn, L("lev_money_positions_long") - L("lev_money_positions_short")))
            if L("asset_mgr_positions_long") is not None and L("asset_mgr_positions_short") is not None:
                am.append((ts, kn, L("asset_mgr_positions_long") - L("asset_mgr_positions_short")))
            oi.append((ts, kn, L("open_interest_all")))
        src = f"CFTC COT TFF ({code}, {name})"
        S.append(Series(key=f"cftc_lev_{a}", label="CFTC TFF: tőkeáttételes alapok nettó (long − short)", asset=a,
                        source=src, private=False, unit="szerződés", freq=7 * DAY, obs=lev,
                        note="heti, keddi állapot, pénteki közzététel"))
        S.append(Series(key=f"cftc_am_{a}", label="CFTC TFF: vagyonkezelők nettó (long − short)", asset=a,
                        source=src, private=False, unit="szerződés", freq=7 * DAY, obs=am, note="heti"))
        S.append(Series(key=f"cftc_oi_{a}", label="CFTC TFF: nyitott pozíciók", asset=a, source=src, private=False,
                        unit="szerződés", freq=7 * DAY, obs=oi, note="heti"))
    for a in ("btc", "eth"):
        A = a.upper()
        by = {}
        for r in rows(j("data/coinmetrics", f"{a}.csv")):
            by.setdefault(r["metric"], {})[r["date"]] = (fnum(r["value"]), r.get("status") or "")
        status = {m: {d: s for d, (_, s) in v.items()} for m, v in by.items()}

        def mk(metric_vals, key, label, unit, note="", st=None):
            obs = [(p_time(d), p_time(d) + DAY, v) for d, v in metric_vals.items()]
            return Series(key=key, label=label, asset=A, source="Coin Metrics Community", private=False, unit=unit,
                          freq=DAY, obs=obs, note=note, extra={"status": st or {}})

        g = lambda m: {d: v for d, (v, _) in by.get(m, {}).items()}  # noqa: E731
        mv, mc = g("CapMVRVCur"), g("CapMrktCurUSD")
        fi, fo = g("FlowInExNtv"), g("FlowOutExNtv")
        S.append(mk(mv, f"cm_mvrv_{A}", "MVRV (piaci / realizált érték)", "hányados", st=status.get("CapMVRVCur")))
        rc = {d: mc[d] / mv[d] for d in mv if d in mc and mc[d] and mv[d]}
        S.append(mk(rc, f"cm_realcap_{A}", "Realizált tőkeérték (CapMrktCurUSD / CapMVRVCur)", "USD",
                    note="származtatott; realizált ár nem számolható (SplyCur nincs letöltve)", st=status.get("CapMVRVCur")))
        S.append(mk(fi, f"cm_flowin_{A}", "Tőzsdei beáramlás", A, st=status.get("FlowInExNtv")))
        S.append(mk(fo, f"cm_flowout_{A}", "Tőzsdei kiáramlás", A, st=status.get("FlowOutExNtv")))
        net = {d: fi[d] - fo[d] for d in fi if d in fo and fi[d] is not None and fo[d] is not None}
        S.append(mk(net, f"cm_netflow_{A}", "Tőzsdei nettó áramlás (be − ki)", A, st=status.get("FlowInExNtv")))
    return S


def load_private(root):
    S = []
    j = lambda *p: os.path.join(root, *p)  # noqa: E731
    for a in ("BTC", "ETH"):
        S.append(bar_series(j("data/deribit/dvol_1h", f"{a}.csv"), "time_utc", "close", HOUR, key=f"dvol_{a}",
                            label="DVOL (Deribit, órás záró)", asset=a, source="Deribit (privát)", private=True,
                            unit="index (évesített %)", freq=HOUR))
        S.append(event_series(j("data/deribit/funding_1h", f"{a}.csv"), "time_utc", "interest_8h",
                              key=f"drb_funding_{a}", label="Deribit-finanszírozás (interest_8h)", asset=a,
                              source="Deribit (privát)", private=True, unit="arány / 8 óra", freq=HOUR))
    for a, sym in (("BTC", "PF_XBTUSD"), ("ETH", "PF_ETHUSD")):
        S.append(event_series(j("data/kraken_futures/funding", f"{sym}.csv"), "time_utc", "relativeFundingRate",
                              key=f"krf_funding_{a}", label="Kraken Futures finanszírozás (relatív, órás)", asset=a,
                              source="Kraken Futures (privát)", private=True, unit="arány / óra", freq=HOUR))
        S.append(bar_series(j("data/kraken_futures/future-basis", f"{sym}_1h.csv"), "time_utc", "basis", HOUR,
                            key=f"krf_basis_{a}", label="Kraken Futures bázis (órás)", asset=a,
                            source="Kraken Futures (privát)", private=True, unit="arány", freq=HOUR,
                            note="4 tizedesre kerekítve a forrásban"))
    usdt = {}
    for r in rows(j("data/kraken_usdt/USDTUSD_1h.csv")):
        usdt[p_time(r["time_utc"])] = fnum(r["close"])
    S.append(Series(key="usdtusd", label="Kraken USDT/USD (órás záró)", asset="USDT", source="Kraken (privát)",
                    private=True, unit="USD", freq=HOUR, obs=[(t, t + HOUR, v) for t, v in usdt.items()],
                    note="csak az utolsó 720 órás gyertya (kb. 30 nap) érhető el; percentilis ezen az ablakon"))
    return S, usdt


def coinbase_premium(pub, priv, usdt):
    """Coinbase-prémium = Coinbase USD záró / (Binance USDT záró × Kraken USDT/USD záró) − 1, azonos órára."""
    out = []
    for a, cb, bn in (("BTC", "BTC-USD", "BTCUSDT"), ("ETH", "ETH-USD", "ETHUSDT")):
        b = {p_time(r["time_utc"]): fnum(r["close"]) for r in rows(os.path.join(pub, "data/binance/1h", f"{bn}.csv"))}
        obs = []
        for r in rows(os.path.join(priv, "data/coinbase/1h", f"{cb}.csv")):
            t = p_time(r["time_utc"])
            c, bb, u = fnum(r["close"]), b.get(t), usdt.get(t)
            if c and bb and u:
                obs.append((t, t + HOUR, c / (bb * u) - 1.0))
        out.append(Series(key=f"cbprem_{a}", label="Coinbase-prémium (Coinbase USD / (Binance USDT × USDT/USD) − 1)",
                          asset=a, source="Coinbase, Kraken USDTUSD (privát) + Binance spot", private=True,
                          unit="arány", freq=HOUR, obs=obs,
                          note="csak ott, ahol mindhárom órás záró megvan; a USDT/USD-ablak (kb. 30 nap) korlátozza"))
    return out


# ---------------------------------------------------------------- számítás
def value_at(obs, t):
    lo, hi = 0, len(obs) - 1
    best = None
    while lo <= hi:
        mid = (lo + hi) // 2
        if obs[mid][0] <= t:
            best, lo = obs[mid], mid + 1
        else:
            hi = mid - 1
    return best


def stats(s, now):
    if not s.obs:
        return None
    ts, kn, v = s.obs[-1]
    win = [x for x in s.obs if ts - 365 * DAY < x[0] <= ts]
    less = sum(1 for x in win if x[2] < v)
    eq = sum(1 for x in win if x[2] == v)
    pct = 100.0 * (less + 0.5 * eq) / len(win)
    ch = {}
    for d in (1, 7):
        p = value_at(s.obs, ts - d * DAY)
        ch[d] = (v - p[2], p[0]) if p else (None, None)
    exp = int(round(min(365 * DAY, ts - s.obs[0][0] + s.freq) / s.freq))  # rövidebb előzménynél a meglévő szakaszra
    gaps, longest = None, dt.timedelta(0)
    prev = None
    for x in win:
        if prev is not None and x[0] - prev > longest:
            longest = x[0] - prev
        prev = x[0]
    if s.freq < 7 * DAY:
        gaps = max(0, exp - len(win))
    span = win[-1][0] - win[0][0] if win else dt.timedelta(0)
    return {"ts": ts, "known": kn, "v": v, "age": now - kn, "pct": pct, "n": len(win), "ch": ch, "gaps": gaps,
            "exp": exp, "longest": longest, "span": span, "first": s.obs[0][0]}


# ---------------------------------------------------------------- formázás
def f_t(t):
    return f"{t.strftime('%Y-%m-%d %H:%M')} UTC / {t.astimezone(BUD).strftime('%m-%d %H:%M')} Bp"


def f_age(d):
    h = d.total_seconds() / 3600
    return f"{h:.1f} ó" if h < 48 else f"{h / 24:.1f} nap"


def f_v(x, unit=""):
    if x is None:
        return "–"
    a = abs(x)
    if unit.startswith("arány"):
        return f"{x * 100:+.4f}%" if a < 0.01 else f"{x * 100:+.2f}%"
    if a >= 1e9:
        return f"{x / 1e9:.3f} Mrd"
    if a >= 1e6:
        return f"{x / 1e6:.3f} M"
    if a >= 1000:
        return f"{x:,.0f}".replace(",", " ")
    return f"{x:.4g}" if a >= 0.01 else f"{x:.3e}"


def f_ch(x, unit):
    if x is None:
        return "–"
    if unit.startswith("arány"):
        return f"{x * 1e4:+.2f} bp"
    s = f_v(x, unit)
    return s if s.startswith(("+", "-")) else "+" + s


def sha16(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:16]


def git_head(root):
    try:
        return subprocess.run(["git", "-C", root, "log", "-1", "--format=%h %cI"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return "?"


def next_fomc(root, now):
    for r in rows(os.path.join(root, "reference/macro_events.csv")):
        if r["event_type"] == "FOMC" and r["time_utc"] and p_time(r["time_utc"]) > now:
            return r
    return None


def render(series, now, pub_root, priv_root, public_only):
    L = [f"# Medusa – tájékoztató pillanatkép az új indikátorokról ({now.strftime('%Y-%m-%d')})", "",
         "> **Leíró összefoglaló, NEM JEL.** Előrejelzést, vételi vagy eladási javaslatot nem tartalmaz; kapcsolatot "
         "az indikátorok és a jövőbeli hozam vagy volatilitás között nem számol; küszöböt nem hangol. A Medusa "
         "szabályai (v0, D-006, D-007, D-011) változatlanok. A „szélső” jelölés csak annyit jelent, hogy az érték a "
         "saját 365 napos eloszlásának 5%-os szélén van.", "",
         f"Futtatva: {now.strftime('%Y-%m-%dT%H:%M:%SZ')} ({now.astimezone(BUD).strftime('%Y-%m-%d %H:%M')} Budapest) · "
         f"{VERSION} · nyilvános tároló: `{git_head(pub_root)}`" + ("" if public_only else
                                                                     f" · privát tároló: `{git_head(priv_root)}`"),
         "", ("Csak a nyilvános forrásokból számolt rész (Binance Vision, alternative.me, CFTC, Coin Metrics, "
              "macro_events.csv)." if public_only else "Teljes pillanatkép: nyilvános és privát források. "
              "**A privát sorok nem közölhetők** (Deribit, Kraken, Coinbase felhasználási feltételei)."), "",
         "Módszer: percentilis = az utolsó érték középrangja a saját (ts − 365 nap, ts] ablakában; változás = utolsó "
         "érték − a ts − 1 (7) napnál nem későbbi utolsó megfigyelés. Arány típusú soroknál a változás "
         "bázispontban (bp). Kor = futás ideje − az érték ismertté válásának ideje (gyertyánál a gyertya vége).", ""]
    fomc = next_fomc(pub_root, now)
    if fomc:
        t = p_time(fomc["time_utc"])
        L += [f"**Következő FOMC-ülés (döntés):** {f_t(t)} – {(t - now).total_seconds() / 86400:.1f} nap múlva "
              f"(`reference/macro_events.csv`, ellenőrzött: {'igen' if fomc['verified'] == '1' else 'nem – ideiglenes'}).", ""]
    L += ["SOL és XRP: a felsorolt új adatsorok egyike sem tartalmaz SOL-t vagy XRP-t (Binance Vision futures/BVOL, "
          "Deribit, Kraken Futures, Coinbase és Coin Metrics csak BTC és ETH; CFTC TFF csak CME BTC/ETH), ezért rájuk "
          "nincs sor.", ""]
    res = {}
    groups = {}
    for s in series:
        groups.setdefault(s.source, []).append(s)
    L += ["## Összesítő táblázat", "",
          "| Eszköz | Adatsor | Forrás | Utolsó érték | Időbélyeg (UTC / Budapest) | Kor | Percentilis (365 nap, n) | "
          "Δ 1 nap | Δ 7 nap | Jelölés |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in series:
        r = stats(s, now)
        res[s.key] = r
        if r is None:
            L.append(f"| {s.asset} | {s.label} | {s.source} | nincs adat | | | | | | |")
            continue
        flag = "szélső (alsó)" if r["pct"] <= 5 else "szélső (felső)" if r["pct"] >= 95 else ""
        if s.freq >= 7 * DAY:
            d1 = "n. a. (heti)"
        else:
            d1 = f_ch(r["ch"][1][0], s.unit)
        win_note = "" if r["span"] >= 300 * DAY else f", csak {r['span'].days} nap"
        L.append(f"| {s.asset} | {s.label} | {s.source} | {f_v(r['v'], s.unit)} | {f_t(r['ts'])} | {f_age(r['age'])} | "
                 f"{r['pct']:.1f} (n = {r['n']}{win_note}) | {d1} | {f_ch(r['ch'][7][0], s.unit)} | {flag} |")
    L += ["", "## Adatminőség forrásonként", "",
          "| Adatsor | Eszköz | Első megfigyelés | Hiányzó időpont / várt (365 nap vagy a rövidebb előzmény) | Leghosszabb kimaradás | "
          "Késés (kor) | Megjegyzés |", "|---|---|---|---|---|---|---|"]
    for s in series:
        r = res[s.key]
        if r is None:
            continue
        g = "n. a. (heti)" if r["gaps"] is None else f"{r['gaps']} / {r['exp']}" + ("" if r["span"] >= 300 * DAY else
                                                                                   f" ({r['span'].days} napos előzmény)")
        note = s.note
        st = s.extra.get("status")
        if st:
            last_d = r["ts"].strftime("%Y-%m-%d")
            fl = sum(1 for d, v in st.items() if v == "flash" and d >= (r["ts"] - 6 * DAY).strftime("%Y-%m-%d"))
            note = (note + "; " if note else "") + (f"utolsó érték státusza: {st.get(last_d) or 'nincs jelölve (végleges?)'}; "
                                                    f"az utolsó 7 napból „flash”: {fl}")
        L.append(f"| {s.label} | {s.asset} | {s.obs[0][0].strftime('%Y-%m-%d')} | {g} | {f_age(r['longest'])} | "
                 f"{f_age(r['age'])} | {note} |")
    L += ["", "## Bemeneti fájlok ujjlenyomata (sha256[:16])", ""]
    files = sorted({os.path.relpath(p, pub_root) for p in _seen if p.startswith(os.path.abspath(pub_root))})
    for p in files:
        L.append(f"- nyilvános `{p}`: `{sha16(os.path.join(pub_root, p))}`")
    if not public_only:
        for p in sorted({os.path.relpath(p, priv_root) for p in _seen if p.startswith(os.path.abspath(priv_root))}):
            L.append(f"- privát `{p}`: `{sha16(os.path.join(priv_root, p))}`")
    return "\n".join(L) + "\n", res


_seen = set()
_open = open


def _tracking_open(path, *a, **k):
    if isinstance(path, str) and path.endswith(".csv"):
        _seen.add(os.path.abspath(path))
    return _open(path, *a, **k)


def main():
    global open  # noqa: PLW0603
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--public-root", required=True)
    ap.add_argument("--private-root")
    ap.add_argument("--public-only", action="store_true")
    ap.add_argument("--now", help="a futás ideje (ISO, UTC); alapértelmezés: most")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if not a.public_only and not a.private_root:
        ap.error("--private-root kell, vagy --public-only")
    open = _tracking_open  # a bemeneti fájlok ujjlenyomatához
    now = p_time(a.now) if a.now else dt.datetime.now(UTC).replace(microsecond=0)
    S = load_public(a.public_root)
    if not a.public_only:
        P, usdt = load_private(a.private_root)
        S += P + coinbase_premium(a.public_root, a.private_root, usdt)
    order = {"BTC": 0, "ETH": 1, "piac": 2, "USDT": 3}
    S.sort(key=lambda s: (order.get(s.asset, 9), s.private))
    text, _ = render(S, now, os.path.abspath(a.public_root), os.path.abspath(a.private_root or "."), a.public_only)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with _open(a.out, "w") as f:
        f.write(text)
    print(f"kész: {a.out} ({len(S)} adatsor)")


if __name__ == "__main__":
    main()
