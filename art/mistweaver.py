"""Eldwyn Mistweaver. Run from the repository root with Blender 4.3.2."""
import math
import sys
from functools import partial
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.costume import human_bones, project_shell
from lib.humanoid import Part, animate, blend, build_mesh, export, make_rig

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.fps = 24

# Profile coordinates refer to the original study at a logical 1200 by 800.
FRONT, BACK, SIDE = 249, 658, 986
SOLE, UNIT = 789, 1.83/785
shell = partial(project_shell, front=FRONT, back=BACK)
image = bpy.data.images.load(str(Path(__file__).parent / 'textures/mistweaver.jpg'))
image.pack()


def surface(name, roughness, use_atlas=True):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = roughness
    if use_atlas:
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        output = tex.outputs['Color']
    else:
        paint = mat.node_tree.nodes.new('ShaderNodeVertexColor')
        paint.layer_name = 'Paint'
        output = paint.outputs['Color']
    mat.node_tree.links.new(output, shader.inputs['Base Color'])
    return mat


materials = {m.name: m for m in (
    surface('Embroidered wool', .94), surface('Hood and face', .83),
    surface('Gloves and boots', .79), surface('Ashwood', .84, False),
    surface('Flax winding', .89, False), surface('Veined quartz', .34, False),
)}
head = Part('PilgrimHood', subdivision=0)
mantle = Part('Mantle', subdivision=0)
robe = Part('Robe', subdivision=0)
limbs = Part('Body', subdivision=0)
staff = Part('Staff', subdivision=0)


def point(y, fx, sx):
    return ((sx-SIDE)*UNIT, (fx-FRONT)*UNIT, (SOLE-y)*UNIT)


def hood_pose(y, fx, sx, across):
    x, lateral, z = point(y, fx, sx)
    if sx > SIDE:
        # Give the nose a bridge and tip, and set the eyes beneath the brow.
        nose = math.exp(-((fx-FRONT)/7)**2)
        sockets = math.exp(-((abs(fx-FRONT)-12)/7)**2)
        x += .029*nose*math.exp(-((y-66)/15)**2) - .011*sockets*math.exp(-((y-52)/8)**2)
    return (x, lateral, z), 'Head'


shell(head, [
    (6,241,255,968,990),(12,231,267,951,1010),(21,221,275,940,1028),
    (33,217,281,935,1030),(44,212,285,931,1033),(51,209,287,930,1036),
    (60,206,290,931,1037),(67,203,294,932,1044),(75,200,297,933,1039),
    (84,196,300,938,1037),(96,191,305,941,1036),(107,189,308,934,1020),
    (115,189,308,928,1010),(124,194,300,929,1007),(132,210,285,935,1003),
], hood_pose, 'Hood and face', side_uv=True, count=40)


def bodice_pose(y, fx, sx, across):
    amount = max(0,min(1,(y-205)/72))
    joint = blend('Chest','Spine',amount) if y < 277 else blend('Spine','Hips',min(1,(y-277)/43))
    return point(y, fx, sx), joint


shell(robe, [
    (119,225,272,947,1011),(136,206,289,941,1018),(162,189,308,932,1024),
    (184,183,315,930,1035),(204,189,307,932,1047),(227,194,303,935,1046),
    (253,198,300,940,1043),(272,198,300,950,1041),(278,192,304,945,1046),
    (292,192,307,945,1047),(298,189,311,943,1048),(317,183,315,939,1051),
], bodice_pose, 'Embroidered wool')
# A separate draped yoke, stepped at the edges of the two layers.
shell(mantle, [
    (118,213,287,940,1008),(127,189,310,937,1012),(142,165,332,930,1018),
    (157,151,345,926,1027),(166,148,349,924,1030),(178,141,356,921,1032),
    (195,131,365,918,1037),(207,123,368,914,1038),(213,127,364,914,1038),
], lambda y, fx, sx, a: (point(y,fx,sx), blend('Chest','UpperArm_L' if a>0 else 'UpperArm_R',
                                                    max(0, (abs(a)-.63)/.37)*.8)),
      'Embroidered wool')


def skirt_pose(y, fx, sx, across):
    hem = min(.95,max(0,(y-314)/295))
    left = (1 + across)/2
    return point(y,fx,sx), {'Hips':1-hem,'Thigh_L':hem*left,'Thigh_R':hem*(1-left)}


