"""Rigid equipment in the humanoid bind stance, measured in metres."""
import math

from mathutils import Vector


def _rod(part, bone, material, rings, colors, sides=10):
    part.tube([(p,r,s,bone) for p,r,s in rings], material, sides,
              paint=lambda i,k:(material,colors[k % len(colors)]))


def flanged_mace(figure):
    joint = 'Hand_R'
    mace = figure.part('Mace',joint)
    oak = figure.material('Dark oak and cord',.86,dyed=True)
    steel = figure.material('Worked mace steel',.54,dyed=True,metalness=.48)
    def shaft(z): return (.035,-.273,.896+z)
    _rod(mace,joint,oak,[(shaft(z),r,r) for z,r in [(-.15,.019),(-.13,.026),(.12,.019),(.47,.017),(.49,.025)]],
         ['533c2a','795639','664931'])
    _rod(mace,joint,steel,[(shaft(z),r,r) for z,r in [(.44,.028),(.46,.036),(.50,.025),(.62,.022),(.64,.029),(.66,.010)]],
         ['66625d','8c8980','545553'])
    for k in range(7):
        a=k*math.tau/7
        flank=[]
        for twist in [-.075,.075]:
            points=[]
            for z,r in [(.46,.026),(.49,.047),(.56,.076),(.60,.067),(.635,.022)]:
                x,y,h=shaft(z)
                points.append(mace.add_vert((x+r*math.cos(a+twist),y+r*math.sin(a+twist),h),joint))
            flank.append(points)
        mace.face(flank[0],steel,'74726c')
        mace.face(flank[1][::-1],steel,'565855')
        for j in range(5):
            n=(j+1)%5
            mace.face([flank[0][j],flank[1][j],flank[1][n],flank[0][n]],steel,'98978e')


def sun_shield(figure):
    joint='Forearm_L'
    shield=figure.part('Shield',joint)
    hide=figure.material('Gesso, oxblood and gilt',.80,dyed=True)
    # Convex heater shield. Six rings carry the rim, painted field and sunburst.
    count=32
    centre=Vector((.040,.349,1.07))
    def ring(scale,depth,shape=None):
        indices=[]
        for i in range(count):
            a=i*math.tau/count
            c,s=math.cos(a),math.sin(a)
            width=.233*(1-.56*max(0,-s)**2)
            h=max(-1,min(.78,s))
            radius=shape(i) if shape else scale
            indices.append(shield.add_vert(centre+Vector((width*c*radius,depth,.342*h*radius)),joint))
        return indices
    def band(one,two,col):
        for i in range(count):
            j=(i+1)%count
            shield.face([one[i],one[j],two[j],two[i]],hide,col)
    back=ring(1,0)
    shield.face(back[::-1],hide,'553b2d')
    edge=ring(1,.021);band(back,edge,'674e38')
    lip=ring(.974,.025);band(edge,lip,'ad9271')
    field=ring(.936,.030);band(lip,field,'793a30')
    sun=ring(1,.056,lambda i:.63 if i%2==0 else .24)
    band(field,sun,'a4997e')
    medallion=ring(.18,.068);band(sun,medallion,'a77a39')
    shield.face(medallion,hide,'be9754')


def longbow(figure, *, length, reflex, wood, quiver):
    joint = 'Hand_L'
    bow = figure.part('Bow',joint)
    tackle = figure.material('Bowstave, horn and leather',.84,dyed=True)
    grip = (.036,.275,.89)
    arc=[]
    for i in range(-20,21):
        t=i/20
        x=grip[0]-.18*t*t+reflex*t**8
        width=.020*(1-abs(t)**1.55)+.003
        arc.append(((x,grip[1],grip[2]+length*t/2),width,width*.68))
    _rod(bow,joint,tackle,arc,wood)
    string=figure.part('RestingString',joint)
    _rod(string,joint,tackle,[(arc[k][0],.0021,.0021) for k in [0,-1]],['bead90'],5)
    for p,name in [(arc[0][0],'LowerNock'),(arc[-1][0],'UpperNock'),(grip,'ArrowRest')]:
        x,y,z=p
        piece=figure.part(name,joint)
        _rod(piece,joint,tackle,[((x,y,z-.009),.006,.006),((x,y,z+.009),.006,.006)],['aa956c'],6)
    for i in range(-5,6):
        z=grip[2]+i*.011
        _rod(bow,joint,tackle,[((grip[0],grip[1],z-.004),.025,.020),
                              ((grip[0],grip[1],z+.004),.025,.020)],['5f4231','71553e'])
    bag=figure.part('ArrowSheaf','Chest')
    def spine(t):return (-.147-.045*t,-.14+.277*t,.96+.59*t)
    leather=['775039','864e3d','684334'] if quiver=='oxblood' else ['515337','666044','53523e']
    _rod(bag,'Chest',tackle,[(spine(t),r,r*.78) for t,r in [(0,.03),(.06,.046),(.86,.057),(.96,.064),(1,.062)]],leather,16)
    for i in range(7):
        a=i*math.tau/7
        def shaft(t):
            x,y,z=spine(t)
            return x+.023*math.cos(a),y+.032*math.sin(a),z
        top=1.25+(i%3)*.029
        _rod(bag,'Chest',tackle,[(shaft(1),.003,.003),(shaft(top),.003,.003)],wood,6)
        for k in range(3):
            x,y,z=shaft(top)
            feather=(x+.015*math.cos(k*math.tau/3),y+.015*math.sin(k*math.tau/3),z-.014)
            bag.face([bag.add_vert(p,'Chest') for p in [shaft(top-.13),shaft(top-.012),feather]],tackle,'bbb6a1')
