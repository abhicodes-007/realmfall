"""Original Realmfall hero. Build with Blender 4.3.2 (see the README).

Coordinates are metres, facing +X with Z up, so the hero's right hand is on -Y.
One skinned body carries every class; the game dyes it per realm, class and
hero and shows only the gear that hero carries. Gear rides on bones: weapons
in the right hand, the bow in the left, the shield on the left forearm,
headgear and hair on the head, the cape on its own bone off the chest.

The look is deliberately stylised: a slightly large head, broad shoulders and
big hands and boots, so a hero still reads at a distance and in realm colours.
"""
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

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


class Part:
    """A mesh under construction: faces carry a material name and a vertex colour."""

    def __init__(self, name):
        self.name, self.verts, self.faces, self.weights = name, [], [], []

    def add_vert(self, p, w):
        self.verts.append(tuple(p))
        self.weights.append({w: 1} if isinstance(w, str) else w)
        return len(self.verts) - 1

    def face(self, idx, material, colour='ffffff', smooth=True):
        self.faces.append((idx, material, colour, smooth))

    def tube(self, rings, material, sides=12, hint=(0, 0, 1), caps=(True, True), paint=None, skip=None):
        """rings: (centre, radius across, radius along hint, weights). Faces run ring to ring."""
        first = len(self.verts)
        pts = [Vector(r[0]) for r in rings]
        for i, (c, a, b, w) in enumerate(rings):
            t = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
            # `a` lies toward the hint (the front, for upright tubes) and k = 0 faces it.
            u = Vector(hint) - t * t.dot(Vector(hint))
            if u.length < 1e-6:
                u = Vector((1, 0, 0)) if abs(t.x) < .9 else Vector((0, 1, 0))
            u.normalize()
            v = t.cross(u).normalized()
            for k in range(sides):
                th = math.tau * k / sides
                self.add_vert(Vector(c) + u * (a * math.cos(th)) + v * (b * math.sin(th)), w)
        n = len(rings)
        for i in range(n - 1):
            for k in range(sides):
                if skip and skip(i, k):
                    continue
                k2 = (k + 1) % sides
                quad = [first + i*sides + k, first + i*sides + k2, first + (i+1)*sides + k2, first + (i+1)*sides + k]
                m, col = (paint(i, k) if paint else (material, 'ffffff'))
                self.face(quad, m, col)
        if caps[0]:
            self.face([first + k for k in reversed(range(sides))], material, paint(0, 0)[1] if paint else 'ffffff')
        if caps[1]:
            self.face([first + (n-1)*sides + k for k in range(sides)], material, paint(n-2, 0)[1] if paint else 'ffffff')

    def slab(self, outline, origin, ax_u, ax_v, thick, material, w, colour='ffffff', back=None):
        """Extrudes a 2D outline (in the u, v plane) by `thick` along u x v. Flat shaded."""
        o, U, V = Vector(origin), Vector(ax_u), Vector(ax_v)
        N = U.cross(V).normalized() * (thick / 2)
        front = [self.add_vert(o + U*x + V*y + N, w) for x, y in outline]
        rear = [self.add_vert(o + U*x + V*y - N, w) for x, y in outline]
        self.face(front, material, colour, False)
        self.face(list(reversed(rear)), back or material, colour, False)
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            self.face([front[j], front[i], rear[i], rear[j]], material, colour, False)

    def box(self, centre, size, material, w, colour='ffffff', rot=None):
        cx, cy, cz = centre
        sx, sy, sz = (s / 2 for s in size)
        r = rot or Matrix.Identity(3)
        corners = []
        for z in (-sz, sz):
            for y in (-sy, sy):
                for x in (-sx, sx):
                    corners.append(self.add_vert(Vector((cx, cy, cz)) + r @ Vector((x, y, z)), w))
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.face([corners[i] for i in f], material, colour, False)


def blend(a, b, t=.5):
    return {a: 1 - t, b: t}


# ---------------------------------------------------------------- the body
body = Part('Body')

