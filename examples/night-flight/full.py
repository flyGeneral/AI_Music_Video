"""夜航 • full-length animated cut. Run with Python 3, Pillow, NumPy and FFmpeg."""
from math import sin, cos, pi, exp, atan2
from functools import lru_cache
from pathlib import Path
import subprocess
import random
import os
import sys

from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
import render as r

W,H = 1920,1080
FPS=24
S=1.5
DURATION=r.plan['audio_duration_ms']/1000
N=int(DURATION*FPS+.99999)
ROOT=r.ROOT
OUT=ROOT/'夜航-乌托邦.mp4'
ink='#14223c'
sun='#ffe5a5'
red='#d23937'
blue='#305578'
paper='#faebc9'
skin='#ffbb8a'
shade='#c96a54'
ease=r.ease

def ramp(t,a,b):
    return ease((t-a)/(b-a))

def mix(a,b,p):
    return tuple(round(int(a[i:i+2],16)*(1-p)+int(b[i:i+2],16)*p) for i in (1,3,5))

@lru_cache(maxsize=400)
def curve(points):
    result=[points[0]]
    for pt in points[1:]:
        if len(pt)==2:
            result.append(pt)
        else:
            x,y=result[-1]
            a,b,c,d=pt
            for j in range(1,14):
                u=j/13
                result.append(((1-u)**2*x+2*u*(1-u)*a+u*u*c,(1-u)**2*y+2*u*(1-u)*b+u*u*d))
    return result

class Pen:
    def __init__(self,im,x=0,y=0,z=1,flip=1,angle=0):
        self.im=im
        self.d=ImageDraw.Draw(im,'RGBA')
        self.x,self.y,self.z,self.f,self.a=x,y,z,flip,angle
        self.c=z*cos(angle)
        self.s=z*sin(angle)

    def xy(self,x,y):
        return self.x+self.f*x*self.c-y*self.s, self.y+self.f*x*self.s+y*self.c

    def at(self,x,y,z=1,flip=1,angle=0):
        return Pen(self.im,*self.xy(x,y),self.z*z,self.f*flip,self.a+self.f*angle)

    def pts(self,points):
        return [(int(x*S),int(y*S)) for x,y in (self.xy(*pt) for pt in points)]

    def poly(self,color,*points):
        self.d.polygon(self.pts(curve(points)),color)

    def line(self,color,w,*points):
        self.d.line(self.pts(curve(points)),color,max(1,round(w*self.z*S)),joint='curve')

    def box(self,x,y,w,h,col):
        self.poly(col,(x,y),(x+w,y),(x+w,y+h),(x,y+h))

    def dot(self,x,y,rad,col,ry=None):
        ry=rad if ry is None else ry
        if abs(self.a)>.01 and rad!=ry:
            self.poly(col,*[(x+rad*cos(j*pi/16),y+ry*sin(j*pi/16)) for j in range(32)])
            return
        a,b=self.xy(x,y)
        self.d.ellipse(((a-rad*self.z)*S,(b-ry*self.z)*S,(a+rad*self.z)*S,(b+ry*self.z)*S),col)

    def glow(self,x,y,rad,col,alpha):
        a,b=self.xy(x,y)
        r.light(self.im,a*S,b*S,rad*self.z*S,col,alpha)

def back(c):
    return Image.new('RGB',(W,H),c)

@lru_cache(maxsize=10)
def wash(a,b):
    return r.gradient(W,H,[(0,a),(H,b)])

def backdrop(a,b):
    return wash(a,b).copy()

