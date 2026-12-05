# Medusa – tájékoztató pillanatkép az új indikátorokról (2026-12-05)

> **Leíró összefoglaló, NEM JEL.** Előrejelzést, vételi vagy eladási javaslatot nem tartalmaz; kapcsolatot az indikátorok és a jövőbeli hozam vagy volatilitás között nem számol; küszöböt nem hangol. A Medusa szabályai (v0, D-006, D-007, D-011) változatlanok. A „szélső” jelölés csak annyit jelent, hogy az érték a saját 365 napos eloszlásának 5%-os szélén van.

Futtatva: 2026-12-05T20:30:00Z (2026-12-05 21:30 Budapest) · medusa_snapshot v1.0 (2026-12-05) · nyilvános tároló: `f447322 2026-12-05T21:14:18+01:00`

Csak a nyilvános forrásokból számolt rész (Binance Vision, alternative.me, CFTC, Coin Metrics, macro_events.csv).

Módszer: percentilis = az utolsó érték középrangja a saját (ts − 365 nap, ts] ablakában; változás = utolsó érték − a ts − 1 (7) napnál nem későbbi utolsó megfigyelés. Arány típusú soroknál a változás bázispontban (bp). Kor = futás ideje − az érték ismertté válásának ideje (gyertyánál a gyertya vége).

**Következő FOMC-ülés (döntés):** 2026-12-09 19:00 UTC / 12-09 20:00 Bp – 3.9 nap múlva (`reference/macro_events.csv`, ellenőrzött: nem – ideiglenes).

SOL és XRP: a felsorolt új adatsorok egyike sem tartalmaz SOL-t vagy XRP-t (Binance Vision futures/BVOL, Deribit, Kraken Futures, Coinbase és Coin Metrics csak BTC és ETH; CFTC TFF csak CME BTC/ETH), ezért rájuk nincs sor.

## Összesítő táblázat

