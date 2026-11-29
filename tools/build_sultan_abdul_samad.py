"""Independent Blender landmark master grounded in the mapped outline and reference photos."""
import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path.cwd()
SOURCE = ROOT/"assets/source/blender/sultan_abdul_samad"
RENDERS = ROOT/"build/stage2-sultan"
RENDERS.mkdir(parents=True,exist_ok=True)
DIMS = json.loads((SOURCE/"dimensions.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system="METRIC"


def material(name,color,metal=0,roughness=.68):
    item=bpy.data.materials.new(name)
    item.use_nodes=True
    item.diffuse_color=(*color,1)
    shader=item.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value=(*color,1)
    shader.inputs["Metallic"].default_value=metal
    shader.inputs["Roughness"].default_value=roughness
    return item


terra=material("Fired brick / Poly Haven",(.39,.18,.087))
stone=material("Limestone and pale lime render",(.68,.56,.38),0,.78)
band=material("Carved limestone / lit edges",(.79,.68,.51),0,.61)
copper=material("Ochre copper sheets",(.49,.18,.058),.72,.28)
dark=material("Vent and window recess",(.048,.035,.032),0,.86)
roofmat=material("Weathered terracotta roof",(.37,.105,.046),0,.72)
clock=material("Clock enamel",(.062,.077,.077),.15,.34)
dial=material("Clock indices and hands",(.88,.79,.61),.3,.39)
n=terra.node_tree.nodes
for item,input_name in [("Diffuse","Base Color"),("nor_gl","Normal"),("Rough","Roughness")]:
    path=SOURCE/f"brick_{item}.jpg"
    if not path.is_file():
        continue
    tex=n.new("ShaderNodeTexImage")
    tex.image=bpy.data.images.load(str(path))
    tex.image.colorspace_settings.name="sRGB" if item=="Diffuse" else "Non-Color"
    source=tex.outputs["Color"]
    if item=="nor_gl":
        normal=n.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value=.37
        terra.node_tree.links.new(source,normal.inputs["Color"])
        source=normal.outputs["Normal"]
    terra.node_tree.links.new(source,n["Principled BSDF"].inputs[input_name])


def mesh(name,points,faces,shader):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.update()
    obj=bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(shader)
    if shader==terra:
        uv=data.uv_layers.new(name="Masonry UV")
        for face in data.polygons:
            for loop in face.loop_indices:
                p=data.vertices[data.loops[loop].vertex_index].co
                axis=p.y if abs(face.normal.x)>abs(face.normal.y) else p.x
                uv.data[loop].uv=(axis/2.1,p.z/2.1)
    return obj


def box(name, x,y,z, sx,sy,sz,mat,edge=0):
    v=[(x+a*sx*.5,y+b*sy*.5,z+c*sz*.5)
       for a,b,c in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                     (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    obj=mesh(name,v,[(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],mat)
    if edge:
        bevel=obj.modifiers.new("Eased masonry edges","BEVEL")
        bevel.width=edge
        bevel.segments=2
    return obj


def revolution(name,x,y,profile,mat,sides=48):
    verts=[(x+r*math.cos(j*math.tau/sides),y+r*math.sin(j*math.tau/sides),z)
           for z,r in profile for j in range(sides)]
    faces=[(k*sides+i,k*sides+(i+1)%sides,(k+1)*sides+(i+1)%sides,(k+1)*sides+i)
           for k in range(len(profile)-1) for i in range(sides)]
    faces.extend([tuple(reversed(range(sides))),tuple(range(len(verts)-sides,len(verts)))])
    obj=mesh(name,verts,faces,mat)
    for face in obj.data.polygons[:-2]:
        face.use_smooth=sides>12
    return obj


def arch(name,x,y,z,span,rise,thick,depth,mat):
    n=18
    points=[]
    for offset in (0,depth):
        for i in range(n+1):
            a=i*math.pi/n
            roundness=math.sin(a)**.86
            points.extend([(x+span*.5*math.cos(a),y+offset,z+rise*roundness),
                           (x+(span*.5+thick)*math.cos(a),y+offset,z+(rise+thick)*roundness)])
    p=(n+1)*2
    faces=[]
    for s in range(n):
        k=2*s
        faces.extend([(k+2,k,k+1,k+3),(k+p,k+p+2,k+p+3,k+p+1),
                      (k,k+2,k+p+2,k+p),(k+3,k+1,k+p+1,k+p+3)])
    faces.extend([(0,p,p+1,1),(p-2,p-1,2*p-1,2*p-2)])
    return mesh(name,points,faces,mat)


def arcade(x,y,floor,span,zbase,mat=stone):
    half=span*.5
    top=3.0 if floor==0 else 2.17
    rise=1.64 if floor==0 else 1.2
    upright=.32 if floor==0 else .21
    for d in (-1,1):
        side=x+d*(half+upright*.5)
        box("Arch pier",side,y+.24,zbase+top*.5,upright,.61,top,mat,.04)
        box("Impost course",side,y+.19,zbase+top,.48,.76,.18,band)
    arch("Masonry voussoir band",x,y,zbase+top,span,rise,.25,.55,mat)
    arch("Inner brick rebate",x,y+.37,zbase+top,span,rise,.14,.42,terra)
    box("Recess behind the arcade",x,y+2.25,zbase+top*.76,span+.40,.2,top+rise*.64,dark)


outline=[(-p[0],p[1]) for p in DIMS["mapped_outline_m"][:-1]]
xlo,xhi=min(v[0] for v in outline),max(v[0] for v in outline)
for (ax,ay),(bx,by) in zip(outline,outline[1:]+outline[:1]):
    if max(ay,by)<14 and abs(ax-bx)>1.1:
        continue
    obj=mesh("Mapped side and rear footprint wall",[(ax,ay,0),(bx,by,0),(bx,by,10.4),(ax,ay,10.4)],[(0,1,2,3)],terra)
    obj.data.materials.append(stone)
roof=mesh("OSM plan / terracotta roof surface",[(x,y,10.5) for x,y in outline],[tuple(range(len(outline)))],roofmat)
if roof.data.polygons[0].normal.z<0:
    roof.data.polygons[0].flip()

front_elements=[]
for direction in (-1,1):
    for index in range(22):
        x=direction*(12.6+4.24*index)
        if x<xlo+2.4 or x>xhi-2.4 or abs(abs(x)-41.5)<4.4:
            continue
        y=.9+max(0,abs(x)-43)*.155
        front_elements.append((x,y))
        arcade(x,y,0,3.48,.46)
        arcade(x,y+.06,1,2.90,5.44)
        box("Spandrel brick strips",x,y+.43,5.05,4.18,.64,.61,terra)
        box("Balustrade sill",x,y+.15,5.53,4.12,.84,.24,band)
        for j in range(6):
            box("Gallery baluster",x+(j-2.5)*.57,y+.24,5.93,.105,.18,.62,stone,.02)
        for height,rise,offset in [(9.3,.18,.58),(9.73,.24,.78),(10.68,.32,.90)]:
            box("Continuous articulated cornice",x,y+offset/2,height,4.20,offset,rise,band,.02)
        box("West roof fascia",x,y+.53,10.17,4.23,.76,.75,terra)
        box("Gallery base",x,y+.52,.22,4.19,.98,.42,stone)

for x in (-8.2,0,8.2):
    arcade(x,-.65,0,6.02,.28)
    arch("West entrance contrasting arch",x,-.89,3.28,6.18,1.83,.46,.28,terra)
    box("Entrance parapet",x,0.0,5.88,8.12,1.18,.55,band,.04)
    box("Entrance upper spandrel",x,.18,6.45,8.12,.84,.68,terra)
    if x:
        arcade(x,.62,1,3.0,6.78)
        box("Upper portico eave",x,.88,10.56,8.25,1.10,.34,band)

for center in (-41.5,41.5):
    y=2.4
    revolution("Round stair turret masonry",center,y,[(0,3.25),(12.5,3.25),(12.78,3.43),(16.95,3.21)],terra,48)
    for z,r in [(4.97,3.38),(5.41,3.49),(10.58,3.5),(11.0,3.48),(12.35,3.44),(16.47,3.57),(16.91,3.59)]:
        revolution("Turret limestone stringcourse",center,y,[(z-.13,r),(z+.13,r)],band)
    for i in range(10):
        a=math.tau*i/10
        panel=box("Turret arched window recess",0,0,0,.59,.12,2.27,dark,.065)
        panel.location=(center+3.25*math.cos(a),y+3.25*math.sin(a),14.33)
        panel.rotation_euler.z=a+math.pi/2
    revolution("Copper onion cupola",center,y,[(17.0,3.51),(17.57,3.33),(18.73,3.22),
               (19.65,2.88),(20.44,2.02),(21.08,1.17),(21.46,.52),(21.80,.25),(22.14,0.1)],copper,64)
    revolution("Cupola spindle finial",center,y,[(22.14,.2),(22.35,.24),(22.61,.105),(23.8,.015)],dial,24)
    for i in range(15):
        a=math.tau*i/15
        ornament=box("Turret entablature dentil",0,0,0,.29,.39,.24,stone,.018)
        ornament.location=(center+3.54*math.cos(a),y+3.54*math.sin(a),16.83)
        ornament.rotation_euler.z=a

tower_y=3.5
box("Central clock tower lower body",0,tower_y,10.05,8.05,7.2,9.2,terra,.12)
box("Central clock tower main shaft",0,tower_y,21.8,5.93,5.94,14.4,terra,.08)
for x in (-2.7,-.9,.9,2.7):
    box("Vertical stone shaft rib",x,.48,21.1,.20,.22,12.7,band,.009)
for x in (-1.73,0,1.73):
    box("Tower needle arch recess",x,.44,24.9,.56,.18,2.57,dark,.02)
    arch("Pale shaft arch framing",x,.27,26.18,.60,.83,.14,.19,stone)
for z,s,h in [(14.7,7.62,.35),(28.84,6.49,.42),(29.58,7.01,.38),
              (30.18,7.34,.39),(35.05,7.45,.44),(35.60,7.08,.48)]:
    box("Carved tower belt course",0,tower_y,z,s,s,h,band,.06)
box("Clock room",0,tower_y,32.52,6.44,6.44,4.4,stone,.075)
for face in range(4):
    a=face*math.pi/2
    radial=Vector((math.sin(a),-math.cos(a),0))
    perpendicular=Vector((math.cos(a),math.sin(a),0))
    center=Vector((0,tower_y,32.58))+radial*3.33
    for radius,depth,mat in [(1.62,.10,band),(1.48,.13,clock),(1.39,.03,clock)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=radius,depth=depth,location=center+radial*.045)
        obj=bpy.context.object
        obj.name="Clock face enamel and stone surround"
        obj.rotation_euler=radial.to_track_quat("Z","Y").to_euler()
        obj.data.materials.append(mat)
        center+=radial*.052
    for tick in range(12):
        p=math.tau*tick/12
        loc=center+perpendicular*(1.15*math.sin(p))+Vector((0,0,1))*(1.15*math.cos(p))
        mark=box("Clock index",0,0,0,.09,.06,.15,dial,.012)
        mark.location=loc
        mark.rotation_euler.z=a
    for length,theta in [(.91,.57),(.70,-.83)]:
        hand=box("Clock hand",0,0,0,.083,.055,length,dial,.012)
        hand.location=center+radial*.032+perpendicular*(math.sin(theta)*length*.40)+Vector((0,0,1))*(math.cos(theta)*length*.40)
        hand.rotation_euler=(0,theta,a)

revolution("Central copper onion dome",0,tower_y,[(35.59,3.25),(36.20,3.04),(37.11,2.71),(37.81,2.19),
           (38.32,1.47),(38.64,.89),(38.94,.45),(39.08,.29)],copper,72)
revolution("Clock tower upper lantern and finial",0,tower_y,[(39.08,.32),(39.25,.55),(39.75,.37),(40.13,.17),
           (40.24,.24),(40.45,.10),(41,.015)],dial,24)

building=[obj for obj in scene.objects if obj.type=="MESH"]
bpy.ops.file.pack_all()

scene.render.engine="CYCLES"
scene.cycles.samples=16
scene.cycles.use_denoising=False
scene.render.resolution_x=1050
scene.render.resolution_y=650
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-.38
scene.world=bpy.data.worlds.new("Sultan daylight")
scene.world.use_nodes=True
tree=scene.world.node_tree
sky=tree.nodes.new("ShaderNodeTexSky")
sky.sky_type="NISHITA"
sky.sun_elevation=math.radians(46)
sky.sun_rotation=math.radians(144)
tree.links.new(sky.outputs["Color"],tree.nodes["Background"].inputs["Color"])
tree.nodes["Background"].inputs["Strength"].default_value=.24
review_ground=material("Offline review datum",(.12,.14,.11),0,.94)
mesh("Review datum", [(-385,-380,-.07),(385,-380,-.07),(385,380,-.07),(-385,380,-.07)],[(0,1,2,3)],review_ground)
bpy.ops.object.camera_add()
cam=bpy.context.object
scene.camera=cam
cam.data.clip_end=900
views={"west":((0,-178,9.5),(0,9,17),26),
       "clock":((3,-80,22),(0,3,26),63),
       "southwest":((133,-145,32),(8,20,12),35),
       "northwest":((-133,-145,33),(-7,21,13),36),
       "roof":((112,62,135),(0,30,0),32)}
for name,(eye,target,lens) in views.items():
    cam.location=eye
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.lens=lens
    if name in os.getenv("REALKL_SULTAN_VIEWS","west").split(","):
        scene.render.filepath=str(RENDERS/f"sultan_{name}.png")
        bpy.ops.render.render(write_still=True)
(SOURCE/"cameras.json").write_text(json.dumps(views,indent=2)+"\n")
bpy.ops.wm.save_as_mainfile(filepath=str(SOURCE/"sultan_abdul_samad.blend"))

# Keep the editable elements in the mother file and batch the delivered mesh by
# material to keep draw calls low in the Android runtime.
groups={}
for obj in building:
    groups.setdefault(obj.data.materials[0].name,[]).append(obj)
bpy.ops.object.select_all(action="DESELECT")
runtime=[]
for shader,objects in groups.items():
    for obj in objects:
        bpy.context.view_layer.objects.active=obj
        for modifier in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        obj.select_set(True)
    if len(objects)>1:
        bpy.ops.object.join()
    merged=bpy.context.object
    merged.name="Sultan Abdul Samad — "+shader
    merged.select_set(False)
    runtime.append(merged)

anchor=bpy.data.objects.new("OSM building 801337963 / UTM anchor",None)
bpy.context.collection.objects.link(anchor)
anchor.location=(*DIMS["origin_east_north_m"],DIMS["road_relative_height_m"])
axis=DIMS["north_axis"]
anchor.rotation_euler.z=math.atan2(axis[1],axis[0])-math.pi
bpy.ops.object.select_all(action="DESELECT")
anchor.select_set(True)
for obj in runtime:
    obj.parent=anchor
    obj.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(ROOT/"engine/art/sultan_abdul_samad.glb"),use_selection=True,export_apply=True)
print(f"Finished Sultan Abdul Samad master with {len(building)} source meshes and {len(runtime)} runtime batches.")
