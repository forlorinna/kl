"""Build the park-review feature set from OSM ways and the Lake Symphony relation."""
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

from shapely import LineString, Point, Polygon, box, constrained_delaunay_triangles
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union

from extract_geodata import local

root = ET.parse("data/raw/park-local.osm").getroot()
nodes = {n.get("id"): local(float(n.get("lon")), float(n.get("lat"))) for n in root.findall("node")}
ways = {w.get("id"): [nodes[n.get("ref")] for n in w.findall("nd") if n.get("ref") in nodes]
        for w in root.findall("way")}
source = json.loads(Path("world/tiles/klcc.json").read_text())
features = {f["id"]: f for f in source["features"]}
placement = json.loads(Path("data/research/petronas_placement.json").read_text())
review = box(-180,-530,675,195)
lake_rel = root.find("./relation[@id='12236642']")
outer, inner = [], []
for member in lake_rel.findall("member"):
    ring = LineString(ways[member.get("ref")])
    (outer if member.get("role") == "outer" else inner).append(ring)
lake_polygons = []
for border in polygonize(outer):
    holes = [list(ring.exterior.coords) for ring in polygonize(inner)
             if border.contains(ring.representative_point())]
    lake_polygons.append(Polygon(border.exterior.coords, holes))
if not lake_polygons or sum(p.area for p in lake_polygons) < 1000:
    raise ValueError("Missing mapped Lake Symphony area")


def polygons(g):
    if g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    if hasattr(g, "geoms"):
        return [p for child in g.geoms for p in polygons(child)]
    return []


def triangles(geom):
    return [list(orient(t, sign=1).exterior.coords)[:-1]
            for p in polygons(geom) for t in constrained_delaunay_triangles(p).geoms]


surface = []
pavement = {"path": [], "road": []}
map_features = []
park_feature = features["w10590000"]
park = Polygon(park_feature["points"]).buffer(0)
surface.append({"id":park_feature["id"], "kind":"park", "triangles":triangles(park)})
map_features.append({"kind":"park","points":park_feature["points"]})
for i, lake in enumerate(lake_polygons):
    surface.append({"id":f"r12236642_{i}", "kind":"water", "triangles":triangles(lake),
                    "boundary":list(lake.exterior.coords)})
    surface.append({"id":f"r12236642_edge_{i}", "kind":"edge",
                    "triangles":triangles(lake.buffer(.42).difference(lake))})
    # Draw the triangulated lake so the mapped island stays visible.
    for t in triangles(lake):
        map_features.append({"kind":"water","points":[*t,t[0]]})

hiways = {"service":4, "residential":6, "unclassified":6, "living_street":5, "secondary":9,
          "primary":11, "tertiary":7, "footway":1.8, "pedestrian":3.3, "path":1.8,
          "cycleway":2.2}
for f in features.values():
    tags, points = f["tags"], f["points"]
    highway = tags.get("highway")
    if highway not in hiways or len(points) < 2 or tags.get("bridge") not in (None,"no")        or tags.get("tunnel") not in (None,"no") or tags.get("layer") not in (None,"0")        or tags.get("indoor") == "yes":
        continue
    path = LineString(points)
    if not review.intersects(path):
        continue
    width = hiways[highway]
    kind = "path" if highway in ("footway","pedestrian","path","cycleway") else "road"
    pavement[kind].append(path.buffer(width/2, cap_style=2, join_style=2).intersection(review))
    map_features.append({"kind":kind, "points":points})

all_walks = unary_union(pavement["path"])
all_roads = unary_union(pavement["road"]).difference(all_walks)
for kind, geom in (("path",all_walks),("road",all_roads)):
    surface.append({"id":f"klcc_{kind}_surface", "kind":kind, "triangles":triangles(geom)})

trees, fountains = [], []
for element in root.findall("node"):
    tag = {item.get("k"):item.get("v") for item in element.findall("tag")}
    xy = nodes[element.get("id")]
    if tag.get("natural") == "tree" and park.covers(Point(xy)) \
            and not any(lake.covers(Point(xy)) for lake in lake_polygons):
        trees.append({"osm_id":"n"+element.get("id"), "xy":xy})
    if tag.get("amenity") == "fountain" and any(lake.covers(Point(xy)) for lake in lake_polygons):
        fountains.append({"osm_id":"n"+element.get("id"), "xy":xy})

# A geotagged Commons view gives a real park camera location. Snap the walk spawn
# to the closest surface path so the player begins on mapped public paving.
reference = local(101.712968,3.156366)
p = min((LineString(f["points"]) for f in map_features if f["kind"]=="path"),
        key=lambda line: line.distance(Point(reference)))
spawn = list(p.interpolate(p.project(Point(reference))).coords)[0]
for item in surface:
    if item["kind"]=="water":
        assert not Polygon(item["boundary"]).contains(Point(spawn))
out = {
    "tower_center": placement["midpoint_east_north"],
    "spawn":spawn, "geotag_camera":reference, "features":map_features,
    "fountains":fountains,
    "lake_barriers":[v["boundary"] for v in surface if v["kind"]=="water"],
    "source":"https://www.openstreetmap.org/relation/12236642",
    "license":"ODbL-1.0", "credit":"© OpenStreetMap contributors"
}
Path("engine/data/klcc_map.json").write_text(json.dumps(out,separators=(",",":"))+"\n")
Path("world/tiles/klcc_surfaces.json").write_text(json.dumps({
    "features":surface, "mapped_trees":trees, "tile_id":"klcc-park-study-001",
    "lake_relation":"r12236642", "license":"ODbL-1.0",
    "source_map_bbox":"101.711,3.154,101.717,3.158",
    "source_map_sha256":hashlib.sha256(Path("data/raw/park-local.osm").read_bytes()).hexdigest()
},separators=(",",":"))+"\n")
print(f"{len(surface)} surfaces, {len(lake_polygons)} lake outer rings, spawn {spawn}, camera {reference}")
