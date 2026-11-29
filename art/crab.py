"""Original Realmfall shore crab. Build with Blender 4.3.2 (see the README).

Built with art/lib/beast.py. A wide, flat carapace, eyes on stalks, eight
walking legs and two heavy pincers. The shell takes the monster's colour, the
underside and claw tips its second colour.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.beast import Beast

b = Beast()
b.bone('Body', (-.22, 0, .30), (.22, 0, .30))
b.bone('Head', (.22, 0, .30), (.34, 0, .32), 'Body')


def shell(i, height):
    if height < -.3:
        return (1, 'd8c8b8')
    return (0, 'b0a090' if height > .6 else 'a09080')


# The carapace: wide in Y, flat in Z, with a ridged front edge.
b.profile([(-.32, .30, .05, .03, 'Body'), (-.28, .31, .24, .09, 'Body'), (-.18, .32, .38, .13, 'Body'),
           (-.04, .33, .44, .14, 'Body'), (.10, .33, .43, .135, 'Body'), (.22, .32, .36, .11, {'Body': .5, 'Head': .5}),
           (.30, .31, .22, .08, 'Head'), (.34, .30, .08, .04, 'Head')], shell, sides=14)
# Bumps along the shell's back.
for x, y in [(-.12, 0), (.02, .14), (.02, -.14), (.12, 0)]:
    b.profile([(x - .05, .45, .02, .02, 'Body'), (x, .465, .05, .03, 'Body'), (x + .05, .45, .02, .02, 'Body')], (0, 'a89888'), y=y, sides=8)

# Eyes on stalks.
for side in (-1, 1):
    b.column([(.30, side * .08, .36, .018, .018, 'Head'), (.30, side * .08, .44, .015, .015, 'Head'),
              (.30, side * .08, .47, .028, .028, 'Head'), (.30, side * .08, .50, .01, .01, 'Head')],
             lambda i, h: (2, '121012') if i >= 2 else (0, 'a09080'), sides=8)

legs = []
for k, x in enumerate([.14, .03, -.08, -.19]):
    for side in (-1, 1):
        label = f'Leg{k}' + ('Near' if side < 0 else 'Far')
        hip = (x, side * .36, .28)
        knee = (x - .04 * k + .04, side * .62, .40)
        foot = (x - .08 * k + .06, side * .84, .0)
        a = b.bone(label + '0', hip, knee, 'Body')
        c = b.bone(label + '1', knee, foot, a)
        legs.append((k, side, a, c))
        pts = [hip, tuple((hip[i] + knee[i]) / 2 for i in range(3)), knee,
               tuple(knee[i] + (foot[i] - knee[i]) * .5 for i in range(3)), foot]
        b.limb(pts, [.035, .033, .03, .022, .008], [a, a, {a: .5, c: .5}, c, c],
               lambda i, h: (1, 'd8c8b8') if h < -.4 else (0, 'a89888'), sides=7)

# Two heavy claws: shoulder, forearm and a big pincer with a hinged finger.
claws = []
for side in (-1, 1):
    tag = 'Near' if side < 0 else 'Far'
    shoulder = (.26, side * .26, .30)
    elbow = (.42, side * .44, .34)
    wrist = (.56, side * .36, .32)
    arm = b.bone('Arm' + tag, shoulder, elbow, 'Body')
    fore = b.bone('Fore' + tag, elbow, wrist, arm)
    claw = b.bone('Claw' + tag, wrist, (.82, side * .34, .32), fore)
    finger = b.bone('Jaw' if side < 0 else 'Finger', (.66, side * .34, .36), (.86, side * .34, .38), claw)
    claws.append((side, arm, fore, claw, finger))
    b.limb([shoulder, elbow], [.045, .05], [arm, {arm: .5, fore: .5}], (0, 'a89888'))
    b.limb([elbow, wrist], [.05, .06], [{arm: .5, fore: .5}, fore], (0, 'a89888'))
    # The palm and fixed finger, then the moving finger above it.
    b.profile([(.54, .32, .06, .05, fore), (.60, .32, .085, .075, claw), (.68, .32, .085, .07, claw),
               (.76, .30, .05, .035, claw), (.84, .295, .02, .015, claw), (.86, .295, .004, .004, claw)],
              lambda i, h: (2, '2a2220') if i >= 4 else (1, 'd8c8b8') if h < -.3 else (0, 'b0a090'), y=side * .34, sides=10)
    b.profile([(.66, .37, .035, .025, finger), (.74, .375, .035, .022, finger), (.82, .37, .02, .015, finger),
               (.865, .36, .004, .004, finger)],
              lambda i, h: (2, '2a2220') if i >= 2 else (0, 'b0a090'), y=side * .34, sides=8)

b.build('ShoreCrab', ['Coat', 'Pattern', 'Markings'], textured={'Coat', 'Pattern'}, seed=67, tile='Shell', roughness=.6)


def leg(f, k, side, swing=0, lift=0, bend=0):
    a, c = next((a, c) for kk, s, a, c in legs if kk == k and s == side)
    b.key(a, f, roll=side * lift, yaw=-side * swing)
    b.key(c, f, roll=side * bend)


b.clip('Idle')
for f, wave in [(1, 0), (13, 1), (25, 0), (37, -1), (49, 0)]:
    b.key('Body', f, lift=.008 * wave)
    for side, arm, fore, claw, finger in claws:
        b.key(arm, f, yaw=side * 4 * wave)
        b.key(finger, f, pitch=-10 * max(0, wave))
b.stash()

b.clip('Stride')
# A fast scuttle: alternate legs on each side.
for n in range(11):
    phase = math.tau * n / 10
    f = n + 1
    b.key('Body', f, lift=.012 * math.cos(phase * 2), roll=3 * math.sin(phase))
    for k in range(4):
        for side in (-1, 1):
            t = phase + (0 if (k % 2 == 0) == (side < 0) else math.pi)
            leg(f, k, side, swing=12 * math.sin(t), lift=16 * max(0, math.cos(t)))
    for side, arm, fore, claw, finger in claws:
        b.key(arm, f, roll=side * 4 * math.sin(phase))
b.stash()

b.clip('Bite')
# Both claws rise, lunge and snap shut.
for f, raise_, reach, snap in [(1, 0, 0, 0), (4, 25, -10, -35), (7, 10, 25, 5), (10, 5, 10, 0), (14, 0, 0, 0)]:
    b.key('Body', f, -raise_ * .2, forward=reach * .003)
    for side, arm, fore, claw, finger in claws:
        b.key(arm, f, pitch=-raise_, yaw=-side * reach * .6)
        b.key(fore, f, yaw=side * reach * .4)
        b.key(finger, f, pitch=snap)
b.stash()

b.clip('Fall')
# Flipped onto its back, legs curling.
for f, roll, up, curl in [(1, 0, 0, 0), (5, 60, .12, 20), (10, 160, .30, 50), (16, 178, .26, 70)]:
    b.key('Body', f, roll=roll, lift=up)
    for k in range(4):
        for side in (-1, 1):
            leg(f, k, side, lift=curl * .5, bend=-curl)
b.stash()

b.export('src/assets/shore-crab.glb')
