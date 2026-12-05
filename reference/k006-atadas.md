# K-006 átadás – adatgyűjtő bővítése (állapot: 2026-12-05)

Csak adatgyűjtés. Elemzés, modell és teszt nem készült; a D-012 tervezet jóváhagyásra vár, addig DVOL- vagy BVOL-alapú
eredményt senki nem számol. A D-003, D-006, D-007, D-009, D-011 és a reggeli Medusa-feladat nem változott.
PR: https://github.com/dabisattila-design/Medusa-data/pull/2

## Fájlok és ujjlenyomatok (`sha256[:16]`)

| Fájl | sha256[:16] |
|---|---|
| `scripts/k006_common.py` | `00254810a72ea370` |
| `scripts/fetch_deribit.py` | `46d5f0d5dadc1f4d` |
| `scripts/fetch_binance_futures.py` (futures + BVOLIndex) | `2d2a0eda86ae71bc` |
| `scripts/fetch_kraken_futures.py` | `850954fbcf635153` |
| `scripts/fetch_coinbase.py` (Coinbase + Kraken USDTUSD) | `15db3d3a09f5cf61` |
| `scripts/fetch_cftc.py` | `47d1ae2f7640ae4d` |
| `scripts/fetch_fng.py` | `3a6713a9cef00ac9` |
| `scripts/fetch_coinmetrics.py` | `890b6f4ad93822b6` |
| `reference/build_fomc_events.py` | `3067c24e67e725ab` |
| `reference/macro_events.csv` | `5140542d3e94014f` |
| `.github/workflows/external-data.yml` | `739ae6dcfbeee072` |
| `.github/workflows/binance-futures-data.yml` | `bc8d6afc2ceef83e` |
| privát: `Medusa-data-private/.github/workflows/private-data.yml` | `28179a55b433c42e` |

## Hol mi van

**Nyilvános tároló (dabisattila-design/Medusa-data)**
- `data/binance_futures/` – Binance Vision USD-M futures: `funding/` (2020-01-től), `premium_1h/` (2020-01-től),
  `metrics_1h/` (BTCUSDT 2020-09-01-től, ETHUSDT 2021-12-01-től), `manifest.csv` (a BVOL fájljai is).
- `data/binance_options/bvol_1h/` – Binance opciós volatilitási index (BVOLIndex), órás összesítés.
- `data/fng/` (Fear & Greed, 2018-02-01-től), `data/coinmetrics/` (+ `vintages/`), `data/cftc/tff/` (133741, 146021, 133742, 146022).
- `reference/macro_events.csv` – FOMC 2018–2027 (CPI/NFP kihagyva: a bls.gov 403-mal elutasítja a gépi lekérést).
- Munkafolyamatok: `external-data.yml` (Fear & Greed, Coin Metrics, CFTC; 00:07, 04:37, 10:37, 16:37 UTC),
  `binance-futures-data.yml` (03:23, 08:47, 10:47, 16:47 UTC; ütemezve legfeljebb 15 perc, kézzel 38 perc).
  A PR-ellenőrzések külön concurrency-csoportban, `--dry-run` módban futnak.

**Privát tároló (dabisattila-design/Medusa-data-private)** – a forrás felhasználási feltételei miatt nem közöljük:
- `data/deribit/` – DVOL 1D és 1h (BTC, ETH; 2021-03-24-től), perpetual funding 1h (2019-04-30-tól), `state.json`.
- `data/kraken_futures/` – funding (kb. 1 év visszamenőleg, utána folyamatos), analitika 1d/1h.
- `data/kraken_usdt/` – USDT/USD 1h és 1d (az utolsó 720 gyertyától folyamatos).
- `data/coinbase/1h/` – BTC-USD (2015-07-20-tól), ETH-USD (2016-05-01-től).
- Munkafolyamat: `private-data.yml`, naponta 00:07 és 04:37 UTC + kézi indítás; a szkripteket a nyilvános tároló main
  ágáról veszi, saját `GITHUB_TOKEN`-nel commitol (secret nincs). Az Actions-perckeretet a munkamenet nem tudta
  lekérdezni (a számlázási API nem érhető el); inkrementális futás kb. 1 számlázott perc.

## Licencdöntések (felhasználói döntés, 2026-12-05)

| Forrás | Döntés | Alap |
|---|---|---|
| Deribit | privát | Exchange Membership Terms (Deribit FZE) 2.10: közzététel csak írásos engedéllyel |
| Kraken Futures, Kraken USDT/USD | privát | Kraken Global Terms 8–9. pont („only for your own benefit”; harmadik félnek nem tehető hozzáférhetővé) |
| Coinbase | privát | a feltételek gépileg nem voltak olvashatók (Cloudflare 403); óvatossági döntés |
| Binance Vision (spot, futures, BVOL) | nyilvános, README-licencjelöléssel | CC BY-NC-SA 4.0, nem kereskedelmi, „Data source: Binance Vision (data.binance.vision)”; a 4.3. pont „host” kifejezése kétértelmű – a README jelzi, kérésre eltávolítjuk |
| Coin Metrics | nyilvános | CC BY-NC 4.0, „Source: Coin Metrics Community Data” |
| alternative.me | nyilvános | forrásmegjelöléssel: „Crypto Fear & Greed Index by alternative.me” |
| CFTC | nyilvános | közkincs (cftc.gov Web Policy), forrásmegjelölés kérve |
| meglévő Kraken spot (`data/ohlc`, `data/ticker`, `data/depth`) | változatlan | nem része a K-006 döntésnek |

## BVOL (Binance opciós volatilitási index)

- Forrás: `data.binance.vision/data/option/daily/BVOLIndex/<BTCBVOLUSDT|ETHBVOLUSDT>/<SYM>-BVOLIndex-YYYY-MM-DD.zip`
  (csak napi fájl). Oszlopok: `calc_time` (ms), `symbol`, `base_asset`, `quote_asset`, `index_value`; kb. másodperces sorok.
- Kezdet: 2023-06-20 (mindkét szimbólum), 1238 napi fájl (2026-12-04-ig).
- Hiányzó napok (mindkettőnél azonosak): 2023-09-25; 2023-10-24; 2024-06-11–12; 2024-06-30; 2025-12-15 – 2026-01-04 (21 nap).
- Tárolás: `data/binance_options/bvol_1h/<SYM>.csv`, UTC-órás összesítés: `open`/`close` = az óra első/utolsó rekordja
  változatlanul, `high`/`low`, `n_obs`, `last_calc_time_ms`; a nyers fájl SHA-256-ja a manifestben.

## DVOL (tény, a D-012-höz)

- A Deribit `get_volatility_index_data` órás és napi sora BTC-re és ETH-ra is 2021-03-24 00:00 UTC-től létezik.
- Az időbélyeg a gyertya kezdete: a 00:00 UTC-kor ismert érték a t. nap 23:00-s órás gyertyájának záróértéke.

## Nyitott pontok

- CPI/NFP kiadási időpontok pótlása (bls.gov, kézzel).
- D-012 jóváhagyása (addig nincs DVOL/BVOL-számítás).
