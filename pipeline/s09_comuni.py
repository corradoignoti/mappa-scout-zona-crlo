"""Step 9 - comune prevalente ed elenco dei comuni intersecati da ogni esagono."""
from __future__ import annotations

import geopandas as gpd

from . import io


def run() -> None:
    h = io.load("hex_groups")
    comuni = io.load("comuni")
    inter = gpd.overlay(h[["hex_id", "geometry"]], comuni[["comune", "geometry"]], how="intersection", keep_geom_type=True)
    inter["a"] = inter.area
    inter = inter[inter["a"] > 1.0].sort_values(["hex_id", "a"], ascending=[True, False])
    agg = inter.groupby("hex_id")["comune"].agg(comune_prevalente="first", comuni_esagoni=lambda s: "; ".join(s))
    h = h.merge(agg, left_on="hex_id", right_index=True, how="left")
    print(f"  {io.it(int((h['comuni_esagoni'].str.contains(';')).sum()), ',')} esagoni ricadono in più di un comune")
    io.save(h, "hex_final")
