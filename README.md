# Medusa-data
Provides real-time crypto currency data from Kraken for a research project called Medusa.

## Adatforrások és licencek / Data sources and licences

**Magyarul.** A tároló a Medusa akadémiai kutatás (rövid távú kriptoármozgás és -volatilitás előrejelezhetősége) nyers adatait gyűjti GitHub Actions munkafolyamatokkal, kizárólag nyilvános, kulcs nélküli forrásokból. A K-006 bővítés (2026-12) származtatott piaci (implikált volatilitás, finanszírozás, felár, nyitott pozíciók, likvidáció), intézményi (CFTC COT), hangulati (Fear & Greed) és on-chain (Coin Metrics) adatokat ad hozzá. Az új sorok pont-időbeliek: `first_seen_utc` (mikor került először a tárolóba) és `backfill` (1 = visszamenőleges letöltés, 0 = folyamatos gyűjtés) oszloppal; a meglévő sort a gyűjtő soha nem írja felül.

**English.** This repository collects raw data for the Medusa academic research project (predictability of short-term crypto price moves and volatility) via GitHub Actions, using only public, key-free sources. The K-006 extension (2026-12) adds derivatives (implied volatility, funding, premium/basis, open interest, liquidations), institutional (CFTC COT), sentiment (Fear & Greed) and on-chain (Coin Metrics) data. New rows are point-in-time: `first_seen_utc` (when the row first entered this repository) and `backfill` (1 = historical backfill, 0 = live collection); existing rows are never overwritten.

Akadémiai, nem kereskedelmi célú kutatás. Az adat „ahogy van” (as is), mindenféle garancia nélkül; a jogok az eredeti forrásokat illetik. / Academic, non-commercial research. Data are provided "as is", without warranty of any kind; all rights remain with the original sources.

| Forrás / Source | Mappa / Folder | Frissítés / Update | Történet kezdete / History from | Licenc, felhasználási feltétel / Licence, terms | Kötelező forrásmegjelölés / Required attribution |
|---|---|---|---|---|---|
| Kraken spot (meglévő / existing) | `data/ohlc`, `data/ticker`, `data/depth` | óránként / hourly | a Kraken OHLC ablakától / from Kraken's OHLC window | Kraken Terms of Service (lásd megjegyzés / see note) | Source: Kraken |
| Kraken spot USDT/USD | `data/kraken_usdt` | napi 4× / 4× daily | utolsó 720 gyertya, majd folyamatos / last 720 candles, then live | Kraken Terms of Service (lásd megjegyzés / see note) | Source: Kraken |
| Kraken Futures (funding, analytics) | `data/kraken_futures` | napi 4× / 4× daily | funding: kb. 1 év / ~1 year; analytics: 2022-03 / 2023-03 / 2023-05 | Kraken Terms of Service (lásd megjegyzés / see note) | Source: Kraken Futures |
| Binance Vision spot 1h (meglévő / existing) | `data/binance` | naponta / daily | 2018-01 | CC BY-NC-SA 4.0 (Binance Vision Dataset Terms); a származtatott adat is CC BY-NC-SA 4.0 / derived data under the same licence | Data source: Binance Vision (data.binance.vision) |
| Binance Vision USD-M futures | `data/binance_futures` | napi 4× / 4× daily | funding, premium: 2020-01; metrics: BTC 2020-09, ETH 2021-12 | CC BY-NC-SA 4.0 (Binance Vision Dataset Terms); a származtatott adat is CC BY-NC-SA 4.0 / derived data under the same licence | Data source: Binance Vision (data.binance.vision) |
| Deribit (DVOL, perpetual funding) | `data/deribit` | napi 4× / 4× daily | DVOL: 2021-03-24; funding: 2019-04-30 | Deribit Terms of Service (lásd megjegyzés / see note) | Source: Deribit |
| Coinbase Exchange 1h | `data/coinbase` | napi 4× / 4× daily | BTC-USD 2015-07-20; ETH-USD 2016-05-01 | Coinbase terms (lásd megjegyzés / see note) | Source: Coinbase Exchange |
| alternative.me Crypto Fear & Greed Index | `data/fng` | napi 4× / 4× daily | 2018-02-01 | alternative.me API rules: forrásmegjelöléssel / with attribution | Crypto Fear & Greed Index by alternative.me |
| Coin Metrics Community Data | `data/coinmetrics` | napi 4× / 4× daily | BTC 2009-01-03; ETH 2015-07-30 | CC BY-NC 4.0 | Source: Coin Metrics Community Data |
| CFTC Commitments of Traders (TFF, futures only) | `data/cftc` | napi 4× (heti riport) / 4× daily (weekly report) | 2018-04-10 (CME Bitcoin) | U.S. government information, public domain (cftc.gov Web Policy); acknowledgement requested | Source: U.S. Commodity Futures Trading Commission (CFTC) |
| D-006 volatilitás-előrejelzés / vol forecast (meglévő / existing) | `data/d006` | naponta / daily | – | a Binance Vision adatból számolt származtatott adat: CC BY-NC-SA 4.0 / derived from Binance Vision data | Data source: Binance Vision (data.binance.vision) |

**Megjegyzés / Note.** A Kraken, a Deribit és a Coinbase felhasználási feltételei a nyilvános API-ból származó piaci adatok tárolását és újraközlését nem szabályozzák egyértelműen (a részletek a K-006 pull requestben). A Binance Vision Dataset Terms 4.3. pontja a „hosting”-ot is tiltja; ez nyitott döntés (licencjelölés vagy a nyers adat privát tárolóba költöztetése). / The Kraken, Deribit and Coinbase terms do not clearly address storing and republishing market data from their public APIs (see the K-006 pull request). Section 4.3 of the Binance Vision Dataset Terms also prohibits "hosting"; this is an open decision (licence notice vs moving raw data to a private repository).

A makro-eseménynaptár (FOMC) a `reference/` mappában van, hivatalos forrásból (federalreserve.gov); lásd `reference/README.md`. / The macro event calendar (FOMC) is in `reference/`, from the official source (federalreserve.gov); see `reference/README.md`.