| Eszköz | Adatsor | Forrás | Utolsó érték | Időbélyeg (UTC / Budapest) | Kor | Percentilis (365 nap, n) | Δ 1 nap | Δ 7 nap | Jelölés |
|---|---|---|---|---|---|---|---|---|---|
| BTC | Binance finanszírozási ráta (8 órás) | Binance Vision (USD-M futures) | +0.0040% | 2026-11-30 16:00 UTC / 11-30 17:00 Bp | 5.2 nap | 52.6 (n = 1095) | -0.30 bp | -0.02 bp |  |
| BTC | Binance nyitott pozíciók (darab) | Binance Vision (USD-M futures) | 116 645 | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.6 ó | 99.6 (n = 8760) | -2 223 | +18 215 | szélső (felső) |
| BTC | Binance nyitott pozíciók (USD-érték) | Binance Vision (USD-M futures) | 5.277 Mrd | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.6 ó | 2.0 (n = 8760) | -1.036 Mrd | -616.117 M | szélső (alsó) |
| BTC | Binance prémiumindex (órás záró) | Binance Vision (USD-M futures) | +0.0338% | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.5 ó | 99.9 (n = 8736) | +6.91 bp | +8.76 bp | szélső (felső) |
| BTC | BVOL (Binance volatilitási index, órás záró) | Binance Vision (BVOLIndex) | 54.54 | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.5 ó | 84.4 (n = 8227) | -18.94 | +0.1278 |  |
| BTC | CFTC TFF: tőkeáttételes alapok nettó (long − short) | CFTC COT TFF (133741, CME Bitcoin) | -868 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 99.1 (n = 53) | n. a. (heti) | +73 | szélső (felső) |
| BTC | CFTC TFF: vagyonkezelők nettó (long − short) | CFTC COT TFF (133741, CME Bitcoin) | 963 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 0.9 (n = 53) | n. a. (heti) | -242 | szélső (alsó) |
| BTC | CFTC TFF: nyitott pozíciók | CFTC COT TFF (133741, CME Bitcoin) | 16 424 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 0.9 (n = 53) | n. a. (heti) | -255 | szélső (alsó) |
| BTC | MVRV (piaci / realizált érték) | Coin Metrics Community | 0.8676 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 0.1 (n = 365) | -0.143 | -0.2613 | szélső (alsó) |
| BTC | Realizált tőkeérték (CapMrktCurUSD / CapMVRVCur) | Coin Metrics Community | 1047.486 Mrd | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 0.1 (n = 365) | -7.373 Mrd | -18.296 Mrd | szélső (alsó) |
| BTC | Tőzsdei beáramlás | Coin Metrics Community | 91 853 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 99.6 (n = 365) | -6 417 | +67 719 | szélső (felső) |
| BTC | Tőzsdei kiáramlás | Coin Metrics Community | 64 332 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 99.3 (n = 365) | -13 672 | +38 974 | szélső (felső) |
| BTC | Tőzsdei nettó áramlás (be − ki) | Coin Metrics Community | 27 522 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 99.9 (n = 365) | +7 255 | +28 745 | szélső (felső) |
| ETH | Binance finanszírozási ráta (8 órás) | Binance Vision (USD-M futures) | +0.0043% | 2026-11-30 16:00 UTC / 11-30 17:00 Bp | 5.2 nap | 62.0 (n = 1095) | -0.18 bp | +0.34 bp |  |
| ETH | Binance nyitott pozíciók (darab) | Binance Vision (USD-M futures) | 2.748 M | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.6 ó | 99.9 (n = 8760) | +97 124 | +366 840 | szélső (felső) |
| ETH | Binance nyitott pozíciók (USD-érték) | Binance Vision (USD-M futures) | 3.893 Mrd | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.6 ó | 13.4 (n = 8760) | -398.785 M | -62.455 M |  |
| ETH | Binance prémiumindex (órás záró) | Binance Vision (USD-M futures) | +0.0000% | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.5 ó | 99.5 (n = 8736) | +4.43 bp | +6.70 bp | szélső (felső) |
| ETH | BVOL (Binance volatilitási index, órás záró) | Binance Vision (BVOLIndex) | 114 | 2026-12-04 23:00 UTC / 12-05 00:00 Bp | 20.5 ó | 100.0 (n = 8226) | +35.95 | +44.66 | szélső (felső) |
| ETH | CFTC TFF: tőkeáttételes alapok nettó (long − short) | CFTC COT TFF (146021, CME Ether) | -1 252 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 99.1 (n = 53) | n. a. (heti) | +124 | szélső (felső) |
| ETH | CFTC TFF: vagyonkezelők nettó (long − short) | CFTC COT TFF (146021, CME Ether) | -1 905 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 27.4 (n = 53) | n. a. (heti) | -29 |  |
| ETH | CFTC TFF: nyitott pozíciók | CFTC COT TFF (146021, CME Ether) | 21 721 | 2026-12-01 00:00 UTC / 12-01 01:00 Bp | 24.0 ó | 4.7 (n = 53) | n. a. (heti) | -3 000 | szélső (alsó) |
| ETH | MVRV (piaci / realizált érték) | Coin Metrics Community | 0.7278 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 0.1 (n = 365) | -0.09229 | -0.1042 | szélső (alsó) |
| ETH | Realizált tőkeérték (CapMrktCurUSD / CapMVRVCur) | Coin Metrics Community | 237.596 Mrd | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 0.1 (n = 365) | -3.586 Mrd | -6.206 Mrd | szélső (alsó) |
| ETH | Tőzsdei beáramlás | Coin Metrics Community | 580 188 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 99.0 (n = 365) | -9 681 | +300 981 | szélső (felső) |
| ETH | Tőzsdei kiáramlás | Coin Metrics Community | 457 519 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 97.9 (n = 365) | -52 989 | +243 859 | szélső (felső) |
| ETH | Tőzsdei nettó áramlás (be − ki) | Coin Metrics Community | 122 669 | 2026-12-04 00:00 UTC / 12-04 01:00 Bp | 20.5 ó | 97.4 (n = 365) | +43 308 | +57 122 | szélső (felső) |
| piac | Fear & Greed index | alternative.me | 9 | 2026-12-05 00:00 UTC / 12-05 01:00 Bp | 20.5 ó | 5.5 (n = 365) | +3 | -1 |  |

