# D-014 – pozicionálási blokk, 2. szakasz (történeti, mintán kívüli) eredménye

Futtatva: 2027-01-01T11:48:13Z · szkript: `scripts/medusa_d014_positioning.py` (`4c9bdfaed65ba287`) · D-014 v1.0 (2027-01-01)

Csak összesített statisztika; a napi előrejelzések, veszteségek és a havonta becsült paraméterek a privát tárolóban vannak (`Medusa-data-private/d014/`). Egyik jellemző sem vételi vagy eladási jel.

Mintán kívüli célnapok: 2024-11-01 – 2026-12-31; walk-forward, havi újrabecslés, bővülő ablak; a P1…P6 jellemzők egy nap késleltetéssel (t − 1. nap). DM: egyoldali Diebold–Mariano, d = L(viszonyítási) − L(vizsgált); pozitív érték a vizsgált modellnek kedvez.

## Elsődleges család (Holm, m = 4) – döntő

| Feladat | Eszköz | n | Események (T) | Veszteség, viszonyítási | Veszteség, vizsgált | DM-stat | p | Holm-p | Továbblépés |
|---|---|---|---|---|---|---|---|---|---|
| V, h = 7 (QLIKE, M0′ → MP) | BTC | 784 | – | 0.1803 | 0.1701 | 2.401 | 0.0082 | 0.0327 | **igen** |
| V, h = 7 (QLIKE, M0′ → MP) | ETH | 784 | – | 0.1806 | 0.186 | -1.296 | 0.9026 | 1.0000 | **nem** |
| T (Brier, B0 → BP) | BTC | 784 | 57 (15 epizód) | 0.06776 | 0.06672 | 1.136 | 0.1281 | 0.3842 | **nem** |
| T (Brier, B0 → BP) | ETH | 784 | 135 (27 epizód) | 0.1453 | 0.1501 | -1.536 | 0.9378 | 1.0000 | **nem** |

Döntési szabály (feladat–eszköz páronként): a vizsgált modell átlagos vesztesége kisebb ÉS Holm-p < 0,05. **V: BTC. T: egyik eszközön sem teljesül.** Az „epizód” az egymást követő eseménynapok összefüggő sorozata (átfedő 7 napos ablakok).

## Másodlagos család (Holm, m = 6) – nem döntő

| Feladat | Eszköz | n | Veszteség, viszonyítási | Veszteség, vizsgált | DM-stat | p | Holm-p |
|---|---|---|---|---|---|---|---|
| V, h = 1 (QLIKE, M0′ → MP) | BTC | 790 | 0.3852 | 0.3815 | 1.452 | 0.0732 | 0.4391 |
| V, h = 1 (QLIKE, M0′ → MP) | ETH | 790 | 0.3914 | 0.3924 | -0.345 | 0.6348 | 1.0000 |
| R, h = 1 (négyzetes hiba, R0 → RP) | BTC | 790 | 5.987e-04 | 6.005e-04 | -0.405 | 0.6573 | 1.0000 |
| R, h = 1 (négyzetes hiba, R0 → RP) | ETH | 790 | 0.001297 | 0.001295 | 0.257 | 0.3984 | 1.0000 |
| R, h = 7 (négyzetes hiba, R0 → RP) | BTC | 784 | 0.004278 | 0.004329 | -0.656 | 0.7441 | 1.0000 |
| R, h = 7 (négyzetes hiba, R0 → RP) | ETH | 784 | 0.008915 | 0.009138 | -1.333 | 0.9087 | 1.0000 |

### R – mintán kívüli R², találati arány, nettó hozam

| Eszköz, h | n | Mintán kívüli R² | Találati arány (RP) | Emelkedő célok aránya | Nettó hozam: RP > 0 | Nettó hozam: A és B | Nettó hozam: buy-and-hold | Díjas oldalak (RP / A és B) | Long lépések aránya (RP / A és B) |
|---|---|---|---|---|---|---|---|---|---|
| BTC, h = 1 | 790 | -0.0030 | 52,0% | 49,2% | -78,5% | -30,4% | -30,9% | 220 / 78 | 61,7% / 38,1% |
| BTC, h = 7 | 784 | -0.0118 | 49,0% | 49,0% | -17,8% | 18,1% | -30,9% | 16 / 28 | 89,4% / 38,1% |
| ETH, h = 1 | 790 | 0.0018 | 51,6% | 50,0% | -89,7% | -8,4% | -37,5% | 276 / 66 | 57,3% / 35,4% |
| ETH, h = 7 | 784 | -0.0250 | 49,0% | 47,7% | -28,5% | 36,0% | -37,5% | 42 / 26 | 54,0% / 36,3% |

