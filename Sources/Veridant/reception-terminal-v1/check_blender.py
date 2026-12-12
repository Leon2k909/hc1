"""Import and retain an editable Blender copy, and validate the exported mesh."""
from pathlib import Path
import json
import math
import bpy

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "output/veridant/reception-terminal-v1"
source = OUT / "stage/models/props/shared/veridant_reception_terminal_v1/terminal.obj"
assert "filepath" in bpy.ops.wm.obj_import.get_rna_type().properties
bpy.ops.wm.obj_import(filepath=str(source))
bpy.context.scene.unit_settings.system = "IMPERIAL"
bpy.context.scene.unit_settings.scale_length = .0254
objects = [obj for obj in bpy.context.selected_objects if obj.type == "MESH"]
assert objects
triangles = 0
for obj in objects:
    obj.data.calc_loop_triangles()
    triangles += len(obj.data.loop_triangles)
    for vertex in obj.data.vertices:
        assert all(math.isfinite(value) for value in vertex.co)
    for polygon in obj.data.polygons:
        assert polygon.area > 1e-9
    assert obj.data.uv_layers
destination = Path(__file__).parent / "terminal.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(destination))
report = {"blender": bpy.app.version_string, "triangles": triangles, "meshes": len(objects),
          "finite_vertices": True, "nondegenerate_faces": True, "uv_present": True}
(OUT / "blender-check.json").write_text(json.dumps(report, indent=2))
print(report)
