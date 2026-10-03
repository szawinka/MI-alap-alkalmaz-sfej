"""A konzultációs feladat összes statikus, bemutatható ábrája."""

from __future__ import annotations

import os
from pathlib import Path

from forrasok import PROJECT_ROOT

os.environ.setdefault("MPLCONFIGDIR", str(PROJECT_ROOT / ".cache/matplotlib"))
os.environ.setdefault("XDG_CACHE_HOME", str(PROJECT_ROOT / ".cache"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from elemzes import SCALE, WAVES, hospital_errors, load_official, load_simulation_runs, summarize_simulations, wave_table


FIGURES = PROJECT_ROOT / "eredmenyek/abrak"
OUTPUT = PROJECT_ROOT / "eredmenyek"
COLORS = {"official": "#172b4d", "one": "#147d9c", "two": "#e18731"}


def style(ax: plt.Axes, title: str, ylabel: str) -> None:
    ax.set_title(title, loc="left", fontsize=14, weight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.22)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="x", rotation=30)
    if ax.lines and isinstance(ax.lines[0].get_xdata()[0], (np.datetime64, pd.Timestamp)):
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=7))
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))


def save(fig: plt.Figure, name: str) -> Path:
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / f"{name}.png"
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def line(ax: plt.Axes, df: pd.DataFrame, field: str, label: str, color: str = COLORS["one"], **kwargs) -> None:
    ax.plot(df["date"], df[field], label=label, color=color, linewidth=1.8, **kwargs)


def official_figures(o: pd.DataFrame) -> list[Path]:
    paths: list[Path] = []
    fig, ax = plt.subplots(figsize=(11, 5))
    line(ax, o, "confirmed_cumulative_estimated", "Kumulatív regisztrált esetek")
    observed = o.loc[o.confirmed_cumulative_is_reported]
    ax.scatter(observed.date, observed.confirmed_cumulative_reported, s=3, color=COLORS["official"], label="Jelentett érték")
    style(ax, "Regisztrált esetek alakulása", "Fő")
    ax.legend(); paths.append(save(fig, "01_regisztralt_esetek"))

    fig, ax = plt.subplots(figsize=(11, 5))
    subset = o.dropna(subset=["active_estimated", "recovered_cumulative_estimated", "deaths_cumulative_estimated"])
    ax.stackplot(subset.date, subset.active_estimated, subset.recovered_cumulative_estimated, subset.deaths_cumulative_estimated,
                 labels=["Aktív", "Gyógyult", "Elhunyt"], colors=["#f4a340", "#168a80", "#5b638e"])
    style(ax, "Esetek állapot szerint", "Fő")
    ax.legend(loc="upper left"); paths.append(save(fig, "02_allapotok"))

    fig, ax = plt.subplots(figsize=(11, 5))
    line(ax, o, "new_cases_estimated", "Napi becslés", "#93b9c3")
    line(ax, o, "new_cases_7d", "7 napos átlag", COLORS["one"])
    style(ax, "Új fertőzések és 7 napos átlag", "Fő/nap")
    ax.legend(); paths.append(save(fig, "03_uj_fertozesek"))

    fig, axs = plt.subplots(2, 2, figsize=(13, 8), sharex=True)
    specs = [
        ("hospital_estimated", "Kórházi ápoltak", "Fő"),
        ("new_deaths_7d", "Új elhunytak 7 napos átlaga", "Fő/nap"),
        ("hospital_per_active", "Kórházi ápoltak / aktív esetek", "Arány"),
        ("deaths_per_hospital", "Új elhunytak / kórházi ápoltak", "Arány/nap"),
    ]
    for ax, (field, title, unit) in zip(axs.flat, specs):
        line(ax, o, field, title); style(ax, title, unit)
    fig.suptitle("Kórházi terhelés és halálozás", fontsize=16, weight="bold")
    paths.append(save(fig, "04_korhaz_halalozas"))

    fig, axs = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    line(axs[0], o, "quarantine_estimated", "Házi karantén")
    line(axs[1], o, "quarantine_per_active", "Karantén / aktív fertőzött")
    style(axs[0], "Hatósági házi karantén", "Fő")
    style(axs[1], "Karantén az aktív esetek arányában", "Arány")
    paths.append(save(fig, "05_karanten"))

    fig, ax = plt.subplots(figsize=(11, 5))
    line(ax, o, "growth_factor", "Növekedési faktor")
    ax.axhline(1, color="crimson", linestyle="--", label="1,0: változatlan szint")
    ax.set_ylim(0, min(4, np.nanpercentile(o.growth_factor, 99) * 1.2))
    style(ax, "Növekedési faktor (7 napos átlag / előző 7 nap)", "Arány")
    ax.legend(); paths.append(save(fig, "06_novekedesi_faktor"))

    fig, ax = plt.subplots(figsize=(11, 5))
    line(ax, o, "new_first_vaccinations_estimated", "Első oltás", COLORS["one"])
    line(ax, o, "new_second_vaccinations_estimated", "Második oltás", COLORS["two"])
    style(ax, "Új első és második oltások becsült napi száma", "Fő/nap")
    ax.legend(); paths.append(save(fig, "07_oltasok"))

    fig, axs = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    line(axs[0], o, "new_tests_estimated", "Napi tesztek", "#93b9c3")
    line(axs[0], o, "new_tests_7d", "7 napos átlag")
    line(axs[1], o, "test_positivity_proxy", "Új esetek / új tesztek")
    style(axs[0], "Tesztek száma", "Teszt/nap")
    style(axs[1], "Becsült tesztpozitivitási helyettesítő mutató", "Arány")
    axs[0].legend(); paths.append(save(fig, "08_tesztek_pozitivitas"))

    w = wave_table(o)
    fig, axs = plt.subplots(3, 1, figsize=(11, 11), sharex=True)
    specs = [
        ("hospital_estimated", "Kórházi ápoltak", "Fő"),
        ("deaths_to_hospital", "Új elhunytak 7 napos átlaga / kórházi ápoltak", "Arány/nap"),
        ("new_tests_7d", "Tesztek 7 napos átlaga", "Teszt/nap"),
    ]
    for wave, group in w.groupby("wave", sort=False):
        for ax, (field, _, _) in zip(axs, specs):
            ax.plot(group.day_in_wave, group[field], linewidth=1.7, label=wave)
    for ax, (_, title, unit) in zip(axs, specs):
        style(ax, title, unit)
    axs[0].legend(ncol=3, fontsize=9)
    axs[-1].set_xlabel("Nap a hullám kezdetétől")
    fig.suptitle("Öt kézzel kijelölt hullám összevetése", fontsize=16, weight="bold")
    paths.append(save(fig, "09_ot_hullam"))
    return paths


