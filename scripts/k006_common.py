#!/usr/bin/env python3
"""Medusa K-006 – közös segédfüggvények az új adatgyűjtő szkriptekhez (fetch_deribit.py, fetch_binance_futures.py,
fetch_kraken_futures.py, fetch_coinbase.py, fetch_cftc.py, fetch_fng.py, fetch_coinmetrics.py).

Csak a Python 3.12 standard könyvtárát használja. Nem gyűjt adatot, csak a gyűjtők hívják.

Közös konvenciók (K-006 utasítás, 2. pont):
  - CSV: UTF-8, fejléccel; minden sorban `time_utc` (ISO 8601, Z) és számszerű időbélyeg (az oszlop neve jelzi
    az egységet: `ts_s` = unix másodperc, `ts_ms` = unix ezredmásodperc);
  - időrend, kulcs szerint duplikátum nélkül; a meglévő sort SOHA nem írja át (csak új kulcsot fűz hozzá);
  - `first_seen_utc`: a futás időpontja, amikor a sor először került a tárolóba;
  - `backfill`: 1, ha a sor visszamenőleges letöltésből származik, 0, ha folyamatos gyűjtésből.
    Szabály (gépi, ellenőrizhető): backfill=1, ha (a) a kimeneti fájl a futás előtt üres volt / nem létezett, vagy
    (b) a sor időpontja a futás idejénél több mint a forrásra megadott `live_lag` értékkel korábbi
    (vagyis a sor nem a szokásos közzétételi késésen belül került be). Egyébként backfill=0.
  - `--dry-run`: lekér, ellenőriz, összefoglalót ír, de nem ment; `--root`: más gyökérmappa (helyi teszthez).
  - 3 próbálkozás növekvő várakozással; azonos User-Agent, mint a meglévő szkriptekben.
"""
import argparse, csv, datetime as dt, json, os, sys, time, urllib.error, urllib.request

UA = {"User-Agent": "medusa-research-data/1.0 (academic, public endpoints only)"}
REPO_ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


def iso(ts_s):
    """unix másodperc -> 'YYYY-MM-DDTHH:MM:SSZ'"""
    return dt.datetime.fromtimestamp(ts_s, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    """ISO 8601 (Z vagy +00:00, opcionális törtmásodperc) -> unix másodperc (int)."""
    s = s.strip().replace("Z", "+00:00")
    if "." in s:  # törtmásodperc levágása (a Coin Metrics nanoszekundumot ad)
        head, rest = s.split(".", 1)
        tz = rest[rest.find("+"):] if "+" in rest else ""
        s = head + tz
    d = dt.datetime.fromisoformat(s)
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return int(d.timestamp())


def base_args(desc):
    p = argparse.ArgumentParser(description=desc)
    p.add_argument("--dry-run", action="store_true", help="lekér és ellenőriz, de nem ment")
    p.add_argument("--root", default=None, help="kimeneti gyökérmappa a data/ helyett (helyi teszthez)")
    p.add_argument("--time-limit", type=int, default=0, help="másodperc; 0 = a szkript alapértéke")
    return p


def out_root(args, source):
    root = args.root if args.root else os.path.join(REPO_ROOT, "data")
    return os.path.join(root, source)


class Http:
    """Egyszerű HTTP-kliens: 3 próbálkozás, növekvő várakozás, minimális szünet a kérések között (rate limit)."""

    def __init__(self, min_interval=0.2, timeout=60):
        self.min_interval = min_interval
        self.timeout = timeout
        self._last = 0.0
        self.requests = 0

    def get(self, url, allow_404=False):
        last = None
        for attempt in range(3):
            wait = self.min_interval - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            self.requests += 1
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=self.timeout) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                if e.code == 404 and allow_404:
                    return None
                body = b""
                try:
                    body = e.read()[:300]
                except Exception:  # noqa: BLE001
                    pass
                last = f"HTTP {e.code}: {body.decode('utf-8', 'replace')}"
                if e.code == 429:
                    time.sleep(10 * (attempt + 1))
                    continue
                if 400 <= e.code < 500 and e.code not in (408, 425):
                    break  # kliensoldali hiba: nincs értelme újrapróbálni
            except Exception as e:  # noqa: BLE001
                last = repr(e)
            time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"{url}: {last}")

    def json(self, url, allow_404=False):
        b = self.get(url, allow_404=allow_404)
        return None if b is None else json.loads(b)


