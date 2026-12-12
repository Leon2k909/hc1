"""Game-ready CC0 Poly Haven bottles, with original UVs and packaging."""
from functools import lru_cache
from pathlib import Path
import json
import math
import shutil
import numpy as np
from PIL import Image
import riverdale_parts as P

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'Sources/Veridant/photoreal-bottles'
PREFIX = 'materials/veridant/photoreal-bottles'
GLTF = json.loads((SOURCE / 'bottles.gltf').read_text())
MATERIALS = {PREFIX + '/' + mat['name'].removeprefix('wine_bottles_01_'):
             PREFIX + '/' + mat['name'].removeprefix('wine_bottles_01_') + '.vmat'
             for mat in GLTF['materials']}
KINDS = ('bordeaux', 'burgundy', 'alsace', 'champagne',
         'alsace', 'bordeaux', 'champagne', 'burgundy')


@lru_cache(maxsize=1)
def meshes():
    data = json.loads((SOURCE / 'game-meshes.json').read_text())
    return {kind: [(mat, np.asarray(points), np.asarray(normals), uv)
                   for mat, points, normals, uv in rows] for kind, rows in data.items()}


def bottle(model, u, d, z, rng, family, height, yaw=None):
    yaw = rng.uniform(-.27, .27) if yaw is None else yaw
    # Preserve the layout generator's random sequence and cabinet grain placement.
    if family not in (2, 6):
        rng.random()
    angle = yaw + math.pi
    c, s = math.cos(angle), math.sin(angle)
    turn = np.array(((c, s, 0), (-s, c, 0), (0, 0, 1)))
    centre = np.array((u, d, z))
    for material, points, normals, uv in meshes()[KINDS[family]]:
        paint = PREFIX + '/' + material.removeprefix('wine_bottles_01_')
        ns = normals @ turn
        P.card(model, paint, points @ turn * height + centre, ns.sum(axis=0), uv=uv, normals=ns)
    return height


def write_materials(directory):
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    images = GLTF['images']
    textures = GLTF['textures']

    def texture_path(index):
        return SOURCE / images[textures[index]['source']]['uri']

    for material in GLTF['materials']:
        name = material['name'].removeprefix('wine_bottles_01_')
        pbr = material['pbrMetallicRoughness']
        glass = name.startswith('glass_')
        color = pbr.get('baseColorFactor', [1, 1, 1, 1])
        if name.startswith('wine_'):
            color = {'wine_red': (.10, .025, .012), 'wine_light_red': (.36, .10, .055),
                     'wine_clear': (.48, .39, .18)}[name]
        color_path = '[' + ' '.join(str(v) for v in color[:3]) + ' 0]'
        if 'baseColorTexture' in pbr:
            path = texture_path(pbr['baseColorTexture']['index'])
            shutil.copy2(path, out / path.name)
            color_path = PREFIX + '/' + path.name
            if name.startswith('glass_'):
                tint = {'glass_orange': (.78, .58, .30), 'glass_yellow': (.85, .90, .62),
                        'glass_clear': (.94, .97, .96), 'glass_green': (.48, .68, .30)}[name]
                pixels = np.asarray(Image.open(path).convert('RGB'), dtype=float)
                filename = name + '_color.png'
                Image.fromarray(np.uint8(np.clip(pixels * tint, 0, 255))).save(out / filename)
                color_path = PREFIX + '/' + filename
        normal_path = 'materials/veridant/backbar-v2/flat_normal.png'
        if 'normalTexture' in material:
            filename = ('wine_bottles_01_paper_nor_dx_2k.png' if name not in
                        ('seal_cork', 'glass_orange', 'glass_green', 'glass_clear', 'glass_yellow')
                        else 'wine_bottles_01_nor_dx_2k.png')
            shutil.copy2(SOURCE / 'textures' / filename, out / filename)
            normal_path = PREFIX + '/' + filename
            strength = material['normalTexture'].get('scale', 1.)
            if strength != 1:
                normal = np.asarray(Image.open(out / filename).convert('RGB'), dtype=float) / 127.5 - 1
                normal[..., :2] *= strength
                normal /= np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
                filename = name + '_normal.png'
                Image.fromarray(np.uint8(np.clip(normal * .5 + .5, 0, 1) * 255)).save(out / filename)
                normal_path = PREFIX + '/' + filename
        rough = '[' + ' '.join([str(pbr.get('roughnessFactor', .15))] * 3) + ' 0]'
        metal = '[0 0 0 0]'
        ao = '[1 1 1 0]'
        if 'metallicRoughnessTexture' in pbr:
            image = Image.open(texture_path(pbr['metallicRoughnessTexture']['index'])).convert('RGB')
            for channel, suffix in ((0, 'ao'), (1, 'rough'), (2, 'metal')):
                image.getchannel(channel).save(out / (name + '_' + suffix + '.png'))
            rough, metal, ao = [PREFIX + '/' + name + '_' + suffix + '.png'
                               for suffix in ('rough', 'metal', 'ao')]
        alpha = ''
        if material.get('alphaMode') == 'MASK':
            filename = texture_path(pbr['baseColorTexture']['index']).name.replace('_diff_2k.jpg', '_alpha_2k.png')
            shutil.copy2(SOURCE / 'textures' / filename, out / filename)
            alpha = f'    F_ALPHA_TEST "1"\n    TextureTranslucency "{PREFIX}/{filename}"\n'
        # Glass shells refract opaque absorbing liquid cores. Each display gets a
        # local render object so transparent sorting uses the cabinet's bounds.
        shader = 'glass' if glass else 'complex'
        settings = ('    F_GLASS_QUALITY "2"\n    g_flRefractionStrength "1.018"\n'
                    '    g_flBlurAmount "0.002"\n    AlbedoAbsorption "0.12"\n'
                    '    g_flTintColor "[1 1 1 0]"\n') if glass else ('    F_SPECULAR "1"\n'
                    '    g_vColorTint "[0.78 0.75 0.68 1]"\n    g_flModelTintAmount "1"\n')
        text = ('// Poly Haven Wine Bottles 01, CC0-1.0\n"Layer0"\n{\n'
                f'    shader "shaders/{shader}.shader"\n' + settings + alpha +
                f'    TextureColor "{color_path}"\n    TextureNormal "{normal_path}"\n'
                f'    TextureRoughness "{rough}"\n    TextureMetalness "{metal}"\n'
                f'    TextureAmbientOcclusion "{ao}"\n}}\n')
        (out / (name + '.vmat')).write_text(text)
