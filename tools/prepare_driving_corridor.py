"""Route a continuous driving study through real OSM nodes and sample an open DSM."""
import csv
import hashlib
import heapq
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import rasterio
from pyproj import Transformer

OUT = Path("world/tiles/stage2_corridor.json")
ROAD_GRAPH = Path("world/tiles/road_graph.json")
DEM = Path("data/raw/n03_e101_copernicus30.tif")
ANCHORS = [
    ("setapak", "Setapak Central", 101.72004, 3.20338, "Jalan Genting Kelang"),
    ("klcc", "Kuala Lumpur City Centre", 101.71220, 3.15836, "Jalan Ampang"),
    ("trx", "Tun Razak Exchange", 101.71901, 3.14334, None),
    ("pavilion", "Pavilion Kuala Lumpur", 101.71332, 3.14827, "Jalan Bukit Bintang"),
    ("merdeka118", "Merdeka 118", 101.70125, 3.14173, None),
    ("dataran", "Dataran Merdeka", 101.69330, 3.14834, "Jalan Raja"),
]
ROADS = {
    "motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
    "living_street", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
    "service",
}
MAJOR = {"motorway", "trunk", "primary", "secondary"}


def read_graph():
    raw = json.loads(ROAD_GRAPH.read_text())
    nodes = raw["nodes_wgs84_lon_lat"]
    project = Transformer.from_crs(4326, raw["meta"]["epsg"], always_xy=True)
    easting, northing = raw["meta"]["origin_utm_east_north"]
    keys = tuple(nodes)
    lon, lat = zip(*(nodes[key] for key in keys))
    e, n = project.transform(lon, lat)
    xy = {int(k): (x-easting, y-northing) for k, x, y in zip(keys, e, n)}
    edges = defaultdict(list)
    incoming = set()
    road_nodes = defaultdict(set)
    for way in raw["ways"]:
        tags = way["tags"]
        highway = tags.get("highway")
        if highway not in ROADS or tags.get("service") in {"parking_aisle", "driveway", "drive-through"}:
            continue
        if tags.get("tunnel") not in (None, "no"):
            continue
        if any(tags.get(key) in {"no","private","customers","agricultural","delivery"}
               for key in ("access","vehicle","motor_vehicle","motorcar")):
            continue
        ns = way["nodes"]
        # Permit mapped motorway defaults and traffic-circle direction without joins at geometric crossings.
        oneway = tags.get("oneway")
        if oneway == "-1":
            ns = ns[::-1]
        one = (oneway in {"-1", "yes", "true", "1"} or
               oneway not in {"no", "false", "0"} and
               (highway == "motorway" or tags.get("junction") in {"roundabout", "circular"}))
        name = tags.get("name", "")
        if name:
            road_nodes[name].update(ns)
        for a, b in zip(ns, ns[1:]):
            distance = math.dist(xy[a], xy[b])
            if distance < .05:
                continue
            factor = 1.0 if highway in MAJOR else (1.45 if highway == "service" else 1.12)
            edges[a].append((b, distance*factor, way))
            incoming.add(b)
            if not one:
                edges[b].append((a, distance*factor, way))
                incoming.add(a)
    return raw["meta"], xy, edges, incoming, road_nodes


def closest(anchor, xy, edges, incoming, road_nodes, transformer):
    _, _, lon, lat, preferred = anchor
    point = transformer(lon, lat)
    local = [node for node in road_nodes.get(preferred, []) if node in edges and node in incoming]
    if not local or min(math.dist(xy[n], point) for n in local) > 325:
        local = edges.keys() & incoming
    return min(local, key=lambda n: math.dist(xy[n], point)), point


def connected_component(edges, seed):
    reverse = defaultdict(set)
    forward = {}
    for node, links in edges.items():
        forward[node] = {target for target, _, _ in links}
        for target in forward[node]:
            reverse[target].add(node)

    def reach(neighbors):
        visited, pending = {seed}, [seed]
        while pending:
            node = pending.pop()
            unseen = neighbors.get(node, set()) - visited
            visited.update(unseen)
            pending.extend(unseen)
        return visited

    return reach(forward) & reach(reverse)