# Torso, worn armour, from the crotch to the neck. Shoulders broaden the chest.
body.tube([
    ((0, 0, .86), .11, .15, 'Hips'), ((0, 0, .95), .145, .195, 'Hips'),
    ((0, 0, 1.05), .15, .2, blend('Hips', 'Spine')), ((0, 0, 1.15), .14, .185, 'Spine'),
    ((.01, 0, 1.27), .155, .215, blend('Spine', 'Chest')), ((.02, 0, 1.38), .17, .25, 'Chest'),
    ((.01, 0, 1.47), .165, .27, 'Chest'), ((0, 0, 1.54), .14, .25, 'Chest'),
    ((0, 0, 1.59), .085, .11, blend('Chest', 'Neck')),
], 'Armor', 16, hint=(1, 0, 0), paint=lambda i, k: ('Armor', 'e6e6e6' if i in (2, 3) else 'ffffff'))
# Neck and head (skin), with a face toward +X
body.tube([((0, 0, 1.57), .06, .065, blend('Chest', 'Neck')), ((0, 0, 1.68), .062, .067, 'Neck')],
          'Skin', 10, hint=(1, 0, 0), caps=(False, False))
body.tube([
    ((.025, 0, 1.655), .07, .075, 'Head'), ((.025, 0, 1.69), .115, .105, 'Head'),
    ((.015, 0, 1.75), .135, .125, 'Head'), ((.005, 0, 1.82), .14, .13, 'Head'),
    ((0, 0, 1.88), .132, .122, 'Head'), ((-.005, 0, 1.93), .108, .1, 'Head'),
    ((-.01, 0, 1.965), .065, .06, 'Head'), ((-.01, 0, 1.98), .015, .015, 'Head'),
], 'Skin', 16, hint=(1, 0, 0))
# Face: brows, eyes, nose and mouth sit just proud of the front of the head
for s in (-1, 1):
    body.box((.147, s*.046, 1.797), (.012, .024, .032), 'Eyes', 'Head')
    body.box((.145, s*.05, 1.835), (.014, .05, .011), 'Hair', 'Head', '8c8c8c', rot=Matrix.Rotation(s * .18, 3, 'X'))
    body.box((.075, s*.133, 1.79), (.045, .016, .06), 'Skin', 'Head', 'eadbd2')  # ears
body.slab([(0, -.03), (.035, 0), (0, .03)], (.145, 0, 1.765), (1, 0, 0), (0, 0, 1), .045, 'Skin', 'Head', 'f0e4dc')
body.box((.15, 0, 1.722), (.01, .06, .012), 'Eyes', 'Head')

for side, s in (('R', -1), ('L', 1)):
    ua, fa, hd = f'UpperArm_{side}', f'Forearm_{side}', f'Hand_{side}'
    body.tube([
        ((0, s*.30, 1.53), .085, .085, ua), ((0, s*.33, 1.46), .08, .077, ua),
        ((0, s*.345, 1.33), .07, .066, ua), ((.006, s*.352, 1.23), .062, .059, blend(ua, fa)),
        ((.012, s*.357, 1.12), .06, .057, fa), ((.02, s*.36, 1.01), .055, .052, fa),
        ((.024, s*.361, .965), .05, .047, blend(fa, hd)),
    ], 'Armor', 12, hint=(1, 0, 0),
        paint=lambda i, k: ('ArmorDark', 'ffffff') if i >= 3 else ('Armor', 'ffffff'))
    # Big mitten hands
    body.tube([((.028, s*.362, .955), .055, .046, hd), ((.036, s*.364, .9), .064, .052, hd),
               ((.044, s*.366, .845), .06, .049, hd), ((.048, s*.366, .81), .035, .03, hd)],
              'Skin', 10, hint=(1, 0, 0))
    body.box((.075, s*.33, .91), (.04, .03, .06), 'Skin', hd, 'f2e8e0')  # thumb
    # Pauldron, realm-coloured, capping the shoulder
    body.tube([((0, s*.32, 1.44), .118, .113, ua), ((0, s*.33, 1.51), .125, .118, ua),
               ((0, s*.325, 1.57), .095, .09, ua), ((0, s*.315, 1.605), .035, .033, ua)],
              'Trim', 12, hint=(1, 0, 0), caps=(False, True))
    # Legs: trousers into tall boots, boots into broad feet
    th, sh, ft = f'Thigh_{side}', f'Shin_{side}', f'Foot_{side}'
    body.tube([
        ((0, s*.112, .93), .1, .098, th), ((.002, s*.118, .8), .094, .09, th),
        ((.006, s*.123, .64), .078, .074, th), ((.01, s*.125, .52), .074, .07, blend(th, sh)),
        ((.008, s*.125, .44), .079, .074, sh), ((.004, s*.125, .3), .072, .067, sh),
        ((0, s*.125, .16), .07, .066, blend(sh, ft, .3)), ((0, s*.125, .1), .072, .068, blend(sh, ft, .6)),
    ], 'ArmorDark', 12, hint=(1, 0, 0), caps=(False, False),
        paint=lambda i, k: ('Leather', 'ffffff' if i != 3 else 'd8d8d8') if i >= 3 else ('ArmorDark', 'ffffff'))
    body.tube([((-.075, s*.125, .07), .072, .06, ft), ((0, s*.125, .07), .076, .068, ft),
               ((.1, s*.125, .055), .068, .052, ft), ((.18, s*.125, .04), .055, .036, ft),
               ((.215, s*.125, .032), .025, .018, ft)],
              'Leather', 12, hint=(0, 0, 1))

