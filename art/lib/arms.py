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


def bearded_axe(figure):
    bone='Hand_R'
    axe=figure.part('Axe',bone)
    wood=figure.material('Oiled ash axe haft',.84,dyed=True)
    steel=figure.material('Forged axe iron',.54,dyed=True,metalness=.42)
    _rod(axe,bone,wood,[((x,-.274,z),r,r*.78) for x,z,r in [
        (.018,.66,.024),(.024,.72,.025),(.035,.90,.021),(.030,1.13,.022),(.006,1.40,.025),(.009,1.48,.027)]],['5e4330','86674b','735337'])
    outline=[(-.045,1.466),(.044,1.47),(.185,1.525),(.216,1.49),(.220,1.418),(.189,1.335),
             (.111,1.270),(.106,1.365),(.060,1.397),(-.043,1.405)]
    sides=[[axe.add_vert((x,-.274+s*(.024 if x<.14 else .004),z),bone) for x,z in outline] for s in (-1,1)]
    for side in sides: axe.face(side,steel,'747875')
    for i in range(len(outline)):
        j=(i+1)%len(outline)
        axe.face([sides[0][i],sides[0][j],sides[1][j],sides[1][i]],steel,'a2a39a')
    # Cant the haft out of the guarding forearm into the forward swing plane.
    axe.verts=[(.035+.88*(z-.90)+.475*(x-.035),y,.90+.475*(z-.90)-.88*(x-.035))
               for x,y,z in axe.verts]


def plank_shield(figure, *, field, design):
    joint='Forearm_L'
    shield=figure.part('Shield',joint)
    paint=figure.material('Painted oak and iron',.80,dyed=True)
    segments=48
    def ring(r,depth):
        return [shield.add_vert((.035+r*math.cos(i*math.tau/segments),.35+depth,1.07+r*math.sin(i*math.tau/segments)),joint) for i in range(segments)]
    def band(a,b,color):
        for i in range(segments):
            j=(i+1)%segments
            col=color(i) if callable(color) else color
            shield.face([a[i],a[j],b[j],b[i]],paint,col)
    rear=ring(.318,0);shield.face(rear[::-1],paint,'624c36')
    lip=ring(.318,.018);band(rear,lip,'584734')
    edge=ring(.298,.025);band(lip,edge,'967b58')
    mid=ring(.225,.031);band(edge,mid,field)
    line=ring(.213,.033);band(mid,line,'ab9670')
    boss=ring(.083,.040)
    band(line,boss,lambda i:'ac9271' if design=='schooled' and i%12<3 else field)
    rim=ring(.073,.048);band(boss,rim,'777875')
    for r,d in [(.063,.082),(.044,.102),(.019,.113)]:
        inner=ring(r,d);band(rim,inner,'636966');rim=inner
    shield.face(rim,paint,'838885')


def pilgrim_staff(figure, style, *, wood, accent):
    bone='Hand_R'
    staff=figure.part('Staff',bone)
    bark=figure.material('Carved staff and bindings',.85,dyed=True)
    ornament=figure.material('Staff finial',.61,dyed=True,metalness=.16)
    origin=Vector((.035,-.273,.90))
    def place(x,y,z):return origin+Vector((x,y,z))
    shaft=[(-.025,-.86,.018),(-.008,-.49,.021),(.006,-.16,.025),(0,.12,.024),
           (-.012,.49,.026),(.014,.72,.029),(.016,.80,.032)]
    _rod(staff,bone,bark,[(place(x,0,z),r,r*.9) for x,z,r in shaft],[wood,'715640',wood,'624b37'])
    for z in [-.065,-.04,-.015,.01,.035,.69,.72,.75]:
        _rod(staff,bone,bark,[(place(.008,0,z),.030,.030),(place(.008,0,z+.010),.030,.030)],['a38a61'])
    if style=='armillary':
        for tilt in [0,1.02,-1.02]:
            hoop=[]
            for i in range(33):
                a=math.tau*i/32
                hoop.append((place(.013+.094*math.cos(a)*math.cos(tilt),.094*math.cos(a)*math.sin(tilt),.885+.094*math.sin(a)),.007,.007))
            _rod(staff,bone,ornament,hoop,[accent],7)
        _rod(staff,bone,ornament,[(place(.013,0,z),r,r) for z,r in [(.857,.01),(.877,.028),(.899,.025),(.910,.008)]],['956241'],12)
    elif style=='rowan':
        for sign in [-1,1]:
            _rod(staff,bone,bark,[(place(.013,0,.76),.025,.020),(place(sign*.049,.01,.825),.016,.013),
                                 (place(sign*.085,.015,.91),.007,.006),(place(sign*.069,0,.948),.002,.002)],[wood])
        for x,y,z in [(-.031,0,.858),(0,.016,.86),(.024,0,.874),(-.009,-.014,.881)]:
            _rod(staff,bone,ornament,[(place(x,y,z-.018),.006,.006),(place(x,y,z),.018,.018),
                                      (place(x,y,z+.017),.006,.006)],[accent,'a05240'],9)
    else:
        _rod(staff,bone,ornament,[(place(.012,0,z),r,r*.70) for z,r in [(.776,.035),(.81,.062),(.925,.055),(.966,.025),(.98,.008)]],[accent,'687e7f','849294','637879'],6)
        for z in [.82,.85,.88]:
            _rod(staff,bone,bark,[(place(-.021,-.031,z-.010),.004,.004),(place(.020,-.042,z+.014),.004,.004)],['c2b9a1'],5)


