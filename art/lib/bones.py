"""An armed skeleton for the creature scripts: skeletons and barrow wights (Blender 4.3.2).

Built on art/lib/beast.py with the creature clips. Bone takes the monster's
colour and rags or armour its second colour; the eyes glow in the bone colour.
`armoured` adds a helm, a breastplate and a tattered cloak.
"""
import math

from lib.beast import Beast


def skeleton(file, name, armoured=False, seed=1):
    b = Beast()
    hip_z, chest_z, neck_z = .98, 1.38, 1.62
    b.bone('Body', (0, 0, hip_z), (0, 0, chest_z))
    b.bone('Chest', (0, 0, chest_z), (.02, 0, neck_z), 'Body')
    b.bone('Head', (.02, 0, neck_z), (.04, 0, 1.92), 'Chest')
    b.bone('Jaw', (.05, 0, 1.70), (.15, 0, 1.66), 'Head')

    BONE, RAG, EYE, METAL = (0, 'e8e0d0'), (1, 'd0c8c0'), (2, 'ffffff'), (3, 'a8acb0')
    DARK = (3, '141210')

    # Spine and pelvis.
    b.limb([(0, 0, hip_z - .05), (-.03, 0, chest_z), (.0, 0, neck_z + .02)], [.035, .03, .025], ['Body', {'Body': .5, 'Chest': .5}, 'Chest'], BONE)
    b.column([(0, 0, hip_z - .10, .06, .10, 'Body'), (0, 0, hip_z - .02, .10, .17, 'Body'), (0, 0, hip_z + .06, .07, .15, 'Body'),
              (0, 0, hip_z + .09, .03, .04, 'Body')], BONE, sides=10)
    # Ribs: pairs curving round from the spine to the breastbone.
    for k in range(5):
        z = neck_z - .08 - k * .055
        r = .15 - .012 * k
        for side in (-1, 1):
            pts = [(-.05, side * .02, z), (-.04, side * r * .9, z - .01), (.04, side * r, z - .03), (.10, side * r * .5, z - .05), (.11, side * .02, z - .06)]
            b.limb(pts, [.012] * 5, ['Chest'] * 5, BONE, sides=5)
    b.limb([(.11, 0, neck_z - .06), (.11, 0, neck_z - .32)], [.018, .015], ['Chest', 'Chest'], BONE, sides=5)
    # Collarbones and the skull with its sockets and jaw.
    for side in (-1, 1):
        b.limb([(.02, side * .03, neck_z - .02), (0, side * .20, neck_z - .04)], [.016, .014], ['Chest', 'Chest'], BONE, sides=5)
    b.column([(.03, 0, 1.68, .05, .05, 'Head'), (.03, 0, 1.73, .10, .085, 'Head'), (.02, 0, 1.81, .115, .095, 'Head'),
              (0, 0, 1.89, .10, .085, 'Head'), (-.01, 0, 1.94, .04, .04, 'Head')], BONE, sides=12)
    b.mirrored([(.115, .02, 1.79), (.11, .065, 1.80), (.105, .06, 1.76), (.115, .025, 1.765)], [(0, 1, 2), (0, 2, 3)], [EYE, EYE], 'Head')
    b.patch([(.13, -.012, 1.745), (.13, .012, 1.745), (.135, 0, 1.725)], [(0, 2, 1)], [DARK], 'Head')
    b.profile([(.02, 1.68, .06, .03, 'Jaw'), (.08, 1.675, .07, .03, 'Jaw'), (.13, 1.68, .045, .025, 'Jaw')], BONE, sides=8)
    # Arms and legs: thin bones with knobbed joints.
    arms, legs = [], []
    for side in (-1, 1):
        tag = 'Near' if side < 0 else 'Far'
        shoulder, elbow, hand = (0, side * .20, neck_z - .05), (.02, side * .23, 1.30), (.08, side * .22, 1.02)
        upper = b.bone('Arm' + tag + '0', shoulder, elbow, 'Chest')
        lower = b.bone('Arm' + tag + '1', elbow, hand, upper)
        arms.append((side, upper, lower))
        b.limb([shoulder, elbow], [.026, .022], [upper, {upper: .5, lower: .5}], BONE, sides=6)
        b.limb([elbow, hand], [.022, .018], [{upper: .5, lower: .5}, lower], BONE, sides=6)
        for f in range(4):
            b.spike((hand[0], hand[1], hand[2]), (hand[0] + .05, hand[1] + side * (f - 1.5) * .012, hand[2] - .10), .008, BONE, lower, sides=3)
        hip, knee, ankle = (0, side * .10, hip_z - .04), (.03, side * .11, .52), (0, side * .11, .08)
        thigh = b.bone('Leg' + tag + '0', hip, knee, 'Body')
        shin = b.bone('Leg' + tag + '1', knee, ankle, thigh)
        legs.append((side, thigh, shin))
        b.limb([hip, knee], [.03, .026], [thigh, {thigh: .5, shin: .5}], BONE, sides=6)
        b.limb([knee, ankle], [.026, .02], [{thigh: .5, shin: .5}, shin], BONE, sides=6)
        b.profile([(-.04, .04, .03, .025, shin), (.04, .035, .035, .02, shin), (.12, .02, .03, .012, shin)], BONE, y=side * .11, sides=6)
        if side > 0:
            # A notched sword, point down in the right hand.
            b.limb([(hand[0] + .01, hand[1], hand[2] + .07), (hand[0] + .02, hand[1], hand[2] - .05)], [.015, .015], [lower, lower], DARK, sides=6)
            b.limb([(hand[0] + .02, hand[1] - .07, hand[2] - .05), (hand[0] + .02, hand[1] + .07, hand[2] - .05)], [.012, .012], [lower, lower], METAL, sides=5)
            b.profile([(hand[0] + .00, hand[2] - .06, .02, .006, lower), (hand[0] + .02, hand[2] - .06, .025, .007, lower)], METAL, y=hand[1], sides=4)
            b.limb([(hand[0] + .02, hand[1], hand[2] - .06), (hand[0] + .10, hand[1], hand[2] - .55), (hand[0] + .13, hand[1], hand[2] - .80)],
                   [.022, .018, .002], [lower] * 3, METAL, sides=4)
    # Rags round the hips, or a wight's armour, helm and cloak.
    b.column([(0, 0, hip_z - .30, .13, .18, 'Body'), (0, 0, hip_z - .12, .11, .17, 'Body'), (0, 0, hip_z + .02, .10, .16, 'Body')],
             RAG, sides=9)
    if armoured:
        b.column([(0, 0, chest_z - .08, .13, .17, 'Chest'), (.01, 0, chest_z + .10, .15, .20, 'Chest'), (.02, 0, neck_z - .04, .13, .22, 'Chest'),
                  (.02, 0, neck_z + .01, .07, .10, 'Chest')], RAG, sides=12)
        b.column([(.02, 0, 1.70, .12, .11, 'Head'), (.02, 0, 1.80, .13, .115, 'Head'), (0, 0, 1.90, .12, .105, 'Head'),
                  (-.01, 0, 1.97, .07, .06, 'Head'), (-.02, 0, 2.02, .01, .01, 'Head')], RAG, sides=12)
        b.patch([(.135, -.11, 1.73), (.135, .11, 1.73), (.13, .1, 1.78), (.13, -.1, 1.78)], [(0, 1, 2), (0, 2, 3)], [RAG, RAG], 'Head')
        for side in (-1, 1):
            b.column([(0, side * .20, neck_z - .12, .07, .07, 'Chest'), (0, side * .21, neck_z - .04, .09, .08, 'Chest'),
                      (0, side * .21, neck_z + .02, .05, .05, 'Chest')], RAG, sides=8)
        # A tattered cloak down the back.
        for k in range(7):
            y = (k - 3) * .055
            b.patch([(-.10, y - .03, neck_z), (-.10, y + .03, neck_z), (-.20, y + .035, .45 + .08 * (k % 3)), (-.19, y - .03, .40 + .06 * (k % 2))],
                    [(0, 2, 1), (0, 3, 2), (0, 1, 2), (0, 2, 3)], [RAG] * 4, 'Chest')

    b.build(name, ['Bone', 'Rag', 'Eyes', 'Markings'], textured={'Rag'}, seed=seed, tile='Rot', roughness=.8)

    b.clip('Idle')
    for f, wave in [(1, 0), (17, 1), (33, 0), (49, -1), (65, 0)]:
        b.key('Chest', f, 2 * abs(wave), roll=2 * wave)
        b.key('Head', f, 3 * wave, yaw=10 * wave, roll=4 * wave)
        b.key('Jaw', f, 6 * max(0, wave))
        for side, upper, lower in arms:
            b.key(upper, f, roll=side * 3 * wave)
    b.stash()

    b.clip('Stride')
    # A jerky, shambling march.
    for n in range(13):
        phase = math.tau * n / 12
        f = n + 1
        b.key('Body', f, 4, roll=5 * math.sin(phase), lift=-.02 * abs(math.cos(phase)))
        b.key('Head', f, roll=6 * math.sin(phase + .8), yaw=5 * math.sin(phase))
        for side, thigh, shin in legs:
            t = phase + (0 if side < 0 else math.pi)
            b.key(thigh, f, pitch=-28 * math.sin(t))
            b.key(shin, f, pitch=32 * max(0, math.sin(t + 1.3)))
        for side, upper, lower in arms:
            t = phase + (math.pi if side < 0 else 0)
            b.key(upper, f, pitch=-22 * math.sin(t))
            b.key(lower, f, pitch=-12)
    b.stash()

    b.clip('Bite')
    # An overhead sword cut.
    for f, raise_, lean, jaw in [(1, 0, 0, 0), (5, -150, -6, 20), (9, 20, 14, 30), (12, 10, 8, 10), (16, 0, 0, 0)]:
        b.key('Chest', f, lean)
        b.key('Jaw', f, jaw)
        b.key('ArmFar0', f, pitch=raise_)
        b.key('ArmFar1', f, pitch=raise_ * .25)
    b.stash()

    b.clip('Fall')
    # Collapsing in a heap.
    for f, down, tilt in [(1, 0, 0), (5, -.15, 10), (10, -.55, 40), (16, -.85, 80)]:
        b.key('Body', f, -tilt * .3, roll=tilt, lift=down)
        b.key('Head', f, tilt * .4)
        for side, thigh, shin in legs:
            b.key(thigh, f, pitch=-tilt * .9)
            b.key(shin, f, pitch=tilt * 1.2)
    b.stash()

    b.export(file)