## Adatminőség forrásonként

| Adatsor | Eszköz | Első megfigyelés | Hiányzó időpont / várt (365 nap vagy a rövidebb előzmény) | Leghosszabb kimaradás | Késés (kor) | Megjegyzés |
|---|---|---|---|---|---|---|
| Binance finanszírozási ráta (8 órás) | BTC | 2020-01-01 | 0 / 1095 | 8.0 ó | 5.2 nap | havi fájlokból; a folyó hónap a következő hónap elején jelenik meg |
| Binance nyitott pozíciók (darab) | BTC | 2022-04-25 | 0 / 8760 | 1.0 ó | 20.6 ó | órás minta (az óra utolsó 5 perces rekordja) |
| Binance nyitott pozíciók (USD-érték) | BTC | 2022-04-25 | 0 / 8760 | 1.0 ó | 20.6 ó | árfolyamhatást is tartalmaz |
| Binance prémiumindex (órás záró) | BTC | 2020-01-01 | 24 / 8760 | 25.0 ó | 20.5 ó | napi fájlokból |
| BVOL (Binance volatilitási index, órás záró) | BTC | 2023-06-20 | 533 / 8760 | 22.2 nap | 20.5 ó | napi fájlokból; ismert hiányzó napok, lásd k006-atadas.md |
| CFTC TFF: tőkeáttételes alapok nettó (long − short) | BTC | 2018-04-10 | n. a. (heti) | 7.0 nap | 24.0 ó | heti, keddi állapot, pénteki közzététel |
| CFTC TFF: vagyonkezelők nettó (long − short) | BTC | 2018-04-10 | n. a. (heti) | 7.0 nap | 24.0 ó | heti |
| CFTC TFF: nyitott pozíciók | BTC | 2018-04-10 | n. a. (heti) | 7.0 nap | 24.0 ó | heti |
| MVRV (piaci / realizált érték) | BTC | 2010-07-18 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: nincs jelölve (végleges?); az utolsó 7 napból „flash”: 0 |
| Realizált tőkeérték (CapMrktCurUSD / CapMVRVCur) | BTC | 2010-07-18 | 0 / 365 | 24.0 ó | 20.5 ó | származtatott; realizált ár nem számolható (SplyCur nincs letöltve); utolsó érték státusza: nincs jelölve (végleges?); az utolsó 7 napból „flash”: 0 |
| Tőzsdei beáramlás | BTC | 2011-04-24 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Tőzsdei kiáramlás | BTC | 2011-04-24 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Tőzsdei nettó áramlás (be − ki) | BTC | 2011-04-24 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Binance finanszírozási ráta (8 órás) | ETH | 2020-01-01 | 0 / 1095 | 8.0 ó | 5.2 nap | havi fájlokból; a folyó hónap a következő hónap elején jelenik meg |
| Binance nyitott pozíciók (darab) | ETH | 2022-04-26 | 0 / 8760 | 1.0 ó | 20.6 ó | órás minta (az óra utolsó 5 perces rekordja) |
| Binance nyitott pozíciók (USD-érték) | ETH | 2022-04-26 | 0 / 8760 | 1.0 ó | 20.6 ó | árfolyamhatást is tartalmaz |
| Binance prémiumindex (órás záró) | ETH | 2020-01-01 | 24 / 8760 | 25.0 ó | 20.5 ó | napi fájlokból |
| BVOL (Binance volatilitási index, órás záró) | ETH | 2023-06-20 | 534 / 8760 | 22.3 nap | 20.5 ó | napi fájlokból; ismert hiányzó napok, lásd k006-atadas.md |
| CFTC TFF: tőkeáttételes alapok nettó (long − short) | ETH | 2021-04-06 | n. a. (heti) | 7.0 nap | 24.0 ó | heti, keddi állapot, pénteki közzététel |
| CFTC TFF: vagyonkezelők nettó (long − short) | ETH | 2021-04-06 | n. a. (heti) | 7.0 nap | 24.0 ó | heti |
| CFTC TFF: nyitott pozíciók | ETH | 2021-04-06 | n. a. (heti) | 7.0 nap | 24.0 ó | heti |
| MVRV (piaci / realizált érték) | ETH | 2015-08-08 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: nincs jelölve (végleges?); az utolsó 7 napból „flash”: 0 |
| Realizált tőkeérték (CapMrktCurUSD / CapMVRVCur) | ETH | 2015-08-08 | 0 / 365 | 24.0 ó | 20.5 ó | származtatott; realizált ár nem számolható (SplyCur nincs letöltve); utolsó érték státusza: nincs jelölve (végleges?); az utolsó 7 napból „flash”: 0 |
| Tőzsdei beáramlás | ETH | 2015-07-30 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Tőzsdei kiáramlás | ETH | 2015-07-30 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Tőzsdei nettó áramlás (be − ki) | ETH | 2015-07-30 | 0 / 365 | 24.0 ó | 20.5 ó | utolsó érték státusza: flash; az utolsó 7 napból „flash”: 7 |
| Fear & Greed index | piac | 2018-02-01 | 0 / 365 | 24.0 ó | 20.5 ó |  |

