"""Original Realmfall hero. Build with Blender 4.3.2 (see the README).

Coordinates are metres, facing +X with Z up, so the hero's right hand is on -Y.
One skinned body carries every class; the game dyes it per realm, class and
hero and shows only the gear that hero carries. Gear rides on bones: weapons
in the right hand, the bow in the left, the shield on the left forearm,
headgear, hair and beard on the head, the cape on its own bone off the chest.

Everything is modelled as a low cage of rings and panels and smoothed with one
level of subdivision, so arms, faces and folds come out rounded rather than
boxy. A grain texture gives cloth, leather and metal some surface, and an
ambient-occlusion pass darkens creases (armpits, under the pauldrons, between
the legs) in the vertex paint. Proportions stay a little heroic: broad
shoulders, big hands and boots and a slightly large head, so a hero still
reads at a distance.
"""
import math
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.fps = 24
bones = {}


def bone(name, head, tail, parent=None):
    bones[name] = (head, tail, parent)


bone('Hips', (0, 0, .95), (0, 0, 1.1))
bone('Spine', (0, 0, 1.1), (0, 0, 1.32), 'Hips')
bone('Chest', (0, 0, 1.32), (0, 0, 1.56), 'Spine')
bone('Neck', (0, 0, 1.56), (0, 0, 1.66), 'Chest')
bone('Head', (0, 0, 1.66), (0, 0, 1.95), 'Neck')
bone('Cape', (-.17, 0, 1.55), (-.22, 0, .95), 'Chest')
for side, s in (('R', -1), ('L', 1)):
    bone(f'UpperArm_{side}', (0, s*.31, 1.52), (0, s*.345, 1.23), 'Chest')
    bone(f'Forearm_{side}', (0, s*.345, 1.23), (.025, s*.36, .96), f'UpperArm_{side}')
    bone(f'Hand_{side}', (.025, s*.36, .96), (.045, s*.365, .82), f'Forearm_{side}')
    bone(f'Thigh_{side}', (0, s*.115, .95), (.01, s*.125, .52), 'Hips')
    bone(f'Shin_{side}', (.01, s*.125, .52), (0, s*.125, .1), f'Thigh_{side}')
    bone(f'Foot_{side}', (0, s*.125, .1), (.17, s*.125, .03), f'Shin_{side}')


def gauss(x, mu, sigma):
    return math.exp(-((x - mu) / sigma) ** 2)


def angdiff(a, b):
    return (a - b + math.pi) % math.tau - math.pi


class Part:
    """A mesh cage under construction. Faces carry a material, a paint colour and UVs."""

    def __init__(self, name, smooth=True, ao=False):
        self.name, self.smooth, self.ao = name, smooth, ao
        self.verts, self.faces, self.weights = [], [], []

    def add_vert(self, p, w):
        self.verts.append(tuple(p))
        self.weights.append({w: 1} if isinstance(w, str) else dict(w))
        return len(self.verts) - 1

    def face(self, idx, material, colour='ffffff', uv=None):
        if uv is None:
            uv = [(self.verts[i][0] * 3, self.verts[i][2] * 3) for i in idx]
        self.faces.append((idx, material, colour, uv))

    def tube(self, rings, material, sides=16, hint=(1, 0, 0), caps=(True, True), paint=None, skip=None,
             radial=None, tile=.3):
        """rings: (centre, radius toward hint, radius across, weights). k = 0 faces the hint.
        radial(i, theta) pushes a vertex out along its ring (metres); paint(i, k) -> (material, colour)."""
        first = len(self.verts)
        pts = [Vector(r[0]) for r in rings]
        for i, (c, a, b, w) in enumerate(rings):
            t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
            u = Vector(hint) - t * t.dot(Vector(hint))
            if u.length < 1e-6:
                u = Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0))
            u.normalize()
            v = t.cross(u).normalized()
            for k in range(sides):
                th = math.tau * k / sides
                d = u * math.cos(th) + v * math.sin(th)
                extra = radial(i, th) if radial else 0
                self.add_vert(Vector(c) + u * (a * math.cos(th)) + v * (b * math.sin(th)) + d * extra, w)
        length = [0.0]
        for p0, p1 in zip(pts, pts[1:]):
            length.append(length[-1] + (p1 - p0).length)
        circ = sum(r[1] + r[2] for r in rings) / len(rings) * math.pi
        wraps = max(1, round(circ / tile))
        n = len(rings)
        for i in range(n - 1):
            for k in range(sides):
                if skip and skip(i, k):
                    continue
                k2 = (k + 1) % sides
                quad = [first + i*sides + k, first + i*sides + k2, first + (i+1)*sides + k2, first + (i+1)*sides + k]
                uvs = [(wraps * k / sides, length[i] / tile), (wraps * (k + 1) / sides, length[i] / tile),
                       (wraps * (k + 1) / sides, length[i+1] / tile), (wraps * k / sides, length[i+1] / tile)]
                m, col = paint(i, k) if paint else (material, 'ffffff')
                self.face(quad, m, col, uvs)
        cap_paint = paint(0, 0) if paint else (material, 'ffffff')
        if caps[0]:
            self.face([first + k for k in reversed(range(sides))], cap_paint[0], cap_paint[1])
        if caps[1]:
            last = paint(n - 2, 0) if paint else (material, 'ffffff')
            self.face([first + (n-1)*sides + k for k in range(sides)], last[0], last[1])

    def sheet(self, grid, material, w, thick, paint=None, tile=.3):
        """A two-sided panel from a grid of points (rows of columns), `thick` apart along each point's normal."""
        rows, cols = len(grid), len(grid[0])
        def normal(r, c):
            a = Vector(grid[min(r+1, rows-1)][c]) - Vector(grid[max(r-1, 0)][c])
            b = Vector(grid[r][min(c+1, cols-1)]) - Vector(grid[r][max(c-1, 0)])
            return a.cross(b).normalized()
        wt = w if callable(w) else (lambda r, c: w)
        front = [[self.add_vert(Vector(grid[r][c]) + normal(r, c) * thick / 2, wt(r, c)) for c in range(cols)] for r in range(rows)]
        back = [[self.add_vert(Vector(grid[r][c]) - normal(r, c) * thick / 2, wt(r, c)) for c in range(cols)] for r in range(rows)]
        for r in range(rows - 1):
            for c in range(cols - 1):
                m, col = paint(r, c) if paint else (material, 'ffffff')
                uv = [(c * .5, r * .5), ((c+1) * .5, r * .5), ((c+1) * .5, (r+1) * .5), (c * .5, (r+1) * .5)]
                self.face([front[r][c], front[r][c+1], front[r+1][c+1], front[r+1][c]], m, col, uv)
                self.face([back[r][c], back[r+1][c], back[r+1][c+1], back[r][c+1]], m, col, uv)
        edge = [(r, 0) for r in range(rows)] + [(rows-1, c) for c in range(1, cols)] + \
               [(r, cols-1) for r in range(rows-2, -1, -1)] + [(0, c) for c in range(cols-2, 0, -1)]
        for (r0, c0), (r1, c1) in zip(edge, edge[1:] + edge[:1]):
            m, col = paint(min(r0, rows-2), min(c0, cols-2)) if paint else (material, 'ffffff')
            self.face([front[r0][c0], back[r0][c0], back[r1][c1], front[r1][c1]], m, col)

    def box(self, centre, size, material, w, colour='ffffff', rot=None):
        cx, cy, cz = centre
        sx, sy, sz = (s / 2 for s in size)
        r = rot or Matrix.Identity(3)
        corners = [self.add_vert(Vector((cx, cy, cz)) + r @ Vector((x, y, z)), w)
                   for z in (-sz, sz) for y in (-sy, sy) for x in (-sx, sx)]
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.face([corners[i] for i in f], material, colour)

    def ball(self, centre, radius, material, w, colour='ffffff', squash=(1, 1, 1)):
        """A small sphere cage (an octahedral box that subdivides round)."""
        self.box(centre, [radius * 1.7 * s for s in squash], material, w, colour)


