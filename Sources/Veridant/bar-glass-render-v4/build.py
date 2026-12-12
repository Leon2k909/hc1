"""Give each existing display a local render origin for glass/probe sorting."""
from pathlib import Path
import json
import re
import shutil
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Tools'))
import map_kit as K
import veridant_backbar_detail as B
import veridant_backbar_bottles as Bottles

OUT = ROOT / 'output/veridant/bar-glass-render-v4'
RESOURCE = 'models/maps/veridant/bar-glass-render-v4'
STAGE = OUT / 'stage'
DEST = STAGE / 'Assets' / RESOURCE
DEST.mkdir(parents=True, exist_ok=True)
STATE = json.loads((OUT / 'state-before.json').read_text())
source = ROOT / 'Assets' / STATE['render']
text = source.read_text()
nodes = re.findall(r'\{\s*_class = "RenderMeshFile".*?\n\s*\},', text, re.S)
displays = []
targets = {}
guards = {str(source.relative_to(ROOT)): text}
for node in nodes:
    name = re.search(r'name = "([^"]+)"', node).group(1)
    if not re.fullmatch(r'veridant_backbar_[0-2]', name):
        continue
    index = int(name[-1])
    relative = re.search(r'filename = "([^"]+)"', node).group(1)
    path = ROOT / 'Assets' / relative
    original = path.read_text()
    guards[str(path.relative_to(ROOT))] = original
    lines = original.splitlines(keepends=True)
    vertices = np.array([list(map(float, line.split()[1:4]))
                         for line in lines if line.startswith('v ')])
    centre = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    centre[1] = 0
    position = centre[[2, 0, 1]]
    paint_names = sorted(set(re.findall(r'^usemtl (.+)$', original, re.M)))
    output = []
    for line in lines:
        if line.startswith('v '):
            point = np.array(list(map(float, line.split()[1:4]))) - centre
            line = 'v ' + ' '.join(f'{v:.6f}' for v in point) + '\n'
        elif line.startswith('mtllib '):
            line = f'mtllib display-{index}.mtl\n'
        output.append(line)
    (DEST / f'display-{index}.obj').write_text(''.join(output))
    (DEST / f'display-{index}.mtl').write_text('\n'.join('newmtl ' + p for p in paint_names))
    model = K.Model()
    for paint in paint_names:
        if paint.startswith('materials/'):
            continue
        model.polygons[paint] = []
        model.material_overrides[paint] = B.MATERIALS[paint]
    K.write_vmdl(DEST / f'display-{index}.vmdl', RESOURCE, f'display-{index}', model)
    document = DEST / f'display-{index}.vmdl'
    document.write_text(document.read_text().replace(f'name = "display-{index}"', f'name = "display_{index}"'))
    displays.append({'index': index, 'position': position.tolist(),
                     'model': f'{RESOURCE}/display-{index}.vmdl'})
    text = text.replace(node, '', 1)
assert len(displays) == 3
marker = '_class = "PhysicsShapeList"'
assert text[text.index(marker):] == source.read_text()[source.read_text().index(marker):]
(DEST / 'buildings.vmdl').write_text(text)
Bottles.write_materials(STAGE / 'Assets/materials/veridant/photoreal-bottles')
for path in (STAGE / 'Assets').rglob('*'):
    if path.is_file():
        targets[str(path.relative_to(ROOT))] = str(path.relative_to(STAGE)).replace('\\', '/')
for relative, original in guards.items():
    backup = OUT / 'before' / relative
    backup.parent.mkdir(parents=True, exist_ok=True)
    backup.write_text(original)
for relative in targets.values():
    path = ROOT / relative
    if path.exists():
        backup = OUT / 'before' / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, backup)
(OUT / 'targets.json').write_text(json.dumps(targets, indent=2))
(OUT / 'source-guards.json').write_text(json.dumps(list(guards), indent=2))
(OUT / 'displays.json').write_text(json.dumps(sorted(displays, key=lambda x: x['index']), indent=2))
print(json.dumps(displays, indent=2))
