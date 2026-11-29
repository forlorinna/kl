"""Render a planimetric review plot and write the available control-point inventory."""
import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw
from pyproj import Transformer

roads = json.loads(Path("world/tiles/road_graph.json").read_text())
transit = json.loads(Path("world/transit/transit_graph.json").read_text())
placement = json.loads(Path("data/research/petronas_placement.json").read_text())
bounds = roads["meta"]["bbox_wgs84"]
west,south,east,north = bounds
image = Image.new("RGB",(1070,1420),"#101C24")
draw = ImageDraw.Draw(image)


def screen(point):
    x,y = point
    return (46+(x-west)/(east-west)*977, 90+(north-y)/(north-south)*1260)


draw.text((46,36),"REAL KL  |  WGS84 RESEARCH ENVELOPE",fill="#ecf3f5",font_size=25)
for way in sorted(roads["ways"], key=lambda w:w["tags"].get("highway") in ("primary","trunk","motorway")):
    major = way["tags"].get("highway") in ("primary","trunk","motorway")
    coords = [screen(roads["nodes_wgs84_lon_lat"][str(node)]) for node in way["nodes"]]
    if len(coords)>1:
        draw.line(coords,fill="#597178" if major else "#2C3F48",width=2 if major else 1)
rows = {}
for line in transit["routes"]:
    direction = line["directions"][0]
    draw.line([screen(point) for point in direction["shape_wgs84_lon_lat"]],fill=line["color"],width=3)
    for stop in direction["stops"]:
        lon,lat = stop["wgs84_lon_lat"]
        if west <= lon <= east and south <= lat <= north:
            x,y = screen((lon,lat))
            draw.ellipse((x-2,y-2,x+2,y+2),fill="#EDF1E8")
            rows[stop["id"]] = [stop["id"],stop["name"],lon,lat,"Prasarana GTFS","Published station point"]

converter = Transformer.from_crs(32647,4326,always_xy=True)
origin = roads["meta"]["origin_utm_east_north"]
for i in (1,2):
    local = placement[f"center_tower{i}_east_north"]
    world = converter.transform(local[0]+origin[0],local[1]+origin[1])
    rows[f"KLCC_T{i}"] = [f"KLCC_T{i}",f"Petronas Tower {i}",*world,"OSM mapped spire outline","Bounding-box center; accuracy unmeasured"]
    x,y = screen(world)
    draw.rectangle((x-4,y-4,x+4,y+4),outline="#F5D58B",width=2)
draw.text((46,1375),"© OpenStreetMap contributors  |  Rail data: Prasarana / Malaysia Government Open API",
          fill="#C6D5D9",font_size=17)
image.save("docs/evidence/kl-planimetric-review.png")
with Path("world/tiles/control_points.csv").open("w") as file:
    output = csv.writer(file)
    output.writerow(("id","name","longitude","latitude","source","precision_note"))
    output.writerows(rows.values())
print(len(rows),"available control points")
