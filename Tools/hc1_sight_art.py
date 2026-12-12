"""Build HC1's original, optional sight graphics in their game rig's local space.

Run python Tools/hc1_sight_art.py to generate the paint maps and
blender -b --factory-startup -P Tools/hc1_sight_art.py for contact shading.
Append -- --satin, -- --graphite or -- --oxide to select another atlas.
The exporter shares the same UV layout. No source images or meshes are read.
"""
from functools import lru_cache
from math import cos, pi, sin, tau
from pathlib import Path

import numpy as np

CAST = "hc1_cast_finish"
SATIN = "hc1_satin_finish"
GRAPHITE = "hc1_graphite_finish"
OXIDE = "hc1_oxide_finish"
SIZE = 2048
PAD = 8


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


def oval(radius, n=24, phase=0):
    t = np.arange(n) * (tau / n) + phase
    return radius * np.column_stack((np.cos(t), np.sin(t)))


def plate(width, height, cut, foot=0):
    a, b = width / 2, height / 2
    d = cut if foot == 0 else foot
    return [(-a+d, -b), (a-d, -b), (a, -b+d), (a, b-cut),
            (a-cut, b), (-a+cut, b), (-a, b-cut), (-a, -b+d)]


def mirrored(right):
    return right + [(-y, z) for y, z in reversed(right)]


def soft_rectangle(width, height, radius):
    corner = np.array([width/2 - radius, height/2 - radius])
    return np.concatenate([corner * np.sign([cos(t+.7), sin(t+.7)])
                           + radius * np.column_stack((np.cos(a), np.sin(a)))
                           for t in np.arange(4) * (pi/2)
                           for a in [np.linspace(t, t+pi/2, 5)]])


def inward(loop, amount):
    tangent = unit(np.roll(loop, -1, axis=0) - loop)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    divider = normal + np.roll(normal, 1, axis=0)
    return loop + divider * (amount / (divider * normal).sum(axis=1))[:, None]


def eased(outline, cut, steps=4):
    """Round the corners of a drawn contour, keeping its straight runs."""
    p = np.asarray(outline, float)
    before = np.roll(p, 1, axis=0) - p
    after = np.roll(p, -1, axis=0) - p
    t = np.linspace(0, 1, steps+1)[:, None, None]

    def trim(delta):
        return unit(delta) * np.minimum(cut, .45*np.linalg.norm(delta, axis=1))[:, None]
    return (p + trim(before)*(1-t)**2 + trim(after)*t**2).transpose(1,0,2).reshape(-1,2)


def cap_indices(lip):
    """Triangulate a recessed profile without filling its negative space."""
    def side(a, b, p):
        return (b[0]-a[0])*(p[:, 1]-a[1]) - (b[1]-a[1])*(p[:, 0]-a[0])

    ids = list(range(len(lip)))
    faces = []
    while len(ids) > 3:
        ring = lip[ids]
        # Prefer wide ears. A thin triangle can collapse when DMX rounds
        # coordinates at the end of the rig transform.
        edge = np.roll(ring, -1, axis=0) - ring
        other = np.roll(edge, -1, axis=0)
        area = edge[:, 0]*other[:, 1] - edge[:, 1]*other[:, 0]
        quality = area / (edge**2 + other**2 + (edge+other)**2).sum(axis=1)
        for i in np.argsort(-quality):
            j, k = (i+1) % len(ids), (i+2) % len(ids)
            a, b, c = ring[[i,j,k]]
            if side(a, b, c[None])[0] <= 1e-9:
                continue
            inside = ((side(a, b, ring) >= -1e-9) & (side(b, c, ring) >= -1e-9)
                      & (side(c, a, ring) >= -1e-9))
            if inside.sum() == 3:
                faces.append((ids[i], ids[j], ids[k]))
                ids.pop(j)
                break
        else:
            raise ValueError("Invalid outline or bevel too wide")
    return np.asarray(faces + [tuple(ids)])


def resample(loop):
    # Keep each silhouette corner. Fill the arcs between them at the same
    # angular samples on both rings so the ribbons never twist.
    entries = []
    for i, a in enumerate(loop):
        b = loop[(i + 1) % len(loop)]
        angle = np.arccos(np.clip(unit(a) @ unit(b), -1, 1))
        pieces = max(1, int(np.ceil(angle * 19 / pi)))
        entries.extend(a + (b-a) * (j/pieces) for j in range(pieces))
    return np.asarray(entries)