def model_band(ax: plt.Axes, df: pd.DataFrame, metric: str, color: str, label: str) -> None:
    mean = df[f"{metric}_mean"].to_numpy(dtype=float)
    std = df[f"{metric}_std"].fillna(0).to_numpy(dtype=float)
    dates = df.date.to_numpy()
    ax.plot(dates, mean, color=color, linewidth=2, label=label)
    ax.fill_between(dates, np.maximum(0, mean - std), mean + std, color=color, alpha=0.16)


def model_figures(runs: pd.DataFrame, summary: pd.DataFrame, o: pd.DataFrame) -> list[Path]:
    paths: list[Path] = []
    first_runs = runs.loc[runs.series == 1]
    first = summary.loc[summary.series == 1]
    second = summary.loc[summary.series == 2]

    fig, axs = plt.subplots(3, 1, figsize=(12, 11), sharex=True)
    one_run = first_runs.loc[first_runs.run == 1]
    axs[0].plot(one_run.date, one_run.I1_scaled, color=COLORS["one"])
    for _, run in first_runs.groupby("run"):
        axs[1].plot(run.date, run.I1_scaled, alpha=0.5, linewidth=1)
    model_band(axs[2], first, "I1_scaled", COLORS["one"], "Átlag ± szórás")
    for ax, title in zip(axs, ["Egy futás I1 görbéje", "Mind a tíz I1 futás", "I1 átlag és szórás"]):
        style(ax, title, "Fő, országos skála")
    axs[2].legend(); paths.append(save(fig, "10_pansim_i1"))

    groups = [
        ("hospital_scaled", "Kórházi ápoltak", "Fő"),
        ("new_cases_scaled", "Napi új fertőzések", "Fő/nap"),
        ("cumulative_cases_scaled", "Kumulatív fertőzések a szimuláció kezdete óta", "Fő"),
        ("active_scaled", "Aktív fertőzöttek", "Fő"),
    ]
    fig, axs = plt.subplots(2, 2, figsize=(14, 9))
    for ax, (metric, title, unit) in zip(axs.flat, groups):
        model_band(ax, first, metric, COLORS["one"], "1. sorozat")
        model_band(ax, second, metric, COLORS["two"], "2. sorozat")
        style(ax, title, unit)
    axs[0, 0].legend(); paths.append(save(fig, "11_pansim_terheles_fertozes"))

    fig, axs = plt.subplots(2, 2, figsize=(14, 9))
    for i in range(6):
        axs[0, 0].plot(first.date, first[f"variant_{i}_share_mean"], label=f"MUT{i}")
    style(axs[0, 0], "Variánsok aránya, 1. sorozat", "Arány")
    axs[0, 0].legend(ncol=3, fontsize=8)
    model_band(axs[0, 1], first, "deaths_cumulative_scaled", COLORS["one"], "1. sorozat")
    model_band(axs[0, 1], second, "deaths_cumulative_scaled", COLORS["two"], "2. sorozat")
    style(axs[0, 1], "Kumulatív halálozás", "Fő")
    model_band(axs[1, 0], first, "new_deaths_scaled", COLORS["one"], "1. sorozat")
    model_band(axs[1, 0], second, "new_deaths_scaled", COLORS["two"], "2. sorozat")
    style(axs[1, 0], "Napi új halálozás", "Fő/nap")
    for field, label in (("Q_scaled_mean", "Karanténban"), ("QT_scaled_mean", "Beteg és karanténban"), ("NQ_scaled_mean", "Beteg, nem karanténban")):
        axs[1, 1].plot(first.date, first[field], label=label)
    style(axs[1, 1], "Karantén és beteg státusz, 1. sorozat", "Fő")
    axs[1, 1].legend(fontsize=8)
    paths.append(save(fig, "12_pansim_varians_halal_karanten"))

    fig, axs = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    for df, color, label in ((first, COLORS["one"], "1. sorozat"), (second, COLORS["two"], "2. sorozat")):
        model_band(axs[0], df, "tests_scaled", color, label)
        axs[1].plot(df.date, df.test_positivity_mean, color=color, label=label)
    style(axs[0], "Modell szerinti tesztek", "Teszt/nap")
    style(axs[1], "Modell szerinti tesztpozitivitás", "Arány")
    axs[0].legend(); paths.append(save(fig, "13_pansim_tesztek"))

    fig, axs = plt.subplots(2, 2, figsize=(14, 9))
    comparisons = [
        ("hospital_scaled", "hospital_reported", "Kórházi ápoltak", "Fő"),
        ("new_cases_scaled", "new_cases_estimated", "Napi új fertőzések", "Fő/nap"),
        ("active_scaled", "active_reported", "Aktív fertőzöttek", "Fő"),
        ("tests_scaled", "new_tests_estimated", "Napi tesztek", "Teszt/nap"),
    ]
    for ax, (metric, observed, title, unit) in zip(axs.flat, comparisons):
        model_band(ax, first, metric, COLORS["one"], "1. sorozat ± szórás")
        model_band(ax, second, metric, COLORS["two"], "2. sorozat ± szórás")
        ax.plot(o.date, o[observed], color=COLORS["official"], linewidth=1.5, label="Hivatalos adat")
        ax.set_xlim(first.date.min(), min(second.date.max(), o.date.max()))
        style(ax, title, unit)
    axs[0, 0].legend(fontsize=8); paths.append(save(fig, "14_modell_hivatalos_osszevetes"))

    fig, axs = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    official_period = o.loc[o.date >= first.date.min()].copy()
    base_cases = official_period.confirmed_cumulative_estimated.iloc[0]
    base_deaths = official_period.deaths_cumulative_estimated.iloc[0]
    axs[0].plot(official_period.date, official_period.confirmed_cumulative_estimated - base_cases,
                color=COLORS["official"], label="Hivatalos növekmény")
    axs[1].plot(official_period.date, official_period.deaths_cumulative_estimated - base_deaths,
                color=COLORS["official"], label="Hivatalos növekmény")
    for df, color, label in ((first, COLORS["one"], "1. sorozat"), (second, COLORS["two"], "2. sorozat")):
        axs[0].plot(df.date, df.cumulative_cases_scaled_mean, color=color, label=label)
        axs[1].plot(df.date, df.deaths_cumulative_scaled_mean - df.deaths_cumulative_scaled_mean.iloc[0], color=color, label=label)
    for ax, title in zip(axs, ["Fertőzések növekménye 2020-09-23-tól", "Halálozások növekménye 2020-09-23-tól"]):
        ax.set_xlim(first.date.min(), min(second.date.max(), o.date.max()))
        style(ax, title, "Fő")
    axs[0].legend(); paths.append(save(fig, "15_kumulativ_novekmeny"))
    return paths


def build_all() -> list[Path]:
    o = load_official()
    runs = load_simulation_runs()
    summary = summarize_simulations(runs)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    o.to_csv(OUTPUT / "hivatalos_napi_adatok.csv", index=False)
    summary.to_csv(OUTPUT / "pansim_atlag_szoras.csv", index=False)
    errors = hospital_errors(o, summary)
    errors.to_csv(OUTPUT / "korhazi_modellhiba.csv", index=False)
    paths = official_figures(o) + model_figures(runs, summary, o)
    print(f"{len(paths)} ábra készült; hibamutatók:\n{errors.to_string(index=False)}")
    return paths


if __name__ == "__main__":
    build_all()
