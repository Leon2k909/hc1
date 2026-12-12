"""Honed granite coping, using a grout-free CC0 Poly Haven surface patch."""
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Sources/Veridant/pool-coping-v3'
RESOURCE = 'materials/veridant/pool-coping-v3'
MATERIALS = {'vr_pool_' + name: RESOURCE + '/' + name + '.vmat'
             for name in ('coping', 'coping_light', 'coping_dark')}


def write_materials(directory):
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    # One photographed 460 mm slab, avoiding baked grout inside the real joints.
    crop = (850, 850, 1200, 1200)
    for name in ('diff', 'nor_dx', 'rough', 'ao'):
        image = Image.open(SOURCE / (name + '.png')).convert('RGB').crop(crop)
        image = image.resize((1024, 1024), Image.Resampling.LANCZOS)
        if name == 'nor_dx':
            normal = np.asarray(image, dtype=float) / 127.5 - 1
            normal[..., :2] *= .55
            normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
            image = Image.fromarray(np.uint8(np.clip(normal * .5 + .5, 0, 1) * 255))
        image.save(out / (name + '.png'))
    for name, tint in (('coping', (1., .98, .93)), ('coping_light', (1.04, 1.02, .97)),
                       ('coping_dark', (.95, .94, .90))):
        text = ('// Granite Tile by Charlotte Baglioni / Poly Haven, CC0-1.0\n"Layer0"\n{\n'
                '    shader "shaders/complex.shader"\n    F_SPECULAR "1"\n'
                f'    TextureColor "{RESOURCE}/diff.png"\n'
                f'    TextureNormal "{RESOURCE}/nor_dx.png"\n'
                f'    TextureRoughness "{RESOURCE}/rough.png"\n'
                f'    TextureAmbientOcclusion "{RESOURCE}/ao.png"\n'
                '    TextureMetalness "[0 0 0 0]"\n'
                f'    g_vColorTint "[{tint[0]} {tint[1]} {tint[2]} 1]"\n'
                '    g_flModelTintAmount "1"\n}\n')
        (out / (name + '.vmat')).write_text(text)