def forged_blade(figure, style, *, length, width, grip):
    sword=style=='leaf'
    bone='Hand_R'
    mesh=figure.part('Sword' if sword else 'Dagger',bone)
    fittings=figure.material('Guard and leather grip',.72,dyed=True)
    steel=figure.material('Honed steel',.48,dyed=True,metalness=.52)
    grip_centre=Vector((.035,-.273,.90))
    def pos(x,y,z):
        # The palm points forward in the shared bind pose.
        along=z+.09
        return grip_centre+Vector((.94*along+.342*x,y,.342*along-.94*x))
    for low,high,r,color in [(-.207,-.182,.025,'92816a'),(-.182,-.018,.020,grip),(-.016,0,.032,'aa946f')]:
        _rod(mesh,bone,fittings,[(pos(0,0,low),r,r*.86),(pos(0,0,high),r,r*.86)],[color])
    if style=='rondel':
        for z in [-.19,-.014]:
            _rod(mesh,bone,fittings,[(pos(0,0,z-.006),.047,.047),(pos(0,0,z+.006),.047,.047)],['8b7961'],16)
    elif sword or style=='thorn':
        span=.11 if sword else .062
        _rod(mesh,bone,fittings,[(pos(-span,0,.007),.008,.009),(pos(0,0,-.010),.020,.018),
                                 (pos(span,0,.007),.008,.009)],['8f7955','a1906b'])
    if style=='seax': profile=[(0,-.8,.55),(.62,-.75,.82),(.73,-.68,1),(.98,.67,.70)]
    elif sword or style=='thorn': profile=[(0,-.73,.73),(.25,-.72,.72),(.57,-1,1),(.77,-.70,.70),(.999,-.02,.02)]
    else: profile=[(0,-.9,.9),(.15,-1,1),(.62,-.57,.57),(.99,-.025,.025)]
    rings=[]
    for z,l,r in profile:
        rings.append([mesh.add_vert(pos(x,y,z*length),bone) for x,y in [(l*width,0),(0,.006),(r*width,0),(0,-.006)]])
    for a,b in zip(rings,rings[1:]):
        for i in range(4):
            j=(i+1)%4;mesh.face([a[i],a[j],b[j],b[i]],steel,['a4aaac','7e898d','a1a7a9','728085'][i])
    mesh.face(rings[-1],steel,'9aa4a6')


def briar_shield(figure):
    joint='Forearm_L'
    shield=figure.part('Shield',joint)
    paint=figure.material('Green hide and antique brass',.79,dyed=True)
    outline=[(-.20,.23),(-.12,.27),(0,.29),(.12,.27),(.20,.23),(.224,.05),
             (.17,-.15),(.08,-.29),(0,-.37),(-.08,-.29),(-.17,-.15),(-.224,.05)]
    def loop(scale,depth):
        return [shield.add_vert((.04+x*scale,.35+depth,1.08+z*scale),joint) for x,z in outline]
    a=loop(1,0);shield.face(a[::-1],paint,'5b4330')
    for scale,depth,color in [(1,.021,'695437'),(.96,.027,'a08b59'),(.91,.032,'52472d'),(.19,.063,'4a5741')]:
        b=loop(scale,depth)
        for i in range(len(a)):
            j=(i+1)%len(a);shield.face([a[i],a[j],b[j],b[i]],paint,color)
        a=b
    shield.face(a,paint,'877747')
    for sign in [-1,1]:
        points=[(.04,.419,.81),(.04+sign*.08,.411,1.00),(.04+sign*.15,.400,1.16),(.04+sign*.10,.400,1.29)]
        _rod(shield,joint,paint,[(p,.006,.005) for p in points],['a08851'],6)
        for z,w in [(1.01,.08),(1.11,.12),(1.22,.135)]:
            _rod(shield,joint,paint,[((.04+sign*w,.409,z),.010,.006),
                                    ((.04+sign*(w-.037),.410,z+.047),.002,.002)],['ad9564'],5)


def antler_crook(figure):
    joint='Hand_R'
    mace=figure.part('Mace',joint)
    horn=figure.material('Antler and worked bronze',.74,dyed=True)
    def twig(points,col):
        _rod(mace,joint,horn,[((.035+.90*z+.436*x,-.274+y,.90+.436*z-.90*x),r,r*.84) for x,y,z,r in points],col)
    twig([(-.014,0,-.18,.018),(0,0,0,.022),(.012,0,.27,.026),(.035,0,.42,.032),(.013,0,.54,.021),(-.04,.01,.60,.006)],['75573b','8d714e','6e5039'])
    twig([(.022,0,.39,.025),(.088,.01,.46,.019),(.115,.02,.55,.009),(.109,.02,.59,.003)],['ac9778','bfa789'])
    twig([(.039,0,.47,.022),(.067,-.02,.55,.011),(.054,-.02,.60,.003)],['b5a080','c0ac8c'])
    for z in [-.10,-.067,.27,.30,.33]:
        twig([(.009,0,z,.027),(.009,0,z+.013,.027)],['ad8c54'])