## Bemeneti fájlok ujjlenyomata (sha256[:16])

- nyilvános `data/binance_futures/funding/BTCUSDT.csv`: `872be5f73febc901`
- nyilvános `data/binance_futures/funding/ETHUSDT.csv`: `17d7040868f02d1e`
- nyilvános `data/binance_futures/metrics_1h/BTCUSDT.csv`: `031339b066ad721f`
- nyilvános `data/binance_futures/metrics_1h/ETHUSDT.csv`: `c7b08fdc9ac9dc05`
- nyilvános `data/binance_futures/premium_1h/BTCUSDT.csv`: `b11f922a9e3b145f`
- nyilvános `data/binance_futures/premium_1h/ETHUSDT.csv`: `572fabddf0b7510f`
- nyilvános `data/binance_options/bvol_1h/BTCBVOLUSDT.csv`: `0ac9040727e1ece4`
- nyilvános `data/binance_options/bvol_1h/ETHBVOLUSDT.csv`: `cc4f66b92f2bec66`
- nyilvános `data/cftc/tff/133741.csv`: `7665ce2b470d03cc`
- nyilvános `data/cftc/tff/146021.csv`: `2454462b0c3915b6`
- nyilvános `data/coinmetrics/btc.csv`: `b11810ba0804ceb3`
- nyilvános `data/coinmetrics/eth.csv`: `b4cdbb84724ca678`
- nyilvános `data/fng/fng_daily.csv`: `ccaefd731ed55389`
- nyilvános `reference/macro_events.csv`: `5140542d3e94014f`

## Leíró megfigyelések (kézi megjegyzés a szkript kimenetéhez; NEM JEL)

Minden pont leíró megfigyelés, nem jel. Kapcsolatot a jövőbeli hozammal vagy volatilitással nem számoltunk. A „teszt az igazoláshoz” azt jelöli, milyen előre rögzített, mintán kívüli vizsgálat kellene ahhoz, hogy a megfigyelésnek bármilyen előrejelző jelentést tulajdonítsunk. Ilyen teszt nincs jóváhagyva, kivéve a D-012-t.

