"""Step 1 - download delle fonti grezze (saltato se i file sono già presenti)."""
from __future__ import annotations

import zipfile
from pathlib import Path

import requests

from . import config

UA = {"User-Agent": "mappa-scout-crlo/0.1 (data pipeline)"}

FILES = {
    # chiave in config.sources -> (destinazione relativa, da estrarre?)
    "istat_sections_2023": ("istat/Dati_regionali_2023.zip", False),
    "istat_boundaries_2021": ("istat/R03_21.zip", True),
    "osm_extract": ("osm/nord-ovest-latest.osm.pbf", False),
    "agesci_groups_xml": ("agesci/gruppi.xml", False),
}
EXTRA = {
    "istat/Elenco-comuni-italiani.csv": "https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv",
}


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  già presente  {dest.name}")
        return
    print(f"  scarico       {url}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=300, headers=UA) as r:
        r.raise_for_status()
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
    tmp.rename(dest)


def extract_sections_2023(zip_path: Path) -> None:
    """Estrae dal pacchetto nazionale solo il file della Lombardia e il tracciato record."""
    out = zip_path.parent / "sezioni_2023"
    wanted = ("R03_Lombardia_2023_sezioni.xlsx", "TRACCIATO FILE REGIONALI.xlsx")
    if all((out / w).exists() for w in wanted):
        return
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for info in z.infolist():
            name = Path(info.filename).name
            if name in wanted:
                (out / name).write_bytes(z.read(info))


def run() -> None:
    cfg = config.load()
    raw = config.paths().raw
    for key, (rel, extract) in FILES.items():
        dest = raw / rel
        download(cfg["sources"][key], dest)
        if extract:
            out = dest.with_suffix("")
            if not out.exists():
                with zipfile.ZipFile(dest) as z:
                    z.extractall(out)
    extract_sections_2023(raw / FILES["istat_sections_2023"][0])
    for rel, url in EXTRA.items():
        download(url, raw / rel)