# Belt with a gold buckle, and the realm tabard front and back
body.tube([((0, 0, .99), .158, .208, blend('Hips', 'Spine', .3)), ((0, 0, 1.07), .158, .208, blend('Hips', 'Spine', .6))],
          'Leather', 16, hint=(1, 0, 0), caps=(False, False))
body.box((.16, 0, 1.03), (.025, .075, .06), 'Gold', blend('Hips', 'Spine', .45), 'ffffff')
for face_x, flip in ((1, 1), (-1, -1)):
    rows = [(1.47, .11, .175, 'Chest'), (1.36, .12, .18, 'Chest'), (1.22, .12, .158, blend('Spine', 'Chest')),
            (1.1, .125, .152, 'Spine'), (.99, .128, .17, 'Hips'), (.86, .13, .17, 'Hips'), (.72, .125, .16, 'Hips'),
            (.69, .1, .16, 'Hips')]
    idx = []
    for z, half, depth, w in rows:
        idx.append((body.add_vert((face_x * (depth + .012), -half, z), w), body.add_vert((face_x * (depth + .012), half, z), w)))
    for (a0, a1), (b0, b1) in zip(idx, idx[1:]):
        quad = [a0, a1, b1, b0] if flip > 0 else [a1, a0, b0, b1]
        body.face(quad, 'Trim', 'ffffff', False)
        body.face(list(reversed(quad)), 'Trim', 'd0d0d0', False)

# --------------------------------------------------------------- the gear
parts = {}


def gear(name):
    parts[name] = (Part(name), None)
    return parts[name][0]


def on_bone(name, bone_name):
    parts[name] = (parts[name][0], bone_name)


# A cloth robe for casters and healers, skinned to the hips and both thighs
robe = gear('Robe')
robe.tube([((.005, 0, 1.08), .158, .208, 'Hips'), ((.005, 0, .96), .175, .225, 'Hips'),
           ((.01, 0, .8), .2, .25, {'Hips': .7, 'Thigh_L': .15, 'Thigh_R': .15}),
           ((.015, 0, .6), .225, .27, {'Hips': .45, 'Thigh_L': .275, 'Thigh_R': .275}),
           ((.02, 0, .42), .25, .29, {'Hips': .35, 'Thigh_L': .325, 'Thigh_R': .325}),
           ((.02, 0, .3), .262, .3, {'Hips': .3, 'Thigh_L': .35, 'Thigh_R': .35})],
          'Armor', 18, hint=(1, 0, 0), caps=(False, False),
          paint=lambda i, k: ('Armor', 'f2f2f2' if k % 3 == 0 else 'ffffff') if i < 4 else ('Trim', 'ffffff'))

hair = gear('Hair')
hair.tube([((-.005, 0, 1.8), .148, .138, 'Head'), ((-.01, 0, 1.87), .145, .135, 'Head'),
           ((-.015, 0, 1.93), .122, .112, 'Head'), ((-.02, 0, 1.975), .08, .072, 'Head'),
           ((-.02, 0, 1.998), .02, .02, 'Head')], 'Hair', 16, hint=(1, 0, 0), caps=(False, True),
          skip=lambda i, k: i == 0 and k in (0, 1, 15) )
