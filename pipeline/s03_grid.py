"""Step 3 - griglia regolare di esagoni (vertice in alto) che copre l'area di studio."""
from __future__ import annotations

import math

import geopandas as gpd
import numpy as np
from shapely.geometry import Polygon

from . import config, io


def hex_grid(bounds: tuple[float, float, float, float], side: float, crs) -> gpd.GeoDataFrame:
    """Esagoni con vertice in alto (stesso orientamento della griglia di Varese) che coprono `bounds`."""
    minx, miny, maxx, maxy = bounds
    w = math.sqrt(3) * side          # distanza orizzontale tra i centri
    h = 1.5 * side                   # distanza verticale tra le righe
    angles = np.deg2rad(np.arange(6) * 60 + 30)
    dx, dy = side * np.cos(angles), side * np.sin(angles)

    # Reticolo ancorato a un'origine fissa: gli hex_id restano stabili se l'area cambia di poco
    x0, y0 = math.floor(minx / w) * w, math.floor(miny / h) * h
    n_rows = int(math.ceil((maxy - y0) / h)) + 1
    n_cols = int(math.ceil((maxx - x0) / w)) + 1

    polys, ids = [], []
    for r in range(n_rows):
        cy = y0 + r * h
        off = w / 2 if r % 2 else 0.0
        for c in range(n_cols):
            cx = x0 + c * w + off
            polys.append(Polygon(np.column_stack([cx + dx, cy + dy])))
            ids.append((r, c))
    gdf = gpd.GeoDataFrame({"row": [i[0] for i in ids], "col": [i[1] for i in ids]}, geometry=polys, crs=crs)
    return gdf


def run() -> None:
    cfg = config.load()
    area = io.load("study_area")
    side = cfg["grid"]["hex_side_m"]
    grid = hex_grid(tuple(area.total_bounds), side, area.crs)

    # Tiene gli esagoni che toccano l'area di studio e li ritaglia sul confine
    grid = grid[grid.intersects(area.union_all())].copy()
    grid = gpd.clip(grid, area).explode(index_parts=False)
    grid = grid[grid.geom_type == "Polygon"]
    # Il ritaglio può spezzare un esagono (fiumi lungo il confine): un solo elemento per cella
    grid = grid.dissolve(by=["row", "col"], as_index=False)
    grid = grid.sort_values(["row", "col"], ascending=[False, True]).reset_index(drop=True)
    grid["hex_id"] = [f"hex_{i:05d}" for i in range(1, len(grid) + 1)]
    grid["area_kmq"] = grid.area / 1e6
    full_area = 1.5 * math.sqrt(3) * side**2 / 1e6
    print(f"  {io.it(len(grid), ',')} esagoni (area dell'esagono intero {io.it(full_area, '.4f')} km²)")
    io.save(grid[["hex_id", "row", "col", "area_kmq", "geometry"]], "grid")