class Artwork:
    def __init__(self):
        self.patches = []
        self.joint = "tag_sight_on"

    def cast(self, center, outline, depth, bevel, paint="slate", *, hole=0, sideways=False, recessed=False):
        """Closed, chamfered polygon or annulus with separate UV strips."""
        edge = np.asarray(outline, float)
        if hole:
            edge = resample(edge)
        lip = inward(edge, bevel)
        n = len(edge)
        half = depth/2
        base = np.asarray(center, float)

        def ring(x, yz):
            points = np.column_stack((np.full(n, x), yz))
            if sideways:
                points = points[:, [1, 0, 2]] * [-1, 1, 1]
            return base + points

        def patch(style, uv, points, faces, smooth=True):
            pts = np.array(points)
            uv = np.array(uv)
            indices = np.array(faces)
            a, b, c = pts[indices].transpose(1, 0, 2)
            flat = unit(np.cross(b-a, c-a))
            normals = np.repeat(flat[:, None, :], 3, axis=1)
            if smooth:
                # Blend only across shallow corners, including the UV seam.
                side = unit(flat[::2] + flat[1::2])
                for j, shift in ((0, 1), (1, -1)):
                    other = np.roll(side, shift, axis=0)
                    shade = np.where(((side*other).sum(1) > .925)[:, None],
                                     unit(side + other), side)
                    if j == 0:
                        normals[::2, 0] = normals[1::2, 0] = normals[1::2, 2] = shade
                    else:
                        normals[::2, 1] = normals[::2, 2] = normals[1::2, 1] = shade
            self.patches.append((style, uv - uv.min(0), pts, normals, indices, self.joint))

        def strip(first, last, style, planar=False):
            i = np.arange(n)
            first = np.vstack((first, first[0]))
            last = np.vstack((last, last[0]))
            points = np.vstack((first, last))
            if planar:
                uv = points[:, [0 if sideways else 1, 2]]
            else:
                ds = np.linalg.norm(np.diff(first + last, axis=0), axis=1) * .5
                distance = np.r_[0, np.cumsum(ds)]
                width = np.linalg.norm(first-last, axis=1).mean()
                uv = np.column_stack((np.tile(distance, 2), np.repeat([0, width], n+1)))
            faces = np.stack((i, i+1, i+n+2, i, i+n+2, i+n+1), axis=1).reshape(-1, 3)
            patch(style, uv, points, faces, not planar)

        front, back = ring(-half, lip), ring(half, lip)
        left, right = ring(-half+bevel, edge), ring(half-bevel, edge)
        trim = "wear" if paint != "shadow" else paint
        strip(front, left, trim)
        strip(left, right, paint)
        strip(right, back, trim)
        if hole:
            radial = unit(edge)
            angles = np.diff(np.unwrap(np.arctan2(radial[:, 1], radial[:, 0])))
            if np.any(angles <= 0) or np.any(np.linalg.norm(lip, axis=1) <= hole + bevel):
                raise ValueError("Folded annular face")
            outer = radial * (hole + bevel)
            inner = radial * hole
            strip(ring(-half, outer), front, paint, True)
            strip(back, ring(half, outer), paint, True)
            strip(ring(half, outer), ring(half-bevel, inner), trim)
            strip(ring(half-bevel, inner), ring(-half+bevel, inner), "shadow")
            strip(ring(-half+bevel, inner), ring(-half, outer), "carbon")
        else:
            if recessed:
                idx = cap_indices(lip)
                patch(paint, lip, front, idx[:, ::-1], False)
                patch(paint, lip, back, idx, False)
            else:
                for face, sign in ((front, -1), (back, 1)):
                    idx = [(n, j, (j+sign) % n) for j in range(n)]
                    patch(paint, np.vstack((lip, lip.mean(0))), np.vstack((face, face.mean(0))), idx, False)

    def fluted(self, x, y, z, radius, depth, lobes):
        rim = oval(radius, 4*lobes)
        rim *= np.tile([.928, 1., 1., .928], lobes)[:, None]
        self.cast((x, y, z), rim, depth, radius*.018, "carbon", sideways=True)
        side = np.sign(y)
        self.cast((x, y+side*depth*.45, z), oval(radius*.80), depth*.28,
                  radius*.05, "oxide", sideways=True)
        self.cast((x, y+side*depth*.59, z), oval(radius*.54, 8, pi/8), depth*.2,
                  radius*.04, "carbon", sideways=True)


def rounded(a):
    # A single dark casting. The inside corner of the silhouette sweeps
    # continuously from each upright into the low, curved saddle.
    cast = a.cast
    cast((-9.26, 0, 6.797), soft_rectangle(.915, 1.528, .117), 1.115, .023, "slate")
    cast((-4.65, 0, 6.637), soft_rectangle(.882, 1.21, .11), .872, .04, "slate")
    cast((-7.103, 0, 7.394), soft_rectangle(.93, .474, .081), 5.44, .024, "slate")
    cast((-7.073, 0, 7.614), soft_rectangle(.731, .095, .037), 5.35, .009, "carbon")
    frame = [(.338,6.049),(.437,6.068),(.468,6.158),(.476,7.187),(.506,7.492),(.511,8.116),(.486,8.59),
             (.48,8.914),(.441,8.966),(.393,8.96),(.371,8.895),(.367,8.417),
             (.342,8.036),(.331,7.982),(.299,7.935),(.246,7.915),(.181,7.907)]
    cast((-9.393, 0, 0), eased(mirrored(frame), .062), .996, .011, "slate", recessed=True)
    # A shallow continuous rounded step catches the light along the return.
    fillet = [(.224,7.818),(.31,7.841),(.38,7.911),(.405,8.031),
              (.408,8.341),(.405,8.553),(.38,8.563),(.374,8.356),(.353,8.04),
              (.339,7.978),(.3,7.925),(.244,7.903),(.18,7.895)]
    cast((-9.89,0,0), eased(mirrored(fillet),.05), .029, .0035, "slate", recessed=True)
    # Set back the middle surface and carry the curve around its shoulders.
    cast((-9.275, 0, 7.934), soft_rectangle(.787,.116,.047), .711, .013, "carbon")
    cast((-9.293, 0, 8.185), soft_rectangle(.754,.252,.075), .54, .022, "carbon")
    cast((-9.324, 0, 8.305), soft_rectangle(.589,.081,.025), .58, .009, "slate")
    cast((-9.388, 0, 8.061), oval(.074,32), .829, .008, "oxide", sideways=True)
    for s in (-1, 1):
        cast((-9.397, s*.192, 8.072), oval(.136,32), .095, .012, "slate", sideways=True)
        cast((-7.008, s*.457, 7.379), soft_rectangle(.049,.12,.022), 3.85, .007, "carbon")
    a.fluted(-9.364, -.586, 8.194, .278, .225, 20)
    cast((-9.364, .513, 8.194), oval(.115,28), .083, .014, "carbon", sideways=True)

    # A slim rounded outline with just one fine recessed border.
    arc = [(.171,-.421),(.166,-.329),(.156,-.279),(.164,-.234),(.212,-.159),
           (.244,-.101),(.256,-.058)]
    arc += [(.261*cos(t), .266*sin(t)) for t in np.linspace(0, pi/2, 19)[:-1]]
    cast((-9.235, 0, 8.736), mirrored(arc), .198, .007, "slate", hole=.194)
    cast((-9.336, 0, 8.736), oval(.237,64), .013, .003, "carbon", hole=.198)

    cast((4.61, 0, 6.42), soft_rectangle(1.04, .775, .122), .646, .041, "slate")
    cast((4.61, 0, 7.348), mirrored([(.394,-.69),(.393,-.44),(.249,.61),(.18,.71)]),
         .458, .032, "slate")
    tip = [(.306,7.988),(.342,8.314),(.297,8.689),(.274,8.789),(.235,8.805),
           (.222,8.746),(.247,8.387),(.215,8.278),(.164,8.241)]
    cast((4.601, 0, 0), eased(mirrored(tip),.05), .189, .008, "slate", recessed=True)
    cast((4.608, 0, 8.264), soft_rectangle(.246,.203,.039), .221, .015, "oxide")
    cast((4.606, 0, 8.508), mirrored([(.059,-.162),(.048,-.095),(.03,.218)]), .125, .005, "carbon")