def person(g,t,girl=False,look=0,joy=0,breeze=0):
    """Profile, pivot at the collar. Local positive x is the line of sight."""
    g=g.at(0,2*sin(2.25*t))
    coat,mid,lit=('#7a2636','#b53c3e','#eb6249') if girl else ('#112241','#1e4465','#316582')
    hair='#291e34' if girl else '#101b33'
    rim='#97504b' if girl else '#435476'
    if girl:
        a=10*sin(3*t)+breeze*42
        g.poly(hair,(-102,-168),(-120,-50,-146-a,15),(-185-a,64,-117-a,110),(-12,100),(7,-111))
        g.line(rim,2,(-114,-96),(-125,-12,-154-a,34),(-166-a,65,-154-a,83))
    g.poly(coat,(-160,357),(-154,80,-124,48),(-99,21,-54,1),(34,-4),(89,37,102,140),(120,350))
    g.poly(mid,(-98,350),(-116,111,-85,66),(-72,33,-28,14),(34,7),(83,40,97,130),(114,350))
    g.poly(lit,(5,22),(48,23,67,55),(89,91,94,151),(80,103,60,84),(40,83))
    g.poly(shade,(-53,-81),(-50,-21),(-61,7),(-5,46),(32,12),(15,-67))
    g.poly(skin,(9,-55),(18,-20),(25,6),(2,26),(-19,-22))
    # jaw and cheek
    h=g.at(-12,-40,1,1,.10+look+.011*sin(t*2.5))
    h.poly(skin,(-77,-133),(-53,-216,67,-172),(120,-148,102,-83),(99,-75),(117,-48),(104,-43),(104,-35),(96,-28),(102,-23),(93,-2,88,4),(84,10,64,8),(7,-10,-35,-47),(-71,-64))
    h.poly(shade,(-51,-93),(-28,-92),(7,-37,62,1),(77,9),(4,-10,-44,-48))
    h.line('#ffdfa4',3,(104,-86),(100,-75),(117,-48),(104,-43))
    h.line('#9c473b',2.3,(99,-30),(88,-29,84-joy*6,-30-joy*9))
    h.dot(54,-49,15,(247,115,95,66),6)
    blink=(t+(1.86 if girl else 0))%3.81
    closed=blink<.135 or joy>.72
    if not closed:
        h.poly('#fff1c7',(58,-78),(70,-91,88,-77),(85,-66,66,-71))
        h.dot(78,-76,6,ink,8)
        h.dot(80,-79,1.8,'#ffffff')
    h.line(hair,3.5,(52,-81),(66,-92 if not closed else -66,89,-77))
    h.line(hair,3,(49,-102+6*joy),(59,-109,84,-98+2*joy))
    if girl:
        h.poly(hair,(-106,-39),(-150,-215,-28,-227),(69,-247,109,-169),(124,-139,111,-94),(81,-112,65,-147),(66,-133,90,-110),(45,-119,24,-160),(16,-98,-13,-67),(5,-17,-7,11),(-50,-35),(-64,27,-124,53))
        h.poly(rim,(-109,-150),(-53,-239,51,-204),(7,-217,-32,-178),(-8,-197,30,-191),(-49,-178,-103,-142))
        h.line('#e88554',3,(-19,-224),(94,-236,112,-142))
        h.line(hair,2,(16,-138),(-1,-23,20,12))
        h.line('#f3af65',5,(-63,-119),(-29,-135))
        h.line('#f3af65',3,(-62,-110),(-31,-125))
    else:
        h.poly(hair,(-71,-5),(-112,-32),(-99,-46),(-127,-69),(-115,-84),(-144,-160,-77,-201),(-93,-219),(-56,-218),(-44,-239),(-22,-220),(58,-252,96,-194),(130,-174),(116,-171),(143,-136),(110,-137),(116,-104),(80,-130),(83,-112),(53,-141),(35,-98),(29,-124),(8,-91),(4,-57),(-25,-76))
        h.poly(rim,(-114,-132),(-62,-224,39,-207),(15,-201),(-15,-182),(-5,-200),(-45,-179),(-42,-193))
        h.line('#ae7e63',3,(11,-222),(78,-228,97,-193),(127,-174))
    h.dot(-12,-66,17,skin,23)
    h.line(shade,3,(-23,-71),(-16,-87,-4,-64),(-12,-56))
    if girl:
        h.dot(-12,-46,5,sun)
        h.line(sun,1,(-12,-43),(-11,-30))
        h.dot(-11,-29,3,sun)
    # collar
    g.poly(lit,(-67,-20),(7,23),(33,-3),(54,20),(24,68),(-76,10))
    g.poly(coat,(-66,-11),(8,28),(-8,61),(-79,15))
    g.line('#edb781' if girl else '#6496a8',2,(9,30),(19,192))
    for j in range(3):
        g.dot(13+3*j,69+j*43,3,sun)
    g.poly(mid,(-122,190),(-128,52,-72,56),(-22,53,-24,192))
    g.line(lit,3,(-119,122),(-117,72,-85,64))

def sleeve(g,girl=False):
    g.poly('#922834' if girl else '#142b4d',(-1540,-88),(-155,-60),(-100,-40),(-101,49),(-1510,118))
    g.poly('#cf4a40' if girl else '#24577c',(-1540,-87),(-104,-54),(-92,24),(-300,33),(-1410,80),(-1540,80))
    g.box(-147,-52,47,99,'#ef7653' if girl else '#4c849a')
    g.line(sun,2,(-143,-42),(-104,-39))
    g.dot(-122,24,5,sun)

def rubber(g):
    g.box(-64,-25,129,58,'#94444b')
    g.box(-64,-31,129,52,'#f99f87')
    g.box(-27,-32,71,65,ink)
    g.box(-27,-32,71,54,'#3c7390')
    g.box(-20,-32,7,54,sun)
    g.line('#fabd89',2,(-62,-30),(62,-30))

def pencil(g,col=red,length=320):
    g.poly('#dd975a',(0,0),(-35,-10),(-35,10))
    g.poly(col,(0,0),(-14,-4),(-14,4))
    g.box(-length,-10,length-32,20,col)
    g.box(-length,-7,length-32,4,(255,239,180,148))
    g.box(-length,-10,9,20,sun)

def grip(g,tool='pen',girl=False,length=320):
    # The nib / leading edge of the eraser is the attachment point.
    h=g.at(-118,-43,.92)
    h.poly(shade,(-164,-43),(-75,-38),(-8,-60),(62,-34),(97,14),(66,53),(-10,72),(-90,38),(-167,40))
    h.poly(skin,(-164,-48),(-84,-44),(-24,-75),(20,-82,56,-48),(90,-5),(44,27),(-41,48),(-96,15),(-166,29))
    sleeve(h,girl)
    if tool=='rubber':
        rubber(g.at(-40,-15,.92,1,.12))
    else:
        pencil(g.at(0,0,1,1,.66),red if girl else ink,length)
    h.poly(shade,(-24,-62),(29,-86,60,-51),(101,-14),(109,10,82,11),(34,-16),(17,14))
    h.poly(skin,(-21,-65),(29,-89,61,-57),(102,-18),(112,1,92,5),(44,-24),(3,-7))
    h.poly('#ffcd97',(-76,-6),(-8,-15,45,-4),(97,4),(110,16,89,27),(30,26),(7,52),(-53,37))
    h.line(shade,2,(43,26),(22,26),(0,43))
    h.dot(78,12,12,'#ffe0b4',7)

