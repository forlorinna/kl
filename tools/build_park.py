"""Create the KLCC map-derived park surface mother file and GLB."""
import json
import math
import random
from pathlib import Path

import bpy

ROOT = Path.cwd()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"


def material(name, color, metal=0.0, roughness=.6):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = roughness
    return mat


materials = {
    "base": material("KLCC local datum groundwork", (.050,.084,.037), roughness=.92),
    "park": material("Tropical lawn preview", (.096,.174,.048), roughness=.87),
    "path": material("KLCC walk paving approximation", (.39,.348,.284), roughness=.82),
    "road": material("Scanned asphalt · Dimitrios Savva / Poly Haven", (.18,.18,.18), roughness=.86),
    "edge": material("Lake retaining edge", (.38,.337,.267), roughness=.73),
    "water": material("Lake Symphony water", (.048,.109,.081), metal=.45, roughness=.25),
}
for kind, prefix in (("road",""),("park","grass_ground_"),("path","grass_concrete_pavement_")):
    tree = materials[kind].node_tree
    shader = tree.nodes.get("Principled BSDF")
    for map_name, color_space, shader_input in (
        ("Diffuse","sRGB","Base Color"), ("nor_gl","Non-Color","Normal"), ("Rough","Non-Color","Roughness")
    ):
        tex = tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(ROOT / f"assets/source/blender/textures/{prefix}{map_name}.jpg"))
        tex.image.colorspace_settings.name = color_space
        output = tex.outputs["Color"]
        if map_name == "nor_gl":
            normal = tree.nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value = .48
            tree.links.new(output, normal.inputs["Color"])
            output = normal.outputs["Normal"]
        tree.links.new(output, shader.inputs[shader_input])


def mesh(name, triangles, mat, z):
    pts, faces = [], []
    for triangle in triangles:
        start = len(pts)
        pts.extend((x,y,z) for x,y in triangle)
        faces.append(tuple(range(start,len(pts))))
    geo = bpy.data.meshes.new(name)
    geo.from_pydata(pts, [], faces)
    geo.update()
    obj = bpy.data.objects.new(name, geo)
    bpy.context.collection.objects.link(obj)
    geo.materials.append(mat)
    uv = geo.uv_layers.new(name="Meters UV")
    for loop in geo.loops:
        vert = geo.vertices[loop.vertex_index]
        uv.data[loop.index].uv = (vert.co.x/2.0, vert.co.y/2.0)
    return obj


ground = [[(-780,-750),(930,-750),(930,530)],[(-780,-750),(930,530),(-780,530)]]
mesh("KLCC_STUDY_SURFACE_DATUM",ground,materials["base"],-.55)
source = json.loads((ROOT/"world/tiles/klcc_surfaces.json").read_text())
z = {"park":-.21, "road":.005, "path":.045, "edge":.09, "water":.02}
by_kind = {kind:[] for kind in z}
for feature in source["features"]:
    by_kind[feature["kind"]].extend(feature["triangles"])
for kind, triangles in by_kind.items():
    if triangles:
        mesh(f"KLCC_{kind.upper()}",triangles,materials[kind],z[kind])
# The licensed vegetation geometry is retained in the mother file. Rasterize it
# for repeated distant mapped tree positions to keep their cost bounded on phones.
from mathutils import Vector

vegetation = ROOT/"assets/source/blender/vegetation/island_tree_02/island_tree_02.gltf"
before = set(scene.objects)
bpy.ops.import_scene.gltf(filepath=str(vegetation))
model = [obj for obj in scene.objects if obj not in before]
parts = [obj for obj in model if obj.type == "MESH"]
bounds = [obj.matrix_world @ Vector(corner) for obj in parts for corner in obj.bound_box]
floor = min(v.z for v in bounds)
height = max(v.z for v in bounds) - floor
width = max(max(v.x for v in bounds)-min(v.x for v in bounds),
            max(v.y for v in bounds)-min(v.y for v in bounds))
side = max(height,width)*1.12
for obj in before:
    obj.hide_render = True
target = Vector((sum(v.x for v in bounds)/len(bounds),sum(v.y for v in bounds)/len(bounds),floor+height/2))
bpy.ops.object.camera_add(location=target+Vector((0,-22,0)))
camera = bpy.context.object
camera.rotation_euler = (target-camera.location).to_track_quat("-Z","Y").to_euler()
camera.data.type = "ORTHO"
camera.data.ortho_scale = side
scene.camera = camera
scene.world = bpy.data.worlds.new("Foliage bake ambient")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (.63,.71,.79,1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = .7
bpy.ops.object.light_add(type="SUN")
bpy.context.object.rotation_euler = (math.radians(32),math.radians(-27),math.radians(19))
bpy.context.object.data.energy = 1.7
scene.render.engine = "CYCLES"
scene.cycles.samples = 9
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 448
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = "RGBA"
bake = ROOT/"build/renders/park_tree_impostor.png"
bake.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(bake)
bpy.ops.render.render(write_still=True)
for obj in before:
    obj.hide_render = False
for obj in set(scene.objects)-before:
    obj.hide_render = True
    obj.hide_set(True)

canopy = material("Baked CC0 foliage card", (.25,.35,.15), roughness=.91)
canopy.use_backface_culling = False
canopy.surface_render_method = "DITHERED"
material_nodes = canopy.node_tree
color = material_nodes.nodes.new("ShaderNodeTexImage")
color.image = bpy.data.images.load(str(bake))
material_shader = material_nodes.nodes.get("Principled BSDF")
material_nodes.links.new(color.outputs["Color"],material_shader.inputs["Base Color"])
solid = material_nodes.nodes.new("ShaderNodeMath")
solid.operation = "GREATER_THAN"
solid.inputs[1].default_value = .46
material_nodes.links.new(color.outputs["Alpha"],solid.inputs[0])
material_nodes.links.new(solid.outputs[0],material_shader.inputs["Alpha"])
verts, faces = [], []
rng = random.Random(278759)
for record in source["mapped_trees"]:
    x,y = record["xy"]
    scale = rng.uniform(4.8,9.5) / height
    angle = rng.uniform(0,math.tau)
    span = side*scale
    z = (height-side)*.5*scale - .19
    for axis in (angle,angle+math.pi/2):
        dx,dy = math.cos(axis)*span/2,math.sin(axis)*span/2
        offset = len(verts)
        verts.extend([(x-dx,y-dy,z),(x+dx,y+dy,z),(x+dx,y+dy,z+span),(x-dx,y-dy,z+span)])
        faces.append(tuple(range(offset,offset+4)))
data = bpy.data.meshes.new("KLCC_OSM_TREE_CARDS")
data.from_pydata(verts,[],faces)
data.update()
trees = bpy.data.objects.new("KLCC_OSM_TREE_CARDS",data)
bpy.context.collection.objects.link(trees)
data.materials.append(canopy)
tree_uv = data.uv_layers.new(name="Canopy atlas UV")
for polygon in data.polygons:
    for i, loop in enumerate(polygon.loop_indices):
        tree_uv.data[loop].uv = ((0,0),(1,0),(1,1),(0,1))[i]

bpy.ops.file.pack_all()
destination = ROOT/"assets/source/blender/klcc_park"
destination.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(destination/"klcc_park.blend"))
bpy.ops.object.select_all(action="DESELECT")
for obj in before | {trees}:
    obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/"engine/art/klcc_terrain.glb"), use_selection=True)
print("KLCC runtime mesh vertices",sum(len(o.data.vertices) for o in before | {trees}),
      len(source["mapped_trees"]), "OSM tree placements")