def compact(a):
    # A shallower, flatter crown and a slim satin collar give this design
    # a different silhouette and surface treatment from the taller casting.
    cast = a.cast
    cast((-4.49, 0, 6.639), soft_rectangle(.874,.362,.061), 1.397, .025, "carbon")
    cast((-4.369, 0, 6.815), soft_rectangle(.811,.129,.042), .792, .012, "graphite")
    frame = [(.158,7.171),(.213,7.158),(.242,7.088),(.26,6.875),
             (.291,6.82),(.391,6.828),(.43,6.879),(.414,7.522),(.392,7.86),(.378,7.949),
             (.315,7.965),(.293,7.931),(.297,7.53),(.279,7.389),(.243,7.343),
             (.187,7.33)]
    cast((-4.371, 0, 0), eased(mirrored(frame), .045), .369, .009, "graphite", recessed=True)
    cast((-4.318,0,7.061), soft_rectangle(.567,.281,.091), .152, .016, "carbon")
    cast((-4.351,0,6.932), oval(.059,24), .645, .006, "oxide", sideways=True)
    for side in (-1, 1):
        cast((-4.39,side*.339,7.022), oval(.045,24), .363, .005, "carbon")
        cast((-4.574,side*.339,7.022), oval(.029,24), .011, .002, "graphite")
    cast((-4.365, 0, 7.388), oval(.093,36), .907, .006, "oxide", sideways=True)
    for s in (-1,1):
        cast((-4.36, s*.176,7.406), oval(.121,32), .184, .011, "carbon", sideways=True)
    a.fluted(-4.365, .479, 7.394, .187, .157, 18)
    cast((-4.365,-.433,7.394), oval(.113,28), .112, .016, "graphite", sideways=True)
    cast((-4.351,0,7.489), soft_rectangle(.434,.055,.018), .175, .006, "carbon")
    # The outline retains short flats on top and a subtle chamfer at each side.
    ridge = mirrored([(.144,-.318),(.167,-.283),(.198,-.176),(.216,-.067),
                      (.215,.052),(.185,.115),(.144,.171),(.083,.205),(.047,.21)])
    cast((-4.299, 0, 7.801), eased(ridge,.036,3), .124, .008, "carbon", hole=.158)
    cast((-4.365, 0, 7.801), oval(.184,56), .016, .003, "graphite", hole=.162)

    a.joint = "tag_barrel_attach"
    cast((11.92,0,6.706), soft_rectangle(.916,.489,.072), .755,.029,"carbon")
    cast((11.758,0,7.128), soft_rectangle(.68,.591,.091), .308,.021,"graphite")
    peaks = [(.243,7.338),(.341,7.474),(.357,7.771),(.324,7.968),(.282,8.036),
             (.247,8.013),(.267,7.84),(.251,7.641),(.19,7.543),(.132,7.52)]
    cast((11.731,0,0), eased(mirrored(peaks),.053), .151,.008,"carbon", recessed=True)
    cast((11.721,0,7.644), mirrored([(.057,-.146),(.049,-.066),(.024,.155)]),.121,.005,"carbon")


def arch(a):
    """Soft arch with a narrow waist and a stepped, dark reveal."""
    cast = a.cast
    for x in (-1.14, 8.61):
        cast((x, 0, 7.682), soft_rectangle(.937, .432, .082), .88, .026, "carbon")
        cast((x, 0, 7.917), soft_rectangle(.736, .224, .062), .66, .016)
        cast((x-.14, 0, 7.781), oval(.102, 28), 1.04, .008, "oxide", sideways=True)
        for s in (-1, 1):
            cast((x-.14, s*.435, 7.793), oval(.159, 32), .144, .013, sideways=True)
    a.fluted(-1.28, -.56, 7.793, .201, .178, 16)
    cast((-1.295, 0, 8.077), soft_rectangle(.413, .395, .066), .235, .018, "carbon")
    arc = [(.179,-.508),(.202,-.441),(.199,-.396),(.178,-.332),
           (.184,-.276),(.245,-.172),(.283,-.075)]
    arc += [(.295*cos(t), .277*sin(t)) for t in np.linspace(0, pi/2, 18)[:-1]]
    cast((-1.339, 0, 8.658), mirrored(arc), .214, .009, hole=.206)
    cast((-1.451, 0, 8.658), oval(.255, 64), .019, .004, "carbon", hole=.21)
    cast((-1.45, 0, 8.264), soft_rectangle(.241, .071, .032), .019, .004, "carbon")
    cast((-1.457, 0, 8.263), soft_rectangle(.192, .04, .018), .016, .003)
    cast((8.719, 0, 8.157), mirrored([(.174,-.218),(.168,-.099),(.097,.143),(.08,.174)]),
         .291, .014, "slate")
    cast((8.725, 0, 8.428), mirrored([(.073,-.149),(.065,-.056),(.031,.226)]),
         .15, .006, "carbon")


