"""Collect mapped non-landmark building footprints with actual OSM height/level tags."""
import hashlib
import json
import math
import re
from pathlib import Path

import osmium
from pyproj import Transformer
from shapely import Point, Polygon, STRtree

PBF = Path("data/raw/kl-corridor.osm.pbf")
layout = json.loads(Path("world/tiles/stage2_corridor.json").read_text())
e0,n0 = layout["road_source"]["origin_utm_east_north"]
project = Transformer.from_crs(4326,layout["road_source"]["epsg"],always_xy=True)
road = layout["points"]
index = STRtree([Point(p[0],p[1]) for p in road])
reserved = re.compile(r"petronas|suria klcc|merdeka 118|exchange (106|trx)|pavilion|sultan abdul samad|menara kuala lumpur|kl tower|stadium merdeka|stadium negara|berjaya times square|central market|pasar seni|masjid jamek|setapak central|titiwangsa",re.I)
items = []


class Collect(osmium.SimpleHandler):
    def way(self, way):
        tags = dict(way.tags)
        if "building" not in tags or tags["building"] in {"no","ruins","construction","roof"} or reserved.search(tags.get("name","")):
            return
        if len(way.nodes) < 4 or not way.is_closed() or not all(n.location.valid() for n in way.nodes):
            return
        height = re.fullmatch(r"([0-9.]+)(?: m)?",tags.get("height",""))
        levels = re.fullmatch(r"([0-9]+)",tags.get("building:levels",""))
        try:
            model_height = float(height[1]) if height else int(levels[1])*3.25 if levels else 0
        except ValueError:
            return
        if not 2.4 <= model_height <= 185:
            return
        xy = [(x-e0,y-n0) for x,y in (project.transform(n.lon,n.lat) for n in way.nodes)]
        outline = Polygon(xy)
        if not outline.is_valid or outline.area < 30 or outline.area > 15000:
            return
        outline = outline.simplify(.45,preserve_topology=True)
        center = outline.centroid
        # Existing KLCC and Dataran landmark masters remain the sources for these sites.
        if math.hypot(center.x,center.y)<160 or math.hypot(center.x+1960,center.y+1070)<145:
            return
        root = road[int(index.nearest(center))]
        if center.distance(Point(root[0],root[1]))>175:
            return
        base = root[2]-.65
        p=[(round(x,2),round(y,2)) for x,y in outline.exterior.coords[:-1]]
        items.append({"id":way.id,"building":tags["building"],"footprint_m":p,"base_m":round(base,2),
                      "wall_to_roof_m":model_height,"height_source":"height" if height else "levels×3.25m",
                      "roof_shape":tags.get("roof:shape")})


Collect().apply_file(PBF,locations=True,idx="flex_mem")
items.sort(key=lambda l:l["id"])
out={"license":"ODbL-1.0","attribution":"© OpenStreetMap contributors",
     "source":"Geofabrik extract derived from pinned road graph PBF",
     "cropped_pbf_sha256":hashlib.sha256(PBF.read_bytes()).hexdigest(),
     "notes":"Footprint-context meshes only. Street-sampled base and levels-to-height factor are approximate. Facade identity is not represented.",
     "features":items}
Path("world/tiles/stage2_buildings.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
print(f"built context dataset: {len(items)} buildings; {sum(i['height_source']=='height' for i in items)} have numeric height values")