shell(robe, [
    (299,191,307,947,1047),(318,182,315,940,1050),(353,175,325,936,1053),
    (411,160,338,932,1055),(480,147,350,929,1059),(548,136,359,923,1064),
    (603,129,365,919,1068),(657,121,372,916,1072),(702,114,377,911,1076),
    (728,109,380,909,1078),(746,186,310,926,1076)
], skirt_pose, 'Embroidered wool', count=36)


for side, sign in (('R',-1),('L',1)):
    upper, forearm, hand = [f'{b}_{side}' for b in ('UpperArm','Forearm','Hand')]
    thigh, shin, foot = [f'{b}_{side}' for b in ('Thigh','Shin','Foot')]

    def arm_pose(y, fx, sx, across):
        x, lateral, z = point(y,fx,sx)
        correction = max(0,y-175)*.17
        if y < 249:
            w = upper
        elif y < 282:
            w = blend(upper,forearm,(y-249)/33)
        else:
            w = blend(forearm,hand,min(1,max(0,(y-346)/28)))
        return (x + .031*min(1,max(0,(y-250)/113)), lateral-sign*correction*UNIT,z), w

    def mirror(rows):
        if sign < 0:
            return rows
        return [(y,2*FRONT-r,2*FRONT-l,n,f) for y,l,r,n,f in rows]

    shell(limbs,mirror([
        (162,157,192,964,1007),(191,141,188,956,1007),(212,133,185,953,1004),
        (229,132,177,955,1000),(245,129,164,957,1002),(264,120,154,959,999),
        (281,117,147,961,995),(302,107,140,963,997),(312,104,137,962,997),
        (332,98,124,967,996),(350,91,116,970,999),(360,87,111,973,998),
        (369,87,108,975,1001),(382,84,109,973,1003),(396,81,110,974,1007),
        (407,90,108,979,1002),
    ]),arm_pose,'Gloves and boots')

    def boot_pose(y,fx,sx,across):
        x,lateral,z = point(y,fx,sx)
        w = blend(shin,foot,min(1,max(0,(y-709)/47)))
        return (x,lateral-sign*.088,z), w

    shell(limbs,mirror([
        (550,148,187,956,1015),(605,142,181,953,1013),(625,142,180,952,1012),
        (665,141,177,955,1010),(697,142,175,959,1008),(723,141,174,959,1007),
        (744,139,171,957,1013),(762,135,172,955,1024),(778,129,171,954,1043),
        (786,128,168,956,1045),
    ]),boot_pose,'Gloves and boots',side_uv=True)


# A forked ash staff with a bound smoky quartz and a helical flax lashing.
grip = (.032,-.270,.905)
def wood(points, material, color, sides=9):
    staff.tube([((x+grip[0],y+grip[1],z+grip[2]),r,r*.92,'Hand_R') for x,y,z,r in points],
               material,sides,paint=lambda row,col:(material,color[col%len(color)]))


wood([(-.028,.013,-.89,.015),(-.009,0,-.66,.020),(.011,.005,-.28,.023),(0,0,0,.023),
      (.012,-.012,.30,.025),(-.014,-.004,.60,.025),(-.024,.012,.75,.030),
      (-.049,.014,.83,.025),(-.071,.008,.91,.012),(-.054,.004,.964,.004)],
     'Ashwood',['73513c','624430','79583e','49352c','826049'])
wood([(-.020,.012,.73,.023),(.018,.014,.79,.021),(.047,.009,.87,.015),(.043,.006,.94,.005)],
     'Ashwood',['745239','5f4536','896b4c'])
wood([(-.008,.006,.80,.012),(-.008,.006,.85,.036),(-.008,.006,.897,.028),(-.011,.006,.936,.002)],
     'Veined quartz',['b7b3a0','d8d7c8','9daba1','bfc5b8'],6)
for start, radius, turns in [(-.065,.024,7),(.695,.030,5)]:
    coil = []
    for j in range(turns*10+1):
        angle = math.tau*j/10
        offset = -.018 if start>0 else 0
        coil.append((offset+radius*math.cos(angle),radius*math.sin(angle),start+.0016*j,.0036))
    wood(coil,'Flax winding',['a08965','99825f'],5)

rig = make_rig(scene,human_bones())
for part, joint in [(head,'Head'),(mantle,None),(robe,None),(limbs,None),(staff,'Hand_R')]:
    build_mesh(scene,rig,materials,part,joint)
animate(scene,rig)
export(Path(__file__).resolve().parents[1] / 'src/assets/mistweaver.glb')