def scallop(a):
    """A shallow bell profile with rolled shoulders and a double plinth."""
    cast = a.cast
    cast((-6.559, 0, 5.914), soft_rectangle(.759,.43,.124), .617, .056, "blue")
    cast((-6.516, 0, 6.131), soft_rectangle(.546,.136,.06), .414, .018, "carbon")
    cast((-6.552, 0, 6.006), oval(.076,28), .756, .009, "oxide", sideways=True)
    for s in (-1, 1):
        cast((-6.55, s*.371, 6.007), oval(.13,32), .09, .014, "blue", sideways=True)
    outline = [(.179,-.331),(.172,-.286),(.158,-.233),(.152,-.181),
               (.19,-.124),(.222,-.062)]
    outline += [(.233*cos(t),.224*sin(t)) for t in np.linspace(0, pi/2, 19)[:-1]]
    cast((-6.403, 0, 6.479), mirrored(outline), .217, .008, "blue", hole=.164)
    cast((-6.516, 0, 6.479), oval(.2,64), .017, .003, "carbon", hole=.169)
    cast((-6.52, 0, 6.214), soft_rectangle(.429,.054,.019), .098, .006, "blue")


def sweep(a):
    """Long, arcing sides with an inset charcoal centre."""
    cast = a.cast
    cast((-6.787, 0, 6.035), soft_rectangle(.943,.429,.088), 2.053, .029, "carbon")
    cast((-6.884, 0, 6.199), soft_rectangle(.812,.217,.089), 1.705, .017, "graphite")
    cast((-6.882, 0, 6.091), oval(.157,32), 1.007, .011, "oxide", sideways=True)
    a.fluted(-6.882, .549, 6.091, .241, .205, 18)
    shape = [(.286,6.177),(.421,6.223),(.447,6.357),(.413,6.639),
             (.429,6.873),(.404,6.949),(.348,6.954),(.319,6.892),
             (.29,6.569),(.261,6.491),(.209,6.464),(.132,6.459)]
    cast((-7.478, 0, 0), eased(mirrored(shape), .063), .569, .012, "graphite", recessed=True)
    cast((-7.518, 0, 6.511), oval(.09,32), .983, .007, "carbon", sideways=True)
    cast((-7.514, -.447, 6.512), oval(.127,32), .129, .011, "slate", sideways=True)
    cast((-7.513, 0, 6.448), soft_rectangle(.511,.139,.061), .43, .01, "slate")
    contour = [(.166,6.457),(.21,6.502),(.225,6.686),(.195,6.816),
               (.147,6.866),(.088,6.863),(.069,6.831),(.068,6.774),(.047,6.755)]
    cast((-7.627, 0, 0), eased(mirrored(contour), .038), .239, .007, "carbon", recessed=True)
    for i, width in enumerate((.261, .309, .333)):
        cast((-7.748, 0, 6.551 + .047*i), soft_rectangle(width,.022,.01), .016, .003, "slate")
    cast((3.471, 0, 6.063), soft_rectangle(.946,.482,.082), 1.058, .032, "carbon")
    cast((3.384, 0, 6.317), soft_rectangle(.746,.233,.071), .915, .02, "graphite")
    cast((3.392, 0, 6.101), oval(.122,32), 1.057, .009, "slate", sideways=True)
    peaks = [(.24,6.323),(.357,6.493),(.396,6.819),(.378,6.994),(.328,7.036),
             (.298,7.012),(.29,6.813),(.248,6.632),(.201,6.561),(.133,6.532)]
    cast((3.357, 0, 0), eased(mirrored(peaks),.048), .307, .01, "graphite", recessed=True)
    cast((3.351, 0, 6.664), mirrored([(.056,-.168),(.051,-.064),(.028,.163)]),
         .14, .005, "carbon")


def crescent(a):
    """Paired tapered shoulders around a rounded cutaway."""
    cast = a.cast
    for x in (-3.083, 1.373):
        cast((x, 0, 6.563), soft_rectangle(.867,.387,.087), .743, .025, "carbon")
        cast((x, 0, 6.744), soft_rectangle(.748,.197,.061), .636, .016, "graphite")
        cast((x-.051, 0, 6.639), oval(.103,24), .914, .008, "slate", sideways=True)
        for s in (-1, 1):
            cast((x-.051, .441*s, 6.64), oval(.142,28), .078, .01, "graphite", sideways=True)
    contour = [(.268,6.699),(.371,6.797),(.379,7.029),(.352,7.388),
               (.372,7.531),(.344,7.592),(.278,7.602),(.251,7.553),
               (.241,7.28),(.226,7.191),(.17,7.142),(.097,7.126)]
    cast((-3.249, 0, 0), eased(mirrored(contour),.056), .371, .011, "graphite", recessed=True)
    cast((-3.301, 0, 7.206), oval(.087,28), .811, .008, "carbon", sideways=True)
    cast((-3.3, .364, 7.204), oval(.157,36), .133, .012, "carbon", sideways=True)
    cup = [(.106,7.033),(.212,7.108),(.225,7.241),(.191,7.492),
           (.156,7.546),(.114,7.535),(.106,7.477)]
    cup += [(.107*cos(t), 7.481+.107*sin(t)) for t in np.linspace(-.19, -pi/2, 12)[:-1]]
    cast((-3.426, 0, 0), eased(mirrored(cup), .034, 3), .252, .006, "carbon", recessed=True)
    cast((-3.553, 0, 7.207), oval(.094,36), .028, .006, "graphite", hole=.061)
    cast((-3.552, 0, 7.207), oval(.057,28), .014, .003, "slate")
    cast((1.205, 0, 7.004), soft_rectangle(.423,.492,.089), .342, .016, "graphite")
    wings = [(.146,7.117),(.248,7.266),(.27,7.502),(.228,7.643),(.166,7.705),
             (.134,7.689),(.16,7.533),(.158,7.401),(.129,7.322),(.082,7.295)]
    cast((1.203, 0, 0), eased(mirrored(wings),.04), .246, .008, "slate", recessed=True)
    cast((1.198, 0, 7.406), mirrored([(.055,-.143),(.046,-.049),(.024,.131)]),
         .119, .005, "carbon")


