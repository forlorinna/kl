"""Build the Petronas Towers exterior study and export a meter-scale runtime mesh."""
import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path.cwd()
SOURCE = ROOT / "assets/source/blender/petronas"
EXPORT = ROOT / "engine/art"
IMAGES = ROOT / "build/renders"
for folder in (SOURCE, EXPORT, IMAGES):
    folder.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, rgb, metallic=0, roughness=.5):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    return mat


MATS = [
    material("Curtain wall / cool laminated glazing", (.10, .20, .24), .55, .21),
    material("Curtain wall / alternate glazing", (.15, .24, .28), .53, .24),
    material("Brushed stainless steel / facade", (.54, .59, .62), .64, .28),
    material("Stainless steel / deep soffit", (.24, .28, .31), .5, .33),
    material("Lobby stone", (.47, .40, .32), .03, .64),
    material("Shadowed vent fins", (.061, .075, .082), .39, .33),
    material("Polished stainless spire", (.69, .72, .73), .66, .22),
]
POINTS = 144


def profile(angle):
    # Envelope of two squares with circular infills in their re-entrant corners.
    boundary = max(.70710678 / max(abs(math.sin(a)), abs(math.cos(a)))
                   for a in (angle + math.tau / 16, angle - math.tau / 16))
    delta = (angle + math.tau / 16) % (math.tau / 8) - math.tau / 16
    center, arc = .637, .235
    disc = arc * arc - (center * math.sin(delta)) ** 2
    return max(boundary, center * math.cos(delta) + math.sqrt(max(0, disc)))


def mesh(name, vertices, faces, indices, materials=MATS):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    for mat in materials:
        data.materials.append(mat)
    for polygon, index in zip(data.polygons, indices):
        polygon.material_index = index
    return obj


def loft(name, center, levels, angles=POINTS, star=True):
    verts, faces, mats = [], [], []
    for z, radius, _ in levels:
        for j in range(angles):
            theta = math.tau * j / angles
            r = radius * (profile(theta) if star else 1)
            verts.append((center + r * math.cos(theta), r * math.sin(theta), z))
    for i, (height, _, index) in enumerate(levels[1:]):
        base = i * angles
        for j in range(angles):
            k = (j + 1) % angles
            faces.append((base+j, base+k, base+k+angles, base+j+angles))
            alternate = 1 if index == 0 and ((j // 3 + int(height) * 7) % 11 == 0) else index
            mats.append(3 if index in (0, 1) and j % 6 == 5 else alternate)
    faces.extend([tuple(reversed(range(angles))), tuple(range(len(verts)-angles, len(verts)))])
    mats.extend([2, 2])
    return mesh(name, verts, faces, mats)


def box(name, center, size, index, angle=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=(0, 0, angle))
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    obj.data.materials.append(MATS[index])
    return obj


def support(name, a, b, r1, r2, index):
    axis = Vector(b) - Vector(a)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2,
                                   depth=axis.length, location=(Vector(a)+Vector(b))*.5)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(MATS[index])
    return obj


def tower(center, number):
    bands = [(26, 33), (39, 31.5), (52, 29), (63, 26.8), (71, 23.5),
             (78, 19.7), (84, 15.7), (88, 12.0)]
    levels = [(0, 32, 4), (3.2, 32, 4), (3.6, 33.2, 2)]
    floor = 0
    for limit, radius in bands:
        while floor < limit:
            floor += 1
            z = 3.6 + floor * 4.09
            levels.extend([(z-1.02, radius-.13, 0), (z-.48, radius-.13, 3),
                           (z-.35, radius+.23, 2), (z, radius+.23, 2)])
        if limit < 88:
            levels.extend([(z+.35, radius, 2), (z+1.12, radius-.7, 2)])
    loft(f"KLCC_PETRONAS_{number}_CURTAIN_WALL", center, levels)
    crown = [(363.52,12.23,2),(366.4,12.4,2),(369.1,11.5,3),(372.3,10.1,2),
             (374.1,9.9,3),(376.6,8.8,2),(379.0,8.5,3),(381.5,7.35,2),
             (384.9,7.1,3),(387.6,6.25,2),(389.0,6.25,2),(392.3,5.3,3),
             (396.0,4.5,2),(404.0,3.35,6),(412.7,2.0,6),(422.2,1.5,6),
             (422.7,2.0,6),(423.4,1.55,6),(433.8,1,6),(436.0,1.2,6),
             (438.0,.68,6),(451.35,.23,6),(451.9,.07,6)]
    loft(f"KLCC_PETRONAS_{number}_CROWN", center, crown, 72, False)
    for sign in (-1,1):
        annex = center + sign*8
        box(f"T{number}_lobby_column", (annex, -27, 7), (1.3, 1.8, 14), 4)
    for side in (-1, 1):
        annex_center = center + (1 if center > 0 else -1)*24
        support(f"T{number}_entry_mast", (annex_center,side*23,0),
                (annex_center,side*23,16.6), .52, .40, 2)


spacing = json.loads((ROOT / "data/research/petronas_placement.json").read_text())["spacing_metres"]
for x, number in ((-spacing/2, 1), (spacing/2, 2)):
    tower(x, number)
bridge_length = 58.4
for z in (169.9, 174.5, 178.8):
    box("KLCC_SKYBRIDGE_DECK", (0,0,z), (bridge_length,7.4,.75), 2)
for side in (-1,1):
    for floor in (172.15,176.6):
        box("KLCC_SKYBRIDGE_GLAZING", (0,side*3.53,floor), (bridge_length,.10,3.82), 0)
    for bay in range(25):
        bay_x = -bridge_length/2 + .38 + bay*2.4
        box("KLCC_SKYBRIDGE_MULLION", (bay_x,side*3.62,174.42), (.13,.20,8.45), 2)
    for end in (-1,1):
        support("KLCC_SKYBRIDGE_INCLINED_LEG",
                (end*27.0,side*2.42,119.3),(0,side*2.42,169.35),1.17,.96,2)
for end in (-1,1):
    box("KLCC_SKYBRIDGE_TOWER_CONNECTION", (end*30.4,0,174.0), (7.5,8.2,9.35), 3)

# Align model X from Tower 1 to Tower 2 using the geographic placement manifest.
placement = ROOT / "data/research/petronas_placement.json"
existing = list(bpy.context.scene.objects)
if placement.exists():
    info = json.loads(placement.read_text())
    turn = info["heading_radians_east_ccw"]
    parent = bpy.data.objects.new("KLCC_PETRONAS_WGS84_PLACEMENT",None)
    bpy.context.collection.objects.link(parent)
    for obj in existing:
        obj.parent = parent
    parent.rotation_euler.z = turn
    parent.location = (*info["midpoint_east_north"], 0)

bpy.ops.object.select_all(action="DESELECT")
for obj in existing:
    obj.select_set(True)
if placement.exists():
    parent.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(EXPORT / "petronas.glb"), use_selection=True, export_apply=True)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.world = bpy.data.worlds.new("KL daylight study")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
