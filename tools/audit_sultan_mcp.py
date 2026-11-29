"""Inspect the authored landmark through the installed local Blender MCP add-on."""
import asyncio
import json
from pathlib import Path
import socket

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=Path.cwd()
OUTPUT=ROOT/"build/stage2-sultan"
SOURCE=ROOT/"assets/source/blender/sultan_abdul_samad/sultan_abdul_samad.blend"


async def audit():
    params=StdioServerParameters(command=str(ROOT/"build/blender-mcp/bin/mcp-for-blender"))
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as client:
            await client.initialize()
            code=f"""
import bpy
from mathutils import Vector
for obj in list(bpy.context.scene.objects):
    if obj.name.startswith('RealKL_Audit_'):
        bpy.data.objects.remove(obj,do_unlink=True)
with bpy.data.libraries.load({str(SOURCE)!r},link=False) as (meta,loaded):
    loaded.objects=[name for name in meta.objects if name not in ('Camera','Review datum')]
meshes=[]
for obj in loaded.objects:
    if obj is not None and obj.type=='MESH':
        obj.name='RealKL_Audit_'+obj.name
        bpy.context.scene.collection.objects.link(obj)
        meshes.append(obj)
bpy.context.view_layer.update()
high=max((obj.matrix_world@Vector(v)).z for obj in meshes for v in obj.bound_box)
print('REAL_KL_SULTAN_MESHES',len(meshes),'HEIGHT_M',round(high,4))
assert abs(high-41.0)<0.001
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        a=area.spaces.active
        a.region_3d.view_location=(0,3,17)
        a.region_3d.view_rotation=Vector((0,-1,.013)).to_track_quat('Z','Y')
        a.region_3d.view_distance=162
        a.region_3d.view_perspective='ORTHO'
        a.shading.color_type='MATERIAL'
"""
            result=await client.call_tool("execute_blender_code",{"code":code})
            result_text=[item.text for item in result.content if item.type=="text"]
            (OUTPUT/"mcp-audit.json").write_text(json.dumps(result_text,indent=2)+"\n")
            assert not result.isError and "HEIGHT_M 41.0" in str(result_text),result_text

    args={"max_size":960,"filepath":str(OUTPUT/"sultan_mcp_viewport.png")}
    with socket.create_connection(("127.0.0.1",9876),timeout=30) as client:
        client.sendall(json.dumps({"type":"get_viewport_screenshot","params":args}).encode())
        raw=bytearray()
        while True:
            chunk=client.recv(65536)
            if not chunk:
                raise EOFError("Blender closed its connection")
            raw.extend(chunk)
            try:
                response=json.loads(raw)
            except json.JSONDecodeError:
                continue
            break
    assert response.get("status")=="success" and Path(args["filepath"]).is_file(),response
    (OUTPUT/"mcp-viewport.json").write_text(json.dumps(response,indent=2)+"\n")


if __name__=="__main__":
    asyncio.run(audit())
