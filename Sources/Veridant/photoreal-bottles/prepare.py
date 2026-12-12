"""Reduce the CC0 source bottles in background Blender, retaining materials and UVs."""
from pathlib import Path
import json
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(HERE / "bottles.gltf"))
result = {}
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        continue
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    modifier = obj.modifiers.new("Game silhouette reduction", "DECIMATE")
    modifier.ratio = .28
    modifier.delimit = {"UV", "MATERIAL"}
    modifier.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    mesh = obj.data
    mesh.calc_loop_triangles()
    positions = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    low = Vector(tuple(min(p[i] for p in positions) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in positions) for i in range(3)))
    centre = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    height = high.z - low.z
    normal_matrix = obj.matrix_world.to_3x3().inverted().transposed()
    uv = mesh.uv_layers.active.data
    triangles = []
    for triangle in mesh.loop_triangles:
        material = obj.material_slots[triangle.material_index].material.name
        points = [(positions[index] - centre) / height for index in triangle.vertices]
        normals = [(normal_matrix @ mesh.corner_normals[index].vector).normalized()
                   for index in triangle.loops]
        coords = [uv[index].uv for index in triangle.loops]
        if (points[1] - points[0]).cross(points[2] - points[0]).length < 1e-10:
            continue
        triangles.append([material, [list(p) for p in points],
                          [list(n) for n in normals], [list(t) for t in coords]])
    result[obj.name.rsplit("_", 1)[-1]] = triangles
    print(obj.name, len(triangles), flush=True)
    obj.select_set(False)
(HERE / "game-meshes.json").write_text(json.dumps(result, separators=(",", ":")))
bpy.ops.wm.save_as_mainfile(filepath=str(HERE / "game-bottles.blend"))
