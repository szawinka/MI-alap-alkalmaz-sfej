"""Helyben futó interaktív COVID-adatmegjelenítő."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html
from plotly.subplots import make_subplots


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kod"))
from elemzes import WAVES, hospital_errors, load_official, load_simulation_runs, summarize_simulations, wave_table  # noqa: E402
from forrasok import CACHE_DIR  # noqa: E402


official = load_official()
runs = load_simulation_runs()
model = summarize_simulations(runs)
errors = hospital_errors(official, model)
waves = wave_table(official)

SOURCE_META = CACHE_DIR / "korona_hun.xlsx.source.json"
source_info = json.loads(SOURCE_META.read_text(encoding="utf-8")) if SOURCE_META.exists() else {}

OFFICIAL_METRICS = {
    "confirmed_cumulative_estimated": ("Regisztrált esetek összesen", "Fő"),
    "new_cases_estimated": ("Új fertőzöttek", "Fő/nap"),
    "new_cases_7d": ("Új fertőzöttek, 7 napos átlag", "Fő/nap"),
    "active_estimated": ("Aktív fertőzöttek", "Fő"),
    "recovered_cumulative_estimated": ("Gyógyultak", "Fő"),
    "deaths_cumulative_estimated": ("Elhunytak összesen", "Fő"),
    "new_deaths_7d": ("Új elhunytak, 7 napos átlag", "Fő/nap"),
    "hospital_estimated": ("Kórházi ápoltak", "Fő"),
    "hospital_per_active": ("Kórházi ápoltak / aktív esetek", "Arány"),
    "quarantine_estimated": ("Házi karantén", "Fő"),
    "quarantine_per_active": ("Karantén / aktív esetek", "Arány"),
    "growth_factor": ("Növekedési faktor", "Arány"),
    "new_first_vaccinations_estimated": ("Új első oltások", "Fő/nap"),
    "new_second_vaccinations_estimated": ("Új második oltások", "Fő/nap"),
    "new_tests_7d": ("Tesztek, 7 napos átlag", "Teszt/nap"),
    "test_positivity_proxy": ("Új esetek / új tesztek", "Arány"),
}

MODEL_METRICS = {
    "hospital_scaled": ("Kórházi ápoltak", "Fő", "hospital_reported"),
    "new_cases_scaled": ("Napi új fertőzések", "Fő/nap", "new_cases_estimated"),
    "active_scaled": ("Aktív fertőzöttek", "Fő", "active_reported"),
    "new_deaths_scaled": ("Napi új halálozások", "Fő/nap", "new_deaths_estimated"),
    "tests_scaled": ("Napi tesztek", "Teszt/nap", "new_tests_estimated"),
    "cumulative_cases_scaled": ("Fertőzések növekménye 2020-09-23-tól", "Fő", "confirmed_cumulative_estimated"),
    "I1_scaled": ("I1 állapot", "Fő", None),
    "Q_scaled": ("Karanténban (Q)", "Fő", "quarantine_reported"),
    "QT_scaled": ("Beteg és karanténban (QT)", "Fő", None),
    "NQ_scaled": ("Beteg, nem karanténban (NQ)", "Fő", None),
    "test_positivity": ("Tesztpozitivitás", "Arány", "test_positivity_proxy"),
}

COLORS = {1: "#1683a2", 2: "#e38b40", "official": "#263449"}


def format_figure(fig: go.Figure, title: str, unit: str) -> go.Figure:
    fig.update_layout(
        title={"text": title, "font": {"size": 22}},
        template="plotly_white",
        font={"family": "Arial, sans-serif", "color": "#253348"},
        paper_bgcolor="white", plot_bgcolor="white",
        hovermode="x unified", margin={"l": 70, "r": 25, "t": 70, "b": 55},
        legend={"orientation": "h", "y": -0.2},
    )
    fig.update_yaxes(title_text=unit, rangemode="tozero", gridcolor="#e9eef3")
    fig.update_xaxes(gridcolor="#f3f5f8")
    return fig


def official_figure(metric: str, start: str | None = None, end: str | None = None) -> go.Figure:
    if metric not in OFFICIAL_METRICS:
        metric = "new_cases_7d"
    title, unit = OFFICIAL_METRICS[metric]
    part = official
    if start:
        part = part.loc[part.date >= start]
    if end:
        part = part.loc[part.date <= end]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=part.date, y=part[metric], mode="lines", name="Idősor", line={"color": "#1683a2", "width": 2.4}))
    reported_flag = metric.removesuffix("_estimated") + "_is_reported"
    if reported_flag in part and metric.endswith("_estimated"):
        observed = part.loc[part[reported_flag]]
        fig.add_trace(go.Scatter(x=observed.date, y=observed[metric], mode="markers", name="Jelentett nap", marker={"size": 4, "color": "#263449"}))
    if metric == "growth_factor":
        fig.add_hline(y=1, line_dash="dash", line_color="#bd4451", annotation_text="1,0")
    return format_figure(fig, title, unit)


def model_figure(metric: str, selected: list[int] | None) -> go.Figure:
    if metric not in MODEL_METRICS:
        metric = "hospital_scaled"
    title, unit, official_field = MODEL_METRICS[metric]
    fig = go.Figure()
    selected = selected or []
    for series in selected:
        part = model.loc[model.series == series]
        if part.empty:
            continue
        color = COLORS[series]
        mean = part[f"{metric}_mean"].to_numpy(dtype=float)
        std = part[f"{metric}_std"].fillna(0).to_numpy(dtype=float)
        dates = part.date
        fig.add_trace(go.Scatter(x=dates, y=np.maximum(0, mean-std), mode="lines", line={"width": 0}, hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=dates, y=mean+std, mode="lines", fill="tonexty", fillcolor="rgba(22,131,162,0.12)" if series == 1 else "rgba(227,139,64,0.12)", line={"width": 0}, name=f"{series}. sorozat szórása", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=dates, y=mean, mode="lines", line={"color": color, "width": 2.5}, name=f"{series}. sorozat átlaga"))
    if official_field:
        part = official.loc[official.date >= model.date.min(), ["date", official_field]].dropna().copy()
        if metric == "cumulative_cases_scaled":
            start_value = part.loc[part.date == model.date.min(), official_field]
            if not start_value.empty:
                part[official_field] = part[official_field] - start_value.iloc[0]
        fig.add_trace(go.Scatter(x=part.date, y=part[official_field], mode="lines", line={"color": COLORS["official"], "width": 2}, name="Hivatalos adat"))
    return format_figure(fig, title + " – modell és hivatalos adat", unit)


def wave_figure() -> go.Figure:
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.11,
                        subplot_titles=("Kórházi ápoltak", "Új elhunytak / kórházi ápoltak", "Tesztek, 7 napos átlag"))
    fields = ("hospital_estimated", "deaths_to_hospital", "new_tests_7d")
    palette = ("#1683a2", "#d49535", "#5b638e", "#58a377", "#c35e77")
    for i, (name, group) in enumerate(waves.groupby("wave", sort=False)):
        for row, field in enumerate(fields, 1):
            fig.add_trace(go.Scatter(x=group.day_in_wave, y=group[field], mode="lines", name=name,
                                     legendgroup=name, showlegend=row == 1, line={"color": palette[i], "width": 2}), row=row, col=1)
    fig.update_layout(height=850, template="plotly_white", hovermode="x unified", paper_bgcolor="white", plot_bgcolor="white",
                      title="Öt hullám egymásra vetítve", legend={"orientation": "h", "y": -0.07}, margin={"l": 70, "r": 20, "t": 75, "b": 70})
    fig.update_xaxes(title_text="Nap a hullám kezdetétől", row=3, col=1)
    return fig


def card(label: str, value: str) -> html.Div:
    return html.Div([html.Div(label, className="card-label"), html.Div(value, className="card-value")], className="card")


app = Dash(__name__, title="COVID-19 adatok és modell")
server = app.server
app.layout = html.Div([
    html.Header([
        html.Div("PPKE · MI alapú alkalmazásfejlesztés", className="eyebrow"),
        html.H1("Koronavírus adatok és modell"),
        html.P("Magyarországi járványadatok és két PanSim-szimulációs sorozat interaktív összevetése."),
    ], className="hero"),
    html.Main([
        html.Div([
            card("Jelentett országos napok", f"{int(official.confirmed_cumulative_is_reported.sum()):,}".replace(",", " ")),
            card("PanSim futások", "20"),
            card("Közös kórházi napok", str(int(errors.days.iloc[0]))),
            card("Legkisebb kórházi MAE", f"{errors.mae.min():.0f} fő"),
        ], className="cards"),
        dcc.Tabs(id="tabs", value="official", children=[
            dcc.Tab(label="Hivatalos adatok", value="official", children=[
                html.Div([
                    html.Div([html.Label("Mutató"), dcc.Dropdown(id="official-metric", options=[{"label": v[0], "value": k} for k, v in OFFICIAL_METRICS.items()], value="new_cases_7d", clearable=False)], className="control"),
                    html.Div([html.Label("Időszak"), dcc.DatePickerRange(id="official-range", start_date=str(official.date.min().date()), end_date=str(official.date.max().date()), display_format="YYYY-MM-DD")], className="control"),
                ], className="controls"),
                dcc.Graph(id="official-chart", config={"displaylogo": False, "toImageButtonOptions": {"format": "png"}}),
                html.P("A köztes napok becsült értékek. A jelentett és a becsült napokat a feldolgozott adatok külön jelölik.", className="note"),
            ]),
            dcc.Tab(label="PanSim és összevetés", value="model", children=[
                html.Div([
                    html.Div([html.Label("Mutató"), dcc.Dropdown(id="model-metric", options=[{"label": v[0], "value": k} for k, v in MODEL_METRICS.items()], value="hospital_scaled", clearable=False)], className="control"),
                    html.Div([html.Label("Sorozatok"), dcc.Checklist(id="model-series", options=[{"label": "1. sorozat", "value": 1}, {"label": "2. sorozat", "value": 2}], value=[1, 2], inline=True)], className="control"),
                ], className="controls"),
                dcc.Graph(id="model-chart", config={"displaylogo": False}),
                html.Div([html.H3("Kórházi terhelés hibája"), html.P("Azonos, ténylegesen jelentett napokon; kisebb érték jobb."),
                          html.Table([html.Thead(html.Tr([html.Th(x) for x in ("Sorozat", "Nap", "MAE", "RMSE", "Átlagos eltérés")])),
                                      html.Tbody([html.Tr([html.Td(f"{int(r.series)}."), html.Td(int(r.days)), html.Td(f"{r.mae:.0f}"), html.Td(f"{r.rmse:.0f}"), html.Td(f"{r.bias:+.0f}")]) for r in errors.itertuples()])], className="error-table")], className="panel"),
            ]),
            dcc.Tab(label="Öt hullám", value="waves", children=[
                dcc.Graph(figure=wave_figure(), config={"displaylogo": False}),
                html.Div([html.H3("Kijelölt időszakok"), html.Ul([html.Li(f"{name}: {start} – {end}") for name, start, end in WAVES]),
                          html.P("A halálozási arány itt a 7 napos átlagú napi új halálesetek és az adott napi kórházi ápoltak hányadosa. A hullámhatárokat kézzel jelöltük ki; a 2022. június utáni időszak nincs az öt hullám között.")], className="panel"),
            ]),
            dcc.Tab(label="Módszertan", value="method", children=[
                html.Div([html.H2("Hogyan készültek az ábrák?"),
                          html.P("A kumulatív magyar adatokat a jelentések között lineárisan interpoláljuk, majd ezek különbségéből becsülünk napi értékeket. A hiányzó nap nem nulla esetet jelent."),
                          html.P("A PanSim 179 500 ágensből áll. A létszámokat 9 730 000 fős magyar népességre skálázzuk; az arányokat változatlanul hagyjuk. Futásonként számoljuk a származtatott mutatókat, majd 10 futás napi átlagát és mintaszórását jelenítjük meg."),
                          html.P("A tesztpozitivitás hivatalos helyettesítő mutatója az új regisztrált esetek és az új mintavételek hányadosa. Ezek definíciója és jelentési ideje eltérhet, ezért nem tekintjük laboratóriumi pozitivitási aránynak."),
                          html.P("Kórházi modellhiba: MAE és RMSE ugyanazon 486 jelentett napon, 2020-09-23 és 2022-05-02 között."),
                          html.P(["Adatforrás: ", html.A("nyilvános magyar COVID-tábla", href=f"https://docs.google.com/spreadsheets/d/1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q/edit", target="_blank"), "; ", html.A("PanSim CSV-k", href="https://users.itk.ppke.hu/~regiszo/covid_data.zip", target="_blank"), "."]),
                          html.P(f"Helyi forrásmásolat: {source_info.get('letoltes_utc', 'nincs még letöltve')}", className="note")], className="panel methodology"),
            ]),
        ]),
    ], className="main"),
    html.Footer("PPKE · Koronavírus adatok és modell · helyben futó bemutató")
])


@app.callback(Output("official-chart", "figure"), Input("official-metric", "value"), Input("official-range", "start_date"), Input("official-range", "end_date"))
def update_official(metric: str, start: str, end: str) -> go.Figure:
    return official_figure(metric, start, end)


@app.callback(Output("model-chart", "figure"), Input("model-metric", "value"), Input("model-series", "value"))
def update_model(metric: str, selected: list[int]) -> go.Figure:
    return model_figure(metric, selected)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