hair.tube([((-.06, 0, 1.69), .095, .13, 'Head'), ((-.055, 0, 1.79), .11, .142, 'Head'), ((-.04, 0, 1.86), .1, .14, 'Head')],
          'Hair', 14, hint=(1, 0, 0))
on_bone('Hair', 'Head')

helm = gear('Helm')
helm.tube([((-.005, 0, 1.72), .158, .148, 'Head'), ((-.005, 0, 1.8), .16, .15, 'Head'), ((-.008, 0, 1.88), .155, .145, 'Head'),
           ((-.012, 0, 1.95), .13, .12, 'Head'), ((-.015, 0, 2.0), .085, .078, 'Head'), ((-.015, 0, 2.025), .02, .02, 'Head')],
          'Metal', 16, hint=(1, 0, 0), caps=(False, True),
          skip=lambda i, k: i == 0 and k in (0, 1, 15))
helm.box((.158, 0, 1.79), (.02, .2, .022), 'DarkMetal', 'Head')        # eye slit
helm.box((.162, 0, 1.75), (.018, .03, .09), 'Metal', 'Head')           # nasal
helm.box((-.01, 0, 2.02), (.25, .03, .05), 'Trim', 'Head')              # crest
on_bone('Helm', 'Head')

crown = gear('Crown')
crown.tube([((-.005, 0, 1.92), .145, .135, 'Head'), ((-.005, 0, 1.98), .147, .137, 'Head')], 'Gold', 16,
           hint=(1, 0, 0), caps=(False, False))
for k in range(8):
    a = math.tau * k / 8
    crown.slab([(-.025, 0), (.025, 0), (0, .07)], (-.005 + math.cos(a) * .145, math.sin(a) * .137, 1.975),
               (-math.sin(a), math.cos(a), 0), (0, 0, 1), .01, 'Gold', 'Head')
on_bone('Crown', 'Head')

hood = gear('Hood')
hood.tube([((-.03, 0, 1.6), .2, .27, 'Head'), ((-.02, 0, 1.68), .175, .19, 'Head'),
           ((-.01, 0, 1.78), .168, .16, 'Head'), ((-.01, 0, 1.88), .163, .155, 'Head'),
           ((-.02, 0, 1.96), .14, .13, 'Head'), ((-.04, 0, 2.02), .09, .08, 'Head'), ((-.07, 0, 2.05), .02, .02, 'Head')],
          'Hood', 16, hint=(1, 0, 0), caps=(False, True),
          skip=lambda i, k: i in (1, 2) and k in (0, 1, 2, 14, 15))
on_bone('Hood', 'Head')

hat = gear('Hat')
hat.tube([((0, 0, 1.88), .33, .33, 'Head'), ((0, 0, 1.9), .33, .33, 'Head'), ((-.005, 0, 1.915), .17, .165, 'Head'),
          ((-.02, 0, 2.05), .13, .125, 'Head'), ((-.05, 0, 2.2), .085, .08, 'Head'), ((-.1, 0, 2.32), .045, .042, 'Head'),
          ((-.17, 0, 2.4), .012, .012, 'Head')], 'Hat', 16, hint=(1, 0, 0),
         paint=lambda i, k: ('Trim', 'ffffff') if i == 2 else ('Hat', 'ffffff'))
on_bone('Hat', 'Head')

cape = gear('Cape')
cape.slab([(-.27, 0), (.27, 0), (.31, -.55), (.33, -1.08), (0, -1.12), (-.33, -1.08), (-.31, -.55)],
          (-.2, 0, 1.56), (0, 1, 0), (0, 0, 1), .025, 'Cape', 'Cape')
on_bone('Cape', 'Cape')

# Weapons are built along +X from the grip, then tilted up and placed in the hand.
GRIP_R = Vector((.05, -.366, .88))
GRIP_L = Vector((.05, .366, .88))


def held(part, grip, tilt_deg, roll=0):
    tilt = Matrix.Rotation(math.radians(-tilt_deg), 3, 'Y') @ Matrix.Rotation(math.radians(roll), 3, 'X')
    for i, p in enumerate(part.verts):
        part.verts[i] = tuple(grip + tilt @ Vector(p))


