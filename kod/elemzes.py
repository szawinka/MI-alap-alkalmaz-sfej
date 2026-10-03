"""A COVID-feladat közös, újrafuttatható adatfeldolgozó függvényei."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd

from forrasok import official_workbook, pansim_archive


SIM_START = pd.Timestamp("2020-09-23")
SIM_POPULATION = 179_500
HUNGARY_POPULATION = 9_730_000
SCALE = HUNGARY_POPULATION / SIM_POPULATION

OFFICIAL_COLUMNS = {
    "Dátum": "date",
    "Regisztrált esetek száma": "confirmed_cumulative_reported",
    "Új esetek száma": "new_cases_reported",
    "Elhunytak": "deaths_cumulative_reported",
    "Gyógyultak": "recovered_cumulative_reported",
    "Mintavétel száma": "tests_cumulative_reported",
    "Aktív fertőzöttek száma": "active_reported",
    "Hatósági házi karantén": "quarantine_reported",
    "Kórházi ápoltak száma": "hospital_reported",
    "Beoltottak száma Magyarországon": "vaccinated_first_cumulative_reported",
    "Második oltás": "vaccinated_second_cumulative_reported",
}

WAVES = (
    ("1. hullám", "2020-03-04", "2020-07-31"),
    ("2. hullám", "2020-08-01", "2021-01-24"),
    ("3. hullám", "2021-01-25", "2021-06-30"),
    ("4. hullám", "2021-07-01", "2021-12-25"),
    ("5. hullám", "2021-12-26", "2022-05-31"),
)


def safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    return numerator.div(denominator.where(denominator > 0))


def load_official(source: Path | None = None) -> pd.DataFrame:
    """Országos napi idősor, jelentett és interpolált értékek megkülönböztetésével."""
    raw = pd.read_excel(source or official_workbook(), sheet_name="koronahun", usecols=list(OFFICIAL_COLUMNS))
    data = raw.rename(columns=OFFICIAL_COLUMNS)
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data = data.dropna(subset=["date"]).sort_values("date")
    if data["date"].duplicated().any():
        raise ValueError("Duplikált dátum a hivatalos adatokban.")
    for col in OFFICIAL_COLUMNS.values():
        if col != "date":
            data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.set_index("date").asfreq("D")

    cumulative = (
        "confirmed_cumulative", "deaths_cumulative", "recovered_cumulative",
        "tests_cumulative", "vaccinated_first_cumulative", "vaccinated_second_cumulative",
    )
    states = ("active", "quarantine", "hospital")
    for name in cumulative + states:
        reported = data[f"{name}_reported"]
        data[f"{name}_estimated"] = reported.interpolate(method="time", limit_area="inside")
        data[f"{name}_is_reported"] = reported.notna()
    for name in cumulative:
        observed = data[f"{name}_reported"].dropna()
        if (observed.diff().dropna() < 0).any():
            raise ValueError(f"Csökkenő kumulatív forrásadat: {name}")

    for name, cumulative_name in (
        ("new_cases", "confirmed_cumulative"),
        ("new_deaths", "deaths_cumulative"),
        ("new_tests", "tests_cumulative"),
        ("new_first_vaccinations", "vaccinated_first_cumulative"),
        ("new_second_vaccinations", "vaccinated_second_cumulative"),
    ):
        data[f"{name}_estimated"] = data[f"{cumulative_name}_estimated"].diff()
    data.loc[data.index[0], "new_cases_estimated"] = data.loc[data.index[0], "confirmed_cumulative_estimated"]
    data["new_cases_7d"] = data["new_cases_estimated"].rolling(7, min_periods=7).mean()
    data["new_deaths_7d"] = data["new_deaths_estimated"].rolling(7, min_periods=7).mean()
    data["new_tests_7d"] = data["new_tests_estimated"].rolling(7, min_periods=7).mean()
    data["growth_factor"] = safe_ratio(data["new_cases_7d"], data["new_cases_7d"].shift(7))
    data["hospital_per_active"] = safe_ratio(data["hospital_estimated"], data["active_estimated"])
    data["deaths_per_hospital"] = safe_ratio(data["new_deaths_7d"], data["hospital_estimated"])
    data["quarantine_per_active"] = safe_ratio(data["quarantine_estimated"], data["active_estimated"])
    data["test_positivity_proxy"] = safe_ratio(data["new_cases_estimated"], data["new_tests_estimated"])
    return data.reset_index()


def load_simulation_runs(archive_path: Path | None = None) -> pd.DataFrame:
    """Mindkét sorozat tíz CSV-jének beolvasása, futásonként származtatott mezőkkel."""
    path = archive_path or pansim_archive()
    frames: list[pd.DataFrame] = []
    pattern = re.compile(r"(?:^|/)series_([12])_(\d+)\.csv$")
    with ZipFile(path) as archive:
        members = [(name, pattern.search(name)) for name in archive.namelist()]
        members = [(name, match) for name, match in members if match]
        for name, match in sorted(members, key=lambda item: (int(item[1][1]), int(item[1][2]))):
            data = pd.read_csv(BytesIO(archive.read(name)))
            if "Unnamed: 0" in data:
                data = data.drop(columns="Unnamed: 0")
            required = {"index", "E", "I1", "I2", "I3", "I4", "I5_h", "I6_h", "R_h", "NI", "D1", "T", "P1", "P2", "Q", "QT", "NQ"} | {f"MUT{i}" for i in range(6)}
            missing = required - set(data)
            if missing:
                raise ValueError(f"Hiányzó modellmezők a(z) {name} fájlban: {sorted(missing)}")
            if not np.array_equal(data["index"].to_numpy(), np.arange(len(data))):
                raise ValueError(f"Nem napi, nullától induló modellindex: {name}")
            data.insert(0, "series", int(match[1]))
            data.insert(1, "run", int(match[2]))
            data.insert(2, "date", SIM_START + pd.to_timedelta(data["index"], unit="D"))
            data["hospital_agents"] = data["I5_h"] + data["I6_h"] + data["R_h"]
            data["active_agents"] = data[["E", "I1", "I2", "I3", "I4", "I5_h", "I6_h"]].sum(axis=1)
            data["new_cases_agents"] = data["NI"]
            data["cumulative_cases_agents"] = data["NI"].cumsum()
            data["deaths_cumulative_agents"] = data["D1"]
            data["new_deaths_agents"] = data["D1"].diff()
            data["tests_agents"] = data["T"] + data["P2"]
            data["positive_tests_agents"] = data["P1"] + data["P2"]
            data["test_positivity"] = safe_ratio(data["positive_tests_agents"], data["tests_agents"])
            for name2 in ("I1", "hospital", "active", "new_cases", "cumulative_cases", "deaths_cumulative", "new_deaths", "tests", "positive_tests"):
                source_name = "I1" if name2 == "I1" else f"{name2}_agents"
                data[f"{name2}_scaled"] = data[source_name] * SCALE
            for name2 in ("Q", "QT", "NQ"):
                data[f"{name2}_scaled"] = data[name2] * SCALE
            for i in range(6):
                data[f"variant_{i}_share"] = data[f"MUT{i}"] / 100
            frames.append(data)
    counts = pd.Series([frame[["series", "run"]].iloc[0].tolist()[0] for frame in frames]).value_counts().to_dict()
    if counts != {1: 10, 2: 10}:
        raise ValueError(f"A két sorozat futásszáma nem 10-10: {counts}")
    return pd.concat(frames, ignore_index=True)


def summarize_simulations(runs: pd.DataFrame) -> pd.DataFrame:
    """Napi átlag és mintaszórás, futásonként már kiszámolt mutatókból."""
    excluded = {"index", "series", "run", "date"}
    numeric = [c for c in runs.select_dtypes(include="number").columns if c not in excluded]
    summary = runs.groupby(["series", "date"], sort=True)[numeric].agg(["mean", "std"])
    summary.columns = [f"{metric}_{stat}" for metric, stat in summary.columns]
    return summary.reset_index()


def hospital_errors(official: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    """Mindkét modell hibája ugyanazon, jelentett kórházi napokon."""
    first = summary.loc[summary.series == 1, ["date", "hospital_scaled_mean"]].rename(columns={"hospital_scaled_mean": "series_1"})
    second = summary.loc[summary.series == 2, ["date", "hospital_scaled_mean"]].rename(columns={"hospital_scaled_mean": "series_2"})
    observed = official.loc[official.hospital_is_reported, ["date", "hospital_reported"]]
    joined = observed.merge(first, on="date").merge(second, on="date")
    if joined.empty:
        raise ValueError("Nincs közös jelentett kórházi nap.")
    records = []
    for series in (1, 2):
        residual = joined[f"series_{series}"] - joined["hospital_reported"]
        records.append({
            "series": series,
            "days": len(joined),
            "start": joined.date.min(),
            "end": joined.date.max(),
            "mae": residual.abs().mean(),
            "rmse": np.sqrt(np.square(residual).mean()),
            "bias": residual.mean(),
        })
    return pd.DataFrame.from_records(records)


def wave_table(official: pd.DataFrame) -> pd.DataFrame:
    """Az öt, kézzel kijelölt hullám közös napindexszel és három mutatóval."""
    frames = []
    for name, begin, end in WAVES:
        part = official.loc[(official.date >= begin) & (official.date <= end)].copy()
        part.insert(0, "wave", name)
        part.insert(1, "day_in_wave", np.arange(len(part)))
        part["deaths_to_hospital"] = safe_ratio(part["new_deaths_7d"], part["hospital_estimated"])
        frames.append(part)
    return pd.concat(frames, ignore_index=True)


def simulated_wave_infection_share(runs: pd.DataFrame) -> pd.DataFrame:
    """NI-események 100 lakosra; az újrafertőződés miatt nem egyedi személyek aránya."""
    records = []
    for wave, begin, end in WAVES:
        expected_days = (pd.Timestamp(end) - pd.Timestamp(begin)).days + 1
        for (series, run), group in runs.groupby(["series", "run"]):
            part = group.loc[(group.date >= begin) & (group.date <= end)]
            if part.empty:
                continue
            records.append({
                "wave": wave,
                "series": series,
                "run": run,
                "covered_days": len(part),
                "wave_days": expected_days,
                "events_per_100_residents": part.new_cases_agents.sum() / SIM_POPULATION * 100,
            })
    data = pd.DataFrame.from_records(records)
    if data.empty:
        return data
    result = data.groupby(["wave", "series"], sort=False).agg(
        covered_days=("covered_days", "first"),
        wave_days=("wave_days", "first"),
        events_mean=("events_per_100_residents", "mean"),
        events_std=("events_per_100_residents", "std"),
    ).reset_index()
    result["complete_wave"] = result.covered_days.eq(result.wave_days)
    return result
