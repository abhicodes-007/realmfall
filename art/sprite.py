"""Original Realmfall bog sprite. Build with Blender 4.3.2 (see the README).

Built with art/lib/beast.py. A small fae of the bogs: a slender glowing body,
big dark eyes, pointed ears, a leafy crest and four dragonfly wings. Its legs
trail away into nothing, and it hangs above the ground. The game makes the
body glow in the monster's colour and the wings see-through in its second.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.beast import Beast

b = Beast()
b.bone('Body', (0, 0, .84), (0, 0, 1.18))
b.bone('Head', (0, 0, 1.18), (0, 0, 1.44), 'Body')
# The casting arm is the Jaw bone, which the creatures spec expects every model to have.
for side, name in [(-1, 'ArmNear'), (1, 'Jaw')]:
    b.bone(name, (0, side * .08, 1.14), (.12, side * .17, .92), 'Body')
for side, name in [(-1, 'LegNear'), (1, 'LegFar')]:
    b.bone(name, (0, side * .04, .86), (-.08, side * .05, .50), 'Body')

SKIN, WING, DARK = (0, 'f0fff8'), (1, 'ffffff'), (2, '101418')

b.column([(.80, .02, .02, 'Body'), (.86, .055, .05, 'Body'), (.95, .06, .055, 'Body'), (1.04, .055, .05, 'Body'),
          (1.12, .075, .06, 'Body'), (1.17, .06, .05, {'Body': .5, 'Head': .5}), (1.20, .03, .03, 'Head')], SKIN, sides=10)
# A large head with a pointed chin.
b.column([(.012, 0, 1.19, .02, .02, 'Head'), (.02, 0, 1.24, .06, .07, 'Head'), (.01, 0, 1.30, .085, .09, 'Head'),
          (0, 0, 1.36, .09, .092, 'Head'), (-.01, 0, 1.41, .075, .08, 'Head'), (-.015, 0, 1.45, .03, .035, 'Head')], SKIN, sides=12)
# Big almond eyes.
b.mirrored([(.075, .028, 1.33), (.084, .06, 1.35), (.075, .075, 1.315), (.068, .045, 1.30)],
           [(0, 1, 2), (0, 2, 3)], [DARK, DARK], 'Head')
# Long pointed ears and a leafy crest.
for side in (-1, 1):
    b.spike((-.01, side * .08, 1.35), (-.08, side * .20, 1.44), .025, SKIN, 'Head')
for k, (x, z) in enumerate([(-.02, 1.45), (-.06, 1.43), (-.09, 1.39), (-.10, 1.33)]):
    b.spike((x, 0, z - .02), (x - .10, 0, z + .07 - .02 * k), .03, WING, 'Head')
# Thin arms and trailing legs.
for side, name in [(-1, 'ArmNear'), (1, 'Jaw')]:
    b.limb([(0, side * .08, 1.14), (.06, side * .15, 1.02), (.12, side * .17, .92)], [.022, .018, .014], [name] * 3, SKIN, sides=6)
for side, name in [(-1, 'LegNear'), (1, 'LegFar')]:
    b.limb([(0, side * .04, .86), (-.03, side * .06, .70), (-.08, side * .05, .52)], [.028, .02, .004], [name] * 3, SKIN, sides=6)

# Four dragonfly wings, each a thin double-sided blade on its own bone.
wings = []
for upper in (True, False):
    for side in (-1, 1):
        name = ('Wing' + ('Near' if side < 0 else 'Far') + ('0' if upper else '1'))
        root = (-.05, side * .04, 1.12 if upper else 1.06)
        tip = (-.14, side * (.44 if upper else .36), 1.34 if upper else .96)
        b.bone(name, root, tip, 'Body')
        wings.append((side, upper, name))
        ax = [tip[i] - root[i] for i in range(3)]
        length = math.dist(root, tip)
        n = 12
        pts = []
        for k in range(n):
            a = math.tau * k / n
            u = .5 + .5 * math.cos(a)
            w = math.sin(a) * (.07 if upper else .06) * (1 - .3 * u)
            pts.append((root[0] + ax[0] * u - .01, root[1] + ax[1] * u, root[2] + ax[2] * u + w))
        centre = len(pts)
        pts.append(tuple(root[i] + ax[i] * .5 for i in range(3)))
        tris = [(k, (k + 1) % n, centre) for k in range(n)]
        b.patch(pts, tris + [tuple(reversed(t)) for t in tris], [WING] * (2 * n), name)

b.build('BogSprite', ['Skin', 'Wing', 'Markings'], roughness=.5, scale=1.2)


def flap(f, beat, sweep=0):
    for side, upper, name in wings:
        b.key(name, f, roll=side * (beat * (1 if upper else .8)), yaw=side * sweep)


b.clip('Idle')
for n in range(25):
    f = n + 1
    beat = 35 * math.sin(math.tau * n / 6)
    flap(f, beat)
    if n % 6 == 0:
        wave = math.sin(math.tau * n / 24)
        b.key('Body', f, lift=.04 * wave, roll=3 * wave)
        b.key('Head', f, roll=-5 * wave, yaw=8 * wave)
        b.key('LegNear', f, pitch=10 * wave)
        b.key('LegFar', f, pitch=-10 * wave)
        b.key('ArmNear', f, roll=-10 * wave)
        b.key('Jaw', f, roll=10 * wave)
b.stash()

b.clip('Stride')
for n in range(13):
    f = n + 1
    flap(f, 40 * math.sin(math.tau * n / 4), sweep=-10)
    if n % 4 == 0:
        b.key('Body', f, 20, lift=.03 * math.sin(math.tau * n / 12))
        b.key('Head', f, -14)
        b.key('LegNear', f, pitch=-30)
        b.key('LegFar', f, pitch=-36)
b.stash()

b.clip('Bite')
# A cast thrown from the outstretched hand.
for f, reach, lean in [(1, 0, 0), (4, 40, -10), (7, -95, 14), (10, -70, 8), (14, 0, 0)]:
    b.key('Jaw', f, pitch=reach)
    b.key('Body', f, lean, forward=lean * .004)
    flap(f, 30 * math.sin(f * 1.7))
b.stash()

b.clip('Fall')
for f, down, tilt, droop in [(1, 0, 0, 0), (6, -.25, 25, 30), (12, -.62, 70, 60), (18, -.72, 85, 70)]:
    b.key('Body', f, roll=tilt, lift=down)
    flap(f, -droop)
b.stash()

b.export('src/assets/bog-sprite.glb')
