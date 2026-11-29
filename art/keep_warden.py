"""Valmora's Keep Warden. Coordinates are metres: +X forward and +Z up.

The bind pose, padded body, fitted armour, and rigid equipment are authored
separately. Another body can keep the same joint names with its own bind pose
and gear fit. Blender 4.3.2 exports the game asset directly from this source.
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.humanoid import Part, animate, blend, build_mesh, export, make_rig

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.fps = 24

# The shorter head and narrower shoulders are built into the bind pose.
# Meshes and attachments below stay in the same coordinate space.
bones = {
    'Hips': ((0, 0, .94), (0, 0, 1.06), None),
    'Spine': ((0, 0, 1.06), (0, 0, 1.25), 'Hips'),
    'Chest': ((0, 0, 1.25), (0, 0, 1.51), 'Spine'),
    'Neck': ((0, 0, 1.51), (0, 0, 1.59), 'Chest'),
    'Head': ((0, 0, 1.59), (0, 0, 1.82), 'Neck'),
    'Cape': ((-.12, 0, 1.47), (-.15, 0, .95), 'Chest'),
}
for side, sign in (('R', -1), ('L', 1)):
    bones.update({
        f'UpperArm_{side}': ((0, sign*.214, 1.48), (.003, sign*.249, 1.205), 'Chest'),
        f'Forearm_{side}': ((.003, sign*.249, 1.205), (.028, sign*.271, .956), f'UpperArm_{side}'),
        f'Hand_{side}': ((.028, sign*.271, .956), (.039, sign*.277, .84), f'Forearm_{side}'),
        f'Thigh_{side}': ((0, sign*.094, .94), (.025, sign*.106, .513), 'Hips'),
        f'Shin_{side}': ((.025, sign*.106, .513), (0, sign*.106, .094), f'Thigh_{side}'),
        f'Foot_{side}': ((0, sign*.106, .094), (.149, sign*.106, .031), f'Shin_{side}'),
    })


def solid(colour):
    return lambda _row, _col: colour


def vertical_profile(part, rings, material, sides=16, caps=(False, False), **kwargs):
    """Vertical ring stack with explicit profile and weight per row."""
    part.tube([((x, 0, z), depth, width, w) for z, x, depth, width, w in rings],
              material, sides, caps=caps, **kwargs)


def texture(name, size, sample):
    image = bpy.data.images.new(name, size, size, alpha=False)
    rng = random.Random(192)
    pixels = []
    for y in range(size):
        for x in range(size):
            rgb = sample(x / size, y / size, rng.random())
            pixels.extend((*[max(0, min(1, c)) for c in rgb], 1))
    image.pixels.foreach_set(pixels)
    image.pack()
    return image


def tile_noise(u, v):
    return (math.sin(math.tau * (3 * u + 2 * v)) +
            math.sin(math.tau * (7 * v - 4 * u)) +
            math.sin(math.tau * (11 * u + 7 * v))) / 3


def fabric(u, v, noise):
    weave = .018 * math.cos(math.tau * 32 * u) * math.cos(math.tau * 32 * v)
    val = .86 + .08 * tile_noise(u, v) + .12 * noise + weave
    return (val, val, val)


def steel_grain(u, v, noise):
    streak = .012 * math.sin(math.tau * (34 * u + 2 * math.sin(math.tau * v)))
    val = .92 + streak + .024 * tile_noise(u, v) + .038 * noise
    return (val, val, val)


def mail_links(u, v, noise):
    row = int(v * 28)
    dx = (u * 19 + .5 * (row % 2)) % 1 - .5
    dy = v * 28 % 1 - .5
    radius = math.hypot(dx, dy * 1.15)
    link = math.exp(-((radius - .38) / .088) ** 2)
    glint = .32 + .32 * max(0, min(1, .52 - dy * .75 - dx * .4))
    val = .23 + link * glint + .09 * noise
    return (val, val * .98, val * .94)


def painted_shield(u, v, noise):
    # The Valmoran gate is a lintel and two posts. The scuffed wood grain runs
    # through both pigments, with shallow seams between the vertical planks.
    lintel = .28 < u < .72 and .66 < v < .735
    posts = (.327 < u < .404 or .596 < u < .673) and .37 < v < .644
    grain = .06 * tile_noise(u, v) + .08 * noise
    seam = .11 if min(abs(u - pl) for pl in (.22, .40, .61, .81)) < .004 else 0
    worn = .13 if noise > .993 else 0
    rgb = (.86, .77, .58) if lintel or posts else (.57, .195, .145)
    return tuple(c * (.87 + grain - seam - worn) for c in rgb)


cloth_tile = texture('Wool and hide', 128, fabric)
steel_tile = texture('Hammered steel', 128, steel_grain)
mail_tile = texture('Mail links', 192, mail_links)
shield_tile = texture('Painted gate shield', 192, painted_shield)


def material(name, rgb, roughness, metal=0, image=None, paint=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Roughness'].default_value = roughness
    bsdf.inputs['Metallic'].default_value = metal
    if image:
        tex = nodes.new('ShaderNodeTexImage')
        tex.image = image
        links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if paint:
        colour = nodes.new('ShaderNodeVertexColor')
        colour.layer_name = 'Paint'
        if image:
            mix = nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1
            links.new(colour.outputs['Color'], mix.inputs[6])
            links.new(tex.outputs['Color'], mix.inputs[7])
            links.new(mix.outputs[2], bsdf.inputs['Base Color'])
        else:
            links.new(colour.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


materials = {m.name: m for m in [
    material('Skin', (1, 1, 1), .78, paint=True),
    material('Hair', (1, 1, 1), .91, paint=True),
    material('Eyes', (.022, .017, .012), .52),
    material('Sclera', (.43, .37, .31), .70),
    material('Wool', (1, 1, 1), .95, image=cloth_tile, paint=True),
    material('Leather', (1, 1, 1), .84, image=cloth_tile, paint=True),
    material('Mail', (1, 1, 1), .87, image=mail_tile),
    material('Plate', (1, 1, 1), .56, .32, image=steel_tile, paint=True),
    material('Blade', (1, 1, 1), .46, .23, paint=True),
    material('ShieldPaint', (1, 1, 1), .88, image=shield_tile),
]}

hip_spine = blend('Hips', 'Spine', .45)
spine_chest = blend('Spine', 'Chest', .55)
chest_neck = blend('Chest', 'Neck', .45)

# An arming doublet, trousers and gloved hands under the harness.
body = Part('Body', subdivision=0)
head = Part('Face', ao=True)
vertical_profile(body, [
    (.84, -.008, .099, .130, 'Hips'), (.91, -.011, .111, .153, 'Hips'),
    (.98, 0, .122, .145, 'Hips'), (1.07, 0, .115, .132, hip_spine),
    (1.16, 0, .117, .14, 'Spine'), (1.27, .003, .128, .164, spine_chest),
    (1.38, .003, .13, .194, 'Chest'), (1.46, -.003, .116, .204, 'Chest'),
    (1.52, -.005, .085, .157, 'Chest'), (1.55, 0, .059, .065, chest_neck),
], 'Wool', caps=(True, True), paint=solid(('Wool', '403c35')))
vertical_profile(body, [
    (1.52, .012, .050, .052, chest_neck), (1.56, .016, .050, .050, 'Neck'),
    (1.61, .02, .053, .053, blend('Neck', 'Head', .65)),
], 'Skin')

# Skull profile, a firm chin and brow, with the nose and cheekbones built into the rings.
face = [
    (1.589, .036, .038, .037), (1.607, .035, .059, .054), (1.625, .026, .073, .069),
    (1.646, .021, .080, .077), (1.666, .019, .087, .083), (1.688, .014, .084, .084),
    (1.707, .013, .087, .086), (1.727, .009, .091, .086), (1.754, .003, .095, .087),
    (1.780, -.002, .086, .078), (1.802, -.007, .069, .064), (1.818, -.012, .040, .036),
]


def bell(d, width):
    return math.exp(-(d / width) ** 2)


def face_shape(row, theta):
    z = face[row][0]
    a = min(theta, math.tau - theta)
    return (
        .035 * bell(z - 1.687, .024) * bell(a, .22)
        + .011 * bell(z - 1.612, .023) * bell(a, .46)
        + .009 * bell(z - 1.685, .023) * bell(a - .83, .24)
        - .010 * bell(z - 1.709, .014) * bell(a - .44, .21)
        + .007 * bell(z - 1.729, .014) * bell(a - .35, .33)
        + .006 * bell(z - 1.648, .010) * bell(a, .35)
    )


def complexion(row, column):
    # Blend the jaw stubble, cheeks and brow across the vertices of each ring.
    colors = []
    for r, c in ((row, column), (row, column + 1), (row + 1, column + 1), (row + 1, column)):
        z = face[r][0]
        theta = math.tau * (c % 32) / 32
        a = min(theta, math.tau - theta)
        stubble = bell(z - 1.620, .027) * bell(a, 1.50)
        socket = bell(z - 1.709, .016) * bell(a - .47, .30)
        cheek = bell(z - 1.679, .020) * bell(a - .82, .32)
        rgb = (247 - 26 * stubble - 23 * socket,
               230 - 26 * stubble - 23 * socket - 11 * cheek,
               216 - 16 * stubble - 18 * socket - 7 * cheek)
        colors.append(''.join(f'{round(channel):02x}' for channel in rgb))
    return ('Skin', colors)


vertical_profile(head, [(z, x, a, b, 'Head') for z, x, a, b in face], 'Skin', 32,
                 caps=(True, True), radial=face_shape, paint=complexion)
for s in (-1, 1):
    head.tube([
        ((-.007, s*.074, 1.704), .021, .015, 'Head'),
        ((-.013, s*.091, 1.701), .027, .018, 'Head'),
        ((-.016, s*.099, 1.700), .017, .011, 'Head'),
    ], 'Skin', 9, hint=(0, 0, 1), paint=solid(('Skin', 'e9cbb8')))
    # Narrow eyes recessed beneath the brows, with a warm lip line.
    head.ball((.085, s*.038, 1.711), .014, 'Sclera', 'Head', squash=(.72, 1.45, .47))
    head.ball((.095, s*.037, 1.711), .007, 'Eyes', 'Head', squash=(.45, .9, .80))
    head.tube([
        ((.095, s*.016, 1.724), .003, .004, 'Head'),
        ((.093, s*.040, 1.729), .0035, .004, 'Head'),
        ((.080, s*.063, 1.724), .002, .003, 'Head'),
    ], 'Hair', 6, hint=(0, 0, 1), paint=solid(('Hair', 'c4b8ab')))
    head.tube([
        ((.100, 0, 1.645), .0028, .003, 'Head'),
        ((.097, s*.019, 1.645), .0028, .0028, 'Head'),
        ((.091, s*.029, 1.646), .0015, .002, 'Head'),
    ], 'Skin', 6, hint=(0, 0, 1), paint=solid(('Skin', 'a68172')))

armour = Part('Harness', subdivision=0)
cloth = Part('Tabard', subdivision=0)
helmet = Part('Sallet')
sword = Part('Sword', smooth=False)
shield = Part('Shield', smooth=False)

# Steel front and back over the doublet. The upper edge tapers into the neck;
# each overlapping fauld opens farther over the hips.
vertical_profile(armour, [
    (1.080, 0, .126, .150, hip_spine), (1.096, 0, .133, .155, 'Spine'),
    (1.153, 0, .141, .151, 'Spine'), (1.239, .005, .145, .161, spine_chest),
    (1.343, .010, .155, .207, 'Chest'), (1.419, .006, .147, .220, 'Chest'),
    (1.466, -.003, .135, .212, 'Chest'), (1.514, -.003, .108, .172, 'Chest'),
    (1.544, .003, .077, .101, chest_neck), (1.549, .006, .067, .071, chest_neck),
], 'Plate', 20, paint=lambda i, k: ('Plate', '9ca5a6' if i in (0, 8) else '909797'),
          radial=lambda i, t: .014 * max(0, math.cos(t)) ** 8 * bell(i - 4, 3))
vertical_profile(armour, [
    (1.502, 0, .078, .086, 'Chest'), (1.527, .008, .070, .081, chest_neck),
    (1.556, .014, .057, .059, 'Neck'), (1.573, .015, .055, .056, 'Neck'),
], 'Mail', 14, tile=.23)
for z, depth, width in [(1.055, .143, .159), (1.008, .154, .173), (.963, .167, .185)]:
    w = blend('Hips', 'Spine', .25 if z < 1 else .55)
    vertical_profile(armour, [
        (z - .012, 0, depth - .004, width - .003, w), (z, 0, depth, width, w),
        (z + .042, 0, depth - .012, width - .011, w), (z + .060, 0, depth - .018, width - .019, w),
    ], 'Plate', 16, paint=lambda i, k: ('Plate', ('7d8383', '9a9f9d', '858a8b')[i]))

for side, s in (('R', -1), ('L', 1)):
    upper, elbow, wrist = f'UpperArm_{side}', f'Forearm_{side}', f'Hand_{side}'
    thigh, shin, foot = f'Thigh_{side}', f'Shin_{side}', f'Foot_{side}'
    arm = [
        ((0, s*.207, 1.493), .068, .057, upper), ((0, s*.224, 1.43), .064, .056, upper),
        ((0, s*.236, 1.37), .058, .051, upper), ((.001, s*.244, 1.30), .053, .049, upper),
        ((.003, s*.248, 1.228), .045, .044, blend(upper, elbow, .30)),
        ((.009, s*.253, 1.176), .045, .043, blend(upper, elbow, .85)),
        ((.020, s*.266, 1.066), .036, .034, elbow), ((.028, s*.271, .956), .027, .026, elbow),
    ]
    body.tube(arm, 'Mail', 10, tile=.235,
              paint=lambda r, c: ('Wool', '8a3831') if r < 3 else ('Mail', 'ffffff'))
    body.tube([
        ((.028, s*.271, .961), .027, .026, blend(elbow, wrist, .65)),
        ((.033, s*.275, .922), .035, .037, wrist),
        ((.043, s*.277, .889), .034, .043, wrist),
        ((.050, s*.277, .863), .026, .037, wrist),
        ((.041, s*.277, .849), .014, .023, wrist),
    ], 'Leather', 12, paint=lambda r, c: ('Leather', '695041' if r == 1 else '514036'))
    body.tube([
        ((.037, s*.251, .932), .012, .012, wrist), ((.060, s*.25, .909), .013, .012, wrist),
        ((.073, s*.260, .884), .011, .010, wrist),
    ], 'Leather', 6, paint=solid(('Leather', '675142')))

    for z, y, depth, width in [(1.441, .231, .083, .066), (1.387, .241, .073, .057)]:
        armour.tube([
            ((0, s*(y + .009), z - .022), depth * .91, width * .96, upper),
            ((0, s*(y + .008), z), depth, width, upper),
            ((-.002, s*y, z + .039), depth, width, upper),
            ((-.012, s*(y - .010), z + .066), depth * .65, width * .75, upper),
        ], 'Plate', 12, caps=(False, True), paint=lambda r, c: ('Plate', 'b5b9b6' if r == 0 else 'a0a6a4'))
        for x in (-.040, .045):
            armour.ball((x, s*(y + width*.83), z + .012), .008, 'Plate', upper, 'd2cbb3')
    armour.tube([
        ((.015, s*.257, 1.156), .046, .046, elbow), ((.016, s*.259, 1.140), .050, .048, elbow),
        ((.025, s*.269, 1.023), .037, .038, elbow), ((.026, s*.270, 1.004), .032, .033, elbow),
    ], 'Plate', 12, caps=(False, False), paint=lambda r, c: ('Plate', 'b4b7b1' if r == 0 else '989d9c'))

    body.tube([
        ((0, s*.089, .968), .085, .078, blend('Hips', thigh, .65)),
        ((0, s*.097, .888), .085, .082, thigh), ((.011, s*.103, .783), .073, .072, thigh),
        ((.020, s*.105, .658), .065, .063, thigh),
        ((.026, s*.106, .540), .049, .053, blend(thigh, shin, .25)),
        ((.020, s*.106, .481), .047, .049, blend(thigh, shin, .85)),
        ((.010, s*.106, .405), .043, .046, shin),
    ], 'Wool', 12, paint=lambda r, c: ('Wool', '474036' if r in (1, 4) else '52493e'))
    # The knee cop spares the back of the knee, where the leg has to bend.
    for rows in (
        [(.478, .072, .025), (.493, .098, .044), (.520, .118, .052), (.551, .099, .043), (.569, .075, .026)],
        [(.230, .037, .020), (.260, .057, .030), (.361, .070, .043), (.413, .075, .047), (.432, .054, .033)],
    ):
        knee = rows[0][0] > .45
        grid = [[(x - abs(f) ** 1.6 * .032, s*.106 + f*w, z)
                 for f in (-1, -.72, -.36, 0, .36, .72, 1)] for z, x, w in rows]
        def leg_plate_weights(r, c):
            return blend(thigh, shin, (.85, .70, .55, .32, .19)[r]) if knee else shin
        armour.sheet(grid, 'Plate', leg_plate_weights, .009,
                     paint=lambda r, c: ('Plate', '7d8384' if r == 0 or c in (0, 5) else '969b99'))
    body.tube([
        ((.014, s*.106, .445), .053, .055, shin), ((.014, s*.106, .418), .054, .055, shin),
        ((0, s*.106, .305), .048, .049, shin), ((-.006, s*.106, .205), .039, .041, shin),
        ((-.005, s*.106, .119), .038, .041, blend(shin, foot, .4)),
        ((.004, s*.106, .070), .039, .044, foot),
    ], 'Leather', 12, caps=(False, False),
              paint=lambda r, c: ('Leather', '624a39' if r in (0, 3) else '524035'))
    body.tube([
        ((-.058, s*.106, .050), .035, .043, foot), ((-.019, s*.106, .063), .051, .051, foot),
        ((.035, s*.106, .059), .045, .054, foot), ((.111, s*.106, .048), .031, .055, foot),
        ((.168, s*.106, .040), .023, .043, foot), ((.181, s*.106, .039), .020, .030, foot),
    ], 'Leather', 12, hint=(0, 0, 1),
              paint=lambda r, c: ('Leather', '342a24' if 4 <= c <= 7 else '5b4739'))

# Separate four-panel wool skirt. Each side follows its own thigh, leaving a
# centre vent front and rear. The thin wool tape is painted along the hem.
for front in (-1, 1):
    for side, s in (('R', -1), ('L', 1)):
        rows = [(1.028, .017, .134, .143), (.955, .020, .154, .176), (.880, .023, .161, .169),
                (.782, .029, .172, .168), (.688, .039, .174, .166), (.672, .041, .174, .165)]
        grid = [[(front * (x - .030 * f ** 2 + .012 * math.sin(f * math.tau)), s * (inside + (edge - inside) * f), z)
                 for f in (0, .11, .28, .61, .88, 1)] for z, inside, edge, x in rows]

        def skirt_weights(r, c):
            return blend('Hips', f'Thigh_{side}', (0, .2, .63, .91, .96, 1)[r])

        def skirt_colour(r, c):
            if r == len(rows) - 2 or c in (0, 4):
                return ('Wool', 'c5aa81')
            return ('Wool', ('914135', 'a34d40', 'a65446', '92463a', '913e32')[r])

        cloth.sheet(grid, 'Wool', skirt_weights, .009, paint=skirt_colour)

# Leather sword belt with a plain iron buckle.
vertical_profile(armour, [
    (1.042, 0, .153, .173, hip_spine), (1.048, 0, .157, .179, hip_spine),
    (1.090, 0, .151, .171, hip_spine), (1.098, 0, .145, .170, hip_spine),
], 'Leather', 16, paint=solid(('Leather', '514035')))
for y in (-.030, .030):
    armour.box((.159, y, 1.071), (.018, .010, .042), 'Plate', hip_spine, 'bfc1ab')
for z in (1.052, 1.090):
    armour.box((.160, 0, z), (.018, .064, .010), 'Plate', hip_spine, 'bfc1ab')
armour.box((.167, 0, 1.071), (.011, .055, .006), 'Plate', hip_spine, 'acaf9f')

# Open-faced sallet: long at the back to cover the nape, and open over the brow.
def helmet_edge(row, theta):
    return .006 * math.cos(theta * 2) if row < 3 else 0


helmet.tube([
    ((-.022, 0, 1.654), .076, .087, 'Head'), ((-.021, 0, 1.675), .098, .095, 'Head'),
    ((-.012, 0, 1.718), .106, .099, 'Head'), ((-.007, 0, 1.742), .113, .103, 'Head'),
    ((-.011, 0, 1.770), .109, .099, 'Head'), ((-.015, 0, 1.799), .092, .086, 'Head'),
    ((-.022, 0, 1.828), .067, .063, 'Head'), ((-.027, 0, 1.846), .032, .032, 'Head'),
    ((-.028, 0, 1.853), .012, .014, 'Head'),
], 'Plate', 24, caps=(False, True), radial=helmet_edge,
    skip=lambda r, c: (r < 3 and (c < 5 - (r == 0) or c >= 19 + (r == 0))),
    paint=lambda r, c: ('Plate', 'b1b7b7' if r == 3 else '909797'))
for s in (-1, 1):
    helmet.ball((.010, s*.101, 1.741), .008, 'Plate', 'Head', 'c8c4ae')

# One-handed sword with a distinct bevel, dark grip and a short iron guard.
sword.tube([
    ((-.115, 0, 0), .017, .017, 'Hand_R'), ((.040, 0, 0), .017, .017, 'Hand_R'),
], 'Leather', 8, hint=(0, 0, 1), paint=solid(('Leather', '44372e')))
sword.tube([
    ((.043, 0, -.082), .010, .013, 'Hand_R'), ((.054, 0, -.056), .014, .013, 'Hand_R'),
    ((.058, 0, 0), .015, .015, 'Hand_R'), ((.054, 0, .056), .014, .013, 'Hand_R'),
    ((.043, 0, .082), .010, .013, 'Hand_R'),
], 'Plate', 8, hint=(1, 0, 0), paint=solid(('Plate', '999888')))
sword.tube([
    ((.065, 0, 0), .027, .007, 'Hand_R'), ((.68, 0, 0), .022, .006, 'Hand_R'),
    ((.815, 0, 0), .014, .004, 'Hand_R'), ((.872, 0, 0), .001, .001, 'Hand_R'),
], 'Blade', 6, hint=(0, 0, 1), paint=lambda r, c: ('Blade', 'd4d6d0' if c in (0, 2, 3, 5) else '919a9c'))
sword.tube([
    ((-.137, 0, 0), .016, .015, 'Hand_R'), ((-.124, 0, 0), .024, .021, 'Hand_R'),
    ((-.103, 0, 0), .018, .017, 'Hand_R'),
], 'Plate', 8, hint=(0, 0, 1), paint=solid(('Plate', 'a5a69a')))
grip = Vector((.052, -.277, .891))
tilt = Matrix.Rotation(math.radians(34), 3, 'Y')
sword.verts = [tuple(grip + tilt @ Vector(p)) for p in sword.verts]

# A cambered heater shield, lightly bowed to sit out from the left arm.
outline = [(-.22, .29), (.22, .29), (.237, .257), (.221, .045),
           (.151, -.161), (.069, -.269), (0, -.340), (-.069, -.269),
           (-.151, -.161), (-.221, .045), (-.237, .257)]
shield_bone = 'Forearm_L'


def shield_point(x, z, depth):
    return (.020 + x + .21 * z, depth - .038 * (x / .237) ** 2, 1.101 + z)


def shield_uv(x, z):
    return (.5 + x / .50, (z + .350) / .65)


border = [shield.add_vert(shield_point(x, z, .366), shield_bone) for x, z in outline]
inner = [shield.add_vert(shield_point(x*.934, z*.956, .372), shield_bone) for x, z in outline]
back = [shield.add_vert(shield_point(x, z, .341), shield_bone) for x, z in outline]
centre = shield.add_vert(shield_point(0, 0, .372), shield_bone)
for i, (x, z) in enumerate(outline):
    j = (i + 1) % len(outline)
    xx, zz = outline[j]
    shield.face([inner[i], inner[j], centre], 'ShieldPaint', uv=[
        shield_uv(x*.934, z*.956), shield_uv(xx*.934, zz*.956), shield_uv(0, 0)])
    shield.face([inner[j], inner[i], border[i], border[j]], 'Plate', '92948b')
    shield.face([border[j], border[i], back[i], back[j]], 'Plate', '666b67')
shield.face(back, 'Leather', '504035')
for x in (-.107, .091):
    shield.box(shield_point(x, .005, .329), (.044, .022, .165), 'Leather', shield_bone, '735847')

rig = make_rig(scene, bones)
for part, joint in ((body, None), (head, None), (armour, None), (cloth, None), (helmet, 'Head'),
                    (sword, 'Hand_R'), (shield, shield_bone)):
    build_mesh(scene, rig, materials, part, joint)
animate(scene, rig)
destination = Path(__file__).resolve().parents[1] / 'src/assets/keep-warden.glb'
export(destination)