def shortest(edges, start, end):
    seen = {start: 0.0}
    prior = {}
    queue = [(0.0, start)]
    while queue:
        distance, node = heapq.heappop(queue)
        if node == end:
            route = []
            while node != start:
                begin, way = prior[node]
                route.append((begin, node, way))
                node = begin
            return route[::-1]
        if distance > seen[node]:
            continue
        for next_node, cost, way in edges[node]:
            total = distance+cost
            if total < seen.get(next_node, math.inf):
                seen[next_node] = total
                prior[next_node] = (node, way)
                heapq.heappush(queue, (total, next_node))
    raise ValueError(f"No connected directed route between OSM nodes {start} and {end}")


def metres_width(tags):
    raw = tags.get("width", "").strip().removesuffix(" m")
    if raw.replace(".", "", 1).isdigit() and 2.4 <= float(raw) <= 32:
        return float(raw)
    lane = tags.get("lanes", "")
    if lane.isdigit():
        return max(3.3, min(22.0, int(lane)*3.35))
    return 9.5 if tags["highway"] in MAJOR else 6.7


def layer_offset(tags):
    try:
        layer = int(tags.get("layer", 0))
    except ValueError:
        layer = 0
    if tags.get("bridge") not in (None, "no"):
        return max(1, layer) * 5.5
    if tags.get("tunnel") in ("yes", "building_passage", "culvert"):
        return min(-1, layer) * 5.5
    return 0.0


