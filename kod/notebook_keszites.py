"""Önálló Jupyter/Colab notebook készítése a projekt moduljaiból."""

from pathlib import Path

import nbformat as nbf

from forrasok import PROJECT_ROOT


DESTINATION = PROJECT_ROOT / "notebookok/COVID_teljes_megoldas.ipynb"


def build() -> Path:
    md = nbf.v4.new_markdown_cell
    code = nbf.v4.new_code_cell
    cells = [
        md("""# COVID-19 járványadatok és PanSim-modell – teljes megoldás

Az oktatói `CovidVisualization.ipynb` feladatváz saját, végigfuttatható megoldása. Helyi Jupyterben és Google Colabban is használható. Az első futás a feladatban megadott nyilvános URL-ekről tölti le a forrásadatokat.

Colabban válaszd a **Futtatás → Összes futtatása** menüpontot, majd görgess a notebook végére: ott jelenik meg a szűrhető webalkalmazás. A szükséges csomagokat az első kódcella telepíti, más fájlt nem kell feltölteni.

Források: [magyar COVID-tábla](https://docs.google.com/spreadsheets/d/1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q/edit), [PanSim ZIP](https://users.itk.ppke.hu/~regiszo/covid_data.zip), [PanSim mezők](https://github.com/khbence/pansim/blob/main/matlab/Readme/Compute_beta.txt)."""),
        code("""from pathlib import Path
import importlib.util, os, subprocess, sys
required = ['pandas', 'openpyxl', 'numpy', 'matplotlib', 'plotly', 'dash']
missing = [name for name in required if importlib.util.find_spec(name) is None]
if missing:
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
project = Path.cwd().parent if Path.cwd().name == 'notebookok' else Path.cwd()
os.chdir(project)
(project / 'kod').mkdir(parents=True, exist_ok=True)
(project / 'webalkalmazas/assets').mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(project / 'kod'))
print('Projekt:', project)"""),
        md("""## 1. Az adatforrások elérése

Az alábbi három kódcellában a projekt saját Python-moduljai láthatók. A notebook futás közben ezekből fájlokat hoz létre, ezért önmagában is megosztható. A letöltő elsőként a Google Sheets XLSX-exportot próbálja, majd az oktatói notebook közvetlen Excel-URL-jét. A letöltött fájlokat gyorsítótárban tárolja."""),
    ]
    for filename in ("forrasok.py", "elemzes.py", "abrak.py"):
        source = (PROJECT_ROOT / "kod" / filename).read_text(encoding="utf-8")
        cells.append(md(f"### `{filename}`"))
        cells.append(code(f"%%writefile {filename}\n" + source))
        cells.append(code(f"(project / '{filename}').replace(project / 'kod/{filename}') if (project / '{filename}').exists() else None"))
    cells.extend([
        md("""## 2. Magyar adatok: beolvasás és hiányzó napok

A `koronahun` lap 1030 napi dátumot tartalmaz. A hiányzó jelentés nem nulla esetet jelent. A kumulatív adatok köztes pontjait lineárisan becsüljük, majd ezek különbségéből számoljuk a napi értékeket. Az eredeti és becsült értékek külön oszlopban maradnak."""),
        code("""from forrasok import official_workbook, pansim_archive
from elemzes import load_official, load_simulation_runs, summarize_simulations, hospital_errors, wave_table, simulated_wave_infection_share, SCALE
print('Hivatalos fájl:', official_workbook())
official = load_official()
print('Időszak:', official.date.min().date(), '–', official.date.max().date())
print('Jelentett esetszámú napok:', int(official.confirmed_cumulative_is_reported.sum()))
print('Becsült köztes napok:', int((~official.confirmed_cumulative_is_reported).sum()))
display(official[['date','confirmed_cumulative_reported','confirmed_cumulative_estimated','new_cases_estimated']].head(12))"""),
        md("""## 3. PanSim: egy fájl, majd 10–10 futás

A szimuláció 2020. szeptember 23-án kezdődik. Az `index` a nap sorszáma; a másik CSV-sorszámot elhagyjuk. A létszámokat `9 730 000 / 179 500` tényezővel skálázzuk. A variánsarányok és a pozitivitási arány változatlanok maradnak."""),
        code("""print('PanSim fájl:', pansim_archive())
runs = load_simulation_runs()
print('Népességi szorzó:', round(SCALE, 4))
display(runs.groupby(['series','run']).size().unstack())
print('Oszlopok:', ', '.join(runs.columns[:52]))
display(runs.loc[(runs.series == 1) & (runs.run == 1), ['date','index','I1','hospital_agents','NI','D1','MUT0']].head())"""),
        md("""## 4. Átlag, szórás és ábrák

A származtatott mutatókat futásonként számoljuk, és utána vesszük a napi átlagot és mintaszórást. Az I1 ábra egy futást, mind a tízet, majd az átlag ± szórást mutatja. A többi 14 ábra lefedi a hivatalos adatokat, az öt hullámot és a modell összevetését."""),
        code("""from abrak import build_all
from IPython.display import Image, display
summary = summarize_simulations(runs)
paths = build_all()
print('Ábrák száma:', len(paths))
for path in paths:
    print(path.name)
    display(Image(filename=str(path), width=950))"""),
        md("""## 5. Öt hullám és modellhiba

A hullámhatárokat kézzel rögzítettük. A halálozási arány ábrája a 7 napos átlagú új halálesetek és a kórházi ápoltak számának hányadosa; nem a fertőzés valódi halálozási kockázata. A modellbeli `NI` napi fertőzési eseményeket jelöl; az újrafertőződés miatt a 100 lakosra jutó események száma akár 100 fölé kerülhet, és nem az egyedi fertőzött személyek aránya. A két modell kórházi hibáját ugyanazon jelentett napokon mérjük. A MAE az abszolút hiba átlaga, az RMSE a nagy hibákat erősebben bünteti."""),
        code("""waves = wave_table(official)
display(waves.groupby('wave').agg(kezdet=('date','min'), vege=('date','max'), korhazi_csucs=('hospital_estimated','max'), eset_csucs_7d=('new_cases_7d','max')))
display(simulated_wave_infection_share(runs).round({'events_mean':2, 'events_std':2}))
errors = hospital_errors(official, summary)
display(errors.round({'mae':1, 'rmse':1, 'bias':1}))"""),
        md("""## 6. Értelmezés és adatminőség

- A 1030 napból 723 napon szerepel jelentett összesített esetszám. A köztes napi értékek becslések.
- Hat jelentett napon az aktív, gyógyult és elhunyt esetek összege eltér a regisztrált esetszámtól; nem módosítottuk az eredeti adatot.
- Az `új esetek / új tesztek` hányados egy napon 1 fölé kerül. A számláló és a nevező definíciója vagy jelentési ideje eltérhet, ezért ez csak helyettesítő mutató.
- A második PanSim-sorozat kisebb kórházi MAE és RMSE értéket ad a közös értékelési időszakon. Ez nem bizonyítja, hogy minden mutatóban jobb.
- A harmadik hullám kórházi csúcsa magasabb, mint az ötödiké, miközben az ötödikben az új esetszám csúcsa nagyobb. Ezt a különbséget önmagában nem tulajdoníthatjuk kizárólag a variánsoknak.

### MI-használat

Az MI segített a Python-kód, az ábrák és a webalkalmazás elkészítésében. Az eredményt a tényleges oszlopnevekkel, a 10–10 modellfutás meglétével, a kumulatív adatok monotonitásával, az eredeti és becsült napok megkülönböztetésével, a népességi skálázással és az azonos dátumokon számított hibával ellenőriztük. A forrásadatok eltéréseit és a tesztpozitivitási anomáliát megőriztük."""),
    ])
    cells.extend([
        md("""## 7. Interaktív webalkalmazás

Az alábbi cellák a szűrhető Dash-felületet is létrehozzák. Az utolsó cella után megjelenik egy **„Interaktív oldal megnyitása új böngészőfülön”** hivatkozás, valamint a beágyazott oldal. Itt választható mutató és időszak, illetve összevethető a két modellsorozat. A felület addig érhető el, amíg a Colab futtatókörnyezete él."""),
        code("%%writefile webalkalmazas/app.py\n" + (PROJECT_ROOT / "webalkalmazas/app.py").read_text(encoding="utf-8")),
        code("%%writefile webalkalmazas/assets/style.css\n" + (PROJECT_ROOT / "webalkalmazas/assets/style.css").read_text(encoding="utf-8")),
        code("""try:
    from google.colab import output as colab_output
except ImportError:
    colab_output = None

from webalkalmazas.app import app, server

if colab_output is not None:
    from threading import Thread
    from urllib.request import urlopen
    from werkzeug.serving import make_server

    http_server = make_server('0.0.0.0', 0, server, threaded=True)
    port = http_server.server_port
    Thread(target=http_server.serve_forever, daemon=True).start()
    with urlopen(f'http://127.0.0.1:{port}/', timeout=30) as response:
        print('Interaktív oldal elindult:', response.status)
    try:
        from html import escape
        from IPython.display import HTML, display
        page_url = colab_output.eval_js(f'google.colab.kernel.proxyPort({port})')
        display(HTML(f'<p><a href="{escape(page_url, quote=True)}" target="_blank" rel="noopener noreferrer">Interaktív oldal megnyitása új böngészőfülön ↗</a></p>'))
    except Exception as error:
        print('Az új fül hivatkozása nem kérhető le:', error)
    colab_output.serve_kernel_port_as_iframe(port, height='900')
else:
    app.run(jupyter_mode='inline', jupyter_height=900, port=8051, debug=False)"""),
    ])
    notebook = nbf.v4.new_notebook(cells=cells, metadata={"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}})
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(notebook, DESTINATION)
    return DESTINATION


if __name__ == "__main__":
    print(build())
