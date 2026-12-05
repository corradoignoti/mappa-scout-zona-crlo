"""Step 4 - impronte degli edifici OSM nell'area di studio (pesi per la ripartizione dasimetrica)."""
from __future__ import annotations

import geopandas as gpd
import osmium
import shapely
from shapely import wkb

from . import config, io


class BuildingHandler(osmium.SimpleHandler):
    def __init__(self, bbox: tuple[float, float, float, float]):
        super().__init__()
        self.bbox = bbox
        self.factory = osmium.geom.WKBFactory()
        self.geoms: list = []
        self.types: list[str] = []

    def area(self, a):
        btype = a.tags.get("building")
        if not btype or btype == "no":
            return
        try:
            g = wkb.loads(self.factory.create_multipolygon(a), hex=True)
        except Exception:  # multipoligoni OSM non validi
            return
        minx, miny, maxx, maxy = g.bounds
        bx0, by0, bx1, by1 = self.bbox
        if maxx < bx0 or minx > bx1 or maxy < by0 or miny > by1:
            return
        self.geoms.append(g)
        self.types.append(btype)


def run() -> None:
    cfg = config.load()
    dcfg = cfg["dasymetric"]
    area = io.load("study_area")
    bbox = tuple(area.buffer(1000).to_crs("EPSG:4326").total_bounds)
    pbf = config.paths().raw / "osm" / "nord-ovest-latest.osm.pbf"

    print(f"  lettura di {pbf.name} (richiede qualche minuto)")
    h = BuildingHandler(bbox)
    h.apply_file(str(pbf), locations=True, idx="flex_mem")
    b = gpd.GeoDataFrame({"building": h.types}, geometry=h.geoms, crs="EPSG:4326").to_crs(cfg["crs_work"])
    print(f"  {io.it(len(b), ',')} edifici nel riquadro")

    b = b[b.intersects(area.union_all())]
    b["geometry"] = shapely.make_valid(b.geometry.values)
    b["area_m2"] = b.area
    excluded = b["building"].isin(dcfg["exclude_building_types"])
    small = b["area_m2"] < dcfg["min_building_area_m2"]
    print(f"  esclusi: {io.it(int(excluded.sum()), ',')} di tipo non residenziale, "
          f"{io.it(int((small & ~excluded).sum()), ',')} sotto {dcfg['min_building_area_m2']} m²")
    b = b[~excluded & ~small].reset_index(drop=True)
    io.save(b[["building", "area_m2", "geometry"]], "buildings")