sword = gear('Sword')
sword.tube([((-.12, 0, 0), .022, .022, 'Hand_R'), ((.06, 0, 0), .022, .022, 'Hand_R')], 'Leather', 8, hint=(0, 0, 1))
sword.box((.08, 0, 0), (.035, .22, .05), 'Gold', 'Hand_R')
sword.slab([(.09, -.035), (.86, -.03), (.95, 0), (.86, .03), (.09, .035)], (0, 0, 0), (1, 0, 0), (0, 0, 1), .018, 'Steel', 'Hand_R')
sword.box((-.135, 0, 0), (.04, .045, .045), 'Gold', 'Hand_R')
held(sword, GRIP_R, 20)
on_bone('Sword', 'Hand_R')

dagger = gear('Dagger')
dagger.tube([((-.08, 0, 0), .02, .02, 'Hand_R'), ((.05, 0, 0), .02, .02, 'Hand_R')], 'Leather', 8, hint=(0, 0, 1))
dagger.box((.06, 0, 0), (.025, .12, .035), 'DarkMetal', 'Hand_R')
dagger.slab([(.07, -.025), (.36, -.012), (.42, 0), (.36, .012), (.07, .025)], (0, 0, 0), (1, 0, 0), (0, 0, 1), .014, 'Steel', 'Hand_R')
held(dagger, GRIP_R, 20)
on_bone('Dagger', 'Hand_R')

axe = gear('Axe')
axe.tube([((-.2, 0, 0), .025, .025, 'Hand_R'), ((.72, 0, 0), .025, .025, 'Hand_R')], 'Wood', 8, hint=(0, 0, 1))
axe.slab([(.56, 0), (.6, -.05), (.7, -.2), (.82, -.24), (.82, .02), (.7, .06)], (0, 0, 0), (1, 0, 0), (0, -1, 0), .022, 'Steel', 'Hand_R')
held(axe, GRIP_R, 20, roll=-90)
on_bone('Axe', 'Hand_R')

mace = gear('Mace')
mace.tube([((-.15, 0, 0), .024, .024, 'Hand_R'), ((.62, 0, 0), .028, .028, 'Hand_R')], 'Wood', 8, hint=(0, 0, 1))
mace.tube([((.6, 0, 0), .05, .05, 'Hand_R'), ((.66, 0, 0), .095, .095, 'Hand_R'), ((.74, 0, 0), .095, .095, 'Hand_R'),
           ((.8, 0, 0), .05, .05, 'Hand_R')], 'DarkMetal', 8, hint=(0, 0, 1))
for k in range(6):
    a = math.tau * k / 6
    mace.slab([(-.035, 0), (.035, 0), (0, .06)], (.7, math.cos(a) * .09, math.sin(a) * .09), (1, 0, 0),
              (0, math.cos(a), math.sin(a)), .02, 'Steel', 'Hand_R')
held(mace, GRIP_R, 20)
on_bone('Mace', 'Hand_R')

staff = gear('Staff')
staff.tube([((0, 0, -.75), .03, .03, 'Hand_R'), ((0, 0, .9), .038, .038, 'Hand_R'), ((0, 0, 1.0), .05, .05, 'Hand_R')],
           'Wood', 8, hint=(1, 0, 0))
staff.tube([((0, 0, 1.0), .03, .03, 'Hand_R'), ((0, 0, 1.08), .085, .085, 'Hand_R'), ((0, 0, 1.18), .06, .06, 'Hand_R'),
            ((0, 0, 1.24), .01, .01, 'Hand_R')], 'Gem', 8, hint=(1, 0, 0))
for i, p in enumerate(staff.verts):
    staff.verts[i] = tuple(GRIP_R + Vector(p))
on_bone('Staff', 'Hand_R')

bow = gear('Bow')
arc = [(math.cos(t) * .1 - .1, 0, math.sin(t) * .62) for t in [math.pi * (-.45 + .9 * j / 10) for j in range(11)]]
bow.tube([((x, y, z), .022 if abs(z) > .1 else .03, .018 if abs(z) > .1 else .026, 'Hand_L') for x, y, z in arc],
         'Wood', 6, hint=(0, 1, 0))
bow.tube([((arc[0][0], 0, arc[0][2]), .004, .004, 'Hand_L'), ((arc[-1][0], 0, arc[-1][2]), .004, .004, 'Hand_L')],
         'String', 4, hint=(1, 0, 0))
