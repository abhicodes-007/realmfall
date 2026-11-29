"""Original Realmfall ice wraith. Build with Blender 4.3.2 (see the README).

Built with art/lib/beast.py. A hooded spectre: a robe that flares to a ragged
hem and trails into mist, wide sleeves with clawed hands, and two cold eyes in
the dark of the hood. It hangs a little above the ground. The game makes the
robe pale and half see-through, the rags and lining its second colour, and the
eyes glow.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.beast import Beast

b = Beast()
b.bone('Body', (0, 0, .95), (0, 0, 1.38))
b.bone('Head', (0, 0, 1.38), (.04, 0, 1.78), 'Body')
b.bone('Brush', (0, 0, .95), (-.06, 0, .22), 'Body')
b.bone('TailTip', (-.06, 0, .22), (-.14, 0, .02), 'Brush')
for side, name in [(-1, 'ArmNear'), (1, 'Jaw')]:
    b.bone(name, (0, side * .22, 1.32), (.16, side * .34, .92), 'Body')

ROBE, RAG, EYE, DARK = (0, 'ffffff'), (1, 'ffffff'), (2, 'ffffff'), (3, '06080c')

# The robe, flaring from narrow shoulders to a wide hem.
b.column([(-.02, 0, .22, .34, .32, {'Brush': .3, 'TailTip': .7}), (-.02, 0, .40, .30, .29, 'Brush'),
          (-.01, 0, .62, .25, .24, 'Brush'), (0, 0, .85, .20, .20, {'Brush': .5, 'Body': .5}),
          (0, 0, 1.05, .19, .21, 'Body'), (0, 0, 1.25, .17, .23, 'Body'), (0, 0, 1.37, .12, .16, 'Body'),
          (.01, 0, 1.42, .07, .08, {'Body': .5, 'Head': .5})], ROBE, sides=14)
# Rags hang from the hem.
for k in range(11):
    a = math.tau * k / 11
    x, y = math.cos(a) * .30, math.sin(a) * .28
    b.spike((x, y, .26), (x * 1.1 - .04, y * 1.1, .0 + .04 * (k % 3)), .07, RAG, 'TailTip', sides=4)
# The hood: deep, peaked, open at the front, with a dark face and two eyes.
b.column([(.02, 0, 1.40, .13, .14, 'Head'), (.02, 0, 1.50, .15, .155, 'Head'), (.01, 0, 1.62, .145, .15, 'Head'),
          (-.01, 0, 1.72, .11, .11, 'Head'), (-.04, 0, 1.80, .05, .05, 'Head'), (-.07, 0, 1.86, .006, .006, 'Head')],
         lambda i, h: RAG if i == 0 else ROBE, sides=12)
b.patch([(.13, -.09, 1.46), (.13, .09, 1.46), (.155, .08, 1.64), (.155, -.08, 1.64), (.17, 0, 1.70)],
        [(0, 1, 2), (0, 2, 3), (3, 2, 4)], [DARK] * 3, 'Head')
for side in (-1, 1):
    b.patch([(.16, side * .025, 1.555), (.16, side * .065, 1.565), (.16, side * .055, 1.535)], [(0, 1, 2) if side > 0 else (0, 2, 1)], [EYE], 'Head')
# Wide sleeves with long clawed hands.
for side, name in [(-1, 'ArmNear'), (1, 'Jaw')]:
    b.limb([(0, side * .20, 1.32), (.07, side * .29, 1.12), (.15, side * .33, .94)], [.07, .09, .11], [name] * 3,
           lambda i, h: RAG if i == 1 else ROBE, sides=10)
    for f in (-1, 0, 1):
        b.spike((.15, side * (.33 + .03 * f), .94), (.22 + .02 * (f == 0), side * (.34 + .05 * f), .80), .012, EYE, name, sides=4)

b.build('IceWraith', ['Robe', 'Rag', 'Eyes', 'Markings'], roughness=.5)


b.clip('Idle')
for f, wave in [(1, 0), (13, 1), (25, 0), (37, -1), (49, 0)]:
    b.key('Body', f, 2 * wave, lift=.05 * wave, roll=2 * wave)
    b.key('Head', f, -3 * wave, yaw=6 * wave)
    b.key('Brush', f, roll=4 * wave, yaw=5 * wave)
    b.key('TailTip', f, roll=-6 * wave, yaw=-8 * wave)
    b.key('ArmNear', f, roll=-6 * wave)
    b.key('Jaw', f, roll=6 * wave)
b.stash()

b.clip('Stride')
for n in range(13):
    phase = math.tau * n / 12
    f = n + 1
    b.key('Body', f, 12, lift=.03 * math.sin(phase))
    b.key('Brush', f, -14, roll=4 * math.sin(phase))
    b.key('TailTip', f, -18, yaw=8 * math.sin(phase))
    b.key('ArmNear', f, pitch=10, roll=-8)
    b.key('Jaw', f, pitch=10, roll=8)
b.stash()

b.clip('Bite')
# Both claws rake forward as it lunges.
for f, reach, lean in [(1, 0, 0), (4, 35, -8), (8, -80, 16), (11, -60, 10), (15, 0, 0)]:
    b.key('Body', f, lean, forward=lean * .005)
    b.key('Jaw', f, pitch=reach)
    b.key('ArmNear', f, pitch=reach * .7)
    b.key('Head', f, lean * .5)
b.stash()

b.clip('Fall')
# The robe empties and folds to the ground.
for f, down, tilt in [(1, 0, 0), (6, -.25, 10), (12, -.62, 40), (18, -.80, 75)]:
    b.key('Body', f, roll=tilt, lift=down)
    b.key('Head', f, 25 * tilt / 75)
    b.key('ArmNear', f, roll=-30 * tilt / 75)
    b.key('Jaw', f, roll=30 * tilt / 75)
b.stash()

b.export('src/assets/ice-wraith.glb')
