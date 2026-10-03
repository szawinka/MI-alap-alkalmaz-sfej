# Koronavírus adatok és PanSim-modell – eredmények

## Források és módszer

Az országos adatok forrása a [nyilvános `korona_hun` Google-tábla](https://docs.google.com/spreadsheets/d/1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q/edit) `koronahun` lapja. A modelladatokat a [PanSim ZIP](https://users.itk.ppke.hu/~regiszo/covid_data.zip) tartalmazza; a [mezők leírása](https://github.com/khbence/pansim/blob/main/matlab/Readme/Compute_beta.txt) alapján értelmeztük az oszlopokat. A program mindkét forrást automatikusan letölti, a tényleges URL-t, letöltési időt és SHA-256 lenyomatot a gyorsítótár mellett rögzíti.

A magyar idősor 2020. március 4. és 2022. december 28. között 1030 napot fed le, de az összesített esetszámhoz csak 723 napon szerepel jelentett érték. A köztes napok kumulatív értékeit lineárisan interpoláltuk; a napi új eseteket, haláleseteket, teszteket és oltásokat ezek különbségéből becsültük. A becslés nem napi megfigyelés. Az állapotjellegű mutatók köztes értékeit szintén interpoláltuk, és mindenhol megőriztük az eredeti jelentett adatot.

A PanSim mindkét sorozatában 10 futás van. A modell 179 500 ágenséből a feladatban szereplő 9 730 000 fős magyar népességre a létszámokat 54,2061-szeresre skáláztuk. A variánsarányokat és a tesztpozitivitást nem szoroztuk. A származtatott mutatókat futásonként számoltuk, majd naponta átlagot és mintaszórást vettünk.

## Hivatalos adatok és az öt hullám

A 7 napos átlagú új esetek legmagasabb értéke 2022. január 31-én körülbelül 16 003 fő/nap. A kórházi létszám legnagyobb jelentett értéke 2021. március 30-án 12 553 fő volt. Az öt hullám határait kézzel jelöltük ki az összehasonlításhoz:

| Hullám | Időszak | Kórházi csúcs | Új esetek 7 napos átlaga, csúcs |
| --- | --- | ---: | ---: |
| 1. | 2020-03-04 – 2020-07-31 | 1 027 | 102 |
| 2. | 2020-08-01 – 2021-01-24 | 8 045 | 5 691 |
| 3. | 2021-01-25 – 2021-06-30 | 12 553 | 9 253 |
| 4. | 2021-07-01 – 2021-12-25 | 7 596 | 10 146 |
| 5. | 2021-12-26 – 2022-05-31 | 5 291 | 16 003 |

Az ötödik hullám esetszámcsúcsa magasabb, de kórházi csúcsa alacsonyabb a harmadikénál. Ez a regisztrált fertőzésekhez viszonyítva kisebb kórházi terhelést jelez, de az eltérő tesztelés, oltottság, jelentési gyakorlat és az időbeli késés miatt önmagában nem méri a variánsok súlyosságát. A házi karantén és aktív esetek aránya is erősen változott; ebből szabályváltozás sejthető, de az ábra önmagában nem azonosítja a szabályok dátumát.

A [hullámok három alábrás összevetése](abrak/09_ot_hullam.png) kórházi létszámot, a 7 napos új halálesetek/kórházi létszám hányadosát és a 7 napos tesztszámot mutatja. Ez a hányados nem fertőzéses halálozási arány; a napi halálozás és a pillanatnyi kórházi létszám időben eltérő folyamatot mér.

## Tesztelés és adatminőség

A számított `új regisztrált esetek / új mintavételek` hányados egy napon 1 fölé került. Ez nem lehet egy azonos napi, azonos személyekre számított valódi tesztpozitivitási arány, ezért az ábrán **helyettesítő mutatóként** szerepel. Az eltérést okozhatja az eltérő jelentési idő, definíció vagy utólagos adatkorrekció; a forrásból az ok nem bizonyítható. A fertőzöttként regisztráltak száma így önmagában nem feltétlenül írja le a járvány valós kiterjedését, különösen ha a tesztelési intenzitás változik.

Az aktív, gyógyult és elhunyt esetek összege 710 közösen jelentett napból 704 napon pontosan egyezik a regisztrált esetszámmal. Hat napon eltérés van; a legnagyobb 2020. november 25-én 2 798 fő. Az adatokat nem módosítottuk utólag.

## A PanSim-futások

Az [I1-ábra](abrak/10_pansim_i1.png) egy futást, az első sorozat mind a tíz futását, valamint az átlag ± szórás sávot mutatja. A [modellmutatók ábrái](abrak/11_pansim_terheles_fertozes.png) a kórházi létszámot, napi és kumulatív fertőzést, valamint az aktív eseteket ábrázolják. Külön szerepelnek a [variánsok, halálozás és karantén](abrak/12_pansim_varians_halal_karanten.png), továbbá a [tesztek és tesztpozitivitás](abrak/13_pansim_tesztek.png).

A modell `NI` mezője napi új fertőzési esemény. Az egyes hullámok `NI`-összege osztható a népességgel, így megkapjuk a **100 lakosra jutó fertőzési események** számát. Ez nem az egyedi fertőzött személyek aránya: az újrafertőződések miatt 100 fölé is kerülhet. A 2. hullám eleje a szimuláció kezdete előtt van, a 2. sorozat pedig az 5. hullám vége előtt lezárul; ezeket a részleges hullámokat nem hasonlítjuk teljes hullámként.

## Modellhiba a kórházi terhelésen

A [közös ábrákon](abrak/14_modell_hivatalos_osszevetes.png) mindkét modell átlaggörbéje és szórássávja mellett a magyar idősor látható. A kumulatív fertőzés és halálozás [külön ábrán](abrak/15_kumulativ_novekmeny.png) a szimuláció kezdetétől vett növekményként szerepel, hogy az eltérő kezdőérték ne torzítson.

A kórházi hibát ugyanazon **486 jelentett napon**, 2020. szeptember 23. és 2022. május 2. között számoltuk. A nem jelentett napok interpolált kórházi értékei nem kerültek a hibaszámításba.

| Sorozat | MAE (fő) | RMSE (fő) | Átlagos eltérés (fő) |
| --- | ---: | ---: | ---: |
| 1. | 823,8 | 1 248,2 | +530,4 |
| 2. | 377,9 | 480,0 | −57,8 |

Ezen a mutatón és ezen az időszakon a 2. sorozat közelebb van a hivatalos kórházi adatokhoz. Az 1. sorozat átlagosan felül-, a 2. enyhén alulbecsli a terhelést. Ez nem jelenti azt, hogy a 2. sorozat minden más mutatóban is jobb. A szórássáv a futások közötti szórás, nem a megfigyelt adat körüli bizonytalanság vagy konfidenciaintervallum.

## Az MI használata

Az MI segített a feldolgozó, ábrázoló, notebook- és Dash-kód elkészítésében. A kimenetet a tényleges forrásfájlokkal ellenőriztük: 10–10 modellfutás, megfelelő oszlopok és napindex, az eredeti és becsült értékek szétválasztása, népességi skálázás, a modellfutásokon belüli mutatószámítás, valamint azonos napokon mért hiba. Az ellenőrzés során talált hat összegeltérést és az 1 fölötti tesztpozitivitási helyettesítő értéket dokumentáltuk.
