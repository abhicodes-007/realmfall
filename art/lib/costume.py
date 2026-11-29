"""Bind joints and three-view UV projection shared by the fitted player costumes."""
import math


def human_bones():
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
    return bones


def project_shell(part, sections, pose, material, *, front, back, side_uv=False, count=28):
    """Loft a closed shell, projecting each face into its corresponding atlas view.

    Each section gives a scanline and its horizontal bounds in the front and
    side studies. The pose function sets the bind coordinates and skin weights
    separately, so the texture's A-pose can fold down to the game's hand grips.
    """
    rings, samples = [], {}
    for y, left, right, near, far in sections:
        ring = []
        for k in range(count):
            angle = math.tau * k / count
            across, forward = math.sin(angle), math.cos(angle)
            fx = (left + right + across * (right - left)) / 2
            sx = (near + far + forward * (far - near)) / 2
            point, weights = pose(y, fx, sx, across)
            vertex = part.add_vert(point, weights)
            ring.append(vertex)
            # Inset samples from the photographed contour to exclude the background.
            front_pixel = (left + right) / 2 + across * (right-left) * .46
            side_pixel = (near + far) / 2 + forward * (far-near) * .45
            samples[vertex] = (front_pixel, back - (front_pixel - front), side_pixel, y)
        rings.append(ring)

    def panel(indices, view):
        part.face(indices, material, uv=[(samples[i][view]/1200, 1-samples[i][3]/800) for i in indices])

    for top, bottom in zip(rings, rings[1:]):
        for k in range(count):
            forward = math.cos(math.tau * (k + .5) / count)
            view = 2 if side_uv and abs(forward) < .55 else (0 if forward > 0 else 1)
            n = (k + 1) % count
            panel([top[k], bottom[k], bottom[n], top[n]], view)
    panel(rings[0], 0)
    panel(rings[-1][::-1], 1)
