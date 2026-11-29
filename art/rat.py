"""Original Realmfall river rat. Build with Blender 4.3.2 (see the README).

Coordinates are metres, nose toward +X and Z up, built like the wolf and the
bear: rings in profile sharing vertices across joints. The rat is drawn large
and scaled down in game. It hunches its back, carries its head low and trails a
long bare tail. Coat and belly are tinted in game; ears, paws, tail and nose
keep their pink.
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


def bone(name, head, tail, parent=None):
    bones[name] = (head, tail, parent)
    return name


bone('Body', (-.34, 0, .36), (.04, 0, .44), None)
bone('Chest', (.04, 0, .44), (.26, 0, .40), 'Body')
bone('Neck', (.26, 0, .40), (.38, 0, .37), 'Chest')
bone('Head', (.38, 0, .37), (.66, 0, .29), 'Neck')
bone('Jaw', (.46, 0, .29), (.64, 0, .26), 'Head')
bone('Brush', (-.40, 0, .31), (-.74, 0, .16), 'Body')
bone('TailTip', (-.74, 0, .16), (-1.16, 0, .07), 'Brush')


def ring_surface(sections, axis, pigment, sides=12):
    """Each section gives centre, two radii and bone weights; pigment paints each face."""
    first = len(verts)
    for x, y, z, a, b, influence in sections:
        for k in range(sides):
            theta = math.tau * k / sides
            u, v = a * math.cos(theta), b * math.sin(theta)
            verts.append((x, y + u, z + v) if axis == 'x' else (x + u, y + v, z))
            weights.append({influence: 1} if isinstance(influence, str) else influence)
    # Follow the profile from root to tip so the painted hairs lie along the limb.
    length = [0.0]
    for a, b in zip(sections, sections[1:]):
        length.append(length[-1] + math.dist(a[:3], b[:3]))
    mean_radius = sum(a+b for _,_,_,a,b,_ in sections) / (2*len(sections))
    wraps = max(1, round(math.tau * mean_radius / .38))

    def face(indices, i, k):
        faces.append([first + n for n in indices])
        uv = []
        for n in indices:
            row, column = divmod(n, sides)
            # The closing face uses the next winding of the tile at the seam.
            if k == sides - 1 and column == 0:
                column = sides
            uv.append((-length[row] / .66, wraps * column / sides))
        uvs.append(uv)
        paint.append(pigment(i, math.sin(math.tau * (k + .5) / sides)) if callable(pigment) else pigment)
    face(list(reversed(range(sides))), 0, 0)
    for i in range(len(sections) - 1):
        for k in range(sides):
            n = (k + 1) % sides
            face([i*sides+k, i*sides+n, (i+1)*sides+n, (i+1)*sides+k], i, k)
    end = (len(sections)-1)*sides
    face([end+k for k in range(sides)], len(sections)-1, 0)




# Material 0 is the coat (the rat's colour), 1 the belly (its second colour) and
# 2 the bare pink skin of the nose, ears, paws and tail, plus the black eyes.
PINK = 'd9a6a0'


def coat(i, height):
    if height < -.45:
        return (1, 'cfc3b4' if i % 2 else 'c4b8a8')
    return (0, 'a09080' if height > .3 else '908070')


def profile(rows, pigment=coat, y=0, sides=12):
    ring_surface([(x, y, z, width, depth, inf) for x, z, width, depth, inf in rows], 'x', pigment, sides)


# Haunches, an arched back, narrow shoulders and a long tapering head.
profile([
    (-.44,.31,.03,.04,'Body'), (-.40,.33,.11,.12,'Body'),
    (-.30,.37,.165,.17,'Body'), (-.16,.42,.18,.20,'Body'),
    (-.02,.44,.17,.19,{'Body':.7,'Chest':.3}), (.10,.42,.15,.17,{'Body':.3,'Chest':.7}),
    (.20,.40,.125,.14,'Chest'), (.29,.385,.10,.11,{'Chest':.5,'Neck':.5}),
    (.37,.37,.09,.095,{'Neck':.5,'Head':.5}), (.44,.35,.08,.08,'Head'),
    (.51,.32,.06,.06,'Head'), (.58,.295,.04,.04,'Head'), (.63,.28,.022,.022,'Head'),
])
profile([(.62,.282,.02,.02,'Head'),(.65,.28,.016,.016,'Head'),(.665,.279,.006,.006,'Head')],
        (2,'c77f7c'), sides=8)
profile([(.47,.30,.045,.02,'Jaw'),(.55,.285,.034,.016,'Jaw'),(.61,.276,.016,.01,'Jaw')],
        lambda i,h: (2,'b07070') if h > .3 else (1,'c4b8a8'), sides=8)
# The long bare tail, ringed in faint scales.
tail = [(-.42,.31,.03,.03,'Brush')]
for k in range(1, 9):
    t = k / 8
    x, z = -.42 - .74*t, .31 - .26*t + .06*math.sin(math.pi*t)
    r = .03 - .024*t
    tail.append((x, z, r, r, 'Brush' if t < .45 else {'Brush':.5,'TailTip':.5} if t < .6 else 'TailTip'))
profile(list(reversed(tail)), lambda i,h: (2, 'd29c97' if i % 2 else 'c48e8a'), sides=8)


def patch(points, triangles, colours, parent):
    first = len(verts)
    verts.extend(points)
    weights.extend([{parent:1} for _ in points])
    for tri, colour in zip(triangles, colours):
        faces.append([first+j for j in tri])
        paint.append(colour)
        uvs.append([(-points[j][0] / .66, points[j][2] / .38) for j in tri])




for side in [-1, 1]:
    def side_patch(points, tris, colors, parent='Head'):
        winding = tris if side > 0 else [tuple(reversed(tri)) for tri in tris]
        patch([(x, y*side, z) for x,y,z in points], winding, colors, parent)

    # Big round ears, thin and pink inside.
    cx, cy, cz, r = .40, .07, .45, .055
    rim = [(cx - .01 + r*.3*math.cos(a), cy + r*.55 + .012*math.sin(a), cz + r*math.sin(a) - .01)
           for a in [math.pi*k/7 - .2 for k in range(8)]]
    pts = [(cx, cy, cz - .035)] + rim
    side_patch(pts, [(0, k, k+1) for k in range(1, 8)] + [(0, k+1, k) for k in range(1, 8)],
               [(0,'8a7a6a')]*7 + [(2,PINK)]*7)
    # Black bead eyes.
    side_patch([(.47,.062,.36),(.50,.057,.365),(.495,.06,.345),(.47,.063,.347)],
               [(0,1,2),(0,2,3)], [(2,'111010'),(2,'1d1a19')])
    # Whiskers: three thin pale spikes from the muzzle.
    for k, (dy, dz) in enumerate([(.10,.03),(.12,0),(.10,-.025)]):
        side_patch([(.60,.03,.29),(.60,.034,.296),(.58+.01*k,.03+dy,.29+dz)],
                   [(0,1,2),(0,2,1)], [(2,'e8e0d4'),(2,'e8e0d4')])

legs = []
for front in [True, False]:
    for side in [-1, 1]:
        y = side * (.085 if front else .10)
        chain = ([(.20,.36),(.19,.18),(.21,.05),(.25,.018)] if front else
                 [(-.28,.36),(-.17,.20),(-.30,.07),(-.24,.018)])
        label = ('Fore' if front else 'Hind') + ('Near' if side < 0 else 'Far')
        parent = 'Chest' if front else 'Body'
        joints = []
        for i,(x,z) in enumerate(chain):
            tx,tz = chain[i+1] if i<3 else (x+.07,.012)
            parent = bone(label+str(i), (x,y,z), (tx,y,tz), parent)
            joints.append(parent)
        legs.append((front,side,joints))
        a,b,c,d = joints
        rows = ([(.20,.40,.07,.06,a),(.195,.27,.055,.045,a),(.19,.18,.035,.032,{a:.5,b:.5}),
                 (.20,.11,.026,.024,b),(.21,.05,.022,.02,{b:.5,c:.5}),(.235,.03,.02,.018,c)] if front else
                [(-.28,.40,.09,.08,a),(-.24,.29,.085,.07,a),(-.17,.20,.05,.045,{a:.5,b:.5}),
                 (-.24,.13,.032,.03,b),(-.30,.07,.024,.022,{b:.5,c:.5}),(-.28,.04,.02,.018,c)])
        ring_surface([(x,y,z,rx,ry,inf) for x,z,rx,ry,inf in reversed(rows)],'z',
                      lambda i,h: (2,PINK) if i < 2 else (0,'908070'),8)
        x,z = chain[-1]
        # Small pink hands and long hind feet.
        length = .05 if front else .09
        profile([(x-.02,.016,.022,.012,d),(x+length*.5,.016,.026,.012,d),
                 (x+length,.012,.018,.008,d)],(2,PINK),y,8)

arm = bpy.data.armatures.new('Murine')
rig = bpy.data.objects.new('RiverRat',arm)
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
for name,(head,tail,parent) in bones.items():
    joint = arm.edit_bones.new(name)
    joint.head, joint.tail = head, tail
    if parent:
        joint.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')

mesh = bpy.data.meshes.new('Rat hide')
mesh.from_pydata(verts, [], faces)
mesh.update()
hide = bpy.data.objects.new('Pelt',mesh)
scene.collection.objects.link(hide)
hide.parent = rig
def paint_fur_tile():
    # Thin overlapping two-tone strokes. Wrap around both edges so one small
    # embedded tile can follow the back, cheeks, tail and all four legs.
    rng = random.Random(59)
    size = 128
    pixels = [rng.uniform(.925, .945) for _ in range(size * size)]
    for _ in range(840):
        x, y = rng.randrange(size), rng.randrange(size)
        length = rng.randrange(8, 32)
        slope, arch = rng.uniform(-.20, .20), rng.uniform(-1.3, 1.3)
        shade = rng.choice((.70, .77, .84, .99, 1.0))
        for dx in range(length):
            t = dx / (length - 1)
            fade = math.sin(math.pi * t) ** .65
            centre = y + dx * slope + arch * fade
            lo = math.floor(centre)
            for iy in (lo, lo + 1):
                amount = (1 - abs(iy - centre)) * fade * .68
                idx = (iy % size) * size + (x + dx) % size
                pixels[idx] += (shade - pixels[idx]) * amount
    tile = bpy.data.images.new('Rat fur', width=size, height=size, alpha=False)
    tile.pixels.foreach_set([channel for value in pixels for channel in (value, value, value, 1.0)])
    # Blender keeps the generated pixels as a PNG in both the .blend and GLB.
    tile.pack()
    return tile


tile = paint_fur_tile()
for name in ['Coat','Belly','Markings']:
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = .91
    colour = material.node_tree.nodes.new('ShaderNodeVertexColor')
    colour.layer_name = 'Pelt'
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
colors = mesh.color_attributes.new(name='Pelt',type='BYTE_COLOR',domain='CORNER')
mapping = mesh.uv_layers.new(name='Coat')
for face,(material,hex_colour),corners in zip(mesh.polygons,paint,uvs):
    face.material_index = material
    # Blend normals along the hide. The triangular ruff and ear tips keep their edges.
    face.use_smooth = len(face.vertices) == 4
    rgb = [int(hex_colour[i:i+2],16)/255 for i in (0,2,4)]
    for index,uv in zip(face.loop_indices,corners):
        colors.data[index].color_srgb = (*rgb,1)
        mapping.data[index].uv = uv
groups = {name:hide.vertex_groups.new(name=name) for name in bones}
for i,influence in enumerate(weights):
    for name,value in influence.items():
        groups[name].add([i],value,'REPLACE')
modifier = hide.modifiers.new('Murine skeleton','ARMATURE')
modifier.object = rig

def key(name, frame, pitch=0, roll=0, yaw=0, lift=0, forward=0):
    joint = rig.pose.bones[name]
    basis = arm.bones[name].matrix_local.to_quaternion().inverted()
    rot = Quaternion((0,1,0),math.radians(pitch)) @ Quaternion((1,0,0),math.radians(roll)) @ Quaternion((0,0,1),math.radians(yaw))
    joint.rotation_quaternion = basis @ rot @ basis.inverted()
    joint.keyframe_insert(data_path='rotation_quaternion',frame=frame)
    if name == 'Body':
        joint.location = basis @ Vector((forward,0,lift))
        joint.keyframe_insert(data_path='location',frame=frame)

rig.animation_data_create()
def clip(name):
    rig.animation_data.action = bpy.data.actions.new(name)
    for joint in rig.pose.bones:
        joint.rotation_quaternion = Quaternion()
        joint.location = (0,0,0)

def stash():
    action = rig.animation_data.action
    track = rig.animation_data.nla_tracks.new()
    track.name = action.name
    track.strips.new(action.name,1,action)
    track.mute = True
    rig.animation_data.action = None

clip('Idle')
# Sniffing: quick nose and head twitches over a breathing body.
for f,yaw,pitch,jaw in [(1,0,0,0),(5,6,-3,4),(8,-4,2,0),(12,8,-6,6),(15,0,0,0),(22,-7,4,3),(26,3,-2,0),(33,0,0,0)]:
    key('Neck',f,pitch,yaw=yaw*.6)
    key('Head',f,pitch*.5,yaw=yaw*.5)
    key('Jaw',f,jaw)
    key('Brush',f,yaw*.3,yaw=-yaw*.8)
    key('TailTip',f,0,yaw=-yaw*1.2)
stash()

clip('Stride')
# A scurrying bound: forepaws together, then hind feet together, the back flexing between.
for n in range(13):
    phase = math.tau*n/12
    f = n+1
    key('Body',f,6*math.sin(phase),lift=.02*math.sin(phase))
    key('Chest',f,-5*math.sin(phase))
    key('Neck',f,3*math.cos(phase))
    key('Brush',f,-6*math.sin(phase),yaw=5*math.sin(phase*.5))
    key('TailTip',f,-4*math.sin(phase))
    for front,side,(a,b,c,d) in legs:
        t = phase + (0 if front else math.pi) + (.25 if side > 0 else 0)
        swing = math.sin(t)
        fold = max(0,-math.cos(t))
        upper = 38*swing
        lower = (40 if front else -48)*fold
        ankle = (-50 if front else 64)*fold
        key(a,f,upper)
        key(b,f,lower)
        key(c,f,ankle)
        key(d,f,-upper-lower-ankle+14*fold)
stash()

clip('Bite')
for f,lean,head,jaw,dx,dz in [(1,0,0,0,0,0),(3,-10,-14,22,-.04,-.02),(6,14,12,30,.09,-.03),
                               (8,8,6,2,.07,-.02),(12,0,0,0,0,0)]:
    key('Body',f,lift=dz,forward=dx)
    key('Neck',f,lean)
    key('Head',f,head)
    key('Jaw',f,jaw)
    for front,side,(a,b,c,d) in legs:
        key(a,f,lean*(.8 if front else -.5))
stash()

clip('Fall')
for f,tilt,down,fold in [(1,0,0,0),(5,20,-.06,24),(11,80,-.20,50),(17,92,-.24,60)]:
    key('Body',f,roll=tilt,lift=down)
    key('Neck',f,fold*.3)
    key('Brush',f,-fold*.2)
    for front,side,(a,b,c,d) in legs:
        key(a,f,fold*(.7 if front else -.7))
        key(b,f,fold*(-.9 if front else .9))
stash()

for joint in rig.pose.bones:
    joint.rotation_quaternion = Quaternion()
    joint.location = (0,0,0)
# A big river rat: the whole rig is drawn 1.4 times the size it was modelled at.
rig.scale = (1.4, 1.4, 1.4)
scene.frame_set(1)
destination = Path(__file__).resolve().parents[1] / 'src/assets/river-rat.glb'
bpy.ops.export_scene.gltf(filepath=str(destination), export_format='GLB', export_animation_mode='NLA_TRACKS',
                          export_vertex_color='MATERIAL', export_skins=True, export_yup=True,
                          export_optimize_animation_keep_anim_armature=False,
                          export_cameras=False, export_lights=False, export_frame_range=False)
