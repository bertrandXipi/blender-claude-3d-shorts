"""Test DoD (a) : passe par le vrai serveur MCP (stdio) et crée un cube dans Blender."""
import asyncio, os, socket, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))

def wait_port(port=9876, timeout=90):
    t0 = time.time()
    while time.time() - t0 < timeout:
        with socket.socket() as s:
            if s.connect_ex(("localhost", port)) == 0:
                return True
        time.sleep(1)
    return False

async def main():
    assert wait_port(), "Blender n'écoute pas sur 9876"
    params = StdioServerParameters(
        command="uv",
        args=["run", "--directory", f"{ROOT}/vendor/blender-mcp", "mcp-for-blender"],
        env={**os.environ, "DISABLE_TELEMETRY": "true", "BLENDER_MCP_DISABLE_TELEMETRY": "true"},
    )
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]
            print("OUTILS:", tools)
            code = ("import bpy\n"
                    "bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,3))\n"
                    "bpy.context.active_object.name='CubeTestMCP'\n"
                    "print([o.name for o in bpy.data.objects])")
            tool = "execute_blender_code" if "execute_blender_code" in tools else next(t for t in tools if "code" in t)
            res = await s.call_tool(tool, {"code": code})
            print("RESULTAT:", [c.text for c in res.content if hasattr(c, "text")])

asyncio.run(main())
