"""Built bronze sliding entrance: extrusions, seals and fitted track hardware."""
from pathlib import Path
import json
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'Tools'))
import map_kit as K
import riverdale_parts as P

OUT = ROOT / 'output/veridant/sliding-entrance-detail-v2'
RESOURCE = 'models/props/veridant/sliding_entrance_detail_v2'
MATERIAL = 'materials/veridant/sliding-entrance-detail-v2'
STAGE = OUT / 'stage'
DEST = STAGE / 'Assets' / RESOURCE
DEST.mkdir(parents=True, exist_ok=True)
MATERIALS = {'bronze': MATERIAL + '/anthracite.vmat', 'seal': MATERIAL + '/seal.vmat',
             'lens': MATERIAL + '/lens.vmat', 'glass': 'materials/veridant/vr_glass_clear.vmat',
             'steel': 'materials/veridant/backbar-v2/steel.vmat'}


def plan(point):
    x, y, z = point
    return np.array((-y, x, z), dtype=float)


def box(model, centre, size, paint='bronze', bevel=.08, grain=(0, 0, 1)):
    centre = plan(centre)
    dx, dy, dz = size
    first = len(model.polygons[paint])
    P.bevel_box(model, centre, np.eye(3), (dy, dx, dz), paint, bevel=bevel)
    if paint != 'bronze':
        return
    grain = plan(grain)
    for index in range(first, len(model.polygons[paint])):
        points, normal = model.polygons[paint][index]
        along = grain - normal * np.dot(grain, normal)
        if np.linalg.norm(along) < .1:
            along = P.perp(normal)[0]
        along = P.unit(along)
        across = P.unit(np.cross(normal, along))
        model.polygon_uvs[(paint, index)] = [(np.dot(p-centre, along)/12,
                                             np.dot(p-centre, across)/12) for p in points]


def rod(model, a, b, radius, paint='steel', sides=12):
    P.rod(model, plan(a), plan(b), radius, paint, sides, True)


def leaf():
    model = K.Model()
    for y in (-14.15, 14.15):
        box(model, (0, y, 48), (1.4, 1.7, 96), bevel=.115)
    box(model, (0, 0, 3), (1.4, 26.6, 6), bevel=.11, grain=(0, 1, 0))
    box(model, (0, 0, 95.1), (1.4, 26.6, 1.8), bevel=.10, grain=(0, 1, 0))
    # Two surfaces describe the physical glazing, recessed between its beads.
    for x, normal in ((.09, (1, 0, 0)), (-.09, (-1, 0, 0))):
        P.card(model, 'glass', [plan(p) for p in ((x,-13.14,6.15),(x,13.14,6.15),
               (x,13.14,94.05),(x,-13.14,94.05))], plan(normal))
    for y in (-13.26, 13.26):
        box(model, (0, y, 50.1), (1.02, .18, 88.2), 'seal', .025)
        for x in (-.55, .55):
            box(model, (x, y, 50.1), (.18, .19, 88.2), bevel=.035)
    for z in (6.08, 94.18):
        box(model, (0, 0, z), (1.02, 26.35, .18), 'seal', .025)
        for x in (-.55, .55):
            box(model, (x, 0, z), (.18, 26.35, .19), bevel=.035, grain=(0, 1, 0))
    for x in (-.735, .735):
        box(model, (x, 0, 3), (.07, 25.3, 4.65), bevel=.025, grain=(0, 1, 0))
    return model


