"""Step 8 - livelli dei gruppi scout e distanza dal gruppo più vicino per ogni esagono.

Fonti:
- data/manual/gruppi_scout_crlo.csv: gruppi della Zona Cremona-Lodi (indirizzi da
  lombardia.agesci.it/zona-cremona-lodi, coordinate dal feed nazionale AGESCI).
- data/raw/agesci/gruppi.xml: feed nazionale AGESCI (www.agesci.it/.../gruppi.xml.php) con
  nome e coordinate di ogni gruppo; usato per i gruppi delle zone vicine.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET

import geopandas as gpd
import numpy as np
import pandas as pd
import requests

from . import config, io

# Zona AGESCI approssimata dalla provincia, per i gruppi fuori dall'area di studio (solo etichetta)
ZONE_BY_PROVINCE = {
    "MI": "Milano / Promise (MI)", "BG": "Bergamo", "BS": "Brescia", "MN": "Mantova",
    "PV": "Pavia", "MB": "Monza e Brianza",
}
# Eccezioni note (titolo del gruppo nel feed AGESCI -> zona), dalle pagine di zona di lombardia.agesci.it
ZONE_OVERRIDES = {"OSTIANO 1": "Mantova"}  # Ostiano è in provincia di Cremona


def _fetch_xml(path, url: str) -> None:
    if path.exists():
        return
    print(f"  scarico {url}")
    r = requests.get(url, timeout=120, headers={"User-Agent": "mappa-scout-crlo/0.1"})
    r.raise_for_status()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)


def load_crlo_groups() -> gpd.GeoDataFrame:
    p = config.paths()
    df = pd.read_csv(p.manual / "gruppi_scout_crlo.csv", dtype=str).fillna("")
    df["latitudine"] = df["latitudine"].astype(float)
    df["longitudine"] = df["longitudine"].astype(float)
    df["indirizzo_completo"] = df.apply(
        lambda r: ", ".join(x for x in [r.indirizzo, f"{r.cap} {r.citta}".strip(), r.provincia, "Italia"] if x), axis=1
    )
    df["tipo"] = "gruppo_scout_agesci"
    df["query_geocoding_usata"] = ""  # coordinate dal feed AGESCI, non geocodificate
    df["url"] = df["sito_web"]
    df["comune"] = df["citta"]
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitudine, df.latitudine), crs="EPSG:4326")


def load_neighbour_groups(crlo: gpd.GeoDataFrame, area: gpd.GeoDataFrame, comuni: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    cfg = config.load()
    p = config.paths()
    xml_path = p.raw / "agesci" / "gruppi.xml"
    _fetch_xml(xml_path, cfg["sources"]["agesci_groups_xml"])
    recs = [m.attrib for m in ET.parse(xml_path).getroot()]
    df = pd.DataFrame(recs)
    df = df[~df["title"].str.startswith(("COM ", "C.Z."))]           # comitati di zona e regionali
    df = df[~df["title"].isin(crlo["titolo_agesci"])]
    g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lng.astype(float), df.lat.astype(float)), crs="EPSG:4326")
    g = g.to_crs(cfg["crs_work"])
    buf = area.union_all().buffer(cfg["study_area"]["neighbour_buffer_m"])
    g = g[g.within(buf)].copy()

    # Provincia dai comuni lombardi; i gruppi fuori dalla Lombardia sono a sud del Po (Emilia-Romagna)
    g = g.sjoin(comuni[["sigla", "comune", "geometry"]], how="left", predicate="within").drop(columns="index_right")
    g["provincia"] = g["sigla"].fillna("")
    g["nome"] = g["title"].str.title()
    g["citta"] = g["comune"].fillna("")
    g["zona"] = g["provincia"].map(ZONE_BY_PROVINCE).fillna("Emilia-Romagna")
    g["zona"] = g["title"].map(ZONE_OVERRIDES).fillna(g["zona"])
    for col in ["indirizzo", "cap", "email", "sito_web", "query_geocoding_usata"]:
        g[col] = ""
    g["indirizzo_completo"] = (g["citta"] + ", " + g["provincia"]).str.strip(", ")
    g["fonte"] = "AGESCI nazionale - gruppi.xml (nome e coordinate); zona stimata dalla provincia"
    g["tipo"] = "gruppo_scout_agesci_zona_vicina"
    g = g.to_crs("EPSG:4326")
    g["latitudine"] = g.geometry.y.round(6)
    g["longitudine"] = g.geometry.x.round(6)
    return g.sort_values("nome").reset_index(drop=True)


def nearest(hexes: gpd.GeoDataFrame, groups: gpd.GeoDataFrame) -> pd.DataFrame:
    cents = hexes.geometry.centroid
    pts = groups.to_crs(hexes.crs)
    cx, cy = cents.x.to_numpy()[:, None], cents.y.to_numpy()[:, None]
    d = np.hypot(cx - pts.geometry.x.to_numpy()[None, :], cy - pts.geometry.y.to_numpy()[None, :])
    i = d.argmin(axis=1)
    return pd.DataFrame(
        {"gruppo_scout_piu_vicino": pts["nome"].to_numpy()[i], "distanza_gruppo_scout_km": (d.min(axis=1) / 1000).round(2)},
        index=hexes.index,
    )


def run() -> None:
    area = io.load("study_area")
    comuni = io.load("comuni_lombardia")
    crlo = load_crlo_groups()
    vicini = load_neighbour_groups(crlo, area, comuni)
    print(f"  {len(crlo)} gruppi nella zona, {len(vicini)} gruppi nelle zone vicine")
    io.save(crlo, "gruppi_scout")
    io.save(vicini, "gruppi_scout_zone_vicine")

    h = io.load("hex_indices")
    all_groups = pd.concat([crlo[["nome", "geometry"]], vicini[["nome", "geometry"]]], ignore_index=True)
    all_groups = gpd.GeoDataFrame(all_groups, geometry="geometry", crs="EPSG:4326")
    h = h.join(nearest(h, all_groups))
    print(f"  distanza dal gruppo più vicino: mediana {io.it(h['distanza_gruppo_scout_km'].median(), '.1f')} km, massima {io.it(h['distanza_gruppo_scout_km'].max(), '.1f')} km")
    io.save(h, "hex_groups")