def reach(g,girl=False):
    g.poly(shade,(-180,-26),(-87,-40),(-23,-86),(0,-91,2,-71),(-19,-30),(80,-60),(93,-57,87,-42),(51,9),(10,48),(-112,38),(-177,56))
    g.poly(skin,(-177,-36),(-90,-42),(-28,-86),(-2,-96,0,-73),(-27,-31),(-10,-22),(90,-58),(112,-54,95,-37),(27,6),(-5,33),(-170,35))
    for j in range(3):
        g.line(skin,17,(-18,13+j*8),(32-j*9,10+j*14),(91-14*j,-21+17*j))
    sleeve(g,girl)

@lru_cache(maxsize=12)
def bg(kind,p=0):
    im=r.city(p/40,kind=='bay').resize((W,H),Image.Resampling.BICUBIC)
    if kind=='day':
        im=Image.blend(im,wash((91,172,202),(255,206,142)),.70)
        r.light(im,850,380,780,(255,234,157),.97)
    return im

def studio(t,day=False,together=False,shift=0):
    im=bg('day' if day else 'room').copy()
    g=Pen(im)
    beam='#744339' if day else '#101a31'
    for x in [0,310,926,1258]:
        g.box(x,0,22,550,beam)
        g.box(x+22,0,4,550,'#b3784b')
    g.box(0,105,1280,16,beam)
    for side in [0,1]:
        h=g.at(1280*side,0,1,1-2*side)
        for i in range(6):
            h.poly(['#512638','#823238','#b34638'][i%3],(i*29,0),(12*i,344),(i*24,620),(i*24+33,620),(i*12+19,344),(i*29+37,0))
        h.box(0,330,99,13,'#c47c42')
    g.box(0,466,1280,254,beam)
    g.box(0,466,1280,9,'#e7a269')
    bob=sin(t*2.4)
    def chair(h):
        h.line('#371f30',31,(-164,344),(-164,-61),(-160,-79,-138,-79),(-91,-79),(-91,287))
        h.line('#c46d3c',5,(-171,100),(-171,-66),(-168,-85,-137,-85),(-97,-85))
        h.box(-155,-34,57,14,'#a2543c')
        h.box(-165,254,268,39,'#813631')
        h.box(-159,253,264,8,'#ca7842')
    chair(g.at(315,339))
    chair(g.at(968+shift,339,1,-1))
    smile=ramp(t,20.4,22.3)*(1-ramp(t,28.6,30)) if t<40 else ramp(t,214,217)*.62
    person(g.at(322,363,.90),t,False,.16+.04*bob-smile*.25,smile)
    if together:
        person(g.at(965,383+smile*19,.91,-1),t,True,.21+.04*bob-smile*.14,smile)
    else:
        if t<47 or 194<=t<198.3:pencil(g.at(1002+shift,582,.8,1,.04),red,125)
    g.box(278,509,709,54,'#532939')
    g.box(278,508,709,12,'#d98850')
    g.box(329,562,41,170,'#411f2d')
    g.box(881,562,41,170,'#411f2d')
    g.poly(paper,(378,485),(859,485),(912,507),(345,507))
    def arm(h,girl):
        h.line('#912638' if girl else '#132942',83,(-61,-62),(-37,-3),(90,-1))
        h.line('#c84339' if girl else '#264e70',66,(-64,-70),(-37,-12),(90,-10))
        h.line(skin,29,(90,-9),(138,-14),(176,1))
        h.line('#ffca92',10,(141,-19),(164,-16),(191,1))
        h.box(64,-42,33,62,'#f6714a' if girl else '#537d90')
        pencil(h.at(184,2,.57,1,1.14+.08*bob),red if girl else ink,163 if girl else 228)
    arm(g.at(329,492),False)
    if together:
        arm(g.at(944,492,1,-1),True)
    # Brass anglepoise lamp and pools of light.
    on=ramp(t,214,214.7) if t>=214 else 0
    for flip in [1,-1]:
        h=g.at(506 if flip==1 else 763,481,.67,flip)
        lit=on if flip==-1 else 1
        h.line(ink,11,(0,0),(-43,-148),(32,-264),(60,-244))
        h.line('#ba7442',3,(5,0),(-38,-148),(37,-264),(65,-244))
        h.dot(-43,-148,11,'#d89953')
        h.dot(0,0,49,ink,9)
        h.poly('#244459',(43,-255),(75,-261),(152,-213),(44,-179))
        h.line('#dc965b',4,(43,-179),(153,-214))
        h.dot(100,-197,18,sun if lit else blue,9)
        if lit:
            h.poly((255,202,96,int(40*lit)),(43,-179),(153,-212),(300,13),(-22,13))
            h.glow(116,-163,200,(255,191,83),.53*lit)
    g.box(0,662,1280,69,(11,18,35,248))
    g.box(0,660,1280,3,(246,157,97,110))
    return im

def foot(g,girl):
    c='#a33439' if girl else '#233a5c'
    g.poly('#341d30' if girl else ink,(-237,-531),(-70,-531),(-135,-103),(-245,-105))
    g.poly('#6b2c40' if girl else '#2f4667',(-138,-530),(-91,-529),(-150,-122),(-185,-122))
    g.box(-229,-163,85,90,'#ffdfaa')
    g.box(-229,-147,85,9,c)
    g.poly('#472437',(-250,-101),(-123,-109),(-69,-65),(-4,-58,0,-19),(0,0),(-253,0))
    g.poly(c,(-247,-109),(-213,-127,-170,-99),(-113,-125),(-68,-72),(-4,-61,0,-20),(-249,-20))
    g.poly('#ffdeac',(-80,-68),(-8,-62,0,-22),(-95,-22))
    g.box(-251,-26,253,19,'#fff0c5')
    g.box(-251,-10,252,6,'#b67751')
    g.line('#f6a35c',4,(-242,-35),(-188,-39),(-122,-78))
    for k in range(3):
        g.line(paper,6,(-145+k*14,-82+k*10),(-119+k*14,-99+k*10))
    g.dot(-197,-76,17,paper)
    g.dot(-197,-76,11,c)