def blend(a, b, t=.5):
    return {a: 1 - t, b: t}


# ================================================================ the body
body = Part('Body', smooth=True, ao=True)
SKIN = 'ffffff'

# Torso: hips, a narrower waist, a deep chest with pectorals and shoulder blades,
# sloping trapezius into the neck. (z, x offset, depth, width, weights)
torso = [(.84, .0, .07, .1, 'Hips'), (.89, 0, .13, .17, 'Hips'), (.96, 0, .148, .193, 'Hips'),
         (1.04, 0, .145, .185, blend('Hips', 'Spine')), (1.12, .005, .137, .172, 'Spine'),
         (1.2, .012, .145, .188, 'Spine'), (1.28, .02, .156, .21, blend('Spine', 'Chest')),
         (1.36, .024, .166, .236, 'Chest'), (1.43, .02, .163, .257, 'Chest'), (1.49, .01, .15, .262, 'Chest'),
         (1.54, 0, .128, .235, 'Chest'), (1.58, 0, .09, .15, blend('Chest', 'Neck', .3)),
         (1.605, .005, .066, .074, blend('Chest', 'Neck', .6))]


def torso_shape(i, th):
    z = torso[i][0]
    front = math.cos(th)
    # Pectorals either side of the breastbone, shoulder blades behind
    pecs = .014 * gauss(z, 1.38, .06) * max(0, front) * gauss(abs(angdiff(th, 0)), .55, .35)
    blades = .01 * gauss(z, 1.42, .07) * max(0, -front) * gauss(abs(angdiff(th, math.pi)), .6, .35)
    belly = -.008 * gauss(z, 1.12, .06) * max(0, front)
    return pecs + blades + belly


body.tube([((x, 0, z), a, b, w) for z, x, a, b, w in torso], 'Armor', 16, radial=torso_shape,
          paint=lambda i, k: ('Armor', 'f0f0f0' if 3 <= i <= 4 else 'ffffff'))
# Collar (gorget) where the armour meets the neck
body.tube([((0, 0, 1.555), .11, .16, 'Chest'), ((0, 0, 1.585), .105, .15, blend('Chest', 'Neck', .3)),
           ((.005, 0, 1.615), .078, .088, blend('Chest', 'Neck', .6))], 'Armor', 14, caps=(False, False),
          paint=lambda i, k: ('Armor', 'e0e0e0'))
# Neck
body.tube([((.005, 0, 1.58), .056, .06, blend('Chest', 'Neck')), ((.012, 0, 1.64), .055, .058, 'Neck'),
           ((.02, 0, 1.69), .056, .06, blend('Neck', 'Head'))], 'Skin', 10, caps=(False, False))

# Head: a sculpted ring stack. Nose, chin, cheekbones, brow and the back of the skull
# are pushed out of the rings; the eye sockets are pressed in.
head = [(1.65, .035, .04, .045), (1.668, .033, .085, .07), (1.69, .025, .108, .095), (1.715, .018, .122, .108),
        (1.74, .012, .13, .116), (1.765, .008, .136, .121), (1.79, .005, .139, .125), (1.815, .002, .141, .127),
        (1.84, -.002, .14, .127), (1.87, -.007, .135, .123), (1.9, -.012, .123, .113), (1.93, -.016, .103, .095),
        (1.955, -.02, .074, .068), (1.975, -.022, .034, .032)]


def head_shape(i, th):
    z = head[i][0]
    a = abs(angdiff(th, 0))
    nose = .036 * gauss(z, 1.768, .018) * gauss(a, 0, .2)
    tip = .01 * gauss(z, 1.752, .01) * gauss(a, 0, .15)
    chin = .016 * gauss(z, 1.672, .018) * gauss(a, 0, .45)
    jaw = .006 * gauss(z, 1.7, .03) * gauss(a, 1.1, .3)
    cheeks = .008 * gauss(z, 1.765, .02) * gauss(a, .75, .25)
    sockets = -.012 * gauss(z, 1.795, .013) * gauss(a, .43, .17)
    brow = .009 * gauss(z, 1.822, .012) * gauss(a, .4, .35)
    skull = .012 * gauss(z, 1.87, .045) * gauss(abs(angdiff(th, math.pi)), 0, .7)
    lips = .005 * gauss(z, 1.722, .008) * gauss(a, 0, .3)
    return nose + tip + chin + jaw + cheeks + sockets + brow + skull + lips


def head_paint(i, k):
    z = head[i][0]
    a = abs(angdiff(math.tau * (k + .5) / 20, 0))
    return ('Skin', SKIN)


