import asyncio
import json
import os
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    work = Path("build/mcp-verification").resolve()
    work.mkdir(parents=True, exist_ok=True)
    server = StdioServerParameters(command=str(Path("build/blender-mcp/bin/mcp-for-blender").resolve()),
                                  env={**os.environ, "BLENDER_HOST": "127.0.0.1", "BLENDER_PORT": "9876"})
    async with stdio_client(server) as (reader, writer):
        async with ClientSession(reader, writer) as mcp:
            await mcp.initialize()
            async def call(name, args):
                output = await mcp.call_tool(name, args)
                if output.isError:
                    raise RuntimeError(str(output.content))
                return [{"type": item.type,
                         "result": getattr(item, "text", None),
                         "mime": getattr(item, "mimeType", None),
                         "encoded_size": len(getattr(item, "data", ""))} for item in output.content]
            calls = {}
            calls["initial"] = await call("get_scene_info", {})
            code = (
                "import bpy\n"
                "bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.7)\n"
                "obj = bpy.context.object\n"
                "obj.name = 'RealKL_MCP_Material_Check'\n"
                "mat = bpy.data.materials.new('RealKL brushed metal check')\n"
                "mat.diffuse_color = (0.21, 0.43, 0.51, 1)\n"
                "obj.data.materials.append(mat)\n"
                f"bpy.ops.wm.save_as_mainfile(filepath={str(work / 'check.blend')!r})\n"
                f"bpy.ops.export_scene.gltf(filepath={str(work / 'check.glb')!r})\n"
                "print(obj.name, len(obj.data.vertices), obj.active_material.name)"
            )
            calls["create_modify_save_export"] = await call("execute_blender_code", {"code": code})
            calls["scene_after"] = await call("get_scene_info", {})
            try:
                calls["viewport"] = await call("get_viewport_screenshot", {"max_size": 800})
            except RuntimeError as error:
                calls["viewport_error"] = str(error)
            (work/"mcp_results.json").write_text(json.dumps(calls, indent=2))
    if not all((work/name).is_file() for name in ("check.blend","check.glb")):
        raise RuntimeError("MCP export artifacts missing")
    print("MCP created and exported mesh")


if __name__ == "__main__":
    asyncio.run(main())