def main():
    meta, xy, edges, incoming, road_nodes = read_graph()
    e0,n0 = meta["origin_utm_east_north"]
    to_utm = Transformer.from_crs(4326, meta["epsg"], always_xy=True)
    to_world = Transformer.from_crs(meta["epsg"],4326,always_xy=True)
    def into_local(lon, lat):
        e,n = to_utm.transform(lon,lat)
        return e-e0,n-n0

    seed, _ = closest(ANCHORS[1], xy, edges, incoming, road_nodes, into_local)
    incoming = connected_component(edges, seed)
    stops = [closest(anchor, xy, edges, incoming, road_nodes, into_local) for anchor in ANCHORS]
    travelled = 0.0
    route = []
    markers = []
    edges_out = []
    for index, ((node, anchor_point), anchor) in enumerate(zip(stops, ANCHORS)):
        markers.append({"id":anchor[0],"name":anchor[1],"osm_road_node":node,
                        "distance_m":round(travelled,3),"road_snap_m":round(math.dist(xy[node],anchor_point),2),
                        "reference_wgs84_lon_lat":[anchor[2],anchor[3]]})
        if index == len(stops)-1:
            break
        part = shortest(edges,node,stops[index+1][0])
        for a,b,way in part:
            assert not route or route[-1][1] == a
            route.append((a,b,way))
            travelled += math.dist(xy[a],xy[b])
            edges_out.append({"from":a,"to":b,"way":way["id"],"name":way["tags"].get("name",""),
                              "highway":way["tags"]["highway"],"bridge":way["tags"].get("bridge"),
                              "tunnel":way["tags"].get("tunnel"),"layer":way["tags"].get("layer")})

    dense = []
    offsets = []
    cumulative = 0.0
    for a,b,way in route:
        x0,y0 = xy[a]
        x1,y1 = xy[b]
        length = math.dist((x0,y0),(x1,y1))
        samples = max(1, math.ceil(length/6.0))
        width = metres_width(way["tags"])
        for i in range(samples):
            t = i/samples
            dense.append([x0+(x1-x0)*t,y0+(y1-y0)*t,cumulative+length*t,width])
            offsets.append(layer_offset(way["tags"]))
        cumulative += length
    dense.append([*xy[route[-1][1]],cumulative,dense[-1][3]])
    offsets.append(offsets[-1])

    x,n,s,width = np.asarray(dense).T
    assert np.all(np.diff(s)>0) and abs(s[-1]-travelled)<.01
    node_step = 35
    low_x = math.floor((x.min()-350)/node_step)*node_step
    high_x = math.ceil((x.max()+350)/node_step)*node_step
    low_n = math.floor((n.min()-350)/node_step)*node_step
    high_n = math.ceil((n.max()+350)/node_step)*node_step
    tx, tn = np.meshgrid(np.arange(low_x,high_x+1,node_step),np.arange(low_n,high_n+1,node_step))
    with rasterio.open(DEM) as dem:
        assert dem.crs.to_epsg() == 4326
        def measure(xs, ns):
            lon,lat = to_world.transform(xs+e0,ns+n0)
            values = np.asarray([float(value[0]) for value in dem.sample(zip(lon,lat))])
            if np.any(~np.isfinite(values)) or np.any(values < -100):
                raise ValueError("DSM void within the corridor or terrain")
            return values
        ground = measure(x,n)
        terrain = measure(tx.ravel(),tn.ravel())
        reference = float(measure(np.array([0.0]),np.array([0.0]))[0])
    # Smooth the DSM road profile over ~35 m to suppress roof/vegetation spikes.
    # Preserve measured street shape and add short transitions for mapped bridge/tunnel levels.
    smooth_offsets = np.convolve(np.pad(offsets,(3,3),mode="edge"),np.ones(7)/7,mode="valid")
    smooth_ground = np.convolve(np.pad(ground,(3,3),mode="edge"),np.ones(7)/7,mode="valid")
    height = np.maximum(smooth_ground, ground) - reference + smooth_offsets + 0.38
    points = [[round(float(a),3),round(float(b),3),round(float(c),3),round(float(d),3),round(float(e),3)]
              for a,b,c,d,e in zip(x,n,height,s,width)]
    manifest = {"scope":"guided physical roadway study; OSM carriageway centres and approximate DSM elevations",
        "road_source":meta,"terrain_source":{
            "provider":"Copernicus DEM GLO-30",
            "url":"https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N03_00_E101_00_DEM/Copernicus_DSM_COG_10_N03_00_E101_00_DEM.tif",
            "tile_sha256":hashlib.sha256(DEM.read_bytes()).hexdigest(),
            "vertical_reference":"EGM2008 orthometric; exported heights relative to the KLCC origin",
            "origin_height_m":round(reference,3),
            "notes":"30 m surface model. Roofs and trees can influence it. Road decks, portals and bridge elevations require separate survey."},
        "total_distance_m":round(travelled,3),"left_side_traffic":True,
        "checkpoints":markers,"edge_sequence":edges_out,
        "layout":"point = [east_m, north_m, relative_height_m, route_distance_m, estimated_true_width_m]",
        "points":points,"terrain":{"grid_origin":[low_x,low_n],"step_m":node_step,
                                 "columns":tx.shape[1],"rows":tx.shape[0],
                                 "heights":[round(float(v-reference),2) for v in terrain]}}
    OUT.write_text(json.dumps(manifest,ensure_ascii=False,separators=(",",":"))+"\n")
    path=Path("engine/data/stage2_corridor.json")
    path.write_text(json.dumps({"checkpoints":markers,"points":points,"total_distance_m":manifest["total_distance_m"]},
                               ensure_ascii=False,separators=(",",":"))+"\n")
    with Path("world/tiles/stage2_corridor_routes.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=edges_out[0].keys())
        writer.writeheader()
        writer.writerows(edges_out)
    print(f"directed edges={len(route)}; path={travelled:.1f} m; samples={len(points)}; terrain={tx.shape}")
    print("checkpoints:", [(m["id"],m["distance_m"],m["road_snap_m"]) for m in markers])
    print("named mapped roads:", ", ".join(dict.fromkeys(e["name"] for e in edges_out if e["name"])))


if __name__ == "__main__":
    main()