for i, p in enumerate(bow.verts):
    bow.verts[i] = tuple(GRIP_L + Vector(p))
on_bone('Bow', 'Hand_L')

shield = gear('Shield')
outline = [(-.24, .2), (.24, .2), (.25, -.05), (.17, -.25), (0, -.36), (-.17, -.25), (-.25, -.05)]
shield.slab(outline, (.04, .47, 1.12), (1, 0, 0), (0, 0, 1), .04, 'Trim', 'Forearm_L', back='Wood')
shield.slab([(x * 1.06, y * 1.06) for x, y in outline], (.04, .45, 1.12), (1, 0, 0), (0, 0, 1), .018, 'Steel', 'Forearm_L')
shield.tube([((.04, .49, 1.12), .07, .07, 'Forearm_L'), ((.04, .52, 1.12), .05, .05, 'Forearm_L'),
             ((.04, .535, 1.12), .01, .01, 'Forearm_L')], 'Gold', 10, hint=(1, 0, 0))
on_bone('Shield', 'Forearm_L')

# ------------------------------------------------------------- armature
arm = bpy.data.armatures.new('Hero')
rig = bpy.data.objects.new('Hero', arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, (head, tail, parent) in bones.items():
    b = arm.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent:
        b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

# Materials. The game dyes the first group per hero; the rest keep these colours.
DYED = ['Armor', 'ArmorDark', 'Trim', 'Skin', 'Hair', 'Hood', 'Hat', 'Cape', 'Gem']
# The game has no reflections to show, so metals stay mostly diffuse to keep their colour.
FIXED = {'Leather': ('4a3424', .85, 0), 'Gold': ('d4af37', .4, .3), 'Metal': ('a8adb5', .45, .3),
         'DarkMetal': ('4a4d55', .5, .25), 'Steel': ('d7dce2', .35, .3), 'Wood': ('5a3d22', .8, 0),
         'Eyes': ('1c1612', .5, 0), 'String': ('e8dcc0', .9, 0)}
materials = {}
for name in DYED + list(FIXED):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    hexc, rough, metal = FIXED.get(name, ('ffffff', .8, 0))
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if name in DYED:
        # The paint shades the dye: white takes the hero's colour as is.
        colour = m.node_tree.nodes.new('ShaderNodeVertexColor')
        colour.layer_name = 'Paint'
        m.node_tree.links.new(colour.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = (*[(int(hexc[i:i+2], 16) / 255) ** 2.2 for i in (0, 2, 4)], 1)
    materials[name] = m


def build(part, bone_name=None):
    mesh = bpy.data.meshes.new(part.name)
    mesh.from_pydata(part.verts, [], [f[0] for f in part.faces])
    mesh.update()
    obj = bpy.data.objects.new(part.name, mesh)
    scene.collection.objects.link(obj)
    order = []
    for _, mname, _, _ in part.faces:
        if mname not in order:
            order.append(mname)
    for mname in order:
        mesh.materials.append(materials[mname])
    paint = mesh.color_attributes.new(name='Paint', type='BYTE_COLOR', domain='CORNER')
    for poly, (_, mname, colour, smooth) in zip(mesh.polygons, part.faces):
        poly.material_index = order.index(mname)
        poly.use_smooth = smooth
        rgb = [int(colour[i:i+2], 16) / 255 for i in (0, 2, 4)]
        for li in poly.loop_indices:
            paint.data[li].color_srgb = (*rgb, 1)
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

# ------------------------------------------------------------ animation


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


def arms_down(f, sway=0):
    for side, s in (('R', -1), ('L', 1)):
        key(f'UpperArm_{side}', f, pitch=sway * -s, roll=s * 4)
        key(f'Forearm_{side}', f, pitch=-12)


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
        key(f'UpperArm_{side}', f, pitch=2 * b, roll=s * (5 + 2 * b))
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
        key(f'UpperArm_{side}', f, pitch=34 * leg, roll=s * 7)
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
                          export_vertex_color='MATERIAL', export_skins=True, export_yup=True,
                          export_optimize_animation_keep_anim_armature=False,
                          export_cameras=False, export_lights=False, export_frame_range=False)