def track():
    model = K.Model()
    # Back case bridges from the wall face to the moving panels' two lanes.
    box(model, (-3.65, 0, 99.4), (.7, 152, 7.2), bevel=.14, grain=(0, 1, 0))
    box(model, (-1, 0, 102.65), (6, 152, .7), bevel=.14, grain=(0, 1, 0))
    for side in (-1, 1):
        box(model, (-1, side*75.65, 99.4), (6, .7, 7.2), bevel=.12)
    box(model, (2.15, 0, 99.45), (.38, 150.5, 5.6), bevel=.14, grain=(0, 1, 0))
    box(model, (2.10, 0, 96.55), (.22, 150, .16), 'seal', .035, grain=(0, 1, 0))
    for lane in (-1., 1.):
        box(model, (lane, 0, 95.92), (.28, 148, .26), 'steel', .045, grain=(0, 1, 0))
    for y in (-61.65, 61.65):
        box(model, (-1.65, y, 56), (6.7, 3.2, 80), bevel=.14)
        box(model, (1.83, y, 56), (.30, 2.15, 79.6), bevel=.075)
        box(model, (.15, y-np.sign(y)*1.45, 56), (2.6, .18, 79.5), 'seal', .035)
        # Small separated base shoe protects the frame-to-paving connection.
        box(model, (-1.6, y, 17.15), (6.8, 3.3, 2.3), 'steel', .10)
    # Flush threshold remains below the moving leaves' quarter-inch clearance.
    box(model, (-.75, 0, 16.075), (8.3, 120, .15), 'steel', .035, grain=(0, 1, 0))
    for lane in (-1., 1.):
        box(model, (lane, 0, 16.16), (.16, 118, .07), 'seal', .02, grain=(0, 1, 0))
    # Motion detector with recessed optical window, seated onto the track cover.
    box(model, (2.69, 0, 99.6), (.85, 6.8, 2.1), 'seal', .32, grain=(0, 1, 0))
    box(model, (3.15, 0, 99.65), (.14, 5.4, 1.20), 'lens', .16, grain=(0, 1, 0))
    for y in (-69, -35, 35, 69):
        for z in (97.5, 101.3):
            rod(model, (2.34,y,z), (2.46,y,z), .145)
            box(model, (2.48,y,z), (.02,.19,.035), 'seal', .006, grain=(0, 1, 0))
    return model


for name, model in (('leaf', leaf()), ('track', track())):
    model.material_overrides.update(MATERIALS)
    model.tile_overrides.update({p: 24 for p in MATERIALS})
    assert not model.boxes and not model.hulls
    for paint, rows in model.polygons.items():
        for points, normal in rows:
            assert np.isfinite(points).all() and np.isfinite(normal).all()
    K.write_model(DEST, RESOURCE, name, model)
    print(name, model.triangle_count(), flush=True)

materials = STAGE / 'Assets' / MATERIAL
materials.mkdir(parents=True, exist_ok=True)
for name, colour, rough, metal in (('seal', '[0.012 0.014 0.013 0]', '.82', '0'),
                                  ('lens', '[0.008 0.012 0.015 0]', '.10', '0')):
    (materials / (name + '.vmat')).write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
        '    F_SPECULAR "1"\n    TextureNormal "materials/default/default_normal.tga"\n'
        f'    TextureColor "{colour}"\n    TextureRoughness "[{rough} {rough} {rough} 0]"\n'
        f'    TextureMetalness "[{metal} {metal} {metal} 0]"\n}}\n')
(materials / 'anthracite_color.png').write_bytes((ROOT / 'Sources/Veridant/door-powdercoat-v3/anthracite_color.png').read_bytes())
(materials / 'anthracite.vmat').write_text('"Layer0"\n{\n    shader "shaders/complex.shader"\n'
    f'    F_SPECULAR "1"\n    TextureColor "{MATERIAL}/anthracite_color.png"\n'
    '    TextureNormal "materials/veridant/backbar-v2/flat_normal.png"\n'
    '    TextureRoughness "[0.55 0.55 0.55 0]"\n'
    '    TextureMetalness "[0.02 0.02 0.02 0]"\n'
    '    g_flMetalness "0.02"\n'
    '    g_vColorTint "[1 1 1 1]"\n    g_flModelTintAmount "1"\n'
    '    g_flRoughnessScaleFactor "1"\n}\n')
targets = {str(p.relative_to(ROOT)): str(p.relative_to(STAGE)).replace('\\', '/')
           for p in (STAGE / 'Assets').rglob('*') if p.is_file()}
(OUT / 'targets.json').write_text(json.dumps(targets, indent=2))
