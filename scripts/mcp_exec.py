"""Envoie un script Python à Blender via le serveur MCP (outil execute_blender_code).
Usage : vendor/blender-mcp/.venv/bin/python scripts/mcp_exec.py scripts/build_scene.py"""
import asyncio, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))


async def main(path):
    params = StdioServerParameters(
        command="uv",
        args=["run", "--directory", f"{ROOT}/vendor/blender-mcp", "mcp-for-blender"],
        env={**os.environ, "DISABLE_TELEMETRY": "true", "BLENDER_MCP_DISABLE_TELEMETRY": "true"},
    )
    async with stdio_client(params, errlog=open(os.devnull, "w")) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            # le Blender ouvert ne voit pas l'environnement de ce terminal : on lui transmet FILM
            code = f"import os\nos.environ['FILM'] = {os.environ.get('FILM', 'epicerie')!r}\n" + open(path).read()
            res = await s.call_tool("execute_blender_code", {"code": code})
            for c in res.content:
                print(getattr(c, "text", c))

asyncio.run(main(sys.argv[1]))