class ErrorLog:
    def __init__(self, folder, dry_run):
        self.folder = folder
        self.dry_run = dry_run
        self.items = []
        self.stamp = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

    def add(self, what, err):
        msg = f"{self.stamp} {what}: {err}"
        self.items.append(msg)
        print("HIBA:", msg, file=sys.stderr)

    def flush(self):
        if not self.items or self.dry_run:
            return
        os.makedirs(self.folder, exist_ok=True)
        with open(os.path.join(self.folder, "errors.log"), "a", encoding="utf-8") as f:
            f.write("\n".join(self.items) + "\n")


class Table:
    """Csak hozzáfűzhető CSV-tábla kulcs szerint.

    columns: az adatoszlopok (a `first_seen_utc` és `backfill` oszlopot a tábla maga teszi a végére);
    key: az a(z) oszlop(ok), ami(k) a sort egyedileg azonosítja (idő + eszköz);
    sort_key: függvény a rendezéshez (sor dict -> összehasonlítható érték);
    time_col: a sor időpontja unix másodpercben (a backfill-szabályhoz) – függvény (sor dict -> int);
    live_lag: másodperc; ennél régebbi új sor backfill=1.
    """

    def __init__(self, path, columns, key, sort_key, time_of, live_lag, run_stamp):
        self.path = path
        self.columns = list(columns) + ["first_seen_utc", "backfill"]
        self.key = key if isinstance(key, (list, tuple)) else [key]
        self.sort_key = sort_key
        self.time_of = time_of
        self.live_lag = live_lag
        self.run_stamp = run_stamp
        self.run_ts = parse_iso(run_stamp)
        self.rows = {}
        self.new = 0
        self.conflicts = 0
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as f:
                rd = csv.DictReader(f)
                old_cols = rd.fieldnames or []
                for r in rd:
                    self.rows[self._k(r)] = r
            # új oszlop esetén (pl. a forrás bővült) a régi sorokban üres marad – érték nem változik
            extra = [c for c in old_cols if c not in self.columns]
            if extra:
                self.columns = self.columns[:-2] + extra + self.columns[-2:]
        self.was_empty = not self.rows

    def _k(self, r):
        return tuple(str(r[k]) for k in self.key)

    def has(self, r):
        return self._k(r) in self.rows

    def keys(self):
        return self.rows.keys()

    def add(self, r):
        """Új sort fűz hozzá, ha a kulcs még nincs bent. Visszaad: True, ha új sor."""
        k = self._k(r)
        if k in self.rows:
            old = self.rows[k]
            if any(str(old.get(c, "")) != str(r.get(c, "")) for c in r if c in old and c not in ("first_seen_utc", "backfill")):
                self.conflicts += 1  # a forrás más értéket ad egy meglévő kulcsra: NEM írjuk felül
            return False
        row = {c: ("" if r.get(c) is None else r.get(c)) for c in self.columns if c in r}
        row["first_seen_utc"] = self.run_stamp
        old_row = (self.run_ts - self.time_of(r)) > self.live_lag
        row["backfill"] = "1" if (self.was_empty or old_row) else "0"
        self.rows[k] = row
        self.new += 1
        return True

    def ordered(self):
        return sorted(self.rows.values(), key=self.sort_key)

    def save(self, dry_run):
        if dry_run or self.new == 0:
            return
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self.columns, extrasaction="ignore")
            w.writeheader()
            for r in self.ordered():
                w.writerow(r)
        os.replace(tmp, self.path)

    def summary(self, label):
        rows = self.ordered()
        if rows:
            first, last = rows[0].get("time_utc", "?"), rows[-1].get("time_utc", "?")
        else:
            first = last = "-"
        print(f"[{label}] {self.path}: összesen {len(rows)} sor (új: {self.new}, eltérő újraközlés: {self.conflicts}); "
              f"első: {first}; utolsó: {last}; oszlopok: {','.join(self.columns)}")


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def save_json(path, obj, dry_run):
    if dry_run:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


class Deadline:
    def __init__(self, seconds):
        self.end = time.monotonic() + seconds if seconds > 0 else None

    def over(self):
        return self.end is not None and time.monotonic() > self.end