body.tube([((x, 0, z), a, b, 'Head') for z, x, a, b in head], 'Skin', 20, radial=head_shape, paint=head_paint)
for s in (-1, 1):
    # Eyeballs with a dark iris, and brows of the hero's hair
    body.ball((.131, s*.043, 1.797), .021, 'EyeWhite', 'Head', squash=(.8, 1.15, .8))
    body.ball((.146, s*.043, 1.797), .011, 'Iris', 'Head', squash=(.5, .9, 1.1))
    body.tube([((.135, s*.018, 1.826), .007, .009, 'Head'), ((.142, s*.045, 1.832), .009, .01, 'Head'),
               ((.132, s*.072, 1.826), .006, .007, 'Head')], 'Hair', 6, hint=(0, 0, 1),
              paint=lambda i, k: ('Hair', 'c8c8c8'))
    # Mouth
    body.tube([((.143, s*.024, 1.724), .0035, .003, 'Head'), ((.149, s*.008, 1.721), .004, .0035, 'Head'),
               ((.15, 0, 1.721), .004, .0035, 'Head')], 'Iris', 6, hint=(0, 0, 1))
    # Ears
    body.tube([((-.002, s*.118, 1.79), .044, .028, 'Head'), ((-.008, s*.137, 1.792), .042, .026, 'Head'),
               ((-.014, s*.146, 1.796), .03, .016, 'Head')], 'Skin', 10, hint=(0, 0, 1),
              paint=lambda i, k: ('Skin', 'f0e2da'))

for side, s in (('R', -1), ('L', 1)):
    ua, fa, hd = f'UpperArm_{side}', f'Forearm_{side}', f'Hand_{side}'
    arm = [((0, s*.29, 1.535), .078, .082, ua), ((0, s*.318, 1.48), .072, .074, ua),
           ((.002, s*.336, 1.41), .068, .066, ua), ((.004, s*.346, 1.33), .062, .06, ua),
           ((.006, s*.351, 1.255), .055, .055, blend(ua, fa)), ((.012, s*.355, 1.19), .056, .056, fa),
           ((.017, s*.358, 1.11), .054, .052, fa), ((.021, s*.36, 1.03), .046, .044, fa),
           ((.024, s*.361, .975), .04, .038, blend(fa, hd))]
    # Biceps in front and triceps behind the upper arm
    body.tube(arm, 'Armor', 10, radial=lambda i, th: .009 * gauss(i, 2.5, 1) * max(0, math.cos(th)) +
              .006 * gauss(i, 2, 1) * max(0, -math.cos(th)),
              paint=lambda i, k: ('Armor', 'ffffff') if i < 4 else ('ArmorDark', 'ffffff'))
    # Bracer over the forearm, with a rolled rim
    body.tube([((.012, s*.356, 1.18), .066, .065, fa), ((.013, s*.357, 1.165), .07, .069, fa),
               ((.018, s*.359, 1.08), .063, .061, fa), ((.022, s*.36, 1.0), .056, .054, fa),
               ((.023, s*.36, .985), .052, .05, fa)], 'Leather', 10, caps=(False, False),
              paint=lambda i, k: ('Leather', '5b4130' if i in (0, 3) else '6e4f3a'))
    # Fist: a palm, two rolls of curled fingers across the front and a thumb
    body.tube([((.026, s*.362, .97), .038, .038, blend(fa, hd, .7)), ((.03, s*.364, .935), .044, .05, hd),
               ((.035, s*.366, .9), .045, .052, hd), ((.037, s*.366, .87), .038, .047, hd),
               ((.036, s*.366, .852), .012, .02, hd)], 'Skin', 10)
    for x, z, r in ((.068, .893, .016), (.064, .862, .015)):
        body.tube([((x, s*.366 - .042, z), r, r * 1.05, hd), ((x + .006, s*.366, z), r * 1.05, r * 1.1, hd),
                   ((x, s*.366 + .042, z), r, r * 1.05, hd)], 'Skin', 6, hint=(1, 0, 0))
    body.tube([((.035, s*.33, .935), .016, .015, hd), ((.062, s*.327, .9), .0145, .014, hd),
               ((.082, s*.34, .878), .011, .011, hd)], 'Skin', 6, hint=(0, 0, 1))
    # Pauldron: a domed shoulder plate with a turned rim, angled down the arm
    out = Vector((0, s*.07, -.17)).normalized()
    c = Vector((0, s*.318, 1.545))
    body.tube([(c + out * .075, .1, .094, ua), (c + out * .062, .108, .102, ua), (c + out * .04, .11, .104, ua),
               (c, .106, .1, ua), (c + Vector((0, s*.008, .028)), .09, .082, ua), (c + Vector((0, s*.004, .046)), .055, .05, ua),
               (c + Vector((0, 0, .055)), .015, .015, ua)], 'Trim', 12, hint=(1, 0, 0), caps=(False, True))
    # Legs: trousers to the knee, a knee guard, tall boots with a turned cuff
    th, sh, ft = f'Thigh_{side}', f'Shin_{side}', f'Foot_{side}'
    leg = [((0, s*.108, .96), .102, .098, th), ((.004, s*.114, .86), .098, .093, th),
           ((.008, s*.119, .75), .088, .082, th), ((.011, s*.123, .64), .076, .071, th),
           ((.012, s*.125, .55), .068, .064, blend(th, sh)), ((.011, s*.125, .47), .064, .06, sh),
           ((.008, s*.125, .38), .062, .058, sh)]
    body.tube(leg, 'ArmorDark', 10, caps=(False, True),
              radial=lambda i, th: .008 * gauss(i, 1.5, 1) * max(0, math.cos(th)))
    body.tube([((.066, s*.125, .58), .025, .05, blend(th, sh, .3)), ((.08, s*.125, .545), .03, .055, blend(th, sh)),
               ((.07, s*.125, .5), .022, .045, sh)], 'Armor', 10, hint=(0, 0, 1))
    body.tube([((.01, s*.125, .5), .076, .072, sh), ((.011, s*.125, .47), .082, .078, sh),
               ((.009, s*.125, .44), .074, .07, sh), ((.006, s*.125, .37), .07, .065, sh),
               ((.002, s*.125, .27), .061, .056, sh), ((0, s*.125, .17), .054, .05, blend(sh, ft, .3)),
               ((0, s*.125, .1), .058, .054, blend(sh, ft, .6))], 'Leather', 10, caps=(False, False),
              radial=lambda i, th: .009 * gauss(i, 3.4, .9) * max(0, -math.cos(th)),
              paint=lambda i, k: ('Leather', '5a4030' if i <= 1 else '6e4f3a'))
    body.tube([((-.07, s*.125, .07), .05, .058, ft), ((-.01, s*.125, .075), .058, .068, ft),
               ((.08, s*.125, .06), .045, .066, ft), ((.16, s*.125, .045), .033, .057, ft),
               ((.205, s*.125, .035), .022, .038, ft), ((.222, s*.125, .03), .008, .014, ft)],
              'Leather', 10, hint=(0, 0, 1),
              paint=lambda i, k: ('Leather', '3a2a20' if 4 <= k <= 6 else '6e4f3a'))