def taper(a):
    """Compact arch with shallow, stepped bands on the face."""
    cast = a.cast
    for x, w in ((-7.913, .973), (1.529, .908)):
        cast((x, 0, 5.951), soft_rectangle(w,.405,.074), 1.08, .024, "carbon")
        cast((x, 0, 6.128), soft_rectangle(w*.813,.239,.071), .976, .018, "graphite")
        cast((x+.254, 0, 6.158), oval(.109,32), w*.94, .015, "slate", sideways=True)
        for s in (-1, 1):
            cast((x+.254, s*w*.452, 6.158), oval(.136,32), .103, .013, "carbon", sideways=True)
    outline = [(.24,6.156),(.355,6.259),(.382,6.572),(.354,6.892),
               (.319,7.009),(.263,7.062),(.182,7.056),(.157,7.017),
               (.142,6.915),(.106,6.881),(.074,6.876)]
    cast((-7.576, 0, 0), eased(mirrored(outline),.049), .305, .011, "graphite", recessed=True)
    raised = [(.157,-.218),(.208,-.139),(.232,.092),(.211,.179),(.148,.206)]
    cast((-7.741, 0, 6.591), eased(mirrored(raised),.041,3), .047, .009, "carbon")
    for i, w in enumerate((.228, .285, .317)):
        cast((-7.764, 0, 6.604+i*.058), soft_rectangle(w,.027,.011), .018, .004, "slate")
    cast((1.806, 0, 6.448), mirrored([(.146,-.298),(.133,-.073),(.085,.238),(.058,.269)]),
         .277, .012, "graphite")
    cast((1.814, 0, 6.841), mirrored([(.064,-.16),(.047,.033),(.028,.181)]), .12, .006, "carbon")


def cove(a):
    """Tall outer curves, with a return lip and a softly faceted crown."""
    a.joint = "tag_sling"
    cast = a.cast
    for x in (-4.328, 14.122):
        cast((x, 0, 6.737), soft_rectangle(1.034,.454,.085), 1.029, .028, "slate")
        cast((x, 0, 6.948), soft_rectangle(.938,.213,.07), .912, .019, "carbon")
        cast((x+.202, 0, 6.736), oval(.139,28), 1.189, .014, "carbon", sideways=True)
        cast((x+.202, .568, 6.736), oval(.182,32), .097, .018, "graphite", sideways=True)
    outline = [(.312,6.929),(.462,7.011),(.498,7.153),(.493,7.641),(.47,7.981),
               (.442,8.19),(.391,8.285),(.326,8.293),(.298,8.225),(.311,7.909),
               (.283,7.715),(.251,7.66),(.165,7.622),(.103,7.62)]
    cast((-4.494, 0, 0), eased(mirrored(outline),.065), .652, .016, "slate", recessed=True)
    outline = [(.158,7.472),(.287,7.516),(.372,7.677),(.364,7.893),(.345,7.909),
               (.333,7.878),(.309,7.709),(.27,7.624),(.176,7.586),(.093,7.582)]
    cast((-4.819, 0, 0), eased(mirrored(outline),.04,3), .035, .004, "carbon", recessed=True)
    cast((-4.509, 0, 7.81), oval(.089,28), 1.058, .008, "oxide", sideways=True)
    cast((-4.52, 0, 7.796), soft_rectangle(.443,.202,.077), .469, .015, "carbon")
    a.fluted(-4.511, .552, 7.81, .192, .155, 18)
    cast((-4.51, -.487, 7.809), oval(.143,32), .121, .015, "carbon", sideways=True)
    crown = mirrored([(.142,-.315),(.141,-.233),(.179,-.155),(.202,-.053),(.199,.077),
                      (.183,.115),(.118,.177),(.061,.203)])
    cast((-4.473, 0, 8.172), eased(crown,.041,3), .165, .008, "graphite", hole=.131)
    cast((-4.556, 0, 8.172), oval(.169,56), .018, .004, "carbon", hole=.135)
    cast((13.898, 0, 7.256), mirrored([(.374,-.349),(.368,-.112),(.252,.279),(.201,.353)]),
         .473, .026, "slate")
    detail = [(.193,7.463),(.319,7.671),(.345,7.922),(.309,8.153),(.267,8.246),
              (.218,8.263),(.194,8.226),(.221,7.968),(.191,7.818),(.122,7.759)]
    cast((13.887, 0, 0), eased(mirrored(detail),.041), .192, .008, "slate", recessed=True)
    cast((13.859, 0, 7.943), mirrored([(.061,-.214),(.048,-.042),(.026,.229)]),
         .147, .006, "carbon")