A nettó hozam a teljes időszakra szól (2024-10-31 – 2026-12-31), 0,80% díj oldalanként.

### V – MSE (leíró)

| Eszköz, h | MSE M0′ | MSE MP |
|---|---|---|
| BTC, h = 1 | 5.063e-07 | 5.057e-07 |
| BTC, h = 7 | 2.216e-07 | 2.124e-07 |
| ETH, h = 1 | 2.018e-06 | 2.037e-06 |
| ETH, h = 7 | 6.737e-07 | 6.896e-07 |

## Egyenkénti kihagyás (leíró, csak veszteségátlag)

| Feladat, eszköz | Teljes blokk | P1 nélkül | P2 nélkül | P3 nélkül | P4 nélkül | P5 nélkül | P6 nélkül | Viszonyítási |
|---|---|---|---|---|---|---|---|---|
| V h = 1, BTC (QLIKE) | 0.3815 | 0.3819 | 0.3841 | 0.3814 | 0.3815 | 0.3842 | 0.3808 | 0.3852 |
| V h = 1, ETH (QLIKE) | 0.3924 | 0.3926 | 0.3934 | 0.392 | 0.3915 | 0.3921 | 0.3928 | 0.3914 |
| V h = 7, BTC (QLIKE) | 0.1701 | 0.1701 | 0.1725 | 0.1698 | 0.171 | 0.1799 | 0.1701 | 0.1803 |
| V h = 7, ETH (QLIKE) | 0.186 | 0.1859 | 0.1857 | 0.1855 | 0.1844 | 0.1889 | 0.1858 | 0.1806 |
| T, BTC (Brier) | 0.06672 | 0.06666 | 0.06761 | 0.06679 | 0.06674 | 0.06758 | 0.06639 | 0.06776 |
| T, ETH (Brier) | 0.1501 | 0.1506 | 0.1499 | 0.1494 | 0.1468 | 0.1502 | 0.15 | 0.1453 |

## Likvidációs család (feltáró, külön Holm, m = 6) – nem döntő

L1 = ln(1 + napi Kraken Futures `liquidation-volume`), privát forrás; itt csak összesített statisztika.

| Feladat | n | Veszteség L1 nélkül | Veszteség L1-gyel | DM-stat | p | Holm-p |
|---|---|---|---|---|---|---|
| V BTC h=1 | 790 | 0.382 | 0.3772 | 2.487 | 0.0064 | 0.0386 |
| V BTC h=7 | 784 | 0.1726 | 0.17 | 2.213 | 0.0135 | 0.0673 |
| T BTC | 784 | 0.0671 | 0.06687 | 1.512 | 0.0652 | 0.2609 |
| V ETH h=1 | 790 | 0.3924 | 0.3908 | 0.595 | 0.2760 | 0.8279 |
| V ETH h=7 | 784 | 0.186 | 0.1862 | -0.454 | 0.6750 | 1.0000 |
| T ETH | 784 | 0.1501 | 0.1506 | -1.632 | 0.9486 | 1.0000 |

## Becslési minták

| Feladat, eszköz | Első érvényes origónap | n az első becslésnél (2024-11) | n az utolsó becslésnél (2026-12) | Események az első becslési mintában |
|---|---|---|---|---|
| V h = 1, BTC | 2020-12-01 | 1001 | 1760 | – |
| V h = 1, ETH | 2023-02-14 | 622 | 1381 | – |
| V h = 7, BTC | 2020-12-01 | 998 | 1757 | – |
| V h = 7, ETH | 2023-02-14 | 616 | 1375 | – |
| T, BTC | 2020-12-01 | 917 | 1676 | 95 |
| T, ETH | 2023-02-14 | 616 | 1375 | 59 |

## Megvalósítási pontosítások (a futás előtt rögzítve)