# Belt, buckle and a pouch on the left hip
body.tube([((0, 0, .985), .159, .202, blend('Hips', 'Spine', .3)), ((0, 0, 1.0), .162, .206, blend('Hips', 'Spine', .35)),
           ((0, 0, 1.055), .16, .203, blend('Hips', 'Spine', .55)), ((0, 0, 1.07), .156, .198, blend('Hips', 'Spine', .6))],
          'Leather', 16, caps=(False, False), paint=lambda i, k: ('Leather', '4e3828'))
body.box((.162, 0, 1.028), (.03, .075, .065), 'Gold', blend('Hips', 'Spine', .45))
body.box((.03, .2, .96), (.08, .045, .09), 'Leather', 'Hips', '6e4f3a')

# Tabard front and back, hemmed in a darker band, falling past the hips
for face_x in (1, -1):
    rows = [(1.47, .1, .175), (1.38, .115, .185), (1.26, .12, .168), (1.14, .118, .148),
            (1.0, .13, .168), (.88, .135, .168), (.76, .14, .162), (.66, .145, .156)]
    grid = []
    for z, half, depth in rows:
        x = face_x * (depth + .016 + (.012 if z < .9 else 0))
        grid.append([(x, y * half, z) for y in (-1, -.8, -.2, .2, .8, 1)])
    w = lambda r, c: 'Chest' if rows[r][0] > 1.32 else ('Spine' if rows[r][0] > 1.08 else 'Hips')
    body.sheet(grid, 'Trim', w, .014,
               paint=lambda r, c: ('Trim', 'a8a8a8' if c in (0, 4) or r == len(rows) - 2 else 'ffffff'))

# ================================================================ the gear
parts = {}


def gear(name, smooth=True):
    parts[name] = [Part(name, smooth=smooth), None]
    return parts[name][0]


def on_bone(name, bone_name):
    parts[name][1] = bone_name


# A cloth robe for casters and healers: folds deepen toward a trimmed hem
robe = gear('Robe')
robe_rings = [(1.08, .005, .158, .207, 'Hips'), (.97, .006, .17, .222, 'Hips'),
              (.82, .01, .195, .245, {'Hips': .7, 'Thigh_L': .15, 'Thigh_R': .15}),
              (.64, .014, .22, .265, {'Hips': .45, 'Thigh_L': .275, 'Thigh_R': .275}),
              (.46, .018, .245, .285, {'Hips': .35, 'Thigh_L': .325, 'Thigh_R': .325}),
              (.34, .02, .258, .296, {'Hips': .3, 'Thigh_L': .35, 'Thigh_R': .35}),
              (.3, .02, .26, .298, {'Hips': .3, 'Thigh_L': .35, 'Thigh_R': .35})]
robe.tube([((x, 0, z), a, b, w) for z, x, a, b, w in robe_rings], 'Armor', 21, caps=(False, False),
          radial=lambda i, th: .016 * (i / 6) ** 1.3 * math.sin(th * 7 + .5),
          paint=lambda i, k: ('Trim', 'ffffff') if i >= 4 else ('Armor', 'ffffff'))

# Hair: a cap with chunky locks swept back and down, and a short fringe
hair = gear('Hair')
hair.tube([((-.008, 0, 1.815), .148, .136, 'Head'), ((-.012, 0, 1.87), .146, .136, 'Head'),
           ((-.017, 0, 1.92), .126, .116, 'Head'), ((-.021, 0, 1.958), .086, .078, 'Head'),
           ((-.022, 0, 1.985), .03, .028, 'Head')], 'Hair', 18, caps=(False, True),
          skip=lambda i, k: i == 0 and (k <= 3 or k >= 15))
rnd = random.Random(11)
for j in range(14):
    th = math.radians(62 + 236 * j / 13)
    out = Vector((math.cos(th), math.sin(th), 0))
    side = Vector((-math.sin(th), math.cos(th), 0))
    back = gauss(abs(angdiff(th, math.pi)), 0, .9)
    drop = .1 + .07 * back + rnd.uniform(-.012, .012)
    start = Vector((-.015, 0, 1.91)) + out * .125
    pts = [start, start + out * .016 + Vector((0, 0, -drop * .4)), start + out * .014 + Vector((-.004, 0, -drop * .78)),
           start + out * .004 + Vector((-.006, 0, -drop))]
    hair.tube([(p, t, wdt, 'Head') for p, t, wdt in zip(pts, (.016, .015, .012, .003), (.034, .032, .024, .006))], 'Hair', 6,
              hint=tuple(out))
for j, y in enumerate((-.06, -.02, .025, .065)):
    hair.tube([((.08, y, 1.94), .012, .03, 'Head'), ((.125, y - .012, 1.9), .011, .022, 'Head'),
               ((.142, y - .02, 1.865), .003, .006, 'Head')], 'Hair', 6, hint=(0, 0, 1))
on_bone('Hair', 'Head')

# A beard along the jaw with a moustache; the game gives it to some heroes
beard = gear('Beard')
jaw = []
for j in range(9):
    a = math.radians(-78 + 156 * j / 8)
    z = 1.7 - .03 * gauss(a, 0, .7)
    r = .125 - .02 * abs(math.sin(a))
    jaw.append(((.03 + math.cos(a) * r, math.sin(a) * r * .9, z), .02 + .022 * gauss(a, 0, .6), .025, 'Head'))
beard.tube(jaw, 'Hair', 10, hint=(0, 0, 1))
for s in (-1, 1):
    beard.tube([((.152, s*.006, 1.742), .009, .009, 'Head'), ((.148, s*.03, 1.738), .01, .011, 'Head'),
                ((.134, s*.052, 1.72), .006, .006, 'Head')], 'Hair', 8, hint=(0, 0, 1))
on_bone('Beard', 'Head')

helm = gear('Helm')
helm.tube([((-.008, 0, 1.73), .162, .15, 'Head'), ((-.008, 0, 1.79), .166, .155, 'Head'),
           ((-.01, 0, 1.86), .162, .152, 'Head'), ((-.014, 0, 1.92), .14, .13, 'Head'),
           ((-.017, 0, 1.97), .1, .093, 'Head'), ((-.018, 0, 2.0), .035, .033, 'Head')],
          'Metal', 16, caps=(False, True), skip=lambda i, k: i == 0 and (k <= 2 or k >= 14),
          radial=lambda i, th: .006 * gauss(abs(angdiff(th, 0)), 0, .25) if i >= 2 else 0)
helm.tube([((-.008, 0, 1.83), .172, .16, 'Head'), ((-.008, 0, 1.86), .172, .16, 'Head')], 'DarkMetal', 16,
          caps=(False, False))