def floor(t):
    day=t<30
    end=t>=225
    im=backdrop((124,55,44) if day else (17,26,51),(255,178,93) if day else (171,77,55))
    g=Pen(im)
    g.box(0,415,1280,307,'#b5633b' if day else '#67303a')
    for k in range(-5,6):
        g.line('#381e31',4,(640+k*78,415),(640+k*309,730))
    g.poly((255,190,104,85),(160,415),(850,415),(1160,720),(382,720))
    g.glow(661,422,548,(255,172,74),.75)
    g.box(0,-80,1280,150,'#2f1d30')
    g.box(0,69,1280,6,'#c67b4d')
    y=462 if end else 488+5*sin(t*6)
    g.box(576,0,128,y,'#49212d')
    g.box(591,69,92,y-69,'#853a30')
    g.box(591,69,12,y-69,'#bc5e39')
    g.dot(640,119,9,'#f3ae63')
    g.dot(640,519,174,(30,14,36,103),19)
    if end:
        q=ramp(t,225.2,226.8)
        x=90+550*q
        rubber(g.at(x,493))
        if t<227.94:
            reach(g.at(x-124-1025*ramp(t,226.9,227.9),480,.81),False)
    touch=ramp(t,23,24.7) if day else (ramp(t,227.9,229.53) if end else 1)
    dx=128*(1-touch)
    away=ramp(t,45.1,46.84) if 44<t<47 else 0
    for side in (1,-1):
        x=640-side*(dx+1+(485*away if side==-1 else 0))
        g.dot(x-side*170,615,229,(28,14,30,120),22)
        foot(g.at(x,609-27*sin(away*pi)*(side==-1),1,side),side==-1)
    return im

def portrait(t,girl,look,joy=0,day=False,wind=0):
    im=bg('day' if day else 'bay').filter(ImageFilter.BoxBlur(7))
    g=Pen(im)
    h=g.at(1280 if girl else 0,0,1,-1 if girl else 1)
    h.box(0,0,162,720,ink)
    h.box(168,0,11,720,'#985145')
    h.box(1050,0,35,720,'#0e213c')
    h.box(0,621,1280,99,'#12243b')
    h.box(0,620,1280,8,'#965144')
    h.glow(755,315,500,(255,170,74),.27)
    person(h.at(468,617,1.92),t,girl,look,joy,wind)
    return im

def bloom(g,p=1,color=red):
    for i in range(5):
        h=g.at(0,0,1,1,i*2*pi/5-.26)
        q=max(0,min(1,p*5-i))
        if not q: continue
        line=curve(((0,-4),(-81,-111,-7,-116),(62,-109,7,-3)))
        h.line(color,7,*line[:max(2,int(q*len(line)))])
        if q>.7:
            h.line(color,2,(0,-5),(-23,-57,-14,-78))
    if p>.92:
        g.dot(0,0,23,'#952437')
        g.dot(0,0,16,'#ffb442')
        g.dot(-4,-4,5,sun)

def path(u,bend):
    v=max(0,1-((u-646)/267)**2)
    return 370-bend*178*v*v+4*sin(u*.36)*exp(-((u-807)/17)**2)

def littlechair(g):
    for x in [-48,43]:
        g.line(ink,5,(x,0),(x,69))
    g.line(ink,7,(-48,0),(-52,-90),(44,-90),(44,0),(-48,0))
    for y in [-62,-44,-26]:
        g.line(ink,3,(-44,y),(37,y))

def bridge(g,bend=0,draw=1,missing=0,col=ink):
    for x in [205,1075]:
        g.poly(col,(x-14,428),(x-6,146),(x+5,146),(x+14,428))
        g.dot(x,145,7,red)
        for d in [1,-1]:
            for k in range(1,7):
                u=x+d*k*31
                g.line(col,1.8,(x,153+14*k),(u,path(u,bend)-14))
    for i in [-14,14]:
        for a,b in [(0,640-missing),(640+missing,1280)]:
            b=min(b,int(1280*draw))
            if b<=a: continue
            pts=[(u,path(u,bend)+i) for u in range(int(a),int(b)+1,4)]
            if len(pts)>1:g.line(col,4,*pts)
    for u in range(0,int(1267*draw),34):
        if abs(u-640)>missing:g.line(col,2,(u,path(u,bend)),(u+14,path(u+14,bend)))

@lru_cache(maxsize=1)
def chart():
    im=backdrop((255,242,206),(231,193,148))
    g=Pen(im)
    rng=random.Random(37)
    for i in range(50):
        g.line((182,120,71,37),1,(30*i,0),(30*i,720))
        g.line((182,120,71,37),1,(0,30*i),(1280,30*i))
    for f in [1,-1]:
        h=g.at(0 if f==1 else 1280,0,1,f)
        for x in range(-10,350,42):
            y=rng.randint(60,218)+max(0,x-140)
            h.box(x,y,32,330-y if y<330 else 0,(69,100,106,51))
            for k in range(y,317,16):
                h.line((56,73,92,90),2,(x+4,k),(x+18,k))
        for k in range(6):
            h.line((69,104,115,88),2,(0,432+12*k),(146,412+12*k),(293,445+12*k),(430,441+12*k))
        for k in range(18):
            x=rng.randrange(366)
            y=rng.randrange(530,715)
            h.box(x,y,61,32,(94,92,90,45))
    for x in range(392,924,30):
        y=563+rng.randrange(64)
        g.line('#b69679',1,(x,y),(x+24,y))
    return im

