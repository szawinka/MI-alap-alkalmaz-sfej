"""Az első COVID-feladat: jelentett és interpolált kumulatív esetszám."""

from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd

from forrasok import PROJECT_ROOT, official_workbook


OUTPUT_CSV = PROJECT_ROOT / "adatok/feldolgozott/regisztralt_esetek_naponta.csv"
OUTPUT_SVG = PROJECT_ROOT / "eredmenyek/abrak/regisztralt_esetek.svg"


def prepare_cases(source: Path | None = None) -> pd.DataFrame:
    """A teljes naptári idősor és a hiányzó napokra becsült esetszám."""
    data = pd.read_excel(
        source or official_workbook(),
        sheet_name="koronahun",
        usecols=["Dátum", "Regisztrált esetek száma"],
    )
    data = data.rename(
        columns={"Dátum": "datum", "Regisztrált esetek száma": "jelentett_esetek"}
    )
    data["datum"] = pd.to_datetime(data["datum"], errors="coerce")
    data = data.dropna(subset=["datum"]).sort_values("datum")
    if data["datum"].duplicated().any():
        raise ValueError("A forrás több sort tartalmaz ugyanahhoz a dátumhoz.")
    data["jelentett_esetek"] = pd.to_numeric(data["jelentett_esetek"], errors="coerce")
    data = data.set_index("datum").asfreq("D")
    data["becsult_nap"] = data["jelentett_esetek"].isna()
    data["regisztralt_esetek"] = data["jelentett_esetek"].interpolate(method="time", limit_area="inside")
    if data["regisztralt_esetek"].isna().any():
        raise ValueError("Az idősor elején vagy végén nincs jelentett érték; az interpoláció hiányos.")
    observed = data["jelentett_esetek"].dropna()
    if (observed.diff().dropna() < 0).any():
        raise ValueError("A kumulatív esetszám csökken; vizsgáld meg a forrás korrekcióit.")
    return data.reset_index()


def plot_svg(data: pd.DataFrame, destination: Path = OUTPUT_SVG) -> None:
    """Önálló SVG-ábra; nincs szükség külső rajzoló csomagra."""
    width, height = 1200, 640
    left, right, top, bottom = 100, 40, 85, 115
    pw, ph = width - left - right, height - top - bottom
    values = data["regisztralt_esetek"]
    max_value = float(values.max())
    n = len(data)

    def x(i: int) -> float:
        return left + i * pw / (n - 1)

    def y(v: float) -> float:
        return top + ph * (1 - v / max_value)

    path = " ".join(f"{'M' if i == 0 else 'L'}{x(i):.2f},{y(float(v)):.2f}" for i, v in enumerate(values))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="Regisztrált COVID-19 esetek Magyarországon, 2020–2022">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<text x="100" y="42" font-family="Arial,sans-serif" font-size="26" font-weight="bold" fill="#172b4d">Regisztrált COVID-19 esetek Magyarországon</text>',
        '<text x="100" y="67" font-family="Arial,sans-serif" font-size="14" fill="#526273">Jelentett kumulatív adatok és a köztes napok lineáris becslése</text>',
    ]
    for fraction in (0, 0.25, 0.5, 0.75, 1):
        yy = y(max_value * fraction)
        label = f"{max_value * fraction / 1_000_000:.1f} M".replace(".", ",")
        parts.append(f'<line x1="{left}" y1="{yy:.2f}" x2="{width-right}" y2="{yy:.2f}" stroke="#e4eaf1"/>')
        parts.append(f'<text x="{left-12}" y="{yy+5:.2f}" text-anchor="end" font-family="Arial,sans-serif" font-size="13" fill="#526273">{label}</text>')
    for year in (2020, 2021, 2022):
        target = pd.Timestamp(year=year, month=7 if year == 2020 else 1, day=1)
        idx = int((target - data["datum"].iloc[0]).days)
        if 0 <= idx < n:
            xx = x(idx)
            parts.append(f'<line x1="{xx:.2f}" y1="{top+ph}" x2="{xx:.2f}" y2="{top+ph+8}" stroke="#718096"/>')
            parts.append(f'<text x="{xx:.2f}" y="{top+ph+30}" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" fill="#526273">{year}</text>')
    parts.append(f'<path d="{path}" fill="none" stroke="#147d9c" stroke-width="2.7" stroke-linejoin="round"/>')
    observed = data.index[~data["becsult_nap"]]
    for i in observed:
        parts.append(f'<circle cx="{x(int(i)):.2f}" cy="{y(float(values.iloc[i])):.2f}" r="1.9" fill="#184a7a"/>')
    parts.extend([
        f'<line x1="{left}" y1="{top+ph}" x2="{width-right}" y2="{top+ph}" stroke="#718096"/>',
        '<circle cx="100" cy="590" r="4" fill="#184a7a"/><text x="112" y="595" font-family="Arial,sans-serif" font-size="13" fill="#334155">Jelentett adat</text>',
        '<line x1="260" y1="590" x2="295" y2="590" stroke="#147d9c" stroke-width="3"/><text x="304" y="595" font-family="Arial,sans-serif" font-size="13" fill="#334155">Köztes napokon becsült görbe</text>',
        '<text x="100" y="620" font-family="Arial,sans-serif" font-size="12" fill="#64748b">Forrás: a nyilvános Google Sheets korona_hun tábla, koronahun lap. A becsült értékek nem külön napi jelentések.</text>',
        '</svg>',
    ])
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(parts), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Opcionális helyi forrás; alapértelmezés: online adat.")
    parser.add_argument("--refresh", action="store_true", help="Online forrás ismételt letöltése.")
    args = parser.parse_args()
    if args.refresh and args.source is None:
        official_workbook(refresh=True)
    data = prepare_cases(args.source)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(OUTPUT_CSV, index=False, date_format="%Y-%m-%d", float_format="%.6f")
    plot_svg(data)
    print(f"Időszak: {data['datum'].min().date()} – {data['datum'].max().date()}")
    print(f"Jelentett napok: {(~data['becsult_nap']).sum()}; becsült napok: {data['becsult_nap'].sum()}")
    print(f"Adatsor: {OUTPUT_CSV}")
    print(f"Ábra: {OUTPUT_SVG}")


if __name__ == "__main__":
    main()
