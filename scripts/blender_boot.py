# Lancé par Blender (--python) : active l'addon MCP, coupe la télémétrie, garde les prefs.
import bpy
bpy.ops.preferences.addon_enable(module="blender_mcp_addon")
prefs = bpy.context.preferences.addons["blender_mcp_addon"].preferences
prefs.telemetry_consent = False
bpy.ops.wm.save_userpref()
bpy.context.scene.blendermcp_use_polyhaven = True
print("BOOT OK")