def flower_tip(p):
    j=min(4,int(5*p))
    q=p*5-j
    a=-.26+j*2*pi/5
    u,v=curve(((0,-4),(-81,-111,-7,-116),(62,-109,7,-3)))[min(26,int(q*26))]
    return u*cos(a)-v*sin(a),v*cos(a)+u*sin(a)

def closeup(t):
    im=chart().copy()
    g=Pen(im)
    if t<7:
        q=ramp(t,0,2.31)
        x=55+811*q
        bridge(g,draw=0)
        g.line(ink,5,*[(i,363+20*sin(i*.14)*exp(-((i-768)/26)**2)*(1-ramp(t,4,5.1))) for i in range(0,int(x)+2,2)])
        if t<2.8:
            grip(g.at(x,363+20*sin(x*.14)*exp(-((x-768)/26)**2)-500*ramp(t,2.33,2.8),1,-1))
        else:
            grip(g.at(754+66*sin(t*14)+598*(1-ramp(t,2.8,3.74)+ramp(t,5.14,6.28)),353,1,-1),'rubber')
    elif 30<=t<45:
        start,end=next((a,b) for a,b in [(30,35.2),(35.2,39.6),(39.6,42.8),(42.8,45)] if a<=t<b)
        q=(t-start)/(end-start)
        x=626+(start-30)*7
        y=414+sin(start)*32
        draw=ramp(q,0,.43)
        erase=ramp(q,.57,.84)
        bridge(g)
        bloom(g.at(x,y,1-erase),draw) if erase<1 else None
        u,v=flower_tip(draw)
        grip(g.at(x+u+796*ramp(q,.4,.64),y+v,1,-1),'pen',True,330-(start-30)*15)
        grip(g.at(x+81*sin(q*39)-824*(1-ramp(q,.34,.59)+ramp(q,.85,1)),y-52*sin(q*27)),'rubber')
        g.box(0,0,1280,720,(70,35,63,int((start-30)*5)))
    elif 47<=t<54.9:
        bridge(g,draw=ramp(t,47,51))
        if t<51:
            grip(g.at(1280*ramp(t,47,51),370,1,-1))
        else:
            q=ramp(t,51,53.7)
            littlechair(g.at(655,303,.2+.56*q))
            grip(g.at(655+42*sin(q*19)+815*ramp(t,53.6,54.9),296+34*cos(q*13),1,-1))
    elif 127<=t<145:
        gap=271*ramp(t,138,144.6)
        bridge(g,missing=gap)
        bloom(g.at(640,370,ramp(t,127,129.8)))
        if t>=135:
            q=ramp(t,135,138)
            x=646+min(184,gap)*sin(6*t)-812*(1-q+ramp(t,144,145))
            grip(g.at(x,373+18*sin(t*19)),'rubber')
            for i in range(32):
                n=(t*2.5+i*.13)%1
                g.dot(x+81+116*n,365+51*cos(i*32)*n**.5+50*n*n,3,'#b98c72')
    elif 145<=t<155:
        bloom(g.at(640,370))
        q=ramp(t,146.2,153.2)
        bridge(g,1,draw=(375+542*q)/1280)
        g.line(ink,4,(917,356),(1280,356))
        g.line(ink,4,(917,384),(1280,384))
        for i in range(918,1260,34):
            g.line(ink,2,(i,370),(i+14,370))
        x=375+542*q
        grip(g.at(x,path(x,1)+14+565*(1-ramp(t,145,146.3)+ramp(t,153,154.8)),1,-1))
    else:
        bridge(g,1)
        q=ramp(t,216.6,220.75)
        u,v=flower_tip(q)
        if q:bloom(g.at(650,280),q)
        grip(g.at(650+u+812*(1-ramp(t,216.4,216.95)),280+v-47*ramp(t,220.8,221.46),1,-1),'pen',True,285)
        grip(g.at(309+166*ramp(t,221,222.76),562-174*ramp(t,221,222.76)+542*(1-ramp(t,220.91,221.86)+ramp(t,224,224.95))),'rubber')
    return im

def rain(g,t):
    rng=random.Random(51)
    for _ in range(196):
        x=(rng.randrange(1280)-88*t)%1280
        y=(rng.randrange(720)+rng.randint(250,410)*t)%720
        g.line((208,226,247,57),1,(x,y),(x-3,y+13))

def plane(g,x,y,size,a,red,roll,way=1):
    # Reuse the folded wing geometry from the study, with independent heading.
    if way==1 and not red or way==-1 and red:
        r.plane(g.im,S*x,S*y,S*size,a,red,roll)
    else:
        h=g.at(x,y,size,way,a*way)
        tip=(.58,0)
        far=(-.49,-.30-.13*roll)
        near=(-.39,.18+.13*roll)
        ridge=(-.24,.23)
        fold=(-.23,-.015)
        h.poly('#ff9060',far,tip,fold)
        h.poly('#862435',fold,ridge,tip)
        h.poly('#ee3d38',near,tip,ridge)
        h.poly('#ff583a',near,tip,fold)
        h.line('#ffdb96',.009,far,tip,near)