helm.box((.165, 0, 1.76), (.02, .028, .1), 'Metal', 'Head')                       # nasal
for s in (-1, 1):
    helm.box((.08, s*.155, 1.74), (.12, .02, .11), 'Metal', 'Head')              # cheek guards
helm.tube([((.12, 0, 1.98), .03, .02, 'Head'), ((0, 0, 2.03), .045, .018, 'Head'), ((-.14, 0, 1.97), .03, .016, 'Head')],
          'Trim', 8, hint=(0, 0, 1))                                               # crest
on_bone('Helm', 'Head')

crown = gear('Crown', smooth=False)
crown.tube([((-.008, 0, 1.91), .148, .138, 'Head'), ((-.008, 0, 1.97), .15, .14, 'Head')], 'Gold', 20,
           caps=(False, False))
for k in range(8):
    a = math.tau * k / 8
    p = Vector((-.008 + math.cos(a) * .15, math.sin(a) * .14, 1.965))
    t = Vector((-math.sin(a), math.cos(a), 0))
    crown.tube([(p, .02, .008, 'Head'), (p + Vector((0, 0, .05)), .006, .004, 'Head')], 'Gold', 4, hint=tuple(t))
    crown.ball(p + Vector((0, 0, -.02)) + Vector((math.cos(a), math.sin(a), 0)) * .006, .012, 'Gem', 'Head')
on_bone('Crown', 'Head')

# A deep hood that frames the face and drapes over the shoulders to a point behind
hood = gear('Hood')
hood.tube([((-.04, 0, 1.56), .22, .3, 'Head'), ((-.03, 0, 1.62), .19, .21, 'Head'),
           ((-.02, 0, 1.7), .17, .17, 'Head'), ((-.012, 0, 1.79), .168, .162, 'Head'),
           ((-.014, 0, 1.88), .162, .155, 'Head'), ((-.03, 0, 1.96), .14, .13, 'Head'),
           ((-.07, 0, 2.02), .09, .08, 'Head'), ((-.13, 0, 2.03), .025, .025, 'Head')],
          'Hood', 16, caps=(False, True),
          skip=lambda i, k: i in (1, 2, 3) and (k <= 2 or k >= 14),
          radial=lambda i, th: .01 * math.sin(th * 5) * (1 if i <= 1 else 0),
          paint=lambda i, k: ('Hood', 'b8b8b8' if i in (1, 2, 3) and (k == 3 or k == 13) else 'ffffff'))
on_bone('Hood', 'Head')

hat = gear('Hat')
hat.tube([((0, 0, 1.875), .34, .34, 'Head'), ((0, 0, 1.895), .345, .345, 'Head'), ((-.005, 0, 1.91), .17, .165, 'Head'),
          ((-.02, 0, 2.03), .14, .132, 'Head'), ((-.05, 0, 2.17), .095, .09, 'Head'), ((-.11, 0, 2.29), .055, .05, 'Head'),
          ((-.2, 0, 2.34), .025, .024, 'Head'), ((-.27, 0, 2.31), .006, .006, 'Head')], 'Hat', 16,
         radial=lambda i, th: (-.025 * (1 - math.cos(th)) / 2 if i <= 1 else .008 * math.sin(th * 3 + i)),
         paint=lambda i, k: ('Trim', 'ffffff') if i == 2 else ('Hat', 'ffffff'))
on_bone('Hat', 'Head')

# Cape: a heavy cloth falling in folds from a collar wrapped round the shoulders
cape = gear('Cape')
cape_grid = []
for r in range(8):
    z = 1.58 - r * .16
    fold = .025 * (r / 7) ** .8
    row = []
    for c in range(9):
        y = (-1 + 2 * c / 8) * (.25 + .07 * r / 7)
        x = -.2 - .03 * (r / 7) + .045 * (abs(y) / .25) ** 2 * (1 - r / 7) * 2 - fold * math.cos(y * 26)
        row.append((x, y, z))
    cape_grid.append(row)
cape.sheet(cape_grid, 'Cape', 'Cape', .02, paint=lambda r, c: ('Cape', 'b0b0b0' if r == 6 else 'ffffff'))
for s in (-1, 1):
    cape.ball((-.08, s*.19, 1.56), .025, 'Gold', 'Cape')
on_bone('Cape', 'Cape')

# Weapons are built along +X from the grip, then tilted up and placed in the hand.
GRIP_R = Vector((.05, -.366, .88))
GRIP_L = Vector((.05, .366, .88))


def held(part, grip, tilt_deg, roll=0):
    tilt = Matrix.Rotation(math.radians(-tilt_deg), 3, 'Y') @ Matrix.Rotation(math.radians(roll), 3, 'X')
    for i, p in enumerate(part.verts):
        part.verts[i] = tuple(grip + tilt @ Vector(p))


def blade(part, start, length, width, thick, w, material='Steel'):
    """A diamond-section blade along +X with a short taper to the point."""
    part.tube([((start, 0, 0), width, thick, w), ((start + length * .82, 0, 0), width * .9, thick, w),
               ((start + length * .96, 0, 0), width * .35, thick * .6, w), ((start + length, 0, 0), .002, .002, w)],
              material, 4, hint=(0, 0, 1))


sword = gear('Sword', smooth=False)
sword.tube([((-.12, 0, 0), .02, .02, 'Hand_R'), ((.065, 0, 0), .021, .021, 'Hand_R')], 'Leather', 8, hint=(0, 0, 1),
           paint=lambda i, k: ('Leather', '3a2a20'))
sword.tube([((.07, 0, -.11), .016, .02, 'Hand_R'), ((.085, 0, 0), .022, .026, 'Hand_R'), ((.07, 0, .11), .016, .02, 'Hand_R')],
           'Gold', 6, hint=(1, 0, 0))
blade(sword, .09, .86, .036, .009, 'Hand_R')
sword.ball((-.14, 0, 0), .026, 'Gold', 'Hand_R')
held(sword, GRIP_R, 20)
on_bone('Sword', 'Hand_R')

dagger = gear('Dagger', smooth=False)
dagger.tube([((-.08, 0, 0), .018, .018, 'Hand_R'), ((.05, 0, 0), .019, .019, 'Hand_R')], 'Leather', 8, hint=(0, 0, 1),
            paint=lambda i, k: ('Leather', '3a2a20'))
dagger.box((.06, 0, 0), (.025, .03, .13), 'DarkMetal', 'Hand_R')
blade(dagger, .07, .36, .026, .007, 'Hand_R')
held(dagger, GRIP_R, 20)
on_bone('Dagger', 'Hand_R')

