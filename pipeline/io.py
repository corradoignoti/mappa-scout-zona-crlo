"""Lettura/scrittura: GeoParquet per i file intermedi, GeoJSON compatto per la web map."""
from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import mapping

from . import config


def interim(name: str) -> Path:
    return config.paths().interim / f"{name}.parquet"


def save(gdf: gpd.GeoDataFrame, name: str) -> Path:
    path = interim(name)
    gdf.to_parquet(path)
    print(f"  scritto {path.relative_to(config.ROOT)} ({it(len(gdf), ',')} righe)")
    return path


def load(name: str) -> gpd.GeoDataFrame:
    path = interim(name)
    if not path.exists():
        raise FileNotFoundError(f"{path} mancante: esegui prima lo step che produce '{name}'")
    return gpd.read_parquet(path)


def _round_coords(obj, nd: int):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(c, nd) for c in obj]
        return [_round_coords(o, nd) for o in obj]
    return obj


def _clean_value(v, nd: int):
    if v is None:
        return None
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        if math.isnan(v):
            return None
        return round(float(v), nd)
    return v


def write_geojson(gdf: gpd.GeoDataFrame, path: Path, fields: list[str] | None = None) -> None:
    """Scrive un GeoJSON in CRS84 con coordinate e valori arrotondati e campi in ordine fisso."""
    cfg = config.load()["export"]
    gdf = gdf.to_crs("OGC:CRS84")
    fields = fields or [c for c in gdf.columns if c != gdf.geometry.name]
    features = []
    for row in gdf.itertuples(index=False):
        rec = row._asdict()
        geom = mapping(rec[gdf.geometry.name])
        geom = {"type": geom["type"], "coordinates": _round_coords(geom["coordinates"], cfg["coord_decimals"])}
        props = {f: _clean_value(rec.get(f), cfg["value_decimals"]) for f in fields}
        features.append({"type": "Feature", "properties": props, "geometry": geom})
    fc = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "features": features,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fc, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"  scritto {path.relative_to(config.ROOT)} ({it(len(features), ',')} elementi, {it(path.stat().st_size / 1e6, '.1f')} MB)")


def it(x, spec: str = ",.0f") -> str:
    """Formatta un numero all'italiana: punto per le migliaia, virgola per i decimali."""
    return format(x, spec).replace(",", "\0").replace(".", ",").replace("\0", ".")