def boat(g,t):
    g.poly('#0d2139',(-420,0),(-342,102),(351,102),(413,12))
    g.poly('#b13d39',(-384,51),(-341,106),(351,106),(383,60))
    g.line('#ffbb74',5,(-421,0),(411,12))
    g.box(-365,-114,725,118,'#f2bf82')
    g.box(-324,-175,612,67,'#274064')
    g.box(-286,-227,155,52,'#dda66c')
    g.box(-276,-219,127,30,blue)
    g.box(-127,-188,465,12,'#fbb260')
    g.box(79,-257,39,78,red)
    g.box(79,-259,39,14,ink)
    g.line(ink,5,(-54,-282),(-54,-175))
    g.line('#f6c477',2,(-309,-173),(-54,-282),(286,-175))
    for i in range(11):
        x=-351+i*64
        g.box(x,-97,49,72,ink)
        g.box(x+5,-92,39,58,'#ffa450' if i%4 else '#de6543')
        g.box(x+5,-92,39,32,'#ffdf8c')
        if i%3:
            g.dot(x+26,-63,7,ink)
            g.dot(x+25,-39,13,ink,19)
    for i in range(13):
        g.box(-314+i*46,-163,31,41,'#ffce78' if i%3 else ink)
    g.dot(-54,-282,5,sun)
    g.glow(-54,-282,95,(255,184,63),.75)
    for i in range(42):
        x=-399+(i*133+91*t)%1143
        y=97+12*sin(i*33+t*4)+i*.84
        g.line('#72b7c8' if i%3 else '#fbc574',2.5,(x,y),(x+30+i,y+sin(i)*6))
    for j in range(12):
        for i in range(9):
            x=-336+60*j+sin(t*4+i*18+j)*14
            y=120+i*12+5*sin(4*j+6*t)
            g.line((248,157,80,134),3,(x,y),(x+20+sin(i)*14,y))

def passage(t):
    q=ramp(t,64,74) if t<80 else ramp(t,177,183)
    im=bg('bay',int(q*20)).copy()
    g=Pen(im)
    for i in range(56):
        x=(140*i+t*34)%1280
        y=476+i*4.3+sin(i*2+t*2)*4
        g.line((251,202,140,104),1,(x,y),(x+15,y))
    if t<80:
        boat(g.at(1008-748*q,528+6*sin(t*3),.78+.18*q,1,.014*sin(t*1.9)),t)
        v=(t-64)/10
        plane(g,-94+1530*v,154+279*sin(v*pi)+26*sin(4*pi*v),128+84*sin(v*pi),.46*cos(pi*v),False,sin(7*v))
    else:
        boat(g.at(1154-q*1093,509+8*sin(t*3),.91-.18*q,1,.017*sin(t*2)),t)
    rain(g,t)
    return im

@lru_cache(maxsize=4)
def message_font(size):
    paths=[os.environ.get('MV_FONT',''),'/System/Library/Fonts/Supplemental/Songti.ttc',
           '/System/Library/Fonts/Hiragino Sans GB.ttc','/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc']
    return ImageFont.truetype(next(p for p in paths if p and Path(p).is_file()),size)

def note(t,kind,p=1):
    im=bg('bay' if kind=='deck' else 'room').filter(ImageFilter.BoxBlur(14))
    g=Pen(im)
    g.glow(676,349,560,(255,189,83),.42)
    warm=kind not in ['invite','fold']
    sheet='#b82d36' if warm else '#f5e6c8'
    col='#ffd992' if warm else ink
    yy=7*sin(t*2)+192*(1-p)
    h=g.at(640,360+yy,.68+.32*p)
    h.box(-417,-271,856,574,(8,11,31,106))
    h.box(-426,-286,852,572,sheet)
    h.poly((255,206,140,34),(-426,-286),(-426,286),(418,286))
    h.line((255,230,185,110),2,(-426,-285),(426,-285),(426,286))
    h.line((69,24,35,59),3,(-425,284),(425,-285))
    h.line((255,223,172,85),2,(-425,286),(425,-283))
    h.line((255,223,172,85),2,(-424,-286),(425,286))
    h.line((15,22,46,42),2,(0,-286),(0,286))
    if kind=='question':
        bloom(h.at(0,-83,1.17),1,'#ffdeb0')
        # Typeset the note on the sheet itself so it follows the paper.
        g.d.text((S*640,S*(360+yy+125*h.z)),'这次，还擦吗？',font=message_font(round(73*S*h.z)),fill='#fff1cd',anchor='mm')
    else:
        curved=kind not in ['invite','fold']
        bridge(h.at(-384,-201,.6),int(curved),col=col)
        if curved:
            bloom(h.at(0,27,.7),1,col)
        else:
            littlechair(h.at(10,-43,.65))
        if kind=='both':
            h.poly((255,235,195,123),(-410,-249),(326,-272),(368,249),(-388,275))
            littlechair(h.at(5,149,.67))
    if p<1:
        for f in [1,-1]:
            u=h.at(0,0,1,f)
            u.poly('#ef5d44' if warm else '#c49773',(-427,-286),(-426+424*(1-p),-285),(-426+590*(1-p),285),(-426,286))
    for f in [1,-1]:
        a=h.at(-462*f,147+12*sin(t+f),.95,f,-.08*f)
        reach(a,kind in ['invite','answer','both'])
    return im

def toss(t,start,end,crimson=False,catch=False):
    q=(t-start)/(end-start)
    im=bg('bay').copy()
    g=Pen(im)
    rain(g,t)
    g.box(0,623,1280,115,ink)
    g.box(0,609,1280,18,'#ab6044')
    g.box(42,0,73,611,ink)
    g.box(113,0,5,611,'#d18d58')
    if catch:
        v=1-ramp(q,0,.72)
        x=474+962*v
        y=381-181*v+26*sin(7*v)+66*ramp(q,.78,1)
        reach(g.at(337,447+62*ramp(q,.78,1),1.7,1,-.22))
        plane(g,x,y,320-101*v,.28*v,True,sin(6*v),-1)
    else:
        v=ramp(q,.20,.94)
        x=510+918*v
        y=327-126*v+49*sin(6*v)
        reach(g.at(349-142*ramp(q,.36,.97),414+126*ramp(q,.39,.97),1.86,1,-.23+.31*ramp(q,.36,.97)))
        plane(g,x,y,336-154*v,.26*cos(6*v)-.24,crimson,sin(6*v))
    return im

