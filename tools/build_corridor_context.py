"""Create batched contextual building meshes from mapped non-landmark outlines."""
import json
from pathlib import Path

import bpy

R=Path.cwd()
data=json.loads((R/"world/tiles/stage2_buildings.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system="METRIC"

def material(name, tint):
    shader=bpy.data.materials.new(name)
    shader.diffuse_color=(*tint,1)
    shader.use_nodes=True
    p=shader.node_tree.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value=.82
    if name!="Context roof":
        noise=shader.node_tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value=8
        tint_node=shader.node_tree.nodes.new("ShaderNodeValToRGB")
        tint_node.color_ramp.elements[0].color=(*(v*.73 for v in tint),1)
        tint_node.color_ramp.elements[1].color=(*tint,1)
        shader.node_tree.links.new(noise.outputs["Fac"],tint_node.inputs["Fac"])
        shader.node_tree.links.new(tint_node.outputs["Color"],p.inputs["Base Color"])
    p.inputs["Base Color"].default_value=(*tint,1)
    return shader

mats=[material("Context masonry",(.31,.27,.24)),material("Context concrete",(.40,.39,.34)),
      material("Context plaster",(.55,.52,.45)),material("Context roof",(.21,.125,.09))]
vertices=[]; faces=[]; indexes=[]
for building in data["features"]:
    coords=building["footprint_m"]
    if len(coords)<3:
        continue
    signed=sum(ax*by-bx*ay for (ax,ay),(bx,by) in zip(coords,coords[1:]+coords[:1]))
    if signed<0:
        coords=list(reversed(coords))
    base=building["base_m"]
    height=building["wall_to_roof_m"]
    count=len(coords)
    start=len(vertices)
    vertices.extend([(x,y,base+z) for z in (0,height) for x,y in coords])
    for i in range(count):
        a=start+i; b=start+(i+1)%count
        faces.append((a,b,b+count,a+count))
        indexes.append(building["id"]%3)
    faces.append(tuple(range(start+count,start+2*count)))
    indexes.append(3)

mesh=bpy.data.meshes.new("Mapped building footprints and heights")
mesh.from_pydata(vertices,[],faces)
mesh.update()
obj=bpy.data.objects.new("Stage 2 geographic context shells",mesh)
bpy.context.collection.objects.link(obj)
for material_item in mats:
    mesh.materials.append(material_item)
for face,index in zip(mesh.polygons,indexes):
    face.material_index=index
bpy.ops.export_scene.gltf(filepath=str(R/"engine/art/stage2_context.glb"))
print("context buildings",len(data["features"]),"mesh faces",len(mesh.polygons))
