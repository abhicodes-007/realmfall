"""Original Realmfall wild boar. Build with Blender 4.3.2 (see the README).

Coordinates are metres, snout toward +X and Z up. Like the wolf, the hide is a
chain of rings that share vertices across joints, so the spine, neck and legs
bend as one surface. A wild boar is deep and narrow: high wedge shoulders, a
light rump, a long sloping head and short legs on cloven hooves.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.fps = 24
verts, faces, paint, weights, uvs = [], [], [], [], []
bones = {}

# Materials: 0 is the coat (tinted with the creature's colour), 1 the bristles,
# mane and legs (tinted with its second colour), 2 keeps its own colours.
COAT, BRISTLE, MARK = 0, 1, 2


def bone(name, head, tail, parent=None):
    bones[name] = (head, tail, parent)
    return name


bone('Body', (-.50, 0, .62), (.02, 0, .70))
bone('Chest', (.02, 0, .70), (.40, 0, .74), 'Body')
bone('Neck', (.40, 0, .74), (.60, 0, .66), 'Chest')
bone('Head', (.60, 0, .66), (1.10, 0, .45), 'Neck')
bone('Tail', (-.62, 0, .74), (-.69, 0, .58), 'Body')
bone('TailTip', (-.69, 0, .58), (-.72, 0, .42), 'Tail')


def ring_surface(sections, axis, pigment, sides=12):
    """Each section gives centre, two radii and bone weights; pigment paints each face."""
    first = len(verts)
    for x, y, z, a, b, influence in sections:
        for k in range(sides):
            theta = math.tau * k / sides
            u, v = a * math.cos(theta), b * math.sin(theta)
            verts.append((x, y + u, z + v) if axis == 'x' else (x + u, y + v, z))
            weights.append({influence: 1} if isinstance(influence, str) else influence)
    length = [0.0]
    for a, b in zip(sections, sections[1:]):
        length.append(length[-1] + math.dist(a[:3], b[:3]))
    mean_radius = sum(a+b for _,_,_,a,b,_ in sections) / (2*len(sections))
    wraps = max(1, round(math.tau * mean_radius / .3))

    def face(indices, i, k):
        faces.append([first + n for n in indices])
        uv = []
        for n in indices:
            row, column = divmod(n, sides)
            if k == sides - 1 and column == 0:
                column = sides
            uv.append((-length[row] / .5, wraps * column / sides))
        uvs.append(uv)
        paint.append(pigment(i, math.sin(math.tau * (k + .5) / sides)) if callable(pigment) else pigment)
    face(list(reversed(range(sides))), 0, 0)
    for i in range(len(sections) - 1):
        for k in range(sides):
            n = (k + 1) % sides
            face([i*sides+k, i*sides+n, (i+1)*sides+n, (i+1)*sides+k], i, k)
    end = (len(sections)-1)*sides
    face([end+k for k in range(sides)], len(sections)-1, 0)


def profile(rows, pigment, y=0, sides=14):
    ring_surface([(x, y, z, width, depth, inf) for x, z, width, depth, inf in rows], 'x', pigment, sides)


def patch(points, triangles, colours, parent):
    first = len(verts)
    verts.extend(points)
    weights.extend([{parent: 1} if isinstance(parent, str) else parent for _ in points])
    for tri, colour in zip(triangles, colours):
        faces.append([first+j for j in tri])
        paint.append(colour)
        uvs.append([(-points[j][0] / .5, points[j][2] / .3) for j in tri])


# Grizzled hide: a darker saddle along the spine, paler flanks and a lighter
# belly, with the head darkening toward the snout.
def hide(i, height):
    # One material for the whole hide so the shading stays smooth across the
    # saddle; only the paint darkens toward the spine and the snout.
    if height > .62:
        return (COAT, '8e8273' if i % 2 else '978b7c')
    if height < -.55:
        return (COAT, 'd8ccb9')
    if i >= 12:
        return (COAT, 'a89c8c')
    return (COAT, 'c9bca8' if height > 0 else 'd1c4b0')


profile([
    (-.68, .66, .04, .05, 'Body'), (-.64, .655, .12, .15, 'Body'),
    (-.56, .645, .175, .215, 'Body'), (-.40, .64, .20, .245, 'Body'),
    (-.20, .65, .21, .265, 'Body'), (.02, .67, .22, .295, {'Body': .6, 'Chest': .4}),
    (.20, .685, .235, .32, 'Chest'), (.34, .68, .24, .325, 'Chest'),
    (.47, .665, .225, .30, {'Chest': .5, 'Neck': .5}), (.58, .635, .20, .265, 'Neck'),
    (.68, .60, .175, .225, {'Neck': .4, 'Head': .6}), (.78, .565, .148, .19, 'Head'),
    (.88, .525, .115, .152, 'Head'), (.97, .49, .088, .113, 'Head'),
    (1.05, .462, .072, .088, 'Head'), (1.10, .452, .066, .078, 'Head'),
], hide)
# The flat nose disc with two dark nostrils.
profile([(1.095, .452, .068, .079, 'Head'), (1.122, .452, .064, .074, 'Head'),
         (1.128, .452, .02, .02, 'Head')], (MARK, '5a4644'), sides=14)

for side in [-1, 1]:
    def side_patch(points, tris, colours, parent='Head'):
        winding = tris if side > 0 else [tuple(reversed(t)) for t in tris]
        patch([(x, y*side, z) for x, y, z in points], winding, colours, parent)

    # Nostril
    side_patch([(1.131, .012, .468), (1.131, .036, .462), (1.131, .022, .440)],
               [(0, 2, 1)], [(MARK, '1d1615')])
    # Small, deep-set eye
    side_patch([(.885, .106, .612), (.845, .119, .618), (.858, .117, .592), (.872, .112, .598)],
               [(0, 1, 3), (1, 2, 3)], [(MARK, '201816'), (MARK, '3b2a20')])
    # Pointed ears tipped back and out, darker inside
    side_patch([(.745, .085, .742), (.655, .118, .748), (.66, .205, .875), (.695, .125, .755)],
               [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)],
               [(BRISTLE, '7f756b'), (BRISTLE, '8a8075'), (MARK, '6a4f48'), (BRISTLE, '857b70')])
    # A curved tusk sweeps out and up from the lower jaw
    ring_surface([(1.000, .070*side, .405, .019, .015, 'Head'), (1.020, .090*side, .450, .016, .013, 'Head'),
                  (1.030, .110*side, .495, .012, .010, 'Head'), (1.020, .124*side, .530, .007, .006, 'Head'),
                  (1.003, .130*side, .552, .001, .001, 'Head')], 'z', (MARK, 'efe5cc'), 8)
    # The upper tusk is shorter and hooks back over it
    ring_surface([(1.055, .058*side, .425, .011, .009, 'Head'), (1.065, .078*side, .440, .008, .007, 'Head'),
                  (1.058, .092*side, .462, .001, .001, 'Head')], 'z', (MARK, 'e6dbc0'), 8)

# Bristled mane: a shaggy ridge of backswept tufts from the crown to the middle
# of the back, tallest over the shoulders.
rng = random.Random(29)
spine = [(.72, .79), (.62, .875), (.50, .955), (.40, .995), (.30, 1.005), (.20, 1.0),
         (.08, .97), (-.04, .945), (-.16, .92), (-.28, .905), (-.40, .885)]
def spine_z(x):
    for (x0, z0), (x1, z1) in zip(spine, spine[1:]):
        if x1 <= x <= x0:
            return z0 + (z1 - z0) * (x0 - x) / (x0 - x1)
    return spine[-1][1]
x = .72
while x > -.38:
    shoulder = math.exp(-((x - .32) / .32) ** 2)
    size = .45 + .75 * shoulder
    owner = 'Head' if x > .66 else 'Neck' if x > .5 else 'Chest' if x > .05 else 'Body'
    for row in (-1, 0, 1):
        if row and size < .6:
            continue
        y = row * .026 + rng.uniform(-.008, .008)
        z = spine_z(x) - .012 - abs(row) * .01
        tall = rng.uniform(.035, .06) * size
        lean = rng.uniform(.05, .085) * size
        base = rng.uniform(.026, .034)
        splay = row * rng.uniform(.01, .025)
        pts = [(x + base, y, z), (x - base * .6, y + .014, z), (x - base * .6, y - .014, z),
               (x - lean, y + splay, z + tall)]
        shade = rng.choice(('857a6e', '7a7064', '948a7d', '6f665c'))
        patch(pts, [(0, 3, 1), (1, 3, 2), (2, 3, 0), (0, 1, 2)], [(BRISTLE, shade)] * 4, owner)
    x -= rng.uniform(.028, .04)

# A thin tail ends in a dark tassel.
ring_surface([(-.60, 0, .70, .026, .026, 'Tail'), (-.655, 0, .64, .02, .02, 'Tail'),
              (-.695, 0, .57, .015, .015, {'Tail': .4, 'TailTip': .6}), (-.71, 0, .5, .013, .013, 'TailTip'),
              (-.718, 0, .47, .03, .022, 'TailTip'), (-.722, 0, .40, .004, .004, 'TailTip')],
             'z', lambda i, h: (BRISTLE, '5e564f') if i >= 3 else (COAT, 'b9ad9a'), 8)

legs = []
for front in [True, False]:
    for side in [-1, 1]:
        y = side * (.125 if front else .12)
        chain = ([(.36, .70), (.32, .42), (.345, .17), (.37, .055)] if front else
                 [(-.42, .68), (-.30, .44), (-.44, .20), (-.415, .055)])
        label = ('Fore' if front else 'Hind') + ('Near' if side < 0 else 'Far')
        parent = 'Chest' if front else 'Body'
        joints = []
        for i, (x, z) in enumerate(chain):
            tx, tz = chain[i+1] if i < 3 else (x + .07, .01)
            parent = bone(label+str(i), (x, y, z), (tx, y, tz), parent)
            joints.append(parent)
        legs.append((front, side, joints))
        a, b, c, d = joints
        rows = ([(.36, .78, .095, .068, a), (.35, .60, .088, .066, a), (.32, .42, .052, .047, {a: .5, b: .5}),
                 (.33, .30, .04, .037, b), (.345, .17, .034, .032, {b: .55, c: .45}), (.355, .10, .033, .031, c),
                 (.37, .06, .036, .033, d)] if front else
                [(-.42, .76, .10, .07, a), (-.38, .58, .108, .072, a), (-.30, .44, .066, .057, {a: .5, b: .5}),
                 (-.37, .32, .047, .042, b), (-.44, .20, .034, .032, {b: .45, c: .55}),
                 (-.43, .12, .033, .031, c), (-.415, .06, .036, .033, {c: .5, d: .5})])
        ring_surface([(x, y, z, rx, ry, inf) for x, z, rx, ry, inf in reversed(rows)], 'z',
                     lambda i, h: (BRISTLE, '8d8276') if i < 3 else (COAT, 'c4b7a3'), 10)
        x, z = chain[-1]
        # Two hoof toes, glossy dark horn
        for toe in (-1, 1):
            profile([(x - .035, .035, .022, .03, d), (x + .01, .03, .024, .028, d),
                     (x + .05, .02, .016, .018, d), (x + .07, .012, .004, .005, d)],
                    (MARK, '2b2522'), y + toe * .019, 8)

arm = bpy.data.armatures.new('Suid')
rig = bpy.data.objects.new('WildBoar', arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name, (head, tail, parent) in bones.items():
    joint = arm.edit_bones.new(name)
    joint.head, joint.tail = head, tail
    if parent:
        joint.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

mesh = bpy.data.meshes.new('Boar hide')
mesh.from_pydata(verts, [], faces)
mesh.update()
body = bpy.data.objects.new('Hide', mesh)
scene.collection.objects.link(body)
body.parent = rig


def paint_bristle_tile():
    # Coarse, stiff hairs: short dark and pale strokes with a little wave, laid
    # along the body so the grizzle reads at a distance.
    rng = random.Random(53)
    size = 128
    pixels = [rng.uniform(.86, .9) for _ in range(size * size)]
    for _ in range(1100):
        x, y = rng.randrange(size), rng.randrange(size)
        length = rng.randrange(6, 20)
        slope = rng.uniform(-.25, .25)
        shade = rng.choice((.55, .62, .7, 1.0, 1.0, 1.08))
        for dx in range(length):
            t = dx / (length - 1)
            fade = math.sin(math.pi * t) ** .5
            centre = y + dx * slope
            lo = math.floor(centre)
            for iy in (lo, lo + 1):
                amount = (1 - abs(iy - centre)) * fade * .8
                idx = (iy % size) * size + (x + dx) % size
                pixels[idx] += (shade - pixels[idx]) * amount
    tile = bpy.data.images.new('Bristles', width=size, height=size, alpha=False)
    tile.pixels.foreach_set([channel for value in pixels for channel in (min(value, 1), min(value, 1), min(value, 1), 1.0)])
    tile.pack()
    return tile


tile = paint_bristle_tile()
for name in ['Coat', 'Bristle', 'Markings']:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .93 if name != 'Markings' else .55
    colour = material.node_tree.nodes.new('ShaderNodeVertexColor')
    colour.layer_name = 'Hide'
    pigment = colour.outputs['Color']
    if name != 'Markings':
        texture = material.node_tree.nodes.new('ShaderNodeTexImage')
        texture.image = tile
        multiply = material.node_tree.nodes.new('ShaderNodeMix')
        multiply.data_type = 'RGBA'
        multiply.blend_type = 'MULTIPLY'
        multiply.inputs[0].default_value = 1
        material.node_tree.links.new(pigment, multiply.inputs[6])
        material.node_tree.links.new(texture.outputs['Color'], multiply.inputs[7])
        pigment = multiply.outputs[2]
    material.node_tree.links.new(pigment, shader.inputs['Base Color'])
    mesh.materials.append(material)
colors = mesh.color_attributes.new(name='Hide', type='BYTE_COLOR', domain='CORNER')
mapping = mesh.uv_layers.new(name='Coat')
for face, (material, hex_colour), corners in zip(mesh.polygons, paint, uvs):
    face.material_index = material
    # Smooth the hide; mane tufts, ears and nostrils keep crisp edges.
    face.use_smooth = len(face.vertices) == 4
    rgb = [int(hex_colour[i:i+2], 16)/255 for i in (0, 2, 4)]
    for index, uv in zip(face.loop_indices, corners):
        colors.data[index].color_srgb = (*rgb, 1)
        mapping.data[index].uv = uv
groups = {name: body.vertex_groups.new(name=name) for name in bones}
for i, influence in enumerate(weights):
    for name, value in influence.items():
        groups[name].add([i], value, 'REPLACE')
modifier = body.modifiers.new('Boar skeleton', 'ARMATURE')
modifier.object = rig


def key(name, frame, pitch=0, roll=0, yaw=0, lift=0, forward=0):
    joint = rig.pose.bones[name]
    basis = arm.bones[name].matrix_local.to_quaternion().inverted()
    rot = (Quaternion((0, 1, 0), math.radians(pitch)) @ Quaternion((1, 0, 0), math.radians(roll))
           @ Quaternion((0, 0, 1), math.radians(yaw)))
    joint.rotation_quaternion = basis @ rot @ basis.inverted()
    joint.keyframe_insert(data_path='rotation_quaternion', frame=frame)
    if name == 'Body':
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


# Idle: the boar roots at the ground, snuffles and flicks its tail.
clip('Idle')
for f, root, flick in [(1, 0, 0), (12, 1, 1), (20, .6, -1), (30, 1, 1), (42, 0, 0), (60, 0, -.5), (72, 0, 0)]:
    key('Neck', f, 6 * root)
    key('Head', f, 8 * root, yaw=3 * flick * root)
    key('Chest', f, 2 * root)
    key('Tail', f, yaw=18 * flick)
    key('TailTip', f, yaw=20 * flick)
stash()

# Stride: a quick, short-legged trot with a rolling shoulder.
clip('Stride')
for n in range(13):
    phase = math.tau * n / 12
    f = n + 1
    key('Body', f, 1.5 * math.cos(phase * 2), roll=2.5 * math.sin(phase), lift=-.018 * math.cos(phase * 2))
    key('Head', f, -3 * math.cos(phase * 2))
    key('Tail', f, yaw=14 * math.sin(phase * 2))
    for front, side, (a, b, c, d) in legs:
        t = phase + (math.pi if front == (side < 0) else 0)
        swing = math.sin(t)
        fold = max(0, -math.cos(t))
        upper = 24 * swing
        lower = (30 if front else -32) * fold
        ankle = (-40 if front else 52) * fold
        key(a, f, upper)
        key(b, f, lower)
        key(c, f, ankle)
        key(d, f, -upper - lower - ankle + 8 * fold)
stash()

# Bite: the boar drops its head, drives forward and tosses its tusks upward.
clip('Bite')
for f, neck, head, dx, dz in [(1, 0, 0, 0, 0), (3, 8, 16, -.04, -.03), (6, -6, -26, .11, .015),
                               (8, -4, -18, .09, .01), (13, 0, 0, 0, 0)]:
    key('Body', f, lift=dz, forward=dx)
    key('Neck', f, neck)
    key('Head', f, head)
    for front, side, (a, b, c, d) in legs:
        key(a, f, (neck + head * .3) * (.5 if front else -.4))
stash()

# Fall: the boar keels over onto its side, legs folding.
clip('Fall')
for f, tilt, down, fold in [(1, 0, 0, 0), (6, 18, -.12, 18), (13, 72, -.40, 40), (19, 86, -.46, 50)]:
    key('Body', f, roll=tilt, lift=down)
    key('Neck', f, fold * .2)
    key('Head', f, -fold * .15)
    for front, side, (a, b, c, d) in legs:
        key(a, f, fold * (.6 if front else -.6))
        key(b, f, fold * (-.8 if front else .8))
stash()

for joint in rig.pose.bones:
    joint.rotation_quaternion = Quaternion()
    joint.location = (0, 0, 0)
scene.frame_set(1)
destination = Path(__file__).resolve().parents[1] / 'src/assets/wild-boar.glb'
bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', export_animation_mode='NLA_TRACKS',
                          export_vertex_color='MATERIAL', export_skins=True, export_yup=True,
                          export_optimize_animation_keep_anim_armature=False,
                          export_cameras=False, export_lights=False, export_frame_range=False)