1. A walk-forward „hónapja” az előrejelzés készítésének napja, azaz t + 1 (a t. nap zárása utáni nap, egyben az első célnap) szerinti naptári hónap. Becslés: minden t′ ≥ kezdőnap megfigyelés, amelyre t′ + h a hónap első napja előtt van.
2. Minden összevetésben (eszköz, feladat, h) a két modell azonos mintán becsült és azonos origónapokon értékelt: csak az a nap számít, ahol mindkét modell összes bemenete és a cél is érvényes. Az egyenkénti kihagyás ugyanezen a mintán fut.
3. A standardizálás szórása n − 1 nevezőjű (mintaszórás). Nulla vagy üres arány hiányzó órának számít.
4. Napi záró csak érvényes napra (≥ 22 órás gyertya) létezik; A-hoz a t. és a t − 28. nap, B-hez a t − 19 … t napok mindegyike, T-hez a t … t + 7 napok mindegyike, R-hez a t. és a t + h. nap legyen érvényes.
5. Logit: maximum likelihood (Newton–Raphson), büntetőtag nélkül; ha nem konvergál, a futás hibával megáll.
6. R: Newey–West-késleltetés h − 1. Találati arány: az előrejelzett és a tényleges hozam előjele (> 0) megegyezik.
7. R, gazdasági mérőszám: lépések t = 2024-10-31-től h naponként; díj (0,80%) csak pozícióváltáskor, a végén nyitott pozíció zárása is díjköteles; érvénytelen előrejelzésű napon a pozíció nem változik. „A és B”: long, ha A = 1 és B = 1, különben készpénz. Buy-and-hold: egy belépés, egy kilépés.
8. A másodlagos család egyetlen, hattagú Holm-család (V h = 1: 2, R: 4 teszt); a likvidációs család szintén hattagú.
9. A likvidációs családban MP és BP is a t ≥ 2022-04-01, L1-gyel is érvényes közös mintán újrabecsült.

## Ujjlenyomatok és adatforrás

- `data/binance/1h/BTCUSDT.csv`: sha256[:16] `b2c2afb66eb33348`
- `data/binance_futures/metrics_1h/BTCUSDT.csv`: sha256[:16] `0aa693aaa512d504`
- `data/binance_futures/funding/BTCUSDT.csv`: sha256[:16] `7d5226c715865e2c`
- `data/binance_futures/premium_1h/BTCUSDT.csv`: sha256[:16] `208424e9ce123c2f`
- `privát: data/kraken_futures/liquidation-volume/PF_XBTUSD_1d.csv`: sha256[:16] `0d42a31672989740`
- `data/binance/1h/ETHUSDT.csv`: sha256[:16] `ab049748517e29d7`
- `data/binance_futures/metrics_1h/ETHUSDT.csv`: sha256[:16] `2733ca13a8da40f6`
- `data/binance_futures/funding/ETHUSDT.csv`: sha256[:16] `4cbc51f59c06a0b8`
- `data/binance_futures/premium_1h/ETHUSDT.csv`: sha256[:16] `2e6f60e851c234d4`
- `privát: data/kraken_futures/liquidation-volume/PF_ETHUSD_1d.csv`: sha256[:16] `077f7e60c3a5c955`
- `scripts/medusa_vol_har.py`: sha256[:16] `fdcfdac7a3c3dbe9`
- `scripts/medusa_d012_iv.py`: sha256[:16] `335c2d37dd7ad045`
- nyilvános tároló HEAD: `e3201e1285370b46695181fc20203ae7c2f02ac1 2027-01-01T11:48:03+00:00`
- data/binance/1h utolsó commit: `ddc7798cf45cff3641928006db9cfb99cbf671fb 2027-01-01T11:26:08+00:00`
- data/binance_futures utolsó commit: `ed306d722d2ee9b2cda9e305ad8bc3280679fa5e 2027-01-01T11:27:48+00:00`
- privát tároló HEAD: `792d4bf7bbbafaac2fc7453875a65ac013db1630 2027-01-01T11:42:20+00:00`
- privát data/kraken_futures utolsó commit: `792d4bf7bbbafaac2fc7453875a65ac013db1630 2027-01-01T11:42:20+00:00`

## Kiegészítés (a futás után írva; a fenti számokat nem érinti)

