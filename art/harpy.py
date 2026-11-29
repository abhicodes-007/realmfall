"""Original Realmfall storm harpy. Build with Blender 4.3.2 (see the README).

Built with art/lib/beast.py. A bird-woman: a pale face with a hooked beak and a
crest, a feathered body, broad wings in place of arms, a fanned tail and bird
legs with talons. It hovers above the ground. Feathers take the monster's
colour; the face, chest and wing bars its second colour.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.beast import Beast

b = Beast()
b.bone('Body', (0, 0, .96), (0, 0, 1.38))
b.bone('Head', (0, 0, 1.38), (.03, 0, 1.70), 'Body')
b.bone('Jaw', (.10, 0, 1.52), (.20, 0, 1.47), 'Head')
b.bone('Brush', (-.10, 0, 1.00), (-.42, 0, .82), 'Body')

FEATHER, PALE, LEG, DARK = (0, 'c8b8a4'), (1, 'f4ece0'), (2, 'b8a070'), (2, '1e1a16')


def blade(root, tip, width, colour, bone, lift=(0, 0, 1)):
    """A double-sided feather: a thin diamond from root to tip, widened along `lift`."""
    mid = [root[i] + (tip[i] - root[i]) * .45 for i in range(3)]
    a = tuple(mid[i] + lift[i] * width for i in range(3))
    c = tuple(mid[i] - lift[i] * width * .4 for i in range(3))
    pts = [tuple(root), a, tuple(tip), c]
    tris = [(0, 1, 2), (0, 2, 3)]
    b.patch(pts, tris + [tuple(reversed(t)) for t in tris], [colour] * 4, bone)


# Body: a feathered torso, pale at the chest.
b.column([(-.04, 0, .92, .05, .05, 'Body'), (-.03, 0, 1.00, .12, .13, 'Body'), (0, 0, 1.12, .15, .16, 'Body'),
          (.02, 0, 1.24, .15, .17, 'Body'), (.01, 0, 1.34, .11, .13, 'Body'), (.01, 0, 1.40, .06, .06, {'Body': .5, 'Head': .5})],
         FEATHER, sides=12)
b.profile([(.08, 1.10, .02, .02, 'Body'), (.12, 1.20, .07, .10, 'Body'), (.13, 1.28, .06, .07, 'Body'), (.10, 1.33, .02, .02, 'Body')],
          PALE, sides=8)
# Head: a pale face, dark eyes, a hooked beak and a swept crest.
b.column([(.02, 0, 1.40, .04, .04, 'Head'), (.03, 0, 1.46, .085, .08, 'Head'), (.03, 0, 1.54, .10, .09, 'Head'),
          (.02, 0, 1.62, .09, .085, 'Head'), (0, 0, 1.68, .05, .05, 'Head')], PALE, sides=12)
b.mirrored([(.10, .025, 1.565), (.105, .055, 1.575), (.10, .05, 1.55)], [(0, 1, 2)], [DARK], 'Head')
b.spike((.11, 0, 1.54), (.20, 0, 1.49), .025, LEG, 'Head')
b.spike((.10, 0, 1.50), (.18, 0, 1.47), .016, LEG, 'Jaw')
for k in range(5):
    blade((-.02, 0, 1.62 - .03 * k), (-.24 - .03 * k, 0, 1.74 - .06 * k), .03, FEATHER, 'Head', lift=(0, 1, 0))

# Wings: an arm bone to the wrist, a hand bone to the tip, and a fan of feathers on each.
wings = []
for side in (-1, 1):
    tag = 'Near' if side < 0 else 'Far'
    shoulder, wrist, tip = (0, side * .14, 1.34), (-.04, side * .52, 1.46), (-.10, side * .98, 1.50)
    inner = b.bone('Wing' + tag + '0', shoulder, wrist, 'Body')
    outer = b.bone('Wing' + tag + '1', wrist, tip, inner)
    wings.append((side, inner, outer))
    b.limb([shoulder, wrist], [.05, .035], [inner, {inner: .5, outer: .5}], FEATHER)
    b.limb([wrist, tip], [.035, .01], [{inner: .5, outer: .5}, outer], FEATHER)
    for k in range(17):
        t = k / 16
        bone = inner if t < .45 else outer
        on = [shoulder[i] + (wrist[i] - shoulder[i]) * (t / .45) for i in range(3)] if t < .45 else \
             [wrist[i] + (tip[i] - wrist[i]) * ((t - .45) / .55) for i in range(3)]
        length = .42 - .18 * abs(t - .6)
        end = (on[0] - length * .9, on[1] + side * .06 * t, on[2] - length * .35)
        blade(on, end, .09, PALE if k in (5, 10) else FEATHER, bone, lift=(0, side, 0))
# A fanned tail.
for k in range(7):
    a = (k - 3) / 3
    blade((-.10, a * .03, 1.0), (-.52, a * .20, .78), .045, PALE if k % 3 == 0 else FEATHER, 'Brush', lift=(0, 1, 0))
# Bird legs with talons.
for side in (-1, 1):
    tag = 'Near' if side < 0 else 'Far'
    hip, knee, ankle = (0, side * .07, .96), (.06, side * .09, .74), (-.02, side * .08, .52)
    thigh = b.bone('Leg' + tag + '0', hip, knee, 'Body')
    shin = b.bone('Leg' + tag + '1', knee, ankle, thigh)
    b.limb([hip, knee], [.06, .04], [thigh, {thigh: .5, shin: .5}], FEATHER)
    b.limb([knee, ankle], [.03, .022], [{thigh: .5, shin: .5}, shin], LEG)
    for dy, dx in [(-.03, .08), (0, .10), (.03, .08), (0, -.06)]:
        b.spike(ankle, (ankle[0] + dx, ankle[1] + side * dy, ankle[2] - .07), .012, DARK, shin, sides=4)

b.build('StormHarpy', ['Feather', 'Pale', 'Markings'], textured={'Feather'}, seed=71, tile='Feathers', roughness=.85)


def flap(f, beat, fold=0):
    for side, inner, outer in wings:
        b.key(inner, f, roll=side * beat, yaw=side * fold)
        b.key(outer, f, roll=side * beat * .6, yaw=side * fold * .5)


b.clip('Idle')
for n in range(13):
    f = n + 1
    w = math.sin(math.tau * n / 12)
    flap(f, 38 * w)
    b.key('Body', f, 4 * w, lift=-.05 * w)
    b.key('Head', f, -4 * w)
    b.key('Brush', f, 8 * w)
b.stash()

b.clip('Stride')
for n in range(9):
    f = n + 1
    w = math.sin(math.tau * n / 8)
    flap(f, 44 * w, fold=-8)
    b.key('Body', f, 22, lift=-.04 * w)
    b.key('Head', f, -16)
    b.key('Brush', f, -10 + 6 * w)
    for side in (-1, 1):
        b.key('Leg' + ('Near' if side < 0 else 'Far') + '0', f, pitch=40)
b.stash()

b.clip('Bite')
# Wings flung wide, a shriek, talons raking forward.
for f, spread, shriek, rake in [(1, 0, 0, 0), (4, -40, 25, 20), (8, 30, 40, -70), (11, 10, 15, -40), (15, 0, 0, 0)]:
    flap(f, spread)
    b.key('Jaw', f, pitch=shriek)
    b.key('Head', f, -shriek * .3)
    b.key('Body', f, -rake * .15, forward=-rake * .002)
    for side in (-1, 1):
        b.key('Leg' + ('Near' if side < 0 else 'Far') + '0', f, pitch=rake)
b.stash()

b.clip('Fall')
for f, down, tilt, droop in [(1, 0, 0, 0), (6, -.25, 20, -30), (12, -.62, 65, -55), (18, -.78, 85, -60)]:
    b.key('Body', f, roll=tilt, lift=down)
    flap(f, droop)
b.stash()

b.export('src/assets/storm-harpy.glb')
