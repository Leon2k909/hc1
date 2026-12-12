"""Stage the reflecting-pool stone pass while retaining current portal edits."""
from pathlib import Path
import ast
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Tools'))
import map_kit as K
import veridant_map as V
import veridant_pool_detail as Pool
import veridant_pool_coping as Coping

OUT = ROOT / 'output/veridant/pool-coping-v3'
RESOURCE = 'models/maps/veridant/pool-coping-v3'
STAGE = OUT / 'stage'
DEST = STAGE / 'Assets' / RESOURCE
DEST.mkdir(parents=True, exist_ok=True)
old_spec = importlib.util.spec_from_file_location('prior_pool', Path(__file__).with_name('previous-pool-detail.py'))
old_module = importlib.util.module_from_spec(old_spec)
old_spec.loader.exec_module(old_module)
old, new = K.Model(), K.Model()
old_module.build_into(old, K.Model(), V.POOL, V.POOL_KERB, V.WATER_Z)
Pool.build_into(new, K.Model(), V.POOL, V.POOL_KERB, V.WATER_Z)
assert repr(old.boxes) == repr(new.boxes)
assert repr(old.hulls) == repr(new.hulls)
V.configure(new)
K.write_obj(DEST / 'pool.obj', new, 'veridant_pool_v2')

# Use the already installed route transformation, rather than returning to an
# obsolete pool footprint along its widened neighbouring doorway.
tree = ast.parse((ROOT / 'Sources/Veridant/route-clearance-snd-v1/build.py').read_text())
namespace = {'np': np, 're': re, 'hashlib': hashlib, 'ROOT': STAGE,
             'STAGE': DEST, 'RESOURCE': RESOURCE, 'meshes': {}, 'guards': {}, 'foliage_meshes': set(),
             'portals': json.loads((ROOT / 'output/veridant/route-clearance-snd-v1/portals.json').read_text())}
names = {'vector', 'in_box', 'bar_mask', 'pool_y', 'warp', 'split_portal_faces', 'guard', 'mesh_variant'}
selected = [n for n in tree.body if
            (isinstance(n, ast.FunctionDef) and n.name in names) or
            (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'MOVE_BOXES' for t in n.targets))]
exec(compile(ast.Module(body=selected,
                        type_ignores=[]), 'current-route-transform', 'exec'), namespace)
replacement, moved = namespace['mesh_variant'](RESOURCE + '/pool.obj')

parent = ROOT / 'Assets/models/maps/veridant/route-clearance-snd-v1/model-8b781038b595.vmdl'
text = parent.read_text()
old_pool = 'models/maps/veridant/route-clearance-snd-v1/mesh-17dbd85c3a6d.obj'
assert text.count(old_pool) == 1
updated = text.replace(old_pool, replacement)
for paint, material in Coping.MATERIALS.items():
    pattern = rf'(from = "{paint}\.vmat" to = ")[^"]+("\s*\}})'
    updated, count = re.subn(pattern, lambda m: m[1] + material + m[2], updated)
    assert count == 1, paint
marker = '_class = "PhysicsShapeList"'
assert updated[updated.index(marker):] == text[text.index(marker):]
(DEST / 'dressing.vmdl').write_text(updated)
Coping.write_materials(STAGE / 'Assets/materials/veridant/pool-coping-v3')
targets = {str(p.relative_to(ROOT)): str(p.relative_to(STAGE)).replace('\\', '/')
           for p in (STAGE / 'Assets').rglob('*') if p.is_file()}
for relative in targets.values():
    source = ROOT / relative
    if source.exists():
        backup = OUT / 'before' / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, backup)
for source in (parent, ROOT / 'Assets' / old_pool):
    backup = OUT / 'before' / source.relative_to(ROOT)
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, backup)
(OUT / 'targets.json').write_text(json.dumps(targets, indent=2))
(OUT / 'checks.json').write_text(json.dumps({'triangles': new.triangle_count(),
     'prior_triangles': old.triangle_count(), 'collision_identical': True,
     'physics_suffix_identical': True, 'cap_recess_inches': .8,
     'material_size': [1024, 1024]}, indent=2))
print((OUT / 'checks.json').read_text())
