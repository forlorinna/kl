"""Build an editable Blender master from the OSM route and sampled Copernicus DSM."""
import json
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path.cwd()
DATA = json.loads((ROOT/"world/tiles/stage2_corridor.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system = "METRIC"


def material(name, value, roughness):
    item = bpy.data.materials.new(name)
    item.diffuse_color = (*value,1)
    item.use_nodes = True
    bsdf = item.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*value,1)
    bsdf.inputs["Roughness"].default_value = roughness
    return item


def mesh(name, vertices, faces, shader):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(shader)
    return obj


def faces_for(vertices):
    return [tuple(range(i,i+4)) for i in range(0,len(vertices),4)]


terrain = DATA["terrain"]
columns, rows = terrain["columns"], terrain["rows"]
x0,y0 = terrain["grid_origin"]
step = terrain["step_m"]
heights = terrain["heights"]
verts = []
for row in range(rows):
    for column in range(columns):
        neighborhood = [heights[y*columns+x] for y in range(max(0,row-1),min(rows,row+2))
                        for x in range(max(0,column-1),min(columns,column+2))]
        height = min(heights[row*columns+column],sum(neighborhood)/len(neighborhood))-.44
        verts.append((x0+column*step,y0+row*step,height))
faces = [(k,k+1,k+columns+1,k+columns) for row in range(rows-1)
         for k in range(row*columns,(row+1)*columns-1)]
ground = mesh("Copernicus GLO-30 terrain",verts,faces,material("Coarse DSM terrain",(.073,.121,.066),.94))
for polygon in ground.data.polygons:
    polygon.use_smooth = True

asphalt = material("Photographic asphalt",(.045,.044,.043),.86)
nodes = asphalt.node_tree.nodes
texture = nodes.new("ShaderNodeTexImage")
texture.image = bpy.data.images.load(str(ROOT/"assets/source/blender/textures/Diffuse.jpg"))
asphalt.node_tree.links.new(texture.outputs["Color"],nodes.get("Principled BSDF").inputs["Base Color"])
concrete = material("Concrete road deck edge",(.121,.124,.118),.87)
paint = material("White centre guide markings",(.53,.54,.51),.89)
points = DATA["points"]
side_dirs = []
for i,point in enumerate(points):
    a = Vector(points[max(i-1,0)][:2])
    b = Vector(points[min(i+1,len(points)-1)][:2])
    direction = (b-a).normalized()
    if direction.length_squared < .5:
        direction = (Vector(points[i+1][:2])-Vector(point[:2])).normalized()
    side_dirs.append(Vector((-direction.y,direction.x)))

vertices, markings, sides = [],[],[]
used = set()
for i,(p,q) in enumerate(zip(points,points[1:])):
    key = tuple(sorted((tuple(p[:2]),tuple(q[:2]))))
    if key in used:
        continue
    used.add(key)
    a,b = Vector(p[:2]),Vector(q[:2])
    side_a,side_b = side_dirs[i],side_dirs[i+1]
    local = [
        (*(a+side_a*p[4]/2),p[2]),(*(a-side_a*p[4]/2),p[2]),
        (*(b-side_b*q[4]/2),q[2]),(*(b+side_b*q[4]/2),q[2]),
    ]
    vertices.extend(local)
    for u,v in ((local[0],local[3]),(local[2],local[1])):
        sides.extend([u,v,(v[0],v[1],v[2]-.20),(u[0],u[1],u[2]-.20)])
    if min(p[4],q[4]) >= 5.2 and (p[3]+q[3])*.5 % 24.0 < 10.0:
        markings.extend([(*(a+side_a*.045),p[2]+.018),(*(a-side_a*.045),p[2]+.018),
                         (*(b-side_b*.045),q[2]+.018),(*(b+side_b*.045),q[2]+.018)])

road = mesh("OSM corridor asphalt",vertices,faces_for(vertices),asphalt)
uv = road.data.uv_layers.new(name="Asphalt metre UV")
for loop in road.data.loops:
    point = road.data.vertices[loop.vertex_index].co
    uv.data[loop.index].uv = (point.x/4,point.y/4)
mesh("Centre line study",markings,faces_for(markings),paint)
mesh("Road deck edges",sides,faces_for(sides),concrete)
bpy.ops.file.pack_all()

source = ROOT/"assets/source/blender/driving_corridor"
source.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(source/"realkl_driving_corridor.blend"))
bpy.ops.export_scene.gltf(filepath=str(ROOT/"engine/art/stage2_corridor.glb"))
print(f"road strips={len(used)}; terrain quads={len(faces)}")
