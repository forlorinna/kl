"""Extract a topology-preserving KL road graph and a separate KLCC review subset."""
import argparse
import hashlib
import json
from pathlib import Path

import osmium
from pyproj import Transformer

ORIGIN = (101.7118, 3.1579)
REGION = (101.68, 3.13, 101.75, 3.23)
KLCC = (101.7085, 3.1528, 101.7170, 3.1615)
PROJECT = Transformer.from_crs(4326, 32647, always_xy=True)
EAST, NORTH = PROJECT.transform(*ORIGIN)


def within(x, y, area):
    west, south, east, north = area
    return west <= x <= east and south <= y <= north


def local(lon, lat):
    x, y = PROJECT.transform(lon, lat)
    return [round(x - EAST, 3), round(y - NORTH, 3)]


class MapExtract(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.nodes = {}
        self.roads = []
        self.track = []
        self.klcc = []
        self.stations = []

    def node(self, node):
        if not within(node.location.lon, node.location.lat, REGION):
            return
        name = node.tags.get("name")
        if name and (node.tags.get("railway") in ("station", "halt", "subway_entrance")
                     or node.tags.get("public_transport") == "station"):
            self.stations.append({"id": f"n{node.id}", "name": name,
                                  "wgs84": [node.location.lon, node.location.lat],
                                  "tags": dict(node.tags)})

    def way(self, way):
        tags = dict(way.tags)
        road = tags.get("highway")
        rail = tags.get("railway") in ("subway", "light_rail", "monorail", "rail")
        ground = any(key in tags for key in ("building", "building:part", "natural", "leisure", "water"))
        if not (road or rail or ground):
            return
        coordinates = [(n.lon, n.lat, n.ref) for n in way.nodes if n.location.valid()]
        if len(coordinates) != len(way.nodes) or not any(within(x, y, REGION) for x, y, _ in coordinates):
            return
        if road or rail:
            target = self.roads if road else self.track
            target.append({"id": f"w{way.id}", "nodes": [n for _, _, n in coordinates], "tags": tags})
            for x, y, n in coordinates:
                self.nodes.setdefault(n, [x, y])
        if any(within(x, y, KLCC) for x, y, _ in coordinates):
            self.klcc.append({"id": f"w{way.id}", "tags": tags,
                              "points": [local(x, y) for x, y, _ in coordinates]})


def save(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("pbf", type=Path)
    args = parser.parse_args()
    dataset = MapExtract()
    dataset.apply_file(args.pbf, locations=True, idx="flex_mem")
    with args.pbf.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    meta = {"source": "https://download.geofabrik.de/asia/malaysia-singapore-brunei.html",
            "pbf_sha256": digest, "license": "ODbL-1.0", "credits": "© OpenStreetMap contributors",
            "origin_wgs84_lon_lat": ORIGIN, "origin_utm_east_north": [EAST, NORTH], "epsg": 32647,
            "bbox_wgs84": REGION, "extent_status": "research envelope",
            "vertical_datum": None, "local_axes": "+east,+north in metres"}
    save(Path("world/tiles/road_graph.json"), {"meta": meta, "ways": dataset.roads,
                                             "nodes_wgs84_lon_lat": dataset.nodes})
    save(Path("world/transit/osm_tracks.json"), {"meta": meta, "tracks": dataset.track,
                                               "stations": dataset.stations,
                                               "nodes_wgs84_lon_lat": {n: dataset.nodes[n] for w in dataset.track for n in w["nodes"]}})
    save(Path("world/tiles/klcc.json"), {"meta": meta, "features": dataset.klcc})
    print(f"road ways={len(dataset.roads)} railway ways={len(dataset.track)} station/entrance nodes={len(dataset.stations)} KLCC ways={len(dataset.klcc)}")


if __name__ == "__main__":
    main()
