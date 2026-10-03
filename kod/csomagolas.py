"""Nyers adat nélküli, Google Drive-on átadható ZIP-csomag készítése."""

from pathlib import Path
from shutil import copy2
from zipfile import ZIP_DEFLATED, ZipFile

from forrasok import PROJECT_ROOT


def package_files() -> list[Path]:
    files = [
        PROJECT_ROOT / "README.md",
        PROJECT_ROOT / "requirements.txt",
        PROJECT_ROOT / "requirements-web.txt",
        PROJECT_ROOT / ".python-version",
        PROJECT_ROOT / "render.yaml",
        PROJECT_ROOT / ".gitignore",
        PROJECT_ROOT / "dokumentacio/adatleltar.md",
        PROJECT_ROOT / "eredmenyek/jelentes.md",
        PROJECT_ROOT / "forras-notebook/CovidVisualization.ipynb",
    ]
    for folder, pattern in (("kod", "*.py"), ("tests", "*.py"), ("webalkalmazas", "*.py"), ("webalkalmazas/assets", "*.css"),
                            ("notebookok", "*.ipynb"), ("eredmenyek/abrak", "*.png")):
        files.extend(sorted((PROJECT_ROOT / folder).glob(pattern)))
    return files


def create_upload_folder() -> Path:
    """A GitHub webes feltöltéséhez rendezett, tömörítetlen mappa."""
    output = PROJECT_ROOT / "beadas/github-feltoltes"
    for path in package_files():
        target = output / path.relative_to(PROJECT_ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(path, target)
    return output


def create_package() -> Path:
    output = PROJECT_ROOT / "beadas/covid_projekt_beadas.zip"
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for path in package_files():
            archive.write(path, arcname=Path(PROJECT_ROOT.name) / path.relative_to(PROJECT_ROOT))
    return output


if __name__ == "__main__":
    print(create_upload_folder())
    print(create_package())
