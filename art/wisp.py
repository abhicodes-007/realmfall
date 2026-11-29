"""Original Realmfall will-o'-wisp. Build with Blender 4.3.2 (see the README).

Built with art/lib/beast.py. A teardrop of cold flame around a bright core,
three streaming tails and three motes that circle it. It floats: the model
already hangs above the ground. The game makes the flame glow in the monster's
colour and see-through, and the core glow in its second colour.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.beast import Beast

b = Beast()
b.bone('Body', (0, 0, .70), (0, 0, 1.00))
b.bone('Head', (0, 0, 1.00), (0, 0, 1.40), 'Body')
# The flame's front lobe flares when it strikes; the creatures spec expects a Jaw.
b.bone('Jaw', (.05, 0, .95), (.26, 0, .95), 'Body')
b.bone('Orbit', (0, 0, .90), (0, 0, 1.05), 'Body')
b.bone('Brush', (-.04, 0, .72), (-.30, 0, .52), 'Body')
b.bone('TailTip', (-.30, 0, .52), (-.62, 0, .40), 'Brush')

FLAME, CORE = (0, 'f4f8ff'), (1, 'ffffff')

# The flame: a teardrop pointing up, its top on the Head bone so it flickers.
b.column([(.56, .02, .02, 'Body'), (.64, .10, .10, 'Body'), (.74, .17, .16, 'Body'), (.86, .21, .20, 'Body'),
          (.98, .20, .19, {'Body': .6, 'Head': .4}), (1.10, .16, .15, 'Head'), (1.21, .10, .10, 'Head'),
          (1.31, .05, .05, 'Head'), (1.42, .006, .006, 'Head')], FLAME, sides=14)
# A front lobe that flares out to strike.
b.profile([(.02, .95, .09, .08, 'Jaw'), (.14, .95, .10, .09, 'Jaw'), (.24, .955, .06, .055, 'Jaw'), (.30, .96, .01, .01, 'Jaw')],
          FLAME, sides=10)
# The bright core inside.
b.column([(.70, .02, .02, 'Body'), (.75, .10, .10, 'Body'), (.85, .145, .145, 'Body'), (.96, .13, .13, 'Body'),
          (1.04, .08, .08, 'Body'), (1.09, .01, .01, 'Body')], CORE, sides=10)
# Three tails streaming back and down.
for k, (dy, dz) in enumerate([(0, 0), (.09, .05), (-.09, .05)]):
    pts = [(-.02, dy * .3, .70 + dz * .3), (-.18, dy * .7, .62 + dz * .6), (-.34, dy, .52 + dz), (-.50, dy * 1.1, .45 + dz), (-.64, dy * 1.2, .41 + dz)]
    b.limb(pts, [.07, .055, .04, .022, .004], ['Body', 'Brush', {'Brush': .5, 'TailTip': .5}, 'TailTip', 'TailTip'], FLAME, sides=8)
# Motes on the orbit bone.
for k in range(3):
    a = math.tau * k / 3
    x, y, z = math.cos(a) * .36, math.sin(a) * .36, .90 + .08 * math.sin(2 * a)
    b.column([(x, y, z - .04, .005, .005, 'Orbit'), (x, y, z - .02, .03, .03, 'Orbit'), (x, y, z + .02, .03, .03, 'Orbit'),
              (x, y, z + .04, .005, .005, 'Orbit')], CORE, sides=8)

b.build('Wisp', ['Flame', 'Core'], roughness=.4, scale=1.5)


def spin(f0, frames, turns=1):
    """Keys the orbit through `turns` full turns over `frames`, a quarter turn at a time."""
    for q in range(4 * turns + 1):
        b.key('Orbit', f0 + round(frames * q / (4 * turns)), yaw=90 * q)


b.clip('Idle')
for f, wave in [(1, 0), (13, 1), (25, 0), (37, -1), (49, 0)]:
    b.key('Body', f, lift=.05 * wave, roll=2 * wave)
    b.key('Head', f, roll=6 * wave, pitch=4 * math.sin(f))
    b.key('Brush', f, yaw=8 * wave)
    b.key('TailTip', f, yaw=-12 * wave, pitch=6 * wave)
spin(1, 48)
b.stash()

b.clip('Stride')
# Leaning into the drift, tails streaming.
for n in range(13):
    phase = math.tau * n / 12
    f = n + 1
    b.key('Body', f, 14, lift=.03 * math.sin(phase))
    b.key('Head', f, -8 + 5 * math.sin(phase * 2), roll=4 * math.cos(phase))
    b.key('Brush', f, -10, yaw=10 * math.sin(phase))
    b.key('TailTip', f, -8, yaw=-14 * math.sin(phase))
spin(1, 12)
b.stash()

b.clip('Bite')
# The front lobe flares and the whole flame lunges.
for f, lunge, flare in [(1, 0, 0), (4, -.05, -20), (7, .14, 35), (10, .08, 15), (14, 0, 0)]:
    b.key('Body', f, lunge * 80, forward=lunge)
    b.key('Jaw', f, flare, roll=flare * .4)
    b.key('Head', f, -lunge * 60)
spin(1, 13)
b.stash()

b.clip('Fall')
# Guttering out: it sinks and tips over.
for f, down, tilt in [(1, 0, 0), (6, -.20, 15), (12, -.45, 55), (18, -.55, 80)]:
    b.key('Body', f, roll=tilt, lift=down)
    b.key('Head', f, roll=tilt * .5)
b.stash()

b.export('src/assets/will-o-wisp.glb')
