"""Shared builder for the creature scripts in art/ (Blender 4.3.2).

A creature is drawn as ring surfaces in profile that share vertices across
joints, so one skinned surface flexes at every bone, plus small hand-placed
patches for ears, eyes and claws. Each face carries a material index and a
corner colour; textured materials multiply that colour by a small painted tile,
so the game can tint them with a monster's colours.

    b = Beast(fps=24)
    b.bone('Body', head, tail)
    b.profile([(x, z, width, depth, weight), ...], pigment)
    b.build('MossBear', ['Coat', 'Moss', 'Markings'], textured={'Coat', 'Moss'})
    b.clip('Idle'); b.key('Neck', 1, pitch=3); b.stash()
    b.export('src/assets/moss-bear.glb')

Coordinates are metres with the creature's front toward +X and Z up. Rotations
passed to key() are in degrees about the armature's own axes: pitch about Y,
roll about X and yaw about Z, whatever the bone's direction.
"""
import math
import random
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]


def tile_strokes(seed, name, size=128, strokes=840):
    """Thin overlapping two-tone strokes that wrap on both edges: fur, bristles or bark grain."""
    rng = random.Random(seed)
    pixels = [rng.uniform(.925, .945) for _ in range(size * size)]
    for _ in range(strokes):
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
    tile = bpy.data.images.new(name, width=size, height=size, alpha=False)
    tile.pixels.foreach_set([channel for value in pixels for channel in (value, value, value, 1.0)])
    # Blender keeps the generated pixels as a PNG in both the .blend and GLB.
    tile.pack()
    return tile