axe = gear('Axe', smooth=False)
axe.tube([((-.22, 0, 0), .024, .024, 'Hand_R'), ((.74, 0, 0), .026, .026, 'Hand_R')], 'Wood', 8, hint=(0, 0, 1))
axe.sheet([[(.58, -.03, 0), (.62, -.08, 0), (.66, -.17, 0), (.7, -.24, 0)],
           [(.68, -.03, 0), (.7, -.08, 0), (.74, -.17, 0), (.79, -.27, 0)],
           [(.78, -.03, 0), (.82, -.09, 0), (.88, -.18, 0), (.9, -.25, 0)]], 'Steel', 'Hand_R', .022,
          paint=lambda r, c: ('Steel', 'ffffff'))
axe.tube([((.66, 0, 0), .05, .035, 'Hand_R'), ((.8, 0, 0), .05, .035, 'Hand_R')], 'DarkMetal', 6, hint=(0, 0, 1))
held(axe, GRIP_R, 20, roll=-90)
on_bone('Axe', 'Hand_R')

mace = gear('Mace', smooth=False)
mace.tube([((-.16, 0, 0), .022, .022, 'Hand_R'), ((.62, 0, 0), .027, .027, 'Hand_R')], 'Wood', 8, hint=(0, 0, 1))
mace.tube([((.58, 0, 0), .04, .04, 'Hand_R'), ((.64, 0, 0), .085, .085, 'Hand_R'), ((.74, 0, 0), .09, .09, 'Hand_R'),
           ((.8, 0, 0), .05, .05, 'Hand_R'), ((.82, 0, 0), .01, .01, 'Hand_R')], 'DarkMetal', 10, hint=(0, 0, 1))
for k in range(6):
    a = math.tau * k / 6
    d = Vector((0, math.cos(a), math.sin(a)))
    mace.tube([(Vector((.69, 0, 0)) + d * .07, .03, .012, 'Hand_R'), (Vector((.69, 0, 0)) + d * .14, .004, .003, 'Hand_R')],
              'Steel', 4, hint=(1, 0, 0))
held(mace, GRIP_R, 20)
on_bone('Mace', 'Hand_R')

staff = gear('Staff', smooth=False)
staff.tube([((0, 0, -.75), .028, .028, 'Hand_R'), ((.01, 0, 0), .033, .033, 'Hand_R'), ((0, 0, .85), .036, .036, 'Hand_R'),
            ((0, 0, .95), .05, .05, 'Hand_R')], 'Wood', 8, radial=lambda i, th: .004 * math.sin(th * 3 + i * 2))
for k in range(3):
    a = math.tau * k / 3
    staff.tube([((math.cos(a) * .04, math.sin(a) * .04, .93), .012, .012, 'Hand_R'),
                ((math.cos(a) * .07, math.sin(a) * .07, 1.05), .01, .01, 'Hand_R'),
                ((math.cos(a) * .035, math.sin(a) * .035, 1.18), .006, .006, 'Hand_R')], 'Wood', 6)
staff.tube([((0, 0, .98), .02, .02, 'Hand_R'), ((0, 0, 1.06), .062, .062, 'Hand_R'), ((0, 0, 1.13), .05, .05, 'Hand_R'),
            ((0, 0, 1.18), .008, .008, 'Hand_R')], 'Gem', 6)
for i, p in enumerate(staff.verts):
    staff.verts[i] = tuple(GRIP_R + Vector(p))
on_bone('Staff', 'Hand_R')

bow = gear('Bow', smooth=False)
arc = [(math.cos(t) * .1 - .1 + .015 * math.sin(t * 3) ** 2, 0, math.sin(t) * .62)
       for t in [math.pi * (-.45 + .9 * j / 12) for j in range(13)]]
bow.tube([((x, y, z), .02 if abs(z) > .12 else .03, .016 if abs(z) > .12 else .026, 'Hand_L') for x, y, z in arc],
         'Wood', 6, hint=(0, 1, 0), paint=lambda i, k: ('Leather', '3a2a20') if 5 <= i <= 6 else ('Wood', 'ffffff'))
bow.tube([((arc[0][0], 0, arc[0][2]), .003, .003, 'Hand_L'), ((arc[-1][0], 0, arc[-1][2]), .003, .003, 'Hand_L')],
         'String', 4, hint=(1, 0, 0))
for i, p in enumerate(bow.verts):
    bow.verts[i] = tuple(GRIP_L + Vector(p))
on_bone('Bow', 'Hand_L')

shield = gear('Shield', smooth=False)
outline = [(-.24, .2), (.24, .2), (.25, -.05), (.17, -.25), (0, -.36), (-.17, -.25), (-.25, -.05)]
cols = 7
grid = [[(.04 + outline[c][0] * f, .47 - .05 * (outline[c][0] * f / .25) ** 2, 1.12 + outline[c][1] * f)
         for c in list(range(cols)) + [0]] for f in (1.0, .66, .33, .02)]
shield.sheet(grid, 'Trim', 'Forearm_L', .035, paint=lambda r, c: ('Steel', 'ffffff') if r == 0 else ('Trim', 'ffffff'))
shield.tube([((.04, .49, 1.12), .07, .07, 'Forearm_L'), ((.04, .515, 1.12), .055, .055, 'Forearm_L'),
             ((.04, .53, 1.12), .01, .01, 'Forearm_L')], 'Gold', 12)
on_bone('Shield', 'Forearm_L')