### A Binance `metrics` oszlopainak jelentése

A Binance Vision fájljaihoz külön oszlopleírást nem találtunk; a megfeleltetés az oszlopnevek és a Binance USDⓈ-M Futures API azonos
nevű mutatói alapján történt. A definíciók forrása a Binance hivatalos Python-csomagjának (`binance-sdk-derivatives-trading-usds-futures`
19.1.0, PyPI) az API-dokumentációból átvett leírása; a developers.binance.com oldalt közvetlenül nem tudtuk megnyitni.

| Oszlop | API-mutató | Dokumentált jelentés |
|---|---|---|
| `sum_toptrader_long_short_ratio` (P4) | Top Trader Long/Short Position Ratio | a legnagyobb fedezeti egyenlegű 20% felhasználó nettó long és nettó short **pozícióinak** aránya (Long Position % / Short Position %) |
| `count_toptrader_long_short_ratio` (nem jellemző) | Top Trader Long/Short Account Ratio | ugyanezen kör nettó long és nettó short **számláinak** aránya; minden számla egyszer számít |
| `count_long_short_ratio` (P5) | Long/Short Ratio (`globalLongShortAccountRatio`) | az összes kereskedő long és short számláinak aránya; a dokumentáció képletet nem ad |
| `sum_taker_long_short_vol_ratio` (P6) | Taker Buy/Sell Volume (`takerlongshortRatio`) | a taker vételi és eladási volumen aránya (`buySellRatio`, `buyVol`, `sellVol`); szöveges definíció nincs |
| `sum_open_interest` (P1) | Open Interest Statistics | teljes nyitott pozíció (`sumOpenInterest`) |

### Visszamenőleges likvidációs adat a Binance Vision-ben (csak leírás, a tesztben nem szerepel)

USDT-alapú (um) `liquidationSnapshot` nincs, sem napi, sem havi bontásban. Coin-alapú (cm) napi fájl van: BTCUSD_PERP (472 fájl) és
ETHUSD_PERP (474 fájl), 2023-06-25 – 2024-10-14; azóta nem bővül (bucketlista, 2027-01-01).

### Adathiány, amely a mintát alakítja

- A `sum_toptrader_long_short_ratio` 2021-12-30 és 2022-12-14 között szinte végig üres (2022-05-28 – 06-23 kivételével). Az ellenőrzött
  napon (BTCUSDT, 2022-12-14) a Binance eredeti fájljában is az. A 60 érvényes napos feltétel miatt a BTC tanulómintájából 2021-12-31 – 2023-02-13
  kimarad, az ETH mintája pedig 2022-03-01 helyett 2023-02-14-én kezdődik. A 2022-es eső piac így egyik becslésben sem szerepel.
- Mintán kívül egyetlen origónap érvénytelen: 2026-06-30 (a 2026-06-29-i prémiumadat hiányzik).

### Értelmezési korlátok

- A továbblépési feltétel a négy elsődleges teszt közül egyben teljesül (V, h = 7, BTC). ETH-n ugyanez a blokk rontott az átlagos veszteségen.
- M0′ ⊂ MP és B0 ⊂ BP (egymásba ágyazott modellek). Ilyenkor a DM-statisztika normális közelítése nem pontos, és a kisebb modell
  felé torzíthat (Clark és West, 2007, Journal of Econometrics 138(1), 291–311). A D-014 a DM-tesztet rögzítette, ezért más tesztet nem számoltunk.
- A T-események kevés, összefüggő epizódba tömörülnek, ezért a Brier-különbségek bizonytalansága nagy.
- A másodlagos, a likvidációs és a kihagyásos eredmények nem döntők; új, előre szóló szakaszt ez a dokumentum nem indít.

### Ellenőrzés és protokolleltérés

- Protokolleltérés: nincs. A szkript a futás előtt commitolva (`e3201e1`, 2027-01-01T11:48:03Z), a teszt egyszer futott.
- Egy külön megírt számítás (pandas, statsmodels) a 16 DM-teszt átlagos veszteségeit, statisztikáit és p-értékeit, a T-események számát és
  az „A és B” nettó hozamát is visszaadta (eltérés < 1e-11). A kimenet rögzítése után futott, új változatot nem vizsgált.