1. **On-chain értékeltség (szélső, alsó):** a BTC MVRV 0,868, az ETH-é 0,728 (2026-12-04). Mindkettő a saját 365 napos eloszlásának aljára esik (0,1. percentilis), vagyis a piaci érték a realizált érték alatt van. Az egynapos csökkenés −0,14 (BTC), illetve −0,09 (ETH). A realizált tőkeérték is a 365 napos minimum közelében van. *Teszt az igazoláshoz:* előre rögzített eseményteszt (MVRV < 1 időszakok), a Coin Metrics vintages alapján, pont-időben ismert értékekkel.
2. **Tőzsdei áramlás (szélső, felső):** a be- és a kiáramlás is a 98–99,6. percentilisen van. A nettó beáramlás BTC-nél +27,5 ezer BTC (99,9. percentilis), ETH-nél +123 ezer ETH (97,4. percentilis). Ezek **„flash”** státuszú, revideálható értékek. *Teszt:* nettó áramlás mint előre rögzített magyarázó változó, csak a vintages első közölt értékével.
3. **Binance-pozíciók:** a nyitott pozíciók darabszáma a felső szélen van (BTC 99,6., ETH 99,9. percentilis). USD-értékben viszont alacsony: BTC 2,0. percentilis, ETH 13,4. percentilis. Az eltérés az árfolyam-csökkenés mechanikus hatása. A prémiumindex utolsó órás záróértéke szintén a felső szélen van (99,9 / 99,5), de ez egyetlen óra. *Teszt:* OI-változás és prémium mint HAR-kiegészítő, a D-012 mintájára előre rögzítve.
4. **Implikált volatilitás, BVOL:** az ETH BVOL 114, a 365 napos maximum (100. percentilis; +45 pont 7 nap alatt). A BTC BVOL utolsó órás záróértéke (54,5; 2026-12-04 23:00 UTC) **adatminőségi szempontból gyanús**. Az órán belül 93-ról esett, a rekordszám (2512) kisebb a szokásos kb. 3590-nél, és az előző órák 80–93 között voltak. A számot ezért nem értelmezzük. *Teszt:* a BVOL a D-012-ben csak feltáró szerepű volt (az elsődleges szabály szerint nem teljesült).
5. **CFTC (CME, 2026-12-01-i állapot, a 12-04-i mozgás előtt):** a BTC-nél a tőkeáttételes alapok nettó pozíciója (−868) egy éve a legkevésbé short (99,1. percentilis). A vagyonkezelők nettó pozíciója (963) és a nyitott pozíciók (16 424) az év alsó szélén vannak (0,9. percentilis). Az ETH-nél a nyitott pozíciók a 4,7. percentilisen vannak. Heti adat, n = 53. *Teszt:* heti pozíciós változók előre rögzített, alacsony gyakoriságú tesztje; a kis n miatt korlátozott erővel.
6. **Hangulat:** a Fear & Greed index 9 („Extreme Fear”, 5,5. percentilis). A saját eloszlásához képest alacsony, de nem éri el az 5%-os szélt.
7. **Átlagos tartomány:** a Binance-finanszírozás (BTC 52,6., ETH 62,0. percentilis) 5 napos késéssel érhető el, mert a havi fájl miatt az utolsó érték 2026-11-30-i, így a decemberi mozgást nem tükrözi.
8. **Makró:** a következő FOMC-döntés 2026-12-09 19:00 UTC (20:00 Budapest), 3,9 nap múlva. Az időpont a Fed naptára szerint ideiglenes, és a forrásfájlban nincs ellenőrizve.

**Adatminőség, összefoglalva:** a Binance Vision napi fájljai kb. 20 órát késnek, a havi finanszírozási fájl akár 5 napot. A BVOL 365 napjából 533 óra hiányzik, köztük egy 22 napos szünet (2025-12-15 – 2026-01-04). A Binance prémiumindexből 24 óra hiányzik. A Coin Metrics áramlási adatai „flash” státuszúak és revideálhatók. A vintages-mappában eddig egyetlen lekérés van (2026-12-05), ezért revíziót még nem lehet mérni. Az MVRV-nél a Community API nem jelöl státuszt. A CFTC-adat heti, keddi állapotot mutat, pénteki közzététellel.
