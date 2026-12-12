"""Tapered bevels for rigid first-person art.

Work on the indexed render mesh only. Preserve UV seams, material slots and
skin weights. No changes to world meshes or physics.
"""
from collections import defaultdict

import numpy as np


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def soften_edges(positions, normals, uvs, influences, pos_ids, normal_ids, uv_ids, face_sets):
    """Roll a narrow strip into broad convex creases. Leave thin cutouts alone."""
    if not pos_ids:
        return 0
    xyz = np.asarray(positions)
    normal = np.asarray(normals)
    uv = np.asarray(uvs)
    indices = np.array(pos_ids).reshape(-1, 3)
    points = xyz[indices]
    sides = np.roll(points, -1, axis=1) - points
    lengths = np.linalg.norm(sides, axis=2)
    cross = np.cross(sides[:, 0], sides[:, 1])
    face_n = _unit(cross)
    area2 = np.linalg.norm(cross, axis=1)
    # Scale from the tessellation of this asset. Ignore tiny decorative triangles.
    size = np.percentile(lengths, 75)
    by_edge = defaultdict(list)
    materials = {}
    for material, faces in face_sets.items():
        for corner in faces[::4]:
            materials[corner // 3] = material
    for f, tri in enumerate(indices):
        for j in range(3):
            a, b = tri[j], tri[(j + 1) % 3]
            by_edge[min(a, b), max(a, b)].append((f, j))

    # Both faces get the exact same ridge, even across a UV seam. Refuse
    # borders, concavities, different joints and already smooth transitions.
    candidates = []
    for edge, pair in by_edge.items():
        if len(pair) != 2:
            continue
        (f, j), (g, k) = pair
        length = lengths[f, j]
        if length <= 0 or length < size * .65 or materials[f] != materials[g]:
            continue
        if indices[f, j] != indices[g, (k + 1) % 3]:
            continue
        skin = influences[edge[0]]
        if len(skin) != 1 or any(influences[i] != skin for h in (f, g) for i in indices[h]):
            continue
        cosine = face_n[f] @ face_n[g]
        if not -.38 < cosine < .69 or (points[g, k - 1] - points[f, j]) @ face_n[f] >= 0:
            continue
        if any(normal[normal_ids[3 * h + c]] @ face_n[h] < .84
               for h, s in pair for c in (s, (s + 1) % 3)):
            continue
        height = min(area2[f], area2[g]) / length
        width = min(size * .075, height * .19, length * .105)
        if width < size * .024:
            continue
        # Taper before the endpoints so no edge can extend into a neighbouring
        # triangle. Obtuse corners need more clearance than right angles.
        inset = max(.12, 1.6 * width / length)
        for h, s in pair:
            u = (points[h, s - 1] - points[h, s]) @ sides[h, s] / length ** 2
            inset = max(inset, max(u, 1 - u) * width * length / area2[h] + .04)
        if inset < .35:
            candidates.append((length * width, pair, width, inset, cosine))

    # Contact surfaces between separate shells have no visible edge to soften.
    # A conservative bounds test also avoids rounding into a neighbouring shell.
    lo, hi = points.min(axis=1), points.max(axis=1)
    tolerance = max(size * .003, .00015)

    def touches_opposing_face(h):
        parallel = face_n @ face_n[h] < -.998
        coplanar = np.abs((points[:, 0] - points[h, 0]) @ face_n[h]) < tolerance
        nearby = parallel & coplanar
        return np.any(np.all((lo[nearby] <= hi[h] + tolerance)
                             & (hi[nearby] >= lo[h] - tolerance), axis=1))

    used = set()
    for _, pair, width, inset, cosine in sorted(candidates, reverse=True):
        if any(f in used for f, _ in pair):
            continue
        # Six extra triangles per face. Limit the cost on the optional mesh.
        if (len(used) + 2) * 6 > len(indices) * .22:
            break
        (f, j), (g, _) = pair
        if touches_opposing_face(f) or touches_opposing_face(g):
            continue
        mid_normal = _unit(face_n[f] + face_n[g])
        # Midpoint of a circular fillet between the tangent planes.
        half_cos = np.sqrt((1 + cosine) / 2)
        recess = width * np.sqrt((1 - cosine) / 2) / (1 + half_cos)
        a, b = points[f, j], points[f, (j + 1) % 3]
        ridge = len(positions)
        for t in (inset, 1 - inset):
            positions.append(tuple(np.round(a + (b - a) * t - mid_normal * recess, 6)))
            influences.append(influences[indices[f, j]])
        mid_n = len(normals)
        normals.append(tuple(mid_normal))
        for side, (h, s) in enumerate(pair):
            used.add(h)
            corners = [3 * h + (s + r) % 3 for r in range(3)]
            face_points = points[h, [s, (s + 1) % 3, s - 1]]
            coords = uv[[uv_ids[c] for c in corners]]
            shading = normal[[normal_ids[c] for c in corners]]
            vec = sides[h, s]
            length = lengths[h, s]
            u = (points[h, s - 1] - points[h, s]) @ vec / length ** 2
            w = width * length / area2[h]
            strip = []
            for end, t in enumerate((inset, 1 - inset)):
                crest = (ridge + (end if side == 0 else 1 - end), mid_n, len(uvs))
                uvs.append(tuple(coords[0] * (1 - t) + coords[1] * t))
                bary = np.array([1 - t - w * (1 - u), t - w * u, w])
                inner = (len(positions), len(normals), len(uvs))
                positions.append(tuple(bary @ face_points))
                influences.append(influences[indices[h, s]])
                normals.append(tuple(_unit(bary @ shading)))
                uvs.append(tuple(bary @ coords))
                strip.append((crest, inner))
            (p, left), (q, right) = strip
            a0, b0, c0 = [(pos_ids[c], normal_ids[c], uv_ids[c]) for c in corners]
            # Reuse the existing face slot. Append only the six extra faces.
            for corner, vertex in zip(corners, (left, right, c0)):
                pos_ids[corner], normal_ids[corner], uv_ids[corner] = vertex
            faces = face_sets[materials[h]]
            for tri in ((a0, p, left), (p, q, right), (p, right, left),
                        (q, b0, right), (a0, left, c0), (right, b0, c0)):
                for pos_id, normal_id, uv_id in tri:
                    faces.append(len(pos_ids))
                    pos_ids.append(pos_id)
                    normal_ids.append(normal_id)
                    uv_ids.append(uv_id)
                faces.append(-1)
    return len(used) // 2
