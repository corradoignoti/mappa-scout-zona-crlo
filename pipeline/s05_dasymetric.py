"""Step 5 - ripartizione dasimetrica dei conteggi delle sezioni di censimento sugli esagoni.

I conteggi di ogni sezione vengono divisi tra gli esagoni in proporzione alla superficie degli
edifici OSM che la sezione ha in ciascun esagono. Ogni edificio viene assegnato per intero a una
sezione e a un esagono tramite il suo punto rappresentativo: con esagoni di 375 m l'errore è
trascurabile ed è molto più veloce di un overlay a tre livelli. Le sezioni senza edifici
utilizzabili ricadono sull'esagono che contiene il punto rappresentativo della sezione.
"""
from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd

from . import config, io
from .schema import BASE21_VARS, SECTION_VARS


def load_section_data(procom: set[int]) -> pd.DataFrame:
    raw = config.paths().raw / "istat" / "sezioni_2023"
    cache = config.paths().interim / "sezioni_2023_dati.parquet"
    if cache.exists():
        df = pd.read_parquet(cache)
    else:
        xlsx = raw / "R03_Lombardia_2023_sezioni.xlsx"
        print(f"  lettura di {xlsx.name} (una sola volta, poi in cache)")
        df = pd.read_excel(xlsx, engine="calamine")
        df.to_parquet(cache)
    df = df[df["PROCOM"].astype(int).isin(procom)].copy()
    df["SEZ21_ID"] = df["SEZ21_ID"].astype("int64")
    for v in SECTION_VARS:
        df[v] = pd.to_numeric(df[v], errors="coerce").fillna(0.0)
    return df[["SEZ21_ID", "PROCOM", *SECTION_VARS]]


def section_hex_weights(sez: gpd.GeoDataFrame, grid: gpd.GeoDataFrame, bld: gpd.GeoDataFrame) -> pd.DataFrame:
    """Restituisce (SEZ21_ID, hex_id, weight, method) con pesi che sommano a 1 per sezione."""
    pts = bld.copy()
    pts["geometry"] = bld.geometry.representative_point()
    pts = pts.sjoin(sez[["SEZ21_ID", "geometry"]], predicate="within", how="inner").drop(columns="index_right")
    pts = pts.sjoin(grid[["hex_id", "geometry"]], predicate="within", how="inner").drop(columns="index_right")
    w = pts.groupby(["SEZ21_ID", "hex_id"], as_index=False)["area_m2"].sum()
    w["weight"] = w["area_m2"] / w.groupby("SEZ21_ID")["area_m2"].transform("sum")
    w["method"] = "edifici"

    # Ripiego: sezioni senza edifici utilizzabili -> punto rappresentativo
    rest = sez[~sez["SEZ21_ID"].isin(w["SEZ21_ID"])].copy()
    rest["geometry"] = rest.geometry.representative_point()
    fb = rest.sjoin(grid[["hex_id", "geometry"]], predicate="within", how="left")
    # Punti che non cadono in nessun esagono (ritagliato): si usa l'esagono più vicino
    lost = fb["hex_id"].isna()
    if lost.any():
        near = gpd.sjoin_nearest(rest.loc[fb.index[lost], ["SEZ21_ID", "geometry"]], grid[["hex_id", "geometry"]])
        fb.loc[lost, "hex_id"] = near["hex_id"].to_numpy()
    fb = fb[["SEZ21_ID", "hex_id"]].assign(weight=1.0, method="punto_rappresentativo")
    return pd.concat([w[["SEZ21_ID", "hex_id", "weight", "method"]], fb], ignore_index=True)


def run() -> None:
    sez = io.load("sezioni")
    grid = io.load("grid")
    bld = io.load("buildings")

    data = load_section_data(set(sez["PRO_COM"].astype(int)))
    no_geom = ~data["SEZ21_ID"].isin(sez["SEZ21_ID"])
    if no_geom.any():
        print(f"  ATTENZIONE: {int(no_geom.sum())} sezioni con dati ma senza confine 2021 "
              f"({io.it(data.loc[no_geom, 'P1'].sum(), ',.0f')} residenti) - assegnate alla sezione più popolosa del comune")
        # Sezioni fittizie (es. persone senza fissa dimora): spostate sulla sezione reale
        # più popolosa dello stesso comune
        best = sez.sort_values("POP21", ascending=False).drop_duplicates("PRO_COM").set_index("PRO_COM")["SEZ21_ID"]
        data.loc[no_geom, "SEZ21_ID"] = data.loc[no_geom, "PROCOM"].astype(int).map(best).to_numpy()
        data = data.groupby("SEZ21_ID", as_index=False)[SECTION_VARS].sum()

    vals = sez[["SEZ21_ID", *BASE21_VARS]].merge(data[["SEZ21_ID", *SECTION_VARS]], on="SEZ21_ID", how="left").fillna(0.0)

    w = section_hex_weights(sez, grid, bld)
    fallback = w["method"] == "punto_rappresentativo"
    pop_fb = vals.loc[vals["SEZ21_ID"].isin(w.loc[fallback, "SEZ21_ID"]), "P1"].sum()
    print(f"  {io.it(w['SEZ21_ID'].nunique(), ',')} sezioni, {io.it(int(fallback.sum()), ',')} con ripiego sul punto rappresentativo "
          f"({io.it(pop_fb, ',.0f')} residenti)")

    m = w.merge(vals, on="SEZ21_ID")
    cols = [*SECTION_VARS, *BASE21_VARS]
    m[cols] = m[cols].mul(m["weight"], axis=0)
    m["contrib"] = (m["weight"] > 0) & (m["P1"] > 0)
    agg = m.groupby("hex_id").agg({**{c: "sum" for c in cols}, "contrib": "sum"})
    agg = agg.rename(columns={"contrib": "n_sezioni_contribuenti"}).astype(float)

    h = grid.merge(agg, left_on="hex_id", right_index=True, how="left")
    h[cols + ["n_sezioni_contribuenti"]] = h[cols + ["n_sezioni_contribuenti"]].fillna(0.0)

    # Controllo di conservazione: i totali devono coincidere con quelli delle sezioni
    for c in ("P1", "PF1", "A8", "POP21"):
        src, dst = vals[c].sum(), h[c].sum()
        status = "ok" if np.isclose(src, dst, rtol=1e-9) else "DIFFERENZA"
        print(f"  totale {c:<5} sezioni {io.it(src, '>12,.0f')}  esagoni {io.it(dst, '>12,.1f')}  {status}")
    print(f"  esagoni con residenti: {io.it(int((h['P1'] > 0).sum()), ',')} / {io.it(len(h), ',')}")
    io.save(h, "hex_counts")
