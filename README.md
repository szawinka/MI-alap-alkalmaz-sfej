# Koronavírus adatok és PanSim-modell

## Futtatás online Google Colabban

[![Megnyitás Colabban](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/szawinka/MI-alap-alkalmaz-sfej/blob/main/notebookok/COVID_teljes_megoldas.ipynb)

A GitHubra feltöltött projektből nyisd meg a fenti hivatkozást, majd a Colabban válaszd a **Futtatás → Összes futtatása** menüpontot. A [`COVID_teljes_megoldas.ipynb`](notebookok/COVID_teljes_megoldas.ipynb) önálló notebook: telepíti a hiányzó Python-csomagokat, a feladat nyilvános URL-jeiről letölti az adatokat, elkészíti az elemzéseket és ábrákat, végül a notebook alján megjeleníti a **szűrhető, interaktív webalkalmazást**. Görgess a notebook végére a felülethez. Nem szükséges a projektet a saját gépen telepíteni, a README parancsait végrehajtani vagy adatfájlokat feltölteni. Az első futtatás internetkapcsolatot és néhány percet igényel. A Colabban megjelenő webalkalmazás csak addig él, amíg a notebook futtatókörnyezete aktív.

A [`COVID_teljes_megoldas_futtatva.ipynb`](notebookok/COVID_teljes_megoldas_futtatva.ipynb) az előre elmentett eredmények megtekintésére szolgál. Az újrafuttatáshoz a fenti, `COVID_teljes_megoldas.ipynb` fájlt használd. Mivel a GitHub-tároló privát, az oktatónak GitHub-hozzáférést kell adni hozzá; a Colab szükség esetén GitHub-engedélyezést is kérhet. Nyilvános tárolónál a hivatkozás bejelentkezés nélkül megnyitható.

A PPKE „MI alapú alkalmazásfejlesztés” konzultációs diasorának COVID-feladatára készült, helyben futtatható Python-projekt. Az oktatói `CovidVisualization.ipynb` feladatváz a `forras-notebook/` mappában található; a saját megoldás a `kod/`, `notebookok/` és `webalkalmazas/` mappákban van.

Az alkalmazás az első indításkor maga tölti le a nyilvános adatokat. **Nem kell hozzá külön XLSX- vagy CSV-fájlokat másolni.** A magyar adatokhoz először a [Google Sheets-tábla](https://docs.google.com/spreadsheets/d/1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q/edit) XLSX-exportját használja, szükség esetén az oktatói notebook [közvetlen Excel-linkjét](https://users.itk.ppke.hu/~regiszo/korona_hun.xlsx). A [PanSim ZIP](https://users.itk.ppke.hu/~regiszo/covid_data.zip) szintén automatikusan töltődik le. A letöltés helyi gyorsítótárba kerül; a forrás URL-je, időpontja és SHA-256 lenyomata metaadatfájlban szerepel. Az első indításhoz internetkapcsolat szükséges.

## Gyors indítás helyben

Python 3.12 vagy újabb ajánlott. A projekt gyökerében, Terminalból vagy az Xcode termináljából:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python webalkalmazas/app.py
```

Ezután nyisd meg a `http://127.0.0.1:8050` címet. A Dash-felületen a hivatalos mutatók, a két PanSim-sorozat és az öt hullám interaktívan vizsgálható. Az ábrák PNG-ként is letölthetők a grafikon eszköztárából.

A teljes, futási eredményekkel is elmentett notebook: [`notebookok/COVID_teljes_megoldas_futtatva.ipynb`](notebookok/COVID_teljes_megoldas_futtatva.ipynb). Újrafuttatáshoz:

```sh
python -m jupyter lab
```

A Jupyterben nyisd meg a `notebookok/COVID_teljes_megoldas.ipynb` fájlt, és futtasd a cellákat sorban. A notebook önálló: a saját Python-modulok kódját is tartalmazza, és az adatokat URL-ről tölti le. Colabban ugyanígy feltölthető vagy GitHubról megnyitható. A különálló, korábban elkészült 01-es és 02-es notebook is elérhető.

## Eredmények és felépítés

- [`eredmenyek/jelentes.md`](eredmenyek/jelentes.md): eredmények, számítások, korlátok és MI-használat.
- `eredmenyek/abrak/`: 15 exportált, feliratozott ábra.
- `kod/forrasok.py`: nyilvános adatok letöltése és forrásrögzítés.
- `kod/elemzes.py`: hivatalos és PanSim-adatok, mutatók, hullámok, hiba.
- `kod/abrak.py`: az összes statikus ábra és eredménytábla előállítása.
- `webalkalmazas/`: Plotly–Dash felület és stílus.
- `dokumentacio/adatleltar.md`: források és szerkezet.

Az összes statikus eredmény újra előállítható:

```sh
python kod/abrak.py
python -m unittest discover -s tests
```

A két régebbi részfeladat külön is futtatható `python kod/elso_feladat.py` és `python kod/masodik_feladat.py` paranccsal. Az elsőnél a `--refresh` kapcsoló újra letölti a hivatalos forrást.

## Megosztás

A [`beadas/covid_projekt_beadas.zip`](beadas/covid_projekt_beadas.zip) a kódot, a notebookokat, a dokumentációt és az elkészült ábrákat tartalmazza. A nyers adatokat és a helyi Python-környezetet kihagyja, mert a program szükség esetén automatikusan letölti az adatokat. A ZIP Google Drive-on megosztható; ugyanezek a forrásfájlok GitHub-repozitóriumba is feltölthetők. A `.gitignore` kizárja a letöltött adatokat és a virtuális környezetet.

## Értelmezési határok

A hiányzó napokon számolt értékek becslések. A tesztpozitivitási magyar mutató az új esetek és új mintavételek hányadosa, ezért nem tekinthető ellenőrzött laboratóriumi pozitivitásnak. A modell `NI` összegéből számolt 100 lakosra jutó fertőzési események száma újrafertőződés miatt 100 fölé is kerülhet; ez nem az egyedi fertőzött személyek aránya. A modellhiba a két sorozat közös, ténylegesen jelentett kórházi napjaira vonatkozik.
