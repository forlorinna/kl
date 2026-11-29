"""Preserve operator GTFS public stop sequences and published centreline geometry."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile

from extract_geodata import local


def records(feed, member):
    return list(csv.DictReader(io.StringIO(feed.read(member + ".txt").decode("utf-8-sig"))))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("feed", type=Path)
    args = parser.parse_args()
    with zipfile.ZipFile(args.feed) as feed:
        stops = {r["stop_id"]: r for r in records(feed, "stops")}
        trips = records(feed, "trips")
        times = records(feed, "stop_times")
        shapes = records(feed, "shapes")
        routes = records(feed, "routes")

    output = []
    for route in routes:
        key = route["route_id"]
        if key not in {"AG","PH","KJ","KGL","PYL","MR"}:
            continue
        directions = []
        for trip in (row for row in trips if row["route_id"] == key and row["service_id"] == "MonFri"):
            station_times = sorted((r for r in times if r["trip_id"] == trip["trip_id"]),
                                   key=lambda r:int(r["stop_sequence"]))
            points = sorted((r for r in shapes if r["shape_id"] == trip["shape_id"]),
                            key=lambda r:int(r["shape_pt_sequence"]))
            stations = []
            for row in station_times:
                s = stops[row["stop_id"]]
                wgs = [float(s["stop_lon"]), float(s["stop_lat"])]
                stations.append({"id":s["stop_id"],"name":s["stop_name"],
                                 "wgs84_lon_lat":wgs,"east_north_m":local(*wgs)})
            directions.append({"headsign":trip["trip_headsign"],"direction":trip["direction_id"],
                               "stops":stations,"shape_wgs84_lon_lat":
                               [[float(p["shape_pt_lon"]),float(p["shape_pt_lat"])] for p in points]})
            print(key,trip["direction_id"],len(stations),len(points))
        assert len(directions) == 2 and all(d["stops"] and d["shape_wgs84_lon_lat"] for d in directions), key
        output.append({"line_id":key,"line_name":route["route_long_name"],"color":"#"+route["route_color"],
                       "directions":directions,"playable":False})
    with args.feed.open("rb") as f:
        digest = hashlib.file_digest(f,"sha256").hexdigest()
    data = {
        "source":"https://api.data.gov.my/gtfs-static/prasarana?category=rapid-rail-kl",
        "license":"CC-BY-4.0", "credit":"Prasarana Malaysia Berhad via Malaysia Government Open API",
        "sha256":digest, "scope":"public stops and alignment references. No elevation or real-time schedule.",
        "epsg":32647, "routes":output
    }
    Path("world/transit/transit_graph.json").write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n")


if __name__ == "__main__":
    main()
