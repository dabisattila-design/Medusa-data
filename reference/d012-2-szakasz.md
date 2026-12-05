# D-012 – 2. szakasz (történeti, mintán kívüli) eredménye

Futtatva: 2026-12-05T20:12:53Z · szkript: `scripts/medusa_d012_iv.py` (`335c2d37dd7ad045`) · D-012 v1.0 (2026-12-05)

Csak összesített statisztika. Idősor, napi érték és becsült paraméter a privát tárolóban (`Medusa-data-private/d012/`), mert a DVOL-ból származik (Deribit-feltételek 2.10.).

Tanulóminta: az első érvényes IV-naptól, cél <= 2024-10-31. Mintán kívüli célnapok: 2024-11-01 – 2026-11-30. Minden modell (eszköz, h) páronként azonos mintán.

## DVOL (Deribit) – döntő teszt

### Elsődleges teszt (M1 vs. M0′, QLIKE, h = 7, Holm-korrekció)

| Eszköz | n | QLIKE M0′ | QLIKE M1 | DM-stat | p (egyoldali) | Holm-p |
|---|---|---|---|---|---|---|
| BTC | 754 | 0.1694 | 0.1493 | 2.230 | 0.0129 | 0.0257 |
| ETH | 754 | 0.1781 | 0.1715 | 0.658 | 0.2553 | 0.2553 |

**Döntés:** (a) M1 QLIKE-átlaga kisebb mindkettőnél: igen (BTC: igen, ETH: igen); (b) legalább egy Holm-p < 0,05: igen. **Továbblépés a 3. szakaszra: IGEN.**

### Átlagos veszteség

| Eszköz, h | n | QLIKE M0 (D-006) | QLIKE M0′ | QLIKE M1 (+IV) | QLIKE M2 ((M0′+IV)/2) | MSE M0 (D-006) | MSE M0′ | MSE M1 (+IV) | MSE M2 ((M0′+IV)/2) |
|---|---|---|---|---|---|---|---|---|---|
| BTC, h=1 | 760 | 0.3751 | 0.3757 | 0.3766 | 0.3761 | 3.633e-07 | 3.635e-07 | 3.452e-07 | 3.502e-07 |
| BTC, h=7 | 754 | 0.188 | 0.1694 | 0.1493 | 0.1553 | 1.780e-07 | 1.548e-07 | 1.338e-07 | 1.395e-07 |
| ETH, h=1 | 760 | 0.3928 | 0.3977 | 0.391 | 0.3827 | 1.978e-06 | 1.978e-06 | 1.939e-06 | 1.943e-06 |
| ETH, h=7 | 754 | 0.1805 | 0.1781 | 0.1715 | 0.1632 | 7.208e-07 | 6.783e-07 | 6.340e-07 | 6.266e-07 |

### Diebold–Mariano (egyoldali, d = L(viszonyítási) − L(vizsgált), Newey–West h − 1)

