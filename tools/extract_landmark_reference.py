"""Collect GIS provenance for each required district and landmark without inventing measurements."""
import json
import re
from pathlib import Path

import osmium

SOURCE = Path("data/raw/kl-corridor.osm.pbf")
DEFS = {
    "Petronas Twin Towers": r"^petronas twin towers$|^menara berkembar petronas$",
    "Suria KLCC": r"^suria klcc$",
    "KLCC Park": r"^klcc park$|^taman klcc$",
    "Menara Kuala Lumpur": r"^menara kuala lumpur$|^kl tower$|^kuala lumpur tower$",
    "Merdeka 118": r"merdeka 118|menara merdeka maybank",
    "The Exchange 106": r"^the exchange 106$|^exchange 106$",
    "The Exchange TRX": r"^the exchange trx$|^exchange trx$",
    "TRX City Park": r"^trx city park$|^taman .*trx$",
    "Pavilion Kuala Lumpur": r"^pavilion kuala lumpur$|^pavilion kl$",
    "Bukit Bintang commercial street": r"^jalan bukit bintang$",
    "Dataran Merdeka": r"^dataran merdeka$|^merdeka square$",
    "Sultan Abdul Samad Building": r"^bangunan sultan abdul samad$|^sultan abdul samad building$",
    "Masjid Jamek": r"^masjid jamek kuala lumpur$|^jamek mosque$|^masjid jamek sultan abdul samad$",
    "Saloma Link": r"^saloma link$|^pintasan saloma$",
    "Stadium Merdeka": r"^stadium merdeka$|^merdeka stadium$",
    "Stadium Negara": r"^stadium negara$|^negara stadium$",
    "Berjaya Times Square": r"^berjaya times square$",
    "Central Market": r"^central market$|^pasar seni$",
    "Petaling Street": r"^jalan petaling$|^petaling street$",
    "UTMKL": r"universiti teknologi malaysia|^utm kl$|^utmkl$",
    "Setapak Central": r"^setapak central$",
    "Titiwangsa and surroundings": r"^titiwangsa$|^taman tasik titiwangsa$|^taman titiwangsa$",
}
PATTERNS = {name:re.compile(pattern,re.I) for name,pattern in DEFS.items()}
results = {name:[] for name in DEFS}


def record(entity, kind, coords):
    tags=dict(entity.tags)
    name = tags.get("name","")
    if not name:
        return
    names = [tags.get(k,"") for k in ("name","name:en","name:ms","official_name","alt_name")]
    for target, pattern in PATTERNS.items():
        if not any(pattern.search(n) for n in names):
            continue
        if target == "Central Market" and (tags.get("railway") or tags.get("public_transport")):
            continue
        if not coords:
            continue
        xs,ys=zip(*coords)
        results[target].append({"name":name,"osm_url":f"https://www.openstreetmap.org/{kind}/{entity.id}",
            "representative_wgs84_lon_lat":[round(sum(xs)/len(xs),7),round(sum(ys)/len(ys),7)],
            "source_bounds_wgs84":[min(xs),min(ys),max(xs),max(ys)],
            "height_tag":tags.get("height"),"levels_tag":tags.get("building:levels"),
            "building_tag":tags.get("building"),"highway_tag":tags.get("highway"),
            "architectural_status":"Mapped reference only"})


class References(osmium.SimpleHandler):
    def node(self,node):
        if node.location.valid():
            record(node,"node",[(node.location.lon,node.location.lat)])

    def way(self,way):
        if not way.tags.get("name"):
            return
        record(way,"way",[(n.lon,n.lat) for n in way.nodes if n.location.valid()])


References().apply_file(SOURCE,locations=True,idx="flex_mem")
recorded = 0
for target,candidates in results.items():
    candidates.sort(key=lambda c:(not bool(c["building_tag"]),not bool(c["height_tag"]),"/node/" in c["osm_url"]))
    print(target,len(candidates))
    recorded += int(bool(candidates))
print("Matched",recorded,"named subjects of",len(results))
payload={"license":"ODbL-1.0","author":"© OpenStreetMap contributors","source":"Geofabrik Malaysia data cropped to the driving study envelope",
         "notes":"All matches are GIS research candidates. A point centroid or level tag does not establish survey precision or exterior completion.",
         "landmarks":results}
Path("world/tiles/stage2_landmark_references.json").write_text(json.dumps(payload,indent=2,ensure_ascii=False)+"\n")
