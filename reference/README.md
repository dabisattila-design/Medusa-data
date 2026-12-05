# reference/ – kézzel összeállított referenciaadatok (K-006, 3.8)

## macro_events.csv

Oszlopok: `event_type`, `date`, `time_local`, `timezone`, `time_utc`, `source_url`, valamint két kiegészítő oszlop:
`verified` (1 = a kiadási időt a hivatalos közlemény oldaláról ellenőriztük; 0 = jövőbeli, ütemezett esemény, az idő még nem ellenőrizhető) és `note`.

Előállítás: `python3 reference/build_fomc_events.py > reference/macro_events.csv` (lekérés: 2026-12-05).

### FOMC
- Források: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (2021–2027) és https://www.federalreserve.gov/monetarypolicy/fomchistorical2018.htm, …2019.htm, …2020.htm.
- A döntés dátuma és ideje a döntési közlemény oldaláról (`/newsevents/pressreleases/monetaryYYYYMMDDa.htm`, „For release at 2:00 p.m. EST/EDT”) származik; az UTC-átváltás a közleményben megadott időzóna szerint történt (EST = UTC−5, EDT = UTC−4).
- 2018-01-31 – 2026-10-28: 74 döntés, mind ellenőrizve; köztük 3 rendkívüli ülés eltérő kiadási idővel (2019-10-11 11:00 EDT, 2020-03-03 10:00 EST, 2020-03-15 17:00 EDT).
- 2026-12-09 – 2027-11-17: 9 ütemezett ülés (`verified=0`), az ülés utolsó napja 14:00 ET-vel (a K-006 által megadott szokásos időpont); a Fed szerint a dátumok az előző ülés megerősítéséig ideiglenesek. A 2027. október 26–27-i ülést a naptár „Monetary Policy Strategy Meeting”-ként jelöli.
- Kihagyva: törölt ülés (2020. március 17–18.) és a „notation vote” döntések (pl. 2020. március 19., 23., 31., augusztus 27.).

### CPI és foglalkoztatási jelentés (Employment Situation) – KIHAGYVA
- A hivatalos forrás a bls.gov kiadási naptára (https://www.bls.gov/schedule/news_release/cpi.htm, https://www.bls.gov/schedule/news_release/empsit.htm és az archív https://www.bls.gov/bls/news-release/cpi.htm, …/empsit.htm).
- 2026-12-05-én a bls.gov minden gépi lekérést „Access Denied” (HTTP 403) válasszal utasított el. A tiltást nem kerültük meg, és emlékezetből vagy becsléssel nem pótoltuk az adatot, ezért a CPI- és NFP-sorok hiányoznak (2018-01-01 – 2027-12-31 teljes időszak).
- Pótlás: a fenti BLS-oldalakról böngészőben, kézzel (8:30 ET kiadási idővel), vagy egy olyan környezetből, ahonnan a bls.gov elérhető.