def flare(a):
    """Sculpted flanks with a short charcoal inlay and cool edges."""
    a.joint = "tag_sling"
    cast = a.cast
    for x, depth in ((-3.129,.84), (12.074,.962)):
        cast((x, 0, 6.346), soft_rectangle(1.134,.403,.076), depth, .026, "carbon")
        cast((x, 0, 6.544), soft_rectangle(.941,.308,.099), depth*.923, .02, "blue")
        cast((x-.03, 0, 6.508), oval(.118,32), 1.185, .013, "oxide", sideways=True)
        for s in (-1, 1):
            cast((x-.03, s*.562, 6.508), oval(.182,32), .131, .015, "slate", sideways=True)
    flank = [(.272,-.409),(.346,-.32),(.321,-.172),(.236,.081),(.218,.297),(.17,.369)]
    cast((-3.287, -.005, 7.002), eased(mirrored(flank),.047,3), .394, .013, "blue", recessed=True)
    insert = [(.087,-.227),(.14,-.053),(.158,.132),(.133,.188),(.089,.203)]
    cast((-3.48, -.005, 7.067), eased(mirrored(insert),.045,3), .041, .006, "carbon")
    cast((-3.498, -.005, 7.072), soft_rectangle(.083,.213,.038), .019, .004, "slate")
    edge = [(.16,-.393),(.172,-.283),(.211,-.171),(.23,-.085)]
    edge += [(.228*cos(t),.222*sin(t)) for t in np.linspace(0,pi/2,17)[:-1]]
    cast((-3.312, -.005, 7.672), mirrored(edge), .271, .012, "slate", hole=.135)
    cast((-3.454, -.005, 7.672), oval(.184,64), .031, .004, "blue", hole=.141)
    cast((12.257, -.005, 6.965), mirrored([(.31,-.366),(.308,-.19),(.21,.213),(.165,.279)]),
         .362, .02, "blue")
    peak = [(.191,7.128),(.316,7.309),(.357,7.582),(.343,7.77),(.296,7.855),(.253,7.861),
            (.233,7.794),(.241,7.561),(.189,7.409),(.105,7.349)]
    cast((12.283, -.005, 0), eased(mirrored(peak),.042), .228, .008, "slate", recessed=True)
    cast((12.266, -.005, 7.486), mirrored([(.056,-.176),(.05,-.066),(.029,.185)]),
         .149, .006, "carbon")


def bridge(a):
    """Long recessed silhouette with a scalloped, rounded end."""
    a.joint = "tag_sling"
    cast = a.cast
    cast((-1.157, 0, 6.119), soft_rectangle(.995,.443,.106), 6.717, .027, "carbon")
    cast((-1.158, 0, 6.309), soft_rectangle(.882,.21,.057), 6.539, .018, "slate")
    cast((-3.621, 0, 6.553), soft_rectangle(.943,.617,.112), 1.728, .031, "slate")
    cast((1.747, 0, 6.719), soft_rectangle(.833,.953,.105), .851, .031, "slate")
    cast((-.458, 0, 7.121), soft_rectangle(.842,.274,.069), 5.17, .021, "slate")
    for side in (-1, 1):
        cast((-.451, side*.372, 7.368), soft_rectangle(.108,.39,.046), 5.029, .012, "slate")
    cast((-3.004, 0, 6.875), soft_rectangle(.85,.755,.089), .592, .024, "slate")
    for x in (-2.483, 1.547):
        cast((x, .362, 6.127), oval(.138,28), .644, .014, "oxide", sideways=True)
        a.fluted(x, .658, 6.132, .286, .317, 17)
    outline = [(.276,6.634),(.421,6.705),(.455,6.796),(.436,7.151),(.402,7.542),
               (.375,7.683),(.316,7.717),(.286,7.675),(.296,7.322),(.276,7.12),
               (.237,7.027),(.152,6.992)]
    cast((-3.724, 0, 0), eased(mirrored(outline),.068), .829, .012, "slate", recessed=True)
    cast((-3.655, 0, 7.101), soft_rectangle(.603,.3,.085), .613, .021, "carbon")
    cast((-3.57, 0, 7.187), oval(.107,32), .947, .012, "oxide", sideways=True)
    a.fluted(-3.571, -.461, 7.192, .25, .161, 22)
    cast((-3.566, .432, 7.192), oval(.112,32), .112, .014, "graphite", sideways=True)
    lower = [(.163,-.453),(.162,-.322),(.178,-.24),(.223,-.154),(.262,-.077)]
    lower += [(.268*cos(t),.262*sin(t)) for t in np.linspace(0, pi/2, 19)[:-1]]
    cast((-3.562, 0, 7.655), mirrored(lower), .228, .009, "slate", hole=.19)
    cast((-3.677, 0, 7.655), oval(.234,64), .021, .004, "carbon", hole=.194)


