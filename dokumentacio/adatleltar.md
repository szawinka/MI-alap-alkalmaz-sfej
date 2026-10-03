# Adatleltár – 1. lépés

## Elérhető források

| Fájl | Állapot | Szerep |
| --- | --- | --- |
| `forras-notebook/CovidVisualization.ipynb másolata` | Elérhető, érvényes Jupyter notebook (8 cella) | Az oktatói feladatváz; a letöltési cellán kívül nem tartalmaz kész elemző kódot. Az eredetit változatlanul őrizzük. |
| `adatok/nyers/hivatalos/korona_hun.xlsx` | Elérhető | Magyarországi jelentett adatok; a notebook közvetlenül erre a fájlra hivatkozik. |
| `adatok/nyers/hivatalos/korona_hun_online_export.xlsx` | Elérhető | A diasor nyilvános Google Sheets-táblájából böngészővel exportált munkafüzet; ezt használja a feldolgozás. |
| `adatok/gyorsitotar/covid_data.zip` | Automatikusan letöltve, nem kell a megosztott csomagba tenni | Két PanSim-adatsor futásai. Forrás a notebookban: https://users.itk.ppke.hu/~regiszo/covid_data.zip |

A diasorban Google Sheets-hivatkozás is szerepel: https://docs.google.com/spreadsheets/d/1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q/edit . A táblázat bejelentkezés nélkül megnyílt és exportálható volt. A 2026-10-03-i export `koronahun` (1030 × 39) és `tabla` (1030 × 46) lapját cellánként összevetettük a helyi `korona_hun.xlsx` fájllal: mindkét lapon 0 eltérés volt. A különbség a fájl konténerében vagy más lapokon lehet, az országos idősorban nincs.

Az alkalmazás most induláskor a Google Sheets export URL-jét használja, és sikertelen elérés esetén a notebook közvetlen XLSX-linkjét próbálja. A letöltött fájl a `adatok/gyorsitotar/` mappába kerül, forrás-URL-lel, UTC letöltési idővel és SHA-256 lenyomattal. A PanSim ZIP automatikus letöltését is kipróbáltuk: 20 CSV-t tartalmaz, sorozatonként 10 futással. A gyorsítótárat a Git nem követi.

## Az Excel-fájl szerkezete

Nyolc munkalap található benne: `tabla`, `koronahun`, `megyei`, `widget`, `hullámok2`, `hullámok`, `megyei2`, `napi adatok`. Az országos idősorhoz elsődlegesen a `koronahun` lapot választjuk. Ez 1030 dátumot tartalmaz 2020-03-04 és 2022-12-28 között, emelkedő sorrendben, dátumduplikáció nélkül. A 39 adatmező között szerepel a regisztrált és új esetek, a halálesetek, a gyógyultak, a mintavételek, az aktív fertőzöttek, a karantén, a kórházi ápoltak és az oltások száma.

A `tabla` lap 46 oszlopos és eltérő szerkezetű: a 1030 sorból 723-nál szerepel dátum az első oszlopban, az értékek időben fordított sorrendűek. A `koronahun` ugyanezen 1030 nap mindegyikéhez dátumot rendel, de a jelentés nélküli napokon sok érték hiányzik. A `tabla` és `koronahun` lapot nem szabad egyszerűen egymás alá fűzni.

## Fontos mezők a `koronahun` lapon

| Mező | Jelentett értékkel rendelkező napok | Első / utolsó elérhető nap |
| --- | ---: | --- |
| Regisztrált esetek száma | 723 | 2020-03-04 / 2022-12-28 |
| Új esetek száma | 723 | 2020-03-04 / 2022-12-28 |
| Elhunytak | 710 | 2020-03-16 / 2022-12-28 |
| Gyógyultak | 713 | 2020-03-13 / 2022-12-28 |
| Mintavétel száma | 723 | 2020-03-04 / 2022-12-28 |
| Aktív fertőzöttek száma | 722 | 2020-03-04 / 2022-12-28 |
| Hatósági házi karantén | 650 | 2020-03-18 / 2022-10-05 |
| Új mintavételek száma | 722 | 2020-03-05 / 2022-12-28 |
| Az új elhunytak száma naponta | 710 | 2020-03-16 / 2022-12-28 |
| Kórházi ápoltak száma | 677 | 2020-04-16 / 2022-12-28 |
| Növekedési faktor | 710 | 2020-03-17 / 2022-12-28 |
| Beoltottak száma Magyarországon | 422 | 2020-12-28 / 2022-12-28 |
| Második oltás | 400 | 2021-01-19 / 2022-12-28 |

## A forrás-notebook további pontosításai

- Egy PanSim-futás `I1` görbéjét, majd az első sorozat mind a 10 futását külön-külön is ábrázolni kell.
- A kumulatív fertőzésekből hullámonként a lakosság átfertőződési arányát is kérdezi.
- Kumulatív modelladat és hivatalos adat összevetésénél az eltérő kezdőértéket kezelni kell.

## A 2. lépéshez rögzített adatkezelési elv

A hiányzó jelentés nem nulla esetet jelent. A kumulatív eset-, halál- és tesztszám köztes napjait lehet interpolálni, majd ezek különbségéből napi *becslést* számolni. A heti vagy többnapos jelentésben szereplő „új” értékek nem tekinthetők automatikusan egyetlen nap valós esetszámának. Az állapotjellegű mutatók (például kórházi ápoltak) köztes értékei külön jelölve interpolálhatók. Az eredeti és a becsült értékek külön oszlopban maradjanak. A jelentési időszakokat, eltérő oszlopdefiníciókat és esetleges forrásellentmondásokat a tényleges számítás előtt ellenőrizni kell.
