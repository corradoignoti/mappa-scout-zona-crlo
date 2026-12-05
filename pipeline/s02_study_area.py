"""Step 2 - sezioni di censimento, comuni e area di studio (Zona AGESCI Cremona-Lodi)."""
from __future__ import annotations

import geopandas as gpd
import pandas as pd

from . import config, io
from .schema import BASE21_VARS


def load_comuni_names() -> pd.DataFrame:
    path = config.paths().raw / "istat" / "Elenco-comuni-italiani.csv"
    df = pd.read_csv(path, sep=";", encoding="latin-1", dtype=str)
    df.columns = [c.replace("\n", " ").strip() for c in df.columns]
    code = next(c for c in df.columns if c.startswith("Codice Comune formato numerico"))
    name = next(c for c in df.columns if c.startswith("Denominazione in italiano"))
    sigla = next(c for c in df.columns if c.startswith("Sigla automobilistica"))
    return pd.DataFrame({"PRO_COM": df[code].astype(int), "comune": df[name], "sigla": df[sigla]})


def run() -> None:
    cfg = config.load()
    raw = config.paths().raw
    shp = raw / "istat" / "R03_21" / "SHP" / "R03_21_WGS84.shp"
    sez = gpd.read_file(shp, encoding="latin-1").to_crs(cfg["crs_work"])
    sez["geometry"] = sez.geometry.make_valid()

    names = load_comuni_names()
    comuni = sez.dissolve(by=["PRO_COM", "COD_UTS"], as_index=False)[["PRO_COM", "COD_UTS", "geometry"]]
    comuni = comuni.merge(names, on="PRO_COM", how="left")
    if comuni["comune"].isna().any():
        missing = comuni.loc[comuni["comune"].isna(), "PRO_COM"].tolist()
        print(f"  ATTENZIONE: {len(missing)} codici comunali senza nome nell'elenco ISTAT attuale: {missing[:10]}")
        comuni["comune"] = comuni["comune"].fillna(comuni["PRO_COM"].astype(str))
    # Sigla della provincia presa da un altro comune della stessa provincia (copre codici fusi o rinominati)
    comuni["sigla"] = comuni.groupby("COD_UTS")["sigla"].transform(lambda s: s.ffill().bfill())
    io.save(comuni, "comuni_lombardia")

    codes = cfg["study_area"]["province_codes"]
    sez = sez[sez["COD_UTS"].isin(codes)].copy()
    sez = sez[["SEZ21_ID", "PRO_COM", "COD_UTS", *BASE21_VARS, "geometry"]]
    io.save(sez, "sezioni")

    comuni_area = comuni[comuni["COD_UTS"].isin(codes)].copy()
    io.save(comuni_area, "comuni")

    area = gpd.GeoDataFrame({"name": [cfg["study_area"]["name"]]}, geometry=[comuni_area.union_all()], crs=cfg["crs_work"])
    print(f"  area di studio: {len(comuni_area)} comuni, {io.it(len(sez), ',')} sezioni, {io.it(area.area.iloc[0] / 1e6, ',.0f')} km²")
    io.save(area, "study_area")