def low_profile(a, *, offset, paint, radius, detail):
    """Shared low plinth, trimmed to each of the three silhouettes."""
    a.joint = "tag_sling"
    cast = a.cast
    x, y, z = offset
    body = [(.379,-.636),(.478,-.564),(.515,-.413),(.52,-.257),(.499,-.205),
            (.444,-.156),(.328,-.136),(.227,-.127)]
    cast((x+.996, y, z), eased(mirrored(body),.047,3), 2.718, .031, paint)
    cast((x+.079, y, z-.248), oval(.121,32), 1.159, .015, "oxide", sideways=True)
    for s in (-1, 1):
        cast((x+.079, y+s*.558, z-.246), oval(.168,36), .148, .017, "carbon", sideways=True)
    a.fluted(x+.081, y-.703, z-.246, .184, .192, 20)
    if detail == "scalloped":
        line = [(.215,-.166),(.182,-.115),(.175,-.062),(.183,-.026)]
        line += [(.186*cos(t),.195*sin(t)) for t in np.linspace(0,pi/2,17)[:-1]]
        outline = mirrored(line)
        for s in (-1,1):
            cast((x-.361, y+s*.354, z-.257), oval(.062,32), .026, .006, "carbon")
            cast((x-.373, y+s*.354, z-.257), oval(.039,24), .012, .003, "blue")
    elif detail == "ribbed":
        outline = eased(mirrored([(.196,-.153),(.18,-.058),(.175,.086),
                                  (.137,.144),(.072,.174),(.046,.177)]),.031,3)
        for i in range(3):
            cast((x-.364, y, z-.32+.046*i), soft_rectangle(.513+i*.062,.023,.01),
                 .024, .004, "slate")
    else:
        outline = eased(mirrored([(.263,-.166),(.223,-.092),(.203,-.001),
                                  (.174,.079),(.11,.14),(.063,.154)]),.044,4)
        cast((x-.358, y, z-.291), soft_rectangle(.74,.169,.071), .049, .012, "carbon")
        cast((x-.381, y, z-.295), soft_rectangle(.581,.101,.042), .019, .005, paint)
    cast((x, y, z), outline, .161, .007, paint, hole=radius)
    cast((x-.083, y, z), oval(radius+.034,56), .016, .003, "carbon", hole=radius+.004)


def low_arch(a):
    low_profile(a, offset=(-4.089,-.0064,6.565), paint="blue", radius=.081, detail="scalloped")


def low_facets(a):
    low_profile(a, offset=(-4.089,-.0064,6.565), paint="graphite", radius=.083, detail="ribbed")


def low_dome(a):
    low_profile(a, offset=(-4.018,-.0065,6.556), paint="slate", radius=.092, detail="broad")


ATLASES = {
    CAST: {"l85a2": rounded, "mcx": compact},
    SATIN: {"famas": arch, "fal": scallop, "aug": sweep, "p90": crescent},
    GRAPHITE: {"mp7": taper, "spear": cove, "hk416": flare, "m16": bridge},
    OXIDE: {"ak12": low_arch, "ak15": low_facets, "rpk16": low_dome},
}
MODELS = {model: atlas for atlas, models in ATLASES.items() for model in models}
GROUPS = {model: "carry_handle" if model == "m16" else "iron_sights" for model in MODELS}


@lru_cache(maxsize=1)
def artwork():
    models = {}
    for name, atlas in MODELS.items():
        draw = ATLASES[atlas][name]
        art = Artwork()
        draw(art)
        models[name] = art.patches
    return models


@lru_cache(maxsize=None)
def layout(atlas):
    # Separate, padded UV islands. Both camera distances share the same atlas.
    charts = []
    for key in ATLASES[atlas]:
        patches = artwork()[key]
        for i, (style, uv, *_) in enumerate(patches):
            w, h = uv.max(0)
            charts.append((key, i, style, w, h))
    for scale in range(175, 29, -5):
        x = y = row = 0
        slots = {}
        for key, i, style, w, h in sorted(charts, key=lambda p: -p[4]):
            width, height = (max(6, int(np.ceil(d*scale))) + 2*PAD for d in (w,h))
            if x + width > SIZE:
                y += row
                x = row = 0
            if y + height > SIZE or width > SIZE:
                break
            slots[key, i] = (style, x, y, width, height)
            x += width
            row = max(row, height)
        else:
            return slots
    raise ValueError("Atlas overflow")


def triangles(model, joints):
    """Bind the same artwork to the view rig or the single world root."""
    out = []
    for i, (_, uv, points, normals, faces, joint) in enumerate(artwork()[model]):
        _, x, y, width, height = layout(MODELS[model])[model, i]
        coords = (uv / uv.max(0) * [width-2*PAD, height-2*PAD] + [x+PAD, y+PAD]) / SIZE
        coords[:, 1] = 1 - coords[:, 1]
        links = [(joints[joint] if joints is not None else 0, 1.)]
        for face, ns in zip(faces, normals):
            out.append((MODELS[model], [(points[j], normal, coords[j], links) for j,normal in zip(face, ns)]))
    return out