| Eszköz, h | Összevetés | Veszteség | DM-stat | p |
|---|---|---|---|---|
| BTC, h=1 | M1 (+IV) vs. M0′ | QLIKE | -0.095 | 0.5378 |
| BTC, h=1 | M1 (+IV) vs. M0′ | MSE | 1.315 | 0.0943 |
| BTC, h=1 | M1 (+IV) vs. M0 (D-006) | QLIKE | -0.150 | 0.5597 |
| BTC, h=1 | M1 (+IV) vs. M0 (D-006) | MSE | 1.249 | 0.1059 |
| BTC, h=1 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | -0.042 | 0.5168 |
| BTC, h=1 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 1.178 | 0.1193 |
| BTC, h=7 | M1 (+IV) vs. M0′ | QLIKE | 2.230 | 0.0129 |
| BTC, h=7 | M1 (+IV) vs. M0′ | MSE | 2.229 | 0.0129 |
| BTC, h=7 | M1 (+IV) vs. M0 (D-006) | QLIKE | 2.792 | 0.0026 |
| BTC, h=7 | M1 (+IV) vs. M0 (D-006) | MSE | 2.954 | 0.0016 |
| BTC, h=7 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 2.282 | 0.0112 |
| BTC, h=7 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 2.343 | 0.0096 |
| ETH, h=1 | M1 (+IV) vs. M0′ | QLIKE | 0.816 | 0.2072 |
| ETH, h=1 | M1 (+IV) vs. M0′ | MSE | 0.820 | 0.2062 |
| ETH, h=1 | M1 (+IV) vs. M0 (D-006) | QLIKE | 0.223 | 0.4118 |
| ETH, h=1 | M1 (+IV) vs. M0 (D-006) | MSE | 0.743 | 0.2287 |
| ETH, h=1 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 0.742 | 0.2291 |
| ETH, h=1 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 0.843 | 0.1996 |
| ETH, h=7 | M1 (+IV) vs. M0′ | QLIKE | 0.658 | 0.2553 |
| ETH, h=7 | M1 (+IV) vs. M0′ | MSE | 1.004 | 0.1577 |
| ETH, h=7 | M1 (+IV) vs. M0 (D-006) | QLIKE | 0.712 | 0.2384 |
| ETH, h=7 | M1 (+IV) vs. M0 (D-006) | MSE | 1.530 | 0.0631 |
| ETH, h=7 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 1.358 | 0.0873 |
| ETH, h=7 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 1.729 | 0.0419 |

A másodlagos eredmények (h = 1; M1 vs. M0; M2 vs. M0′; MSE) nem döntők, csak közöljük.

## BVOL (Binance Vision) – FELTÁRÓ, NEM DÖNTŐ

Az elsődleges szabály szerinti (feltáró) kimenet: nem teljesülne (Holm-p: BTC 1.0000, ETH 1.0000).

### Átlagos veszteség

| Eszköz, h | n | QLIKE M0 (D-006) | QLIKE M0′ | QLIKE M1 (+IV) | QLIKE M2 ((M0′+IV)/2) | MSE M0 (D-006) | MSE M0′ | MSE M1 (+IV) | MSE M2 ((M0′+IV)/2) |
|---|---|---|---|---|---|---|---|---|---|
| BTC, h=1 | 738 | 0.3684 | 0.3734 | 0.3696 | 0.3825 | 3.693e-07 | 3.704e-07 | 3.521e-07 | 3.657e-07 |
| BTC, h=7 | 732 | 0.186 | 0.1662 | 0.1682 | 0.1588 | 1.786e-07 | 1.484e-07 | 1.485e-07 | 1.432e-07 |
| ETH, h=1 | 738 | 0.3893 | 0.3874 | 0.3752 | 0.3802 | 2.023e-06 | 1.991e-06 | 2.002e-06 | 2.004e-06 |
| ETH, h=7 | 732 | 0.1772 | 0.1774 | 0.1922 | 0.1602 | 7.266e-07 | 6.466e-07 | 7.124e-07 | 6.321e-07 |

### Diebold–Mariano (egyoldali, d = L(viszonyítási) − L(vizsgált), Newey–West h − 1)