class Beast:
    def __init__(self, fps=24):
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        self.scene = bpy.context.scene
        self.scene.render.fps = fps
        self.verts, self.faces, self.paint, self.weights, self.uvs = [], [], [], [], []
        self.bones = {}
        self.rig = None

    # ---------- skeleton ----------

    def bone(self, name, head, tail, parent=None):
        self.bones[name] = (tuple(head), tuple(tail), parent)
        return name

    # ---------- surfaces ----------

    def ring(self, sections, axis, pigment, sides=12):
        """Rings around `axis` ('x', 'y' or 'z'): each section is (x, y, z, a, b, weights)."""
        verts, faces, weights = self.verts, self.faces, self.weights
        first = len(verts)
        for x, y, z, a, b, influence in sections:
            for k in range(sides):
                theta = math.tau * k / sides
                u, v = a * math.cos(theta), b * math.sin(theta)
                verts.append((x, y + u, z + v) if axis == 'x' else (x + u, y, z + v) if axis == 'y' else (x + u, y + v, z))
                weights.append({influence: 1} if isinstance(influence, str) else influence)
        length = [0.0]
        for p, q in zip(sections, sections[1:]):
            length.append(length[-1] + math.dist(p[:3], q[:3]))
        mean_radius = sum(a + b for _, _, _, a, b, _ in sections) / (2 * len(sections))
        wraps = max(1, round(math.tau * mean_radius / .38))

        def face(indices, i, k):
            faces.append([first + n for n in indices])
            uv = []
            for n in indices:
                row, column = divmod(n, sides)
                if k == sides - 1 and column == 0:
                    column = sides
                uv.append((-length[row] / .66, wraps * column / sides))
            self.uvs.append(uv)
            self.paint.append(pigment(i, math.sin(math.tau * (k + .5) / sides)) if callable(pigment) else pigment)
        face(list(reversed(range(sides))), 0, 0)
        for i in range(len(sections) - 1):
            for k in range(sides):
                n = (k + 1) % sides
                face([i * sides + k, i * sides + n, (i + 1) * sides + n, (i + 1) * sides + k], i, k)
        end = (len(sections) - 1) * sides
        face([end + k for k in range(sides)], len(sections) - 1, 0)

    def profile(self, rows, pigment, y=0, sides=12):
        """Rings along X: rows of (x, z, half-width, half-height, weights)."""
        self.ring([(x, y, z, w, d, inf) for x, z, w, d, inf in rows], 'x', pigment, sides)

    def column(self, rows, pigment, x=0, y=0, sides=12):
        """Rings along Z: rows of (z, half-depth in x, half-width in y, weights), or (x, y, z, a, b, weights)."""
        self.ring([r if len(r) == 6 else (x, y, r[0], r[1], r[2], r[3]) for r in rows], 'z', pigment, sides)

    def limb(self, points, radii, weights, pigment, sides=8):
        """A tube through `points` with matching `radii` and `weights`, its rings facing the main axis it runs along."""
        d = [abs(points[-1][i] - points[0][i]) for i in range(3)]
        axis = 'xyz'[d.index(max(d))]
        rows = [(p[0], p[1], p[2], r, r, w) for p, r, w in zip(points, radii, weights)]
        if points[-1]['xyz'.index(axis)] < points[0]['xyz'.index(axis)]:
            rows.reverse()
        self.ring(rows, axis, pigment, sides)

    def patch(self, points, triangles, colours, parent):
        first = len(self.verts)
        self.verts.extend(points)
        self.weights.extend([{parent: 1} for _ in points])
        for tri, colour in zip(triangles, colours):
            self.faces.append([first + j for j in tri])
            self.paint.append(colour)
            self.uvs.append([(-points[j][0] / .66, points[j][2] / .38) for j in tri])

    def mirrored(self, points, triangles, colours, parent):
        """The same patch on both sides: given for +Y, mirrored to -Y with its winding flipped."""
        for side in (-1, 1):
            tris = triangles if side > 0 else [tuple(reversed(t)) for t in triangles]
            self.patch([(x, y * side, z) for x, y, z in points], tris, colours, parent)

    def spike(self, base, tip, r, colour, parent, sides=5):
        """A cone from `base` to `tip`: claws, horns, thorns, tusks."""
        ax = Vector(tip) - Vector(base)
        n = ax.normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        pts = [tuple(Vector(base) + (u * math.cos(a) + v * math.sin(a)) * r) for a in [math.tau * k / sides for k in range(sides)]]
        pts.append(tuple(tip))
        tris = [(k, (k + 1) % sides, sides) for k in range(sides)]
        self.patch(pts, tris, [colour] * len(tris), parent)

    # ---------- assembly ----------

    def build(self, name, materials, textured=(), seed=1, tile='Coat', roughness=.91, scale=1):
        """Makes the armature and the skinned mesh. Faces paint with (material index, 'rrggbb')."""
        scene = self.scene
        arm = bpy.data.armatures.new(name + 'Bones')
        rig = bpy.data.objects.new(name, arm)
        scene.collection.objects.link(rig)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        for bone_name, (head, tail, parent) in self.bones.items():
            joint = arm.edit_bones.new(bone_name)
            joint.head, joint.tail = head, tail
            if parent:
                joint.parent = arm.edit_bones[parent]
        bpy.ops.object.mode_set(mode='OBJECT')

        mesh = bpy.data.meshes.new(name + ' body')
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        hide = bpy.data.objects.new('Pelt', mesh)
        scene.collection.objects.link(hide)
        hide.parent = rig
        image = tile_strokes(seed, tile) if textured else None
        for material_name in materials:
            material = bpy.data.materials.new(material_name)
            material.use_nodes = True
            shader = material.node_tree.nodes.get('Principled BSDF')
            shader.inputs['Roughness'].default_value = roughness
            colour = material.node_tree.nodes.new('ShaderNodeVertexColor')
            colour.layer_name = 'Pelt'
            pigment = colour.outputs['Color']
            if material_name in textured:
                texture = material.node_tree.nodes.new('ShaderNodeTexImage')
                texture.image = image
                multiply = material.node_tree.nodes.new('ShaderNodeMix')
                multiply.data_type = 'RGBA'
                multiply.blend_type = 'MULTIPLY'
                multiply.inputs[0].default_value = 1
                material.node_tree.links.new(pigment, multiply.inputs[6])
                material.node_tree.links.new(texture.outputs['Color'], multiply.inputs[7])
                pigment = multiply.outputs[2]
            material.node_tree.links.new(pigment, shader.inputs['Base Color'])
            mesh.materials.append(material)
        colors = mesh.color_attributes.new(name='Pelt', type='BYTE_COLOR', domain='CORNER')
        mapping = mesh.uv_layers.new(name='Coat')
        for face, (material, hex_colour), corners in zip(mesh.polygons, self.paint, self.uvs):
            face.material_index = material
            # Rings blend their normals; triangles (ears, claws, eyes) keep their edges.
            face.use_smooth = len(face.vertices) != 3
            rgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
            for index, uv in zip(face.loop_indices, corners):
                colors.data[index].color_srgb = (*rgb, 1)
                mapping.data[index].uv = uv
        groups = {bone_name: hide.vertex_groups.new(name=bone_name) for bone_name in self.bones}
        for i, influence in enumerate(self.weights):
            for bone_name, value in influence.items():
                groups[bone_name].add([i], value, 'REPLACE')
        modifier = hide.modifiers.new('Skeleton', 'ARMATURE')
        modifier.object = rig
        rig.animation_data_create()
        self.rig, self.arm, self.scale = rig, arm, scale
        return rig

    # ---------- animation ----------

    def clip(self, name):
        self.rig.animation_data.action = bpy.data.actions.new(name)
        self.rest()

    def rest(self):
        for joint in self.rig.pose.bones:
            joint.rotation_quaternion = Quaternion()
            joint.location = (0, 0, 0)

    def key(self, name, frame, pitch=0, roll=0, yaw=0, lift=0, forward=0, side=0, move=False):
        """Rotates a bone about the armature's axes; `move` (or any offset) also keys its position."""
        joint = self.rig.pose.bones[name]
        basis = self.arm.bones[name].matrix_local.to_quaternion().inverted()
        rot = Quaternion((0, 1, 0), math.radians(pitch)) @ Quaternion((1, 0, 0), math.radians(roll)) @ Quaternion((0, 0, 1), math.radians(yaw))
        joint.rotation_quaternion = basis @ rot @ basis.inverted()
        joint.keyframe_insert(data_path='rotation_quaternion', frame=frame)
        if move or lift or forward or side or name == 'Body':
            joint.location = basis @ Vector((forward, side, lift))
            joint.keyframe_insert(data_path='location', frame=frame)

    def stash(self):
        action = self.rig.animation_data.action
        track = self.rig.animation_data.nla_tracks.new()
        track.name = action.name
        track.strips.new(action.name, 1, action)
        track.mute = True
        self.rig.animation_data.action = None

    def export(self, path):
        """Writes the GLB to `path`, relative to the repository root ('src/assets/<name>.glb')."""
        self.rest()
        if self.scale != 1:
            self.rig.scale = (self.scale,) * 3
        self.scene.frame_set(1)
        bpy.ops.export_scene.gltf(filepath=str(ROOT / path), export_format='GLB', export_animation_mode='NLA_TRACKS',
                                  export_vertex_color='MATERIAL', export_skins=True, export_yup=True,
                                  export_optimize_animation_keep_anim_armature=False,
                                  export_cameras=False, export_lights=False, export_frame_range=False)