def finish(folder, atlas):
    """Weather the two paints in texture space, following the actual contours."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import distance_transform_edt, gaussian_filter

    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7842)
    palette = {
        "slate": ((43, 42, 41), .43),
        "carbon": ((38, 39, 39), .425),
        "graphite": ((52, 54, 54), .515),
        "oxide": ((77, 72, 66), .36),
        "shadow": ((30, 32, 34), .69),
        "wear": ((61, 61, 60), .345),
        "blue": ((42, 48, 54), .364),
    }
    shape = (SIZE, SIZE)
    tile = np.zeros(shape, dtype=np.uint8)
    matte = np.zeros(shape, dtype=bool)
    coverage = Image.new("L", shape)
    draw = ImageDraw.Draw(coverage)
    for (model, index), (style,x,y,w,h) in layout(atlas).items():
        tile[y:y+h, x:x+w] = list(palette).index(style)
        matte[y:y+h, x:x+w] = model in ("mcx", "aug", "p90", "mp7", "ak15")
        _, uv, _, _, faces, _ = artwork()[model][index]
        pixels = uv / uv.max(0) * [w-2*PAD, h-2*PAD] + [x+PAD, y+PAD]
        for tri in pixels[faces]:
            draw.polygon(tri.reshape(-1).tolist(), fill=255)
    pigment = np.array([p[0] for p in palette.values()], np.float32)[tile]
    roughness = np.array([p[1] for p in palette.values()], np.float32)[tile]

    def noise(sigma):
        a = rng.standard_normal(shape, dtype=np.float32)
        if sigma:
            a = gaussian_filter(a, sigma)
        return a/a.std()

    fine, cloudy, stain = noise(0), noise(1.6), noise(17)
    grain = noise((.45, 4.5))
    hairlines = Image.new("L", shape)
    pen = ImageDraw.Draw(hairlines)
    for x, y in rng.integers(0, SIZE, (9400, 2)):
        length = rng.exponential(5.) + 1
        theta = rng.uniform(0, tau)
        pen.line((x, y, x+cos(theta)*length, y+sin(theta)*length), fill=int(rng.integers(46,226)))
    scratches = np.asarray(hairlines).astype(np.float32) / 255
    bevel = tile == list(palette).index("wear")
    distance = distance_transform_edt(np.asarray(coverage)).astype(np.float32)
    edge = np.maximum(bevel*.88, np.exp(-distance/3.6)).astype(np.float32)
    # The warmer paint wears away in small clusters. The charcoal finish
    # stays more even and gets a softer line along each exposed ridge.
    fatigue = .37*cloudy + .53*fine + .23*stain + 1.22*scratches
    rubbed = np.clip((fatigue+.93)*edge, 0, 1)
    steel = (fatigue+1.05*edge) > (2.62+matte*.29)
    mottling = (4.8*fine + 2.6*cloudy + 2.7*stain + 2.1*grain + 29*scratches) * np.where(matte, .68, 1.)
    if atlas in (GRAPHITE, OXIDE):
        mottling *= .78
        rubbed *= .82
    pigment += np.maximum(0, -cloudy-.33*stain)[...,None] * [5.1,2.6,1.2]
    pigment += (mottling + rubbed*np.where(matte, 11., 18.))[...,None]
    raw = np.clip(187+fine*5+cloudy*7,176,208)
    color = np.where(steel[...,None], raw[...,None] + [2,2,1], pigment)
    metalness = np.where(steel, 255, np.where(tile == list(palette).index("blue"), 96, 0))
    roughness += fine*.039 + cloudy*.038 + stain*.041 + grain*.022 - scratches*.10 - rubbed*.086
    roughness[steel] = .36 + .04*cloudy[steel]
    relief = .041*fine + .051*cloudy + .017*grain - scratches*.142 - steel*.075 + rubbed*.03
    dy, dx = np.gradient(relief)
    normal = unit(np.stack((-dx, -dy, np.ones(shape, np.float32)), axis=-1))
    for name, data in (("color", color), ("normal", (1+normal)*127.5),
                       ("roughness", roughness*255), ("metalness", metalness)):
        Image.fromarray(np.clip(data,0,255).round().astype("uint8")).save(folder / f"{atlas}_{name}.png")


def bake_occlusion(folder, atlas):
    """Run in Blender's factory background session, using the same final UVs."""
    import bpy
    if bpy.data.filepath or not bpy.app.background:
        raise RuntimeError("Use blender -b --factory-startup -P Tools/hc1_sight_art.py")
    scene = bpy.context.scene
    for ob in scene.objects:
        ob.hide_render = True
        ob.select_set(False)
    coords, polys, uvs, shading = {}, [], [], []
    for i, model in enumerate(ATLASES[atlas]):
        for _, tri in triangles(model, None):
            face = []
            for p, normal, uv, _ in tri:
                point = tuple(np.round(p + [0, 5*i, 0], 5))
                face.append(coords.setdefault(point, len(coords)))
                uvs.append(uv)
                shading.append(normal)
            polys.append(face)
    mesh = bpy.data.meshes.new("Cast surfaces")
    mesh.from_pydata(list(coords), [], polys)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
    mesh.polygons.foreach_set("use_smooth", np.ones(len(polys), dtype=bool))
    mesh.normals_split_custom_set(shading)
    mesh.update()
    obj = bpy.data.objects.new("Finish bake", mesh)
    scene.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    image = bpy.data.images.new("Contact shading", width=SIZE, height=SIZE, alpha=False)
    image.colorspace_settings.name = "Non-Color"
    mat = bpy.data.materials.new("Contact shading")
    if mat.node_tree is None:
        mat.use_nodes = True
    mesh.materials.append(mat)
    tree = mat.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    ao = tree.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = .41
    ao.samples = 16
    strength = tree.nodes.new("ShaderNodeMath")
    strength.operation = "MULTIPLY_ADD"
    strength.inputs[1].default_value = .80
    strength.inputs[2].default_value = .20
    emit = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(ao.outputs["AO"], strength.inputs[0])
    tree.links.new(strength.outputs[0], emit.inputs["Color"])
    tree.links.new(emit.outputs[0], output.inputs["Surface"])
    target = tree.nodes.new("ShaderNodeTexImage")
    target.image = image
    tree.nodes.active = target
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.cycles.device = "CPU"
    bpy.context.view_layer.update()
    bpy.ops.object.bake(type="EMIT", use_clear=True, margin=PAD, margin_type="EXTEND")
    pixels = np.empty(SIZE*SIZE*4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    assert (pixels[::4] > .5).sum() > SIZE*SIZE//6, "Occlusion bake is empty"
    image.filepath_raw = str(folder / f"{atlas}_ao.png")
    image.file_format = "PNG"
    image.save()


if __name__ == "__main__":
    import sys
    dest = Path(__file__).resolve().parents[1] / "Assets" / "Weapons" / "Common"
    flags = {"--satin": SATIN, "--graphite": GRAPHITE, "--oxide": OXIDE}
    atlas = next((value for arg, value in flags.items() if arg in sys.argv), CAST)
    if "bpy" in sys.modules:
        bake_occlusion(dest, atlas)
    else:
        finish(dest, atlas)
