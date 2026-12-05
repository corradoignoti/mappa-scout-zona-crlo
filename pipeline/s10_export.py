"""Step 10 - esportazione dei GeoJSON della web map con lo schema dei campi di Varese."""
from __future__ import annotations

from . import config, io, schema
from .s07_indices import top5


def run() -> None:
    out = config.paths().out
    h = io.load("hex_final")
    # Pubblica solo gli esagoni con popolazione residente (come nella mappa di Varese)
    h = h[h["pop_2023"] > 0].copy()
    c = h.geometry.centroid.to_crs("OGC:CRS84")
    h["centroide_lon"], h["centroide_lat"] = c.x.round(7), c.y.round(7)

    missing = [f for f in schema.ESAGONI if f not in h.columns]
    if missing:
        raise KeyError(f"campi in uscita mancanti: {missing}")
    io.write_geojson(h, out / "esagoni.geojson", schema.ESAGONI)
    io.write_geojson(top5(h), out / "top5.geojson", schema.TOP5)
    io.write_geojson(io.load("gruppi_scout"), out / "gruppi_scout.geojson", schema.GRUPPI)
    io.write_geojson(io.load("gruppi_scout_zone_vicine"), out / "gruppi_scout_zone_vicine.geojson", schema.GRUPPI_VICINI)
    io.write_geojson(io.load("study_area"), out / "area_studio.geojson", ["name"])
