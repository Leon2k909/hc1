"""Close courtyard stair backs and infill the overlapping operations window."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "Tools"))
import map_kit as K
import veridant_parts as P
import veridant_map as V

OUT = ROOT / "output/veridant/stair-window-side-fix"
RESOURCE = "models/maps/veridant/stair-window-side-fix"


def signature(paint, points):
    return paint, tuple(sorted(tuple(round(float(c), 5) for c in p) for p in points))


def build():
    old, closed = K.Model(), K.Model()
    for model, seal in ((old, False), (closed, True)):
        P.stone_stair(model, (660,-286), (473,-286), 60, 0, 128,
                      sides=(True,False), name="court stair", closed=seal)
    expected = Counter(signature(paint, points) for paint, rows in old.polygons.items()
                       for points, normal in rows)
    addition = K.Model()
    for paint, rows in closed.polygons.items():
        for points, normal in rows:
            key = signature(paint, points)
            if expected[key]:
                expected[key] -= 1
            else:
                addition.polygon(paint, points, normal=normal)
    assert not any(expected.values())
    # Landing face previously omitted against the same glazed wall.
    P.card(addition, "vr_stone", [P.v(380,-320,0),P.v(473,-320,0),
           P.v(473,-320,128),P.v(380,-320,128)], P.v(0,-1,0))
    # Flush wall infill with the existing exterior and interior finishes.
    P.box(addition, 570,670,-336,-320,30,96,
          {"default":"vr_stone_dark","+n":"vr_stone","-n":"vr_concrete"}, surface="default")
    V.configure(addition)
    addition.uv_source_name = "veridant_buildings"
    for rows in addition.polygons.values():
        for points, normal in rows:
            assert np.isfinite(points).all() and np.isfinite(normal).all()
    K.write_model(OUT/'stage/Assets'/RESOURCE, RESOURCE, "closure", addition)
    if '--model-only' in sys.argv:
        return

    records=[]
    for relative in (
        "Assets/models/maps/veridant/cafe-chair-fix/lobby-full.obj",
        "Assets/models/maps/veridant/veridant_glass.obj",
        "Assets/models/maps/veridant/veridant_glass.vmdl",
    ):
        source=ROOT/relative
        raw=source.read_bytes()
        backup=OUT/'before-source'/relative
        if backup.exists():
            raise RuntimeError(f"Backup exists, refusing to overwrite {backup}")
        backup.parent.mkdir(parents=True,exist_ok=True)
        backup.write_bytes(raw)
        removed=0
        if source.suffix=='.obj':
            vertices=[None];kept=[]
            for line in raw.splitlines(keepends=True):
                if line.startswith(b'v '):vertices.append(tuple(map(float,line.split()[1:4])))
                if line.startswith(b'f '):
                    points=[vertices[int(token.split(b'/')[0])] for token in line.split()[1:]]
                    # OBJ axes are -east, height, north. Includes only this frame/reveal.
                    if all(-671.01<=x<=-568.99 and 28.99<=y<=97.01 and -336.01<=z<=-317.99 for x,y,z in points):
                        removed+=1
                        continue
                kept.append(line)
            assert removed>0,(relative,removed)
            updated=b''.join(kept)
        else:
            def remove(match):
                nonlocal removed
                if b'origin = [ -319.6000, -620.0000, 63.0000 ]' in match.group():
                    removed+=1
                    return b''
                return match.group()
            updated=re.sub(rb'\{\s*_class = "PhysicsShapeBox"[^{}]*\},?',remove,raw)
            assert removed==1
        staged=OUT/'stage'/relative
        staged.parent.mkdir(parents=True,exist_ok=True)
        staged.write_bytes(updated)
        records.append(dict(source=str(source),stage=str(staged),sha256=hashlib.sha256(raw).hexdigest(),removed=removed))
    (OUT/'manifest.json').write_text(json.dumps(records,indent=2))
    print(json.dumps(records,indent=2))


if __name__ == '__main__':
    build()
