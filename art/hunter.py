"""Rebuild Hroth's Hunter, including his short hunting bow and back quiver."""
import math
import sys
from pathlib import Path

ART = Path(__file__).resolve().parent
sys.path.insert(0, str(ART))
from lib.fitted import Costume

hunter = Costume(ART/'textures/hunter.jpg', front=118, back=337, side=511,
                 crown=3, sole=410, height=1.84)
cloth = hunter.material('Wolfskin and quilted linen', .91)
skin = hunter.material('Wool cap and weathered skin', .82)
hide = hunter.material('Oiled hide and wool wraps', .87)
tackle = hunter.material('Horn, ash and sinew', .80, dyed=True)

head = hunter.part('WoolCap', 'Head')
hunter.head(head, [
    (3,115,122,502,518),(7,109,128,497,527),(13,104,133,492,533),
    (23,100,138,491,538),(28,99,139,492,537),(32,101,137,493,539),
    (36,101,137,494,541),(40,102,136,494,543),(44,103,134,496,540),
    (49,105,133,499,538),(55,109,130,501,535),(63,108,129,501,524),
], skin, nose_z=1.67)

body = hunter.part('QuiltedCoat')
hunter.tunic(body, [
    (54,111,127,500,524),(59,102,136,489,526),(66,88,147,479,531),
    (75,75,158,476,536),(87,68,164,474,541),(105,72,161,475,544),
    (120,76,160,479,546),(143,79,156,479,548),(157,76,157,480,548),
    (165,74,161,478,548),(177,69,163,476,552),(198,64,170,475,555),
    (216,60,173,474,556),(223,61,172,475,555),(225,70,169,479,551),
    (242,64,174,478,556),(257,62,177,477,555),(260,64,174,479,552),
], cloth)
arms = hunter.part('Bracers')
hunter.limbs(arms, [
    (77,76,90,491,511),(84,65,91,482,516),(98,57,88,480,522),
    (113,49,81,484,527),(124,44,75,488,531),(129,47,73,490,529),
    (140,42,69,493,528),(154,35,65,495,529),(158,32,57,497,526),
    (163,30,56,497,530),(182,26,48,501,532),(197,23,43,508,535),
    (201,24,42,508,534),(212,22,43,513,540),(224,24,43,518,542),
    (234,27,38,521,541),(239,33,38,524,539),
], hide)
legs = hunter.part('Gaiters')
hunter.limbs(legs, [
    (238,69,110,486,532),(256,68,111,485,535),(269,66,106,486,536),
    (288,63,102,489,535),(303,64,96,488,532),(312,62,94,486,531),
    (317,64,94,484,529),(330,62,91,483,523),(350,62,87,482,517),
    (367,61,84,484,517),(378,60,83,484,521),(387,57,82,487,529),
    (401,52,81,486,546),(408,51,80,487,551),(410,52,79,488,549),
], hide, legs=True)


def stave(part, rings, joint, colours, sides=8):
    part.tube([(p,r,s,joint) for p,r,s in rings],tackle,sides,
              paint=lambda i,k:(tackle,colours[k % len(colours)]))


bow = hunter.part('Bow','Hand_L')
grip = (.036,.275,.888)
arc = []
for j in range(-16,17):
    t = j/16
    x = grip[0] - .162*t*t + .024*t**8
    z = grip[2] + t*.71
    width = .016*(1-abs(t)**1.5) + .004
    arc.append(((x,grip[1],z), width, width*.75))
stave(bow,arc,'Hand_L',['7f6041','64452f','725439','a08252'])
# The renderer connects these two nocks to the fingers during an active draw.
string = hunter.part('RestingString','Hand_L')
stave(string,[(arc[i][0],.0021,.0021) for i in (0,-1)],'Hand_L',['cab997'],5)
for endpoint,name in [(arc[0][0],'LowerNock'),(arc[-1][0],'UpperNock'),(grip,'ArrowRest')]:
    marker = hunter.part(name,'Hand_L')
    x,y,z = endpoint
    stave(marker,[((x,y,z-.007),.005,.005),((x,y,z+.007),.005,.005)],
          'Hand_L',['92734d','b9a17d'],6)
for j in range(10):
    z = grip[2] + (j-4.5)*.012
    stave(bow,[((grip[0],grip[1],z-.004),.024,.020),
               ((grip[0],grip[1],z+.004),.024,.020)],'Hand_L',['52402d','664b35'])

quiver = hunter.part('HuntingQuiver','Chest')
def pocket(t):
    return (-.142-.050*t,-.141+.292*t,.93+.61*t)
stave(quiver,[(pocket(t),r,r*.73) for t,r in [(0,.035),(.07,.047),(.91,.056),(.95,.062),(1,.061)]],
      'Chest',['523e32','70523b','5c4637','71563d'],14)
for j in range(6):
    angle = j*math.tau/6
    lateral, depth = .030*math.cos(angle), .024*math.sin(angle)
    def arrow(t):
        x,y,z = pocket(t)
        return x+depth,y+lateral,z
    end = 1.25+.025*(j%3)
    stave(quiver,[(arrow(1),.003,.003),(arrow(end),.003,.003)],'Chest',['9a7046'],6)
    for k in range(3):
        a = k*math.tau/3
        lower, upper = arrow(end-.095),arrow(end-.012)
        tip=(upper[0]+.012*math.cos(a),upper[1]+.012*math.sin(a),upper[2]-.008)
        quiver.face([quiver.add_vert(p,'Chest') for p in [lower,upper,tip]],tackle,'b4a696')

hunter.save(ART.parent / 'src/assets/hunter.glb')