# ================================================================= armature
arm = bpy.data.armatures.new('Hero')
rig = bpy.data.objects.new('Hero', arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, (head_p, tail_p, parent) in bones.items():
    b = arm.edit_bones.new(name)
    b.head, b.tail = head_p, tail_p
    if parent:
        b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')


def grain_tile():
    """A tiling grain: fine fibres and a little mottling, so cloth, leather and metal aren't flat."""
    rng = random.Random(23)
    size = 128
    px = [rng.uniform(.88, .94) for _ in range(size * size)]
    for _ in range(26):
        cx, cy, rad, sh = rng.randrange(size), rng.randrange(size), rng.uniform(8, 22), rng.uniform(.9, 1.04)
        for y in range(int(cy - rad), int(cy + rad)):
            for x in range(int(cx - rad), int(cx + rad)):
                d = math.hypot(x - cx, y - cy) / rad
                if d < 1:
                    i = (y % size) * size + x % size
                    px[i] *= 1 + (sh - 1) * (1 - d * d)
    for _ in range(1500):
        x, y = rng.randrange(size), rng.randrange(size)
        length = rng.randrange(3, 10)
        shade = rng.choice((.8, .86, 1.0, 1.04))
        horizontal = rng.random() < .5
        for d in range(length):
            i = ((y + (0 if horizontal else d)) % size) * size + (x + (d if horizontal else 0)) % size
            px[i] += (shade - px[i]) * .5
    tile = bpy.data.images.new('Grain', width=size, height=size, alpha=False)
    tile.pixels.foreach_set([c for v in px for c in (min(v, 1), min(v, 1), min(v, 1), 1.0)])
    tile.pack()
    return tile


grain = grain_tile()
# Dyed by the game per hero (the paint shades the dye; white takes it as is), then
# painted-in colours (leather), then plain fixed materials.
DYED = ['Armor', 'ArmorDark', 'Trim', 'Skin', 'Hair', 'Hood', 'Hat', 'Cape', 'Gem']
GRAINED = {'Armor', 'ArmorDark', 'Trim', 'Hood', 'Hat', 'Cape', 'Leather', 'Hair'}
# The game has no reflections to show, so metals stay mostly diffuse to keep their colour.
FIXED = {'Gold': ('d4af37', .4, .3), 'Metal': ('a8adb5', .45, .3), 'DarkMetal': ('4a4d55', .5, .25),
         'Steel': ('d7dce2', .35, .3), 'Wood': ('6a4a2c', .8, 0), 'EyeWhite': ('eeeae4', .4, 0),
         'Iris': ('2b1d14', .3, 0), 'String': ('e8dcc0', .9, 0)}
materials = {}
for name in DYED + ['Leather'] + list(FIXED):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    hexc, rough, metal = FIXED.get(name, ('ffffff', .82, 0))
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if name in FIXED:
        bsdf.inputs['Base Color'].default_value = (*[(int(hexc[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
    else:
        colour = m.node_tree.nodes.new('ShaderNodeVertexColor')
        colour.layer_name = 'Paint'
        out = colour.outputs['Color']
        if name in GRAINED:
            tex = m.node_tree.nodes.new('ShaderNodeTexImage')
            tex.image = grain
            mix = m.node_tree.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            m.node_tree.links.new(out, mix.inputs[6])
            m.node_tree.links.new(tex.outputs['Color'], mix.inputs[7])
            out = mix.outputs[2]
        m.node_tree.links.new(out, bsdf.inputs['Base Color'])
    materials[name] = m
LEATHER = '6e4f3a'


def occlusion(part, strength=.55, reach=.22, rays=24):
    """Darkens each vertex by how much of its hemisphere the mesh itself blocks (deterministic rays)."""
    polys = [f[0] for f in part.faces]
    tree = BVHTree.FromPolygons(part.verts, polys)
    normals = [Vector() for _ in part.verts]
    for poly in polys:
        a, b, c = (Vector(part.verts[i]) for i in poly[:3])
        n = (b - a).cross(c - a)
        for i in poly:
            normals[i] += n
    dirs = []
    golden = math.pi * (3 - math.sqrt(5))
    for j in range(rays):
        z = 1 - (j + .5) / rays
        r = math.sqrt(1 - z * z)
        dirs.append(Vector((math.cos(golden * j) * r, math.sin(golden * j) * r, z)))
    ao = []
    for p, n in zip(part.verts, normals):
        if n.length < 1e-9:
            ao.append(1)
            continue
        n.normalize()
        rot = n.to_track_quat('Z', 'Y')
        hit = 0
        origin = Vector(p) + n * .004
        for d in dirs:
            if tree.ray_cast(origin, rot @ d, reach)[0] is not None:
                hit += 1
        ao.append(1 - strength * hit / rays)
    return ao


def build(part, bone_name=None):
    mesh = bpy.data.meshes.new(part.name)
    mesh.from_pydata(part.verts, [], [f[0] for f in part.faces])
    mesh.update()
    # Panels and shells are wound by hand; make every face point outward so the game lights them.
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(part.name, mesh)
    scene.collection.objects.link(obj)
    order = []
    for _, mname, _, _ in part.faces:
        if mname not in order:
            order.append(mname)
    for mname in order:
        mesh.materials.append(materials[mname])
    ao = occlusion(part) if part.ao else None
    paint = mesh.color_attributes.new(name='Paint', type='BYTE_COLOR', domain='CORNER')
    uvs = mesh.uv_layers.new(name='Grain')
    for poly, (idx, mname, colour, uv) in zip(mesh.polygons, part.faces):
        poly.material_index = order.index(mname)
        poly.use_smooth = part.smooth
        if mname == 'Leather' and colour == 'ffffff':
            colour = LEATHER
        rgb = [int(colour[i:i+2], 16) / 255 for i in (0, 2, 4)]
        at = dict(zip(idx, uv))   # corners may have been reordered when the face was flipped
        for li, vi in zip(poly.loop_indices, poly.vertices):
            t = at[vi]
            shade = ao[vi] if ao else 1
            paint.data[li].color_srgb = (*[c * shade for c in rgb], 1)
            uvs.data[li].uv = t
    if part.smooth:
        sub = obj.modifiers.new('Smooth', 'SUBSURF')
        sub.levels = sub.render_levels = 1
    if bone_name:
        # Rigid gear: parent to the bone, keeping the world position it was built at.
        obj.parent = rig
        obj.parent_type = 'BONE'
        obj.parent_bone = bone_name
        bpy.context.view_layer.update()
        obj.matrix_world = Matrix.Identity(4)
    else:
        obj.parent = rig
        groups = {}
        for i, w in enumerate(part.weights):
            for g, value in w.items():
                if g not in groups:
                    groups[g] = obj.vertex_groups.new(name=g)
                groups[g].add([i], value, 'REPLACE')
        obj.modifiers.new('Skeleton', 'ARMATURE').object = rig
    return obj


build(body)
for name, (part, bone_name) in parts.items():
    build(part, bone_name)

# ================================================================ animation


def key(name, frame, pitch=0, roll=0, yaw=0, lift=0, forward=0):
    """Rotates a bone about world axes (pitch about Y, roll about X, yaw about Z).
    Negative pitch swings a limb forward; on the right arm, negative roll lifts it out."""
    joint = rig.pose.bones[name]
    basis = arm.bones[name].matrix_local.to_quaternion().inverted()
    rot = (Quaternion((0, 0, 1), math.radians(yaw)) @ Quaternion((0, 1, 0), math.radians(pitch))
           @ Quaternion((1, 0, 0), math.radians(roll)))
    joint.rotation_mode = 'QUATERNION'
    joint.rotation_quaternion = basis @ rot @ basis.inverted()
    joint.keyframe_insert(data_path='rotation_quaternion', frame=frame)
    if name == 'Hips':
        joint.location = basis @ Vector((forward, 0, lift))
        joint.keyframe_insert(data_path='location', frame=frame)


rig.animation_data_create()


def clip(name):
    rig.animation_data.action = bpy.data.actions.new(name)
    for joint in rig.pose.bones:
        joint.rotation_quaternion = Quaternion()
        joint.location = (0, 0, 0)


def stash():
    action = rig.animation_data.action
    track = rig.animation_data.nla_tracks.new()
    track.name = action.name
    track.strips.new(action.name, 1, action)
    track.mute = True
    rig.animation_data.action = None


# Idle: breathing, a slow weight shift and the cape stirring
clip('Idle')
for f, b in [(1, 0), (25, 1), (49, 0)]:
    key('Hips', f, lift=-.008 * b)
    key('Spine', f, pitch=-1.5 * b)
    key('Chest', f, pitch=-1 * b)
    key('Neck', f, pitch=1 * b)
    key('Head', f, pitch=1.5 * b, yaw=3 * b)
    key('Cape', f, pitch=-4 - 2 * b)
    for side, s in (('R', -1), ('L', 1)):
        key(f'UpperArm_{side}', f, pitch=2 * b, roll=s * (6 + 2 * b))
        key(f'Forearm_{side}', f, pitch=-14 - 3 * b)
        key(f'Hand_{side}', f)
        key(f'Thigh_{side}', f)
        key(f'Shin_{side}', f)
        key(f'Foot_{side}', f)
stash()

# Run: a 16-frame stride with a counter-swing of the arms and a bob
clip('Run')
for n in range(17):
    ph = math.tau * n / 16
    f = n + 1
    swing = math.sin(ph)
    key('Hips', f, yaw=8 * swing, lift=.035 * math.cos(ph * 2) - .03)
    key('Spine', f, pitch=-7, yaw=-10 * swing)
    key('Chest', f, yaw=-4 * swing)
    key('Head', f, pitch=4, yaw=6 * swing)
    key('Cape', f, pitch=-28 - 6 * math.cos(ph * 2))
    for side, s, sgn in (('R', -1, 1), ('L', 1, -1)):
        leg = sgn * swing   # +1: this leg forward
        lift = max(0, -math.cos(ph + (0 if sgn > 0 else math.pi)))
        key(f'Thigh_{side}', f, pitch=-38 * leg + 8)
        key(f'Shin_{side}', f, pitch=10 + 70 * lift)
        key(f'Foot_{side}', f, pitch=-10 * lift)
        key(f'UpperArm_{side}', f, pitch=34 * leg, roll=s * 8)
        key(f'Forearm_{side}', f, pitch=-50 - 15 * max(0, -leg))
        key(f'Hand_{side}', f)
stash()

# Swing: wind the weapon up over the right shoulder and strike down across
clip('Swing')
for f, up, elbow, twist, lean in [(1, 0, -20, 0, 0), (4, -150, -40, 25, -4), (7, -175, -30, 30, -6),
                                  (9, -50, -10, -25, 10), (11, -25, -20, -15, 6), (14, -10, -20, 0, 0)]:
    key('Spine', f, pitch=lean * .5, yaw=twist * .5)
    key('Chest', f, pitch=lean * .5, yaw=twist * .5)
    key('UpperArm_R', f, pitch=up, roll=-12)
    key('Forearm_R', f, pitch=elbow)
    key('Hand_R', f, pitch=-10 if f in (7, 9) else 0)
    key('UpperArm_L', f, pitch=-25 - twist * .3, roll=10)
    key('Forearm_L', f, pitch=-50)
stash()

# Cast: both hands raised toward the target, working the spell
clip('Cast')
for f, w in [(1, 0), (4, 1), (7, 0), (10, -1), (13, 0)]:
    key('Spine', f, pitch=-3)
    key('Chest', f, pitch=-4)
    key('Head', f, pitch=-4)
    key('UpperArm_R', f, pitch=-68 + 5 * w, roll=-14 + 3 * w)
    key('UpperArm_L', f, pitch=-68 - 5 * w, roll=14 - 3 * w)
    key('Forearm_R', f, pitch=-38 - 6 * w)
    key('Forearm_L', f, pitch=-38 + 6 * w)
    key('Hand_R', f, pitch=-25, roll=-15)
    key('Hand_L', f, pitch=-25, roll=15)
stash()


def aim(f, draw=1.0):
    key('Spine', f, yaw=18)
    key('Chest', f, yaw=12)
    key('Head', f, yaw=-28)
    key('UpperArm_L', f, pitch=-88, roll=6, yaw=-14)
    key('Forearm_L', f, pitch=-4)
    key('Hand_L', f, pitch=-80)  # tip the bow upright
    key('UpperArm_R', f, pitch=-80, roll=-6 - 24 * draw, yaw=-10)
    key('Forearm_R', f, pitch=-40 - 95 * draw, yaw=0)
    key('Hand_R', f)


# Aim: the bow held out in the left hand, string drawn to the cheek
clip('Aim')
aim(1)
aim(13)
stash()

# Shoot: from the draw, loose, then lower the bow
clip('Shoot')
aim(1)
aim(3, 1.05)
key('UpperArm_R', 5, pitch=-70, roll=-40, yaw=-20)
key('Forearm_R', 5, pitch=-90)
aim(8, .3)
aim(11, .1)
stash()

# Die: knees buckle and the hero falls back
clip('Die')
for f, fall, knee, drop, flop in [(1, 0, 0, 0, 0), (5, -10, 40, -.15, 10), (10, -55, 30, -.55, 30), (16, -88, 8, -.82, 45),
                                  (19, -90, 5, -.85, 50)]:
    key('Hips', f, pitch=fall, lift=drop)
    key('Spine', f, pitch=-fall * .08)
    key('Head', f, pitch=-fall * .1, yaw=flop * .3)
    for side, s in (('R', -1), ('L', 1)):
        key(f'Thigh_{side}', f, pitch=-knee * .6)
        key(f'Shin_{side}', f, pitch=knee)
        key(f'UpperArm_{side}', f, pitch=-flop * .6, roll=s * flop)
        key(f'Forearm_{side}', f, pitch=-20)
stash()

for joint in rig.pose.bones:
    joint.rotation_quaternion = Quaternion()
    joint.location = (0, 0, 0)
scene.frame_set(1)
destination = Path(__file__).resolve().parents[1] / 'src/assets/hero.glb'
bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', export_animation_mode='NLA_TRACKS',
                          export_vertex_color='MATERIAL', export_skins=True, export_yup=True, export_apply=True,
                          export_optimize_animation_keep_anim_armature=False,
                          export_cameras=False, export_lights=False, export_frame_range=False)