sky = scene.world.node_tree.nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_elevation = math.radians(38)
sky.sun_rotation = math.radians(154)
sky.altitude = .031
sky.air_density = 1.14
sky.dust_density = .64
sky.ozone_density = 1.0
scene.world.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = .25

datum = material("Neutral exterior study ground", (.165, .18, .16), 0, .79)
mesh("Model-review datum only", [(-1500,-1500,-.05),(1500,-1500,-.05),
      (1500,1500,-.05),(-1500,1500,-.05)], [(0,1,2,3)], [0], [datum])

scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = min(5, os.cpu_count() or 5)
scene.render.resolution_x = 840
scene.render.resolution_y = 820
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
bpy.ops.object.camera_add()
scene.camera = bpy.context.object
center = Vector((*info["midpoint_east_north"], 0)) if placement.exists() else Vector((0,0,0))
cameras = {
    "park_study": ((0,-318,2.0),(0,0,201),24),
    "north_study": ((-20,410,105),(0,0,218),30),
    "bridge": ((87,-143,167),(0,0,174),45),
    "crown": ((105,-224,423),(0,0,389),43),
    "overhead": ((-18,-39,690),(0,0,285),55),
    "south_east": ((365,-345,286),(0,0,223),36),
    "south_west": ((-344,-354,258),(0,0,223),36),
    "north_east": ((380,345,238),(0,0,222),36),
    "north_west": ((-360,374,275),(0,0,222),36),
    "east_side": ((430,10,200),(0,0,222),31),
    "west_side": ((-430,10,200),(0,0,222),31),
}
manifest = {}
for index, (name,(eye,look,lens)) in enumerate(cameras.items()):
    c = scene.camera if index == 0 else bpy.data.objects.new("CAM_"+name,bpy.data.cameras.new(name))
    if index != 0:
        scene.collection.objects.link(c)
    c.name = "CAM_"+name
    c.location = center+Vector(eye)
    target = center+Vector(look)
    c.rotation_euler = (target-c.location).to_track_quat("-Z","Y").to_euler()
    c.data.lens = lens
    c.data.clip_end = 2200
    manifest[name] = {"east_north_up": list(c.location), "target_east_north_up": list(target),
                      "lens_mm": lens, "horizontal_fov_deg": math.degrees(c.data.angle_x),
                      "renderer": "Blender Cycles CPU", "exposure": "AgX default",
                      "reference_alignment": "study framing"}
(SOURCE/"camera.json").write_text(json.dumps(manifest,indent=2)+"\n")
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"petronas.blend"))
print("Tower exterior stats", len(existing), sum(len(o.data.vertices) for o in existing))
for name in os.getenv("REALKL_RENDER_VIEWS","park_study,bridge").split(","):
    if name in manifest:
        scene.camera = bpy.data.objects["CAM_"+name]
        scene.render.filepath = str(IMAGES/f"petronas_{name}.png")
        bpy.ops.render.render(write_still=True)
