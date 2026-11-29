"""Fetch pinned-resolution CC0 photomaterials and reference mesh inputs."""
import hashlib
import json
import urllib.request
from pathlib import Path

from concurrent.futures import ThreadPoolExecutor

output = Path("assets/source/blender")
asset_list = json.load(open("build/downloads/polyhaven-textures.json")) | json.load(open("build/downloads/polyhaven-models.json"))
jobs = []
for asset in ("grass_ground", "grass_concrete_pavement", "island_tree_02"):
    d = json.load(open(f"build/downloads/{asset}.json"))
    if asset != "island_tree_02":
        for name in ("Diffuse", "nor_gl", "Rough"):
            jobs.append((asset, d[name]["1k"]["jpg"], output / "textures" / f"{asset}_{name}.jpg"))
    else:
        gltf = d["gltf"]["1k"]["gltf"]
        base = output / "vegetation" / asset
        jobs.append((asset, gltf, base / f"{asset}.gltf"))
        for name, info in gltf["include"].items():
            jobs.append((asset, info, base / name))


def fetch(job):
    asset, info, dest = job
    dest.parent.mkdir(exist_ok=True, parents=True)
    data = urllib.request.urlopen(info["url"], timeout=25).read()
    assert hashlib.md5(data).hexdigest() == info["md5"], info["url"]
    dest.write_bytes(data)
    return {"asset": asset, "source": info["url"], "author": asset_list[asset]["authors"],
            "path":str(dest), "sha256":hashlib.sha256(data).hexdigest(), "license":"CC0-1.0"}


with ThreadPoolExecutor(max_workers=6) as pool:
    manifest = list(pool.map(fetch, jobs))
Path("data/research/park_art.json").write_text(json.dumps(manifest, indent=2)+"\n")
