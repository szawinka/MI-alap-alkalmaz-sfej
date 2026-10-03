"""A feladat nyilvános adatforrásainak letöltése helyi gyorsítótárba."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = PROJECT_ROOT / "adatok/gyorsitotar"
SHEETS_ID = "1e4VEZL1xvsALoOIq9V2SQuICeQrT5MtWfBm32ad7i8Q"
OFFICIAL_URLS = (
    f"https://docs.google.com/spreadsheets/d/{SHEETS_ID}/export?format=xlsx",
    "https://users.itk.ppke.hu/~regiszo/korona_hun.xlsx",
)
PANSIM_URL = "https://users.itk.ppke.hu/~regiszo/covid_data.zip"


def _valid_archive(path: Path, required: str | None = None) -> bool:
    try:
        with ZipFile(path) as archive:
            names = archive.namelist()
            return bool(names) and (required is None or required in names) and archive.testzip() is None
    except (BadZipFile, OSError):
        return False


def _download(urls: tuple[str, ...], destination: Path, required: str | None = None) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    for url in urls:
        temporary: Path | None = None
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0 COVID-study/1.0"})
            with urlopen(request, timeout=60) as response:
                with NamedTemporaryFile(dir=destination.parent, prefix="letoltes-", delete=False) as stream:
                    temporary = Path(stream.name)
                    while chunk := response.read(1024 * 1024):
                        stream.write(chunk)
            if not _valid_archive(temporary, required):
                raise ValueError("A válasz nem érvényes vagy hiányos XLSX/ZIP fájl.")
            checksum = hashlib.sha256(temporary.read_bytes()).hexdigest()
            temporary.replace(destination)
            metadata = {
                "forras_url": url,
                "letoltes_utc": datetime.now(timezone.utc).isoformat(),
                "sha256": checksum,
            }
            destination.with_suffix(destination.suffix + ".source.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            return destination
        except Exception as exc:
            errors.append(f"{url}: {exc}")
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    raise RuntimeError("Az online adatforrások nem érhetők el:\n" + "\n".join(errors))


def official_workbook(refresh: bool = False) -> Path:
    """Google Sheets-export, szükség esetén a notebook közvetlen XLSX-forrása."""
    path = CACHE_DIR / "korona_hun.xlsx"
    if path.exists() and not refresh:
        if not _valid_archive(path, "xl/workbook.xml"):
            raise ValueError(f"Sérült gyorsítótár: {path}. Frissítsd a letöltést.")
        return path
    return _download(OFFICIAL_URLS, path, required="xl/workbook.xml")


def pansim_archive(refresh: bool = False) -> Path:
    """A PanSim CSV-ket tartalmazó eredeti ZIP; a későbbi modellfeladatokhoz."""
    path = CACHE_DIR / "covid_data.zip"
    if path.exists() and not refresh:
        if not _valid_archive(path):
            raise ValueError(f"Sérült gyorsítótár: {path}. Frissítsd a letöltést.")
        return path
    return _download((PANSIM_URL,), path)
