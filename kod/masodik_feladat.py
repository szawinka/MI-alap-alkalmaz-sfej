"""Aktív, gyógyult és elhunyt esetek egymásra halmozott ábrája."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from forrasok import PROJECT_ROOT, official_workbook


OUTPUT_CSV = PROJECT_ROOT / "adatok/feldolgozott/esetek_allapot_szerint.csv"
OUTPUT_SVG = PROJECT_ROOT / "eredmenyek/abrak/esetek_allapot_szerint.svg"

COLUMNS = {
    "Dátum": "datum",
    "Regisztrált esetek száma": "regisztralt",
    "Aktív fertőzöttek száma": "aktiv",
    "Gyógyultak": "gyogyult",
    "Elhunytak": "elhunyt",
}


def prepare_status(source: Path | None = None) -> pd.DataFrame:
    data = pd.read_excel(source or official_workbook(), sheet_name="koronahun", usecols=list(COLUMNS))
    data = data.rename(columns=COLUMNS)
    data["datum"] = pd.to_datetime(data["datum"], errors="coerce")
    data = data.dropna(subset=["datum"]).sort_values("datum")
    if data["datum"].duplicated().any():
        raise ValueError("Többször előforduló dátum a forrásban.")
    for col in ("regisztralt", "aktiv", "gyogyult", "elhunyt"):
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.set_index("datum").asfreq("D")
    complete = data[["aktiv", "gyogyult", "elhunyt"]].notna().all(axis=1)
    if not complete.any():
        raise ValueError("Nincs olyan nap, amelyen mindhárom állapot ismert.")
    data = data.loc[complete.idxmax():].copy()
    data["jelentett_nap"] = data[["aktiv", "gyogyult", "elhunyt"]].notna().all(axis=1)
    data["egyeztetesi_elteres"] = data["regisztralt"] - data[["aktiv", "gyogyult", "elhunyt"]].sum(axis=1, min_count=3)
    for col in ("aktiv", "gyogyult", "elhunyt"):
        data[f"{col}_becsult"] = data[col].interpolate(method="time", limit_area="inside")
    if data[[f"{c}_becsult" for c in ("aktiv", "gyogyult", "elhunyt")]].isna().any().any():
        raise ValueError("Az egyik idősor végén nincs jelentett adat.")
    data["allapotok_osszege"] = data[["aktiv_becsult", "gyogyult_becsult", "elhunyt_becsult"]].sum(axis=1)
    return data.reset_index()


def plot_stacked_svg(data: pd.DataFrame, destination: Path = OUTPUT_SVG) -> None:
    width, height = 1200, 650
    left, right, top, bottom = 100, 45, 85, 125
    pw, ph = width - left - right, height - top - bottom
    maximum = float(data["allapotok_osszege"].max())
    n = len(data)

    def x(i: int) -> float:
        return left + i * pw / (n - 1)

    def y(v: float) -> float:
        return top + ph * (1 - v / maximum)

    levels = [
        data["aktiv_becsult"],
        data["aktiv_becsult"] + data["gyogyult_becsult"],
        data["allapotok_osszege"],
    ]
    lower = pd.Series(0.0, index=data.index)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Aktív, gyógyult és elhunyt COVID-19 esetek egymásra halmozva">',
        '<rect width="100%" height="100%" fill="#fff"/>',
        '<text x="100" y="42" font-family="Arial,sans-serif" font-size="26" font-weight="bold" fill="#172b4d">COVID-19 esetek állapot szerint</text>',
        '<text x="100" y="67" font-family="Arial,sans-serif" font-size="14" fill="#526273">Aktív esetek, gyógyultak és elhunytak – kumulatív állapotok, Magyarország</text>',
    ]
    for fraction in (0, 0.25, 0.5, 0.75, 1):
        yy = y(maximum * fraction)
        label = f"{maximum * fraction / 1_000_000:.1f} M".replace(".", ",")
        parts.append(f'<line x1="{left}" y1="{yy:.2f}" x2="{width-right}" y2="{yy:.2f}" stroke="#e4eaf1"/>')
        parts.append(f'<text x="{left-12}" y="{yy+5:.2f}" text-anchor="end" font-family="Arial,sans-serif" font-size="13" fill="#526273">{label}</text>')
    for upper, color in zip(levels, ("#f59e0b", "#168a80", "#5b638e")):
        upper_points = " ".join(f"{x(i):.2f},{y(float(v)):.2f}" for i, v in enumerate(upper))
        lower_points = " ".join(f"{x(i):.2f},{y(float(v)):.2f}" for i, v in reversed(list(enumerate(lower))))
        parts.append(f'<polygon points="{upper_points} {lower_points}" fill="{color}" opacity="0.92"/>')
        lower = upper
    for year in (2020, 2021, 2022):
        target = pd.Timestamp(year=year, month=7 if year == 2020 else 1, day=1)
        idx = int((target - data["datum"].iloc[0]).days)
        if 0 <= idx < n:
            xx = x(idx)
            parts.append(f'<text x="{xx:.2f}" y="{top+ph+30}" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#526273">{year}</text>')
    for xx, color, label in ((100, "#f59e0b", "Aktív"), (225, "#168a80", "Gyógyult"), (375, "#5b638e", "Elhunyt")):
        parts.append(f'<rect x="{xx}" y="582" width="14" height="14" fill="{color}"/><text x="{xx+22}" y="594" font-family="Arial,sans-serif" font-size="14" fill="#334155">{label}</text>')
    parts.extend([
        '<text x="100" y="625" font-family="Arial,sans-serif" font-size="12" fill="#64748b">Forrás: nyilvános Google Sheets, koronahun lap. Köztes napok: lineáris becslés. Hat forrásnapon az összeg eltér a regisztrált esetszámtól.</text>',
        '</svg>',
    ])
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    data = prepare_status()
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUTPUT_CSV, index=False, date_format="%Y-%m-%d", float_format="%.6f")
    plot_stacked_svg(data)
    print(f"Időszak: {data['datum'].min().date()} – {data['datum'].max().date()}")
    print(f"Jelentett napok mindhárom mezőben: {data['jelentett_nap'].sum()}")
    print(f"Eltérő összegű forrásnapok: {(data['egyeztetesi_elteres'].fillna(0) != 0).sum()}")
    print(f"Adatsor: {OUTPUT_CSV}")
    print(f"Ábra: {OUTPUT_SVG}")


if __name__ == "__main__":
    main()