| Eszköz, h | Összevetés | Veszteség | DM-stat | p |
|---|---|---|---|---|
| BTC, h=1 | M1 (+IV) vs. M0′ | QLIKE | 0.367 | 0.3568 |
| BTC, h=1 | M1 (+IV) vs. M0′ | MSE | 1.581 | 0.0569 |
| BTC, h=1 | M1 (+IV) vs. M0 (D-006) | QLIKE | -0.116 | 0.5463 |
| BTC, h=1 | M1 (+IV) vs. M0 (D-006) | MSE | 1.025 | 0.1528 |
| BTC, h=1 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | -1.288 | 0.9011 |
| BTC, h=1 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 0.612 | 0.2703 |
| BTC, h=7 | M1 (+IV) vs. M0′ | QLIKE | -0.165 | 0.5654 |
| BTC, h=7 | M1 (+IV) vs. M0′ | MSE | -0.024 | 0.5096 |
| BTC, h=7 | M1 (+IV) vs. M0 (D-006) | QLIKE | 0.760 | 0.2237 |
| BTC, h=7 | M1 (+IV) vs. M0 (D-006) | MSE | 1.350 | 0.0885 |
| BTC, h=7 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 1.200 | 0.1150 |
| BTC, h=7 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 1.105 | 0.1346 |
| ETH, h=1 | M1 (+IV) vs. M0′ | QLIKE | 1.063 | 0.1439 |
| ETH, h=1 | M1 (+IV) vs. M0′ | MSE | -0.247 | 0.5974 |
| ETH, h=1 | M1 (+IV) vs. M0 (D-006) | QLIKE | 0.962 | 0.1681 |
| ETH, h=1 | M1 (+IV) vs. M0 (D-006) | MSE | 0.309 | 0.3785 |
| ETH, h=1 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 0.428 | 0.3344 |
| ETH, h=1 | M2 ((M0′+IV)/2) vs. M0′ | MSE | -0.505 | 0.6933 |
| ETH, h=7 | M1 (+IV) vs. M0′ | QLIKE | -0.906 | 0.8177 |
| ETH, h=7 | M1 (+IV) vs. M0′ | MSE | -1.398 | 0.9190 |
| ETH, h=7 | M1 (+IV) vs. M0 (D-006) | QLIKE | -0.612 | 0.7297 |
| ETH, h=7 | M1 (+IV) vs. M0 (D-006) | MSE | 0.164 | 0.4349 |
| ETH, h=7 | M2 ((M0′+IV)/2) vs. M0′ | QLIKE | 1.855 | 0.0318 |
| ETH, h=7 | M2 ((M0′+IV)/2) vs. M0′ | MSE | 0.869 | 0.1925 |

## Ujjlenyomatok és adatforrás

- `data/binance/1h/BTCUSDT.csv`: sha256 `236c59d4f6e0e25f657155f8d847da94bbdbee1975b71adb6a91693c375a878f`
- `data/binance_options/bvol_1h/BTCBVOLUSDT.csv`: sha256 `0ac9040727e1ece47d86408a14d532804a2513324da656d8f8a7b8626f7f3928`
- `privát: data/deribit/dvol_1h/BTC.csv`: sha256 `1de1e2653dcf40c088ab90453cc7f27cea4419f552c179f756da7f8d4d1bbed6` (lekérés (first_seen_utc): 2026-12-05T18:54:56Z – 2026-12-05T18:54:56Z)
- `data/binance/1h/ETHUSDT.csv`: sha256 `c27166898472b10ac900434d4c63eea69ef562ce7207c4a10e5692004dee12d1`
- `data/binance_options/bvol_1h/ETHBVOLUSDT.csv`: sha256 `cc4f66b92f2bec665b7b4b78cb171f98be3dada152e3351d82b29f6b9a18a3a2`
- `privát: data/deribit/dvol_1h/ETH.csv`: sha256 `b95314023f4ad798be4d06459ff29b91307d3e1ec2c5203094df95ed907e7135` (lekérés (first_seen_utc): 2026-12-05T18:54:56Z – 2026-12-05T18:54:56Z)
- `scripts/medusa_d006_params.json`: sha256 `dcd4a86fdf84c551ea9ee02894f18e1e81f3ba7773c474780b45f9ddb4bcf812`
- `scripts/medusa_vol_har.py`: sha256 `fdcfdac7a3c3dbe923d4f89a7fe7638bc36619f30ae610279f7c442454023e02`
- nyilvános tároló HEAD: `26b9141de7d48716332f6ff8156b0419cd515f80 2026-12-05T20:12:50+00:00`
- data/binance/1h utolsó commit: `56875b90daf37e5c496c182859ca0c1c7b9aa8e2 2026-12-05T02:07:11+00:00`
- data/binance_options utolsó commit: `cc742ecbfa85750172d34eb4058841b12adf3041 2026-12-05T20:12:19+00:00`
- privát tároló HEAD (DVOL): `b91b73ffb6112fcd801a52a9a46e9e326f2ec21f 2026-12-05T19:01:35+00:00`
- data/deribit/dvol_1h utolsó commit: `b91b73ffb6112fcd801a52a9a46e9e326f2ec21f 2026-12-05T19:01:35+00:00`