def traveling(t):
    im=bg('bay',int(40*ramp(t,183,194))).copy()
    g=Pen(im)
    g.box(0,0,1280,61,ink)
    g.box(0,556,1280,200,ink)
    g.box(0,556,1280,12,'#c67242')
    for x in [59,884,1200]:
        g.box(x,0,31,570,ink)
        g.box(x,0,5,570,'#99523a')
    rain(g,t)
    for i in range(32):
        pos=(t*169+i*803)%1300
        g.line((255,188,105,97),3,(pos,526),(pos+18,526))
    q=ramp(t,184.3,188.1)*(1-ramp(t,191.5,194))
    u=g.at(290,817-382*q,.41,1,.02*sin(t*2))
    u.box(-25,-67,1289,626,(177,39,49,215))
    bridge(u,1,col=sun)
    bloom(u.at(646,382),1,paper)
    reach(g.at(840,794-235*q,1.07,-1),True)
    person(g.at(1060,514+8*sin(t*2),1.48,-1),t,True,.24-.36*ramp(t,188,192),.63,.36)
    g.poly((226,215,191,15),(50,61),(401,61),(51,528))
    return im

def pencil_box(t):
    im=backdrop((101,48,42),(170,85,48))
    g=Pen(im)
    for j in range(12):
        g.line('#773d35',3,(0,j*69),(1280,j*69))
    g.box(164,60,970,602,'#453041')
    g.box(174,70,950,582,'#1b243a')
    for x in [204,1098]:
        for y in [98,630]:
            g.dot(x,y,7,sun)
    for j in range(3):
        pencil(g.at(1011,146+68*j,2.2),[blue,'#5a966e','#bb7937'][j],335)
    q=ramp(t,199.4,202.1)
    h=g.at(976,477,2.24)
    pencil(h,red,112)
    x=-112-98*(1-q)
    h.box(x-204,-14,215,28,'#448099')
    h.box(x-204,-9,210,6,'#98c5ba')
    h.box(x-26,-16,42,32,'#d38c4c')
    h.box(x-25,-12,41,9,sun)
    h.box(x-200,-14,20,28,sun)
    reach(g.at(369+203*q-541*ramp(t,202,204),531,1.65,1,-.16))
    g.glow(928,334,440,(255,177,71),.21)
    return im

def doorway(t):
    q=ramp(t,204,208.9)
    swing=ramp(t,209.8,213.35)
    x=871-382*q+716*swing
    im=studio(t)
    g=Pen(im)
    g.box(0,0,438,720,'#1a2840')
    g.box(399,0,32,720,'#10172e')
    g.box(427,0,11,720,'#a9573f')
    g.box(436,0,10,720,sun)
    g.box(x,0,1360,720,'#492d38')
    g.box(x,0,27,720,'#6d3a3d')
    for w in [41,66,76]:
        g.box(x+w,0,4,720,'#985144')
    g.box(x+110,47,297,286,'#36253a')
    g.box(x+110,421,298,279,'#38233a')
    g.dot(x+90,382,30,'#b16b37')
    g.dot(x+87,378,23,'#f7b966')
    g.dot(x+80,371,9,'#ffe796')
    if 208.44<=t<211.2:
        foot(g.at(378+216*ramp(t,208.48,209.17)-350*ramp(t,210.15,211.2),704,.65),False)
        g.box(0,0,399,720,'#1a2840')
        g.box(399,0,29,720,'#10172e')
    if t<209:
        reach(g.at(239+228*ramp(t,204,206.7)-458*ramp(t,207.1,209),541,1.1,1,-.86),True)
    if t>210:
        person(g.at(-132+403*ramp(t,210,213.7),551,1.38),t,True,-.07,.38)
    g.glow(465,300,342,(254,166,61),.16+.25*swing)
    return im

def camera(im,power,x=640,y=360):
    if power<=1.0001:
        return im
    w,h=W/power,H/power
    a=max(0,min(W-w,x*S-w/2))
    b=max(0,min(H-h,y*S-h/2))
    return im.resize((W,H),Image.Resampling.BILINEAR,box=(a,b,a+w,b+h))

def edit(k):
    t=k/FPS
    z=1
    x,y=640,360
    if t<6.5:
        im=closeup(t)
        q=ramp(t,2.364,6.5)
        z=2.13-q*1.13
        x=300+451*ramp(t,0,2.35)-111*q
    elif t<12.25:
        im=studio(t)
        z=1.18-.18*ramp(t,6.5,12.25)
    elif t<16.67:
        im=portrait(t,False,.26-.31*ramp(t,13.7,16.3))
        z=1+.1*ramp(t,12.25,16.67)
    elif t<20.2:
        im=studio(t)
        z=2.47+.26*ramp(t,16.67,20.2)
        x,y=945,573
    elif t<23:
        im=studio(t,True,True)
        z=1.36-.36*ramp(t,20.2,23)
    elif t<26.2:
        im=floor(t)
        z=1+.21*ramp(t,23,26)
        y=461
    elif t<28.35:
        im=portrait(t,True,.08+.1*sin(t*7),1,True)
    elif t<30:
        im=portrait(t,False,.13,.86,True)
    elif t<44.94:
        im=closeup(t)
        z=1.27+.09*sin(1.34*t)
        x=634+6*(t-30)
    elif t<47:
        im=floor(t)
        z,y=1.31,464
    elif t<54.9:
        im=closeup(t)
        z=1+.48*ramp(t,49,54.9)
    elif t<57.46:
        im=note(t,'fold',1-ramp(t,55.1,57.46))
    elif t<64:
        im=toss(t,57.46,64)
    elif t<74:
        im=passage(t)
        z=1+.52*sin(pi*(t-64)/10)**2
        x=896-505*ramp(t,64,74)
        y=425
    elif t<80:
        im=portrait(t,False,-.15+.16*ramp(t,77,80),wind=1)
        h=Pen(im)
        reach(h.at(1438-447*sin(pi*(t-74)/6),815-265*sin(pi*(t-74)/6),1.53,1,-.70))
    elif t<110:
        return r.frame(k-80*FPS).resize((W,H),Image.Resampling.BICUBIC)
    elif t<113.16:
        im=toss(t,110,113.16,True,True)
    elif t<119:
        im=note(t,'question',ramp(t,113.16,114.7))
        z=1+.16*ramp(t,114.1,119)
    elif t<122.93:
        im=note(t,'invite',ramp(t,119,120.5))
        z=1+.23*ramp(t,119,122.93)
    elif t<127:
        im=portrait(t,True,.19+.13*ramp(t,123,126.5))
        z=1.14-.14*ramp(t,123,127)
    elif t<132.5:
        im=closeup(t)
        z=1+.35*ramp(t,127,132.5)
    elif t<135:
        im=portrait(t,False,.34-.16*ramp(t,132.5,135))
        z=1.4
        x=523
    elif t<155:
        im=closeup(t)
        z=1.29+1.14*ramp(t,135.8,138.1)-1.37*ramp(t,143.52,146.3)+.17*ramp(t,151,155)
        if 138<t<144:
            x+=52*sin(t*6)*ramp(t,138,142)*(1-ramp(t,143,144))
            y+=14*sin(t*10)
    elif t<157.8:
        im=note(t,'send',1-ramp(t,155.95,157.8))
    elif t<163:
        im=toss(t,157.8,163,True)
    elif t<167:
        im=note(t,'answer',ramp(t,163,164.15))
        z=1+.34*ramp(t,163,167)
    elif t<170.22:
        im=note(t,'both')
        z=1.19-.19*ramp(t,167,170.22)
    elif t<174:
        im=portrait(t,True,.21-.37*ramp(t,170.3,173.44),.7*ramp(t,171,173))
        z=1+.16*ramp(t,170,174)
    elif t<175.72:
        im=portrait(t,True,-.09,.18,False,1.26)
        g=Pen(im)
        for j in range(3):
            xpos=(t*550+j*713)%2150-330
            g.box(xpos,0,65,720,'#101d38')
            g.box(xpos,0,4,720,'#6d5260')
        z=1.16
        y=350+9*sin(12*t)
    elif t<177.8:
        im=backdrop((18,31,60),(166,68,60))
        g=Pen(im)
        dt=t-175.72
        for j in range(10):
            a=(j*177-dt*510)%1770-220
            g.box(a,0,11,470,'#34233b')
            g.box(a+11,0,3,474,'#ac5743')
        g.box(0,460,1280,260,'#20273f')
        for j in range(10):
            a=(j*166+dt*625)%1660-240
            g.line('#af7451',3,(a,460),(a-129,720))
            g.box(a,471,71,4,sun)
        for side in [0,1]:
            w=(dt*1.7+side*.5)%1
            x=448+(w*2 if w<.5 else 2-w*2)*213
            lift=max(0,-sin(w*2*pi))
            foot(g.at(x,580-121*lift+side*34,1,-1,.23*sin(2*pi*w)),True)
        g.box(0,0,1280,82,'#66253b')
    elif t<183:
        im=passage(t)
    elif t<194:
        im=traveling(t)
        z=1+.18*ramp(t,184,193)
        x=712-87*ramp(t,184,193)
    elif t<198.3:
        im=studio(t,False,False,91-166*ramp(t,194.32,197.75))
        x,y,z=963,553,2.05-.46*ramp(t,194,198)
    elif t<204:
        im=pencil_box(t)
        z=1.11+.24*ramp(t,198.3,204)
        y=447
    elif t<214:
        im=doorway(t)
        q=ramp(t,207.5,208.6)*(1-ramp(t,210.18,211.6))
        z=1+1.39*q
        x=640-107*q
        y=360+238*q
    elif t<216.57:
        im=studio(t,False,True)
        z=1+.08*ramp(t,214,216.57)
    elif t<225:
        im=closeup(t)
        z=1.39+.28*ramp(t,220,224.5)
        x=635-60*ramp(t,221,223)
        y=322+8*sin(28*t)*exp(-((t-220.4)/.31)**2)
    else:
        im=floor(t)
        z=1.76-.52*ramp(t,226.65,230)
        y=508
    im=camera(im,z,x,y)
    if t>230.39:
        im=Image.blend(im,back('#030715'),ramp(t,230.39,231.04))
    return im

if __name__=='__main__':
    out=OUT.with_suffix('.partial.mp4')
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
         '-framerate',str(FPS),'-i','pipe:0','-i',str(ROOT.parents[1]/r.plan['source']),
         '-map','0:v:0','-map','1:a:0','-vf','scale=out_color_matrix=bt709,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-preset','veryfast','-crf','17','-c:a','copy','-metadata','title=夜航 · 乌托邦',
         '-movflags','+faststart',str(out)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for k in range(N):
            proc.stdin.write(edit(k).tobytes())
            if k%240==0:print(f'{k/FPS:.0f} s / {DURATION:.3f} s',flush=True)
    if proc.returncode:
        raise SystemExit(proc.returncode)
    out.replace(OUT)
