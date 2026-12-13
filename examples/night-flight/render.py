"""Render a 30 s original motion study. Requires Pillow, NumPy and FFmpeg."""
import json
import random
import subprocess
from math import sin, cos, pi
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parent
plan = json.loads((ROOT / 'plan.json').read_text(encoding='utf8'))
edit = plan['preview']
W, H = 1280, 720
FPS = edit['fps']
T = edit['start_ms'] / 1000
duration = (edit['end_ms'] - edit['start_ms']) / 1000
shots = edit['shots']
assert shots[0]['in_ms'] == edit['start_ms'] and shots[-1]['out_ms'] == edit['end_ms']
assert all(a['out_ms'] == b['in_ms'] for a,b in zip(shots,shots[1:]))

def ease(p):
    p = max(0, min(1, p))
    return p*p*(3-2*p)

def gradient(w, h, stops):
    rgb = np.array([c for y,c in stops])
    lines = np.stack([np.interp(np.arange(h), [y for y,c in stops], col) for col in rgb.T],axis=1)
    return Image.fromarray(np.broadcast_to(lines[:,None,:],(h,w,3)).astype('uint8'))

def light(im, x, y, radius, color, opacity):
    r = int(radius)
    mask = Image.radial_gradient('L').point(lambda i: int(opacity*255*(1-i/255)**2)).resize((2*r,2*r))
    im.paste(color, (int(x)-r,int(y)-r,int(x)+r,int(y)+r), mask)

def skyline(seed, depth, water=False):
    rng = random.Random(seed)
    im = Image.new('RGBA',(W+1600,H))
    d = ImageDraw.Draw(im)
    x = 0
    while x < im.width:
        w = rng.randint(23,56)*depth
        top = (470 if water else 570) - rng.randint(24,125)*depth
        color = rng.choice([[(43,68,113),(56,84,128),(60,91,131)],[(25,46,85),(17,44,79),(29,56,91)],[(10,24,50),(11,29,58),(14,33,62)]][depth-1])
        d.rectangle((x,top,x+w,470 if water else H),color)
        d.rectangle((x,top,x+w//5,470 if water else H),tuple(c+8 for c in color))
        d.rectangle((x+w*.35,top-8*depth,x+w*.8,top),color)
        if rng.random()<.65:
            mast = top-rng.randint(12,34)*depth
            d.line((x+w*.55,mast,x+w*.55,top),color,depth)
            d.ellipse((x+w*.55-1,mast-1,x+w*.55+1,mast+1),'#fa8a65')
        step = depth*6
        for row in range(top+step, 464 if water else H, step):
            for col in range(x+step,x+w-step+1,step):
                if rng.random()<.51:
                    tint = rng.choices(['#f7b879','#75b6cc','#ffe3a3',tuple(c+15 for c in color)],[2,4,1,16])[0]
                    d.rectangle((col,row,col+step*.48,row+step*.33),tint)
        x += w+rng.randint(-2,12)
    return im

def background(water):
    im = gradient(W,H,[(0,(7,14,45)),(245,(25,62,111)),(400,(96,138,168)),(473,(244,155,121)),(474,(33,70,104)),(720,(6,20,48))])
    rng = random.Random(95)
    light(im,889,193,310,(153,209,239),.39)
    d = ImageDraw.Draw(im)
    for i in range(235):
        x,y = rng.randrange(W), rng.randrange(310)
        d.point((x,y),'#96bdd4')
    d.ellipse((826,130,952,256),'#ffedc9')
    cloud = Image.new('RGBA',im.size)
    c = ImageDraw.Draw(cloud)
    for i in range(52):
        x = rng.randrange(-300,W)
        y = rng.randrange(209,407)
        c.polygon([(x,y),(x+251,y-8),(x+392,y),(x+64,y+6)],(49,86,135,90))
    im.paste(cloud,(0,0),cloud)
    if water:
        for i in range(4200):
            x,y=rng.randrange(W),rng.randrange(474,H)
            col = rng.choice(['#22486d','#2c6080','#112e53'])
            if abs(x-888)<rng.random()*(y-430)*.7 and rng.random()<.54:
                col=rng.choice(['#faa472','#de8b70','#ffd79c'])
            d.line((x,y,x+rng.randrange(3,48),y),col,1)
        for x in (177,618):
            d.polygon([(x-9,490),(x-4,357),(x+4,357),(x+9,490)],'#132948')
            for sign in [-1,1]:
                for j in range(1,12):
                    d.line((x,359+j*4,x+sign*j*19,449),'#213957',1)
        d.rectangle((0,449,830,455),'#122849')
        for x in range(0,833,20):
            d.ellipse((x,446,x+2,448),'#ffcf86')
    return im

bay = background(True)
sky = background(False)
ridges = [skyline(14,1,True),skyline(64,2,True)]
blocks = [skyline(82,1),skyline(157,2),skyline(542,3)]
noise = Image.fromarray(np.random.default_rng(42).normal(128,3,(H,W)).clip(0,255).astype('uint8')).convert('RGB')

def city(p, water=False, reverse=False):
    im = (bay if water else sky).copy()
    for i,layer in enumerate(ridges if water else blocks):
        shift=int((1-p if reverse else p)*[86,290,990][i])
        im.paste(layer,(-shift,0),layer)
    return im

def plane(im, x, y, size, angle, red, roll):
    # Construct the folded wings independently, then bank the far wing.
    palette = (['#fff0c0','#ff9a67','#f3493c','#922a35','#ffcd8e'] if red else
               ['#fffbde','#f6d2a2','#adcde1','#4d6d98','#fff5ce'])
    direction = -1 if red else 1
    def pos(u,v):
        return (round(x+size*direction*(u*cos(angle)-v*sin(angle))),round(y+size*(v*cos(angle)+u*sin(angle))))
    tip = pos(.58,0)
    far = pos(-.49,-.30-.13*roll)
    near = pos(-.39,.18+.13*roll)
    fold = pos(-.23,-.015)
    ridge = pos(-.24,.23)
    d = ImageDraw.Draw(im)
    d.polygon([far,tip,fold],palette[1])
    d.polygon([fold,ridge,tip],palette[3])
    d.polygon([near,tip,ridge],palette[2] if not red else "#b23134")
    d.polygon([near,tip,fold],palette[0] if not red else palette[2])
    d.line([far,tip,near],palette[4],max(1,int(size*.009)))
    d.line([fold,tip],palette[4],max(1,int(size*.006)))
    if size>90:
        d.polygon([pos(-.34,-.196-.065*roll),pos(-.30,-.18-.065*roll),pos(-.28,-.13-.065*roll),pos(-.32,-.146-.065*roll)],'#fff8dc' if red else '#db5646')

def window(im, x, y, s, on, t):
    def box(a,b,c,d,color):
        draw.rectangle((x+s*a,y+s*b,x+s*c,y+s*d),color)
    draw=ImageDraw.Draw(im)
    box(0,-1300,1500,1100,'#071429')
    for j in range(-24,12):
        box(0,j*55,1500,j*55+2,'#182941')
    box(43,-451,784,24,'#213550')
    box(50,-443,776,16,'#050f23')
    glass = gradient(700,405,[(0,(32,67,103)),(405,(11,30,57))])
    gd = ImageDraw.Draw(glass)
    for i in range(0,700,40):
        gd.line((i,0,i,399),'#203b5b',2)
    gd.polygon([(0,80),(0,380),(255,0),(52,0)],'#214263')
    gd.polygon([(283,0),(312,0),(43,405),(12,405)],'#214263')
    if on:
        warm = gradient(700,405,[(0,(255,179,95)),(405,(245,115,62))])
        light(warm,295,194,427,(255,250,188),1)
        wd=ImageDraw.Draw(warm)
        for j in range(12):
            wd.polygon([(j*13,0),(j*18,405),(j*18+17,405),(j*13+12,0)],['#b85640','#843340','#dd7049'][j%3])
        wd.rectangle((490,330,699,405),'#8d3934')
        for j in range(6):
            wd.rectangle((530+j*23,259+(j%3)*14,550+j*23,330),['#71313a','#b45537','#6a3440'][j%3])
        glass=Image.blend(glass,warm,on)
    gd=ImageDraw.Draw(glass)
    rng=random.Random(36)
    for i in range(178):
        a=rng.randrange(700)
        b=(rng.randrange(405)+t*rng.choice([.2,.5,3,15]))%405
        gd.line((a,b,a-1,b+3),'#f8c98c' if on>.5 else '#437295',1)
    im.paste(glass.resize((int(700*s),int(405*s))),(int(x+71*s),int(y-410*s)))
    for a in (65,455,766):
        box(a,-423,a+12,0,'#101c30')
    box(65,-334,767,-324,'#0c192d')
    box(-62,0,808,17,'#e8a770' if on>.6 else '#587b91')
    box(-62,17,808,55,'#0b1b32')
    if on:
        light(im,x+365*s,y-210*s,510*s,(255,181,81),.23*on)

def frame(k):
    time = T+k/FPS
    shot = next(a for a in shots if time*1000<a['out_ms'])
    name = shot['scene']
    t = time-shot['in_ms']/1000
    p = t*1000/(shot['out_ms']-shot['in_ms'])
    if name == 'bay':
        im=city(p,True)
        plane(im,72+807*p,365-167*p-46*sin(2*pi*p),87+68*p,-.18-.29*cos(2*pi*p),False,sin(6*p))
    elif name == 'approach':
        im=city(p)
        x = 1430-755*ease(p)
        window(im,x,486,.84,0,t)
        plane(im,308+465*p,241+206*ease(p)+38*sin(2*pi*p),151-15*p,.16+.24*cos(2*pi*p)-.52*ease((p-.8)*5),False,sin(7*p))
    elif name in ('wait','reply'):
        on = ease(t/.22) if name=='reply' else 0
        im=city(.94)
        x=137-78*(p if name=='wait' else 1-ease(p))+680*(ease((p-.52)/.48) if on else 0)
        window(im,x,557,1.35,on,time)
        plane(im,x+164,493,276,.008*sin(5*t),False,.01*sin(4*t))
        if on:
            q=ease((p-.23)/.82)
            plane(im,x+651-1600*q,395-13*sin(t*2)-128*q-111*sin(pi*q)-48*sin(3*pi*q),212+116*q,-.12-.32*cos(3*pi*q),True,sin(9*q))
    elif name=='return':
        im=city(p,False,True)
        for n in range(8):
            x=840-n*202+990*p
            v=ease((t-.56*n)/.21)
            y=421+47*sin(n*4)
            if v and -100<x<W+100:
                # Anchor the glow to the roofline of the moving foreground.
                source_x = int(x)+int((1-p)*990)
                while y < 650 and not blocks[2].getpixel((source_x,int(y)-26))[3]:
                    y += 4
                light(im,x,y,96,(255,168,76),.6*v)
                ImageDraw.Draw(im).rectangle((x-8,y-12,x+8,y+12),'#ffcf80')
        plane(im,855-444*p,311-91*sin(2*pi*p)+21*sin(4*pi*p),259-134*p,-.12-.35*cos(2*pi*p),True,cos(p*11))
    else:
        im=city(p,True,True)
        plane(im,1070-920*p,261-97*sin(pi*p)+18*sin(3*pi*p),132-93*p,-.29*cos(pi*p),True,sin(8*p))
    rng=random.Random(71)
    d=ImageDraw.Draw(im,'RGBA')
    for i in range(245):
        x=(rng.uniform(0,W)-time*66)%W
        y=(rng.uniform(0,H)+time*rng.uniform(190,360))%H
        d.line((x,y,x-2,y+10),(160,213,240,rng.randrange(14,69)))
    im=ImageChops.add(im,noise,1,-128)
    return im

if __name__=='__main__':
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}',
         '-framerate',str(FPS),'-i','pipe:0','-ss',str(T),'-t',str(duration),'-i',str(ROOT.parents[1]/plan['source']),
         '-map','0:v:0','-map','1:a:0','-vf','scale=out_color_matrix=bt709,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-preset','fast','-crf','18','-c:a','aac','-b:a','192k',
         '-af',f'afade=t=in:d=0.15,afade=t=out:st={duration-.45}:d=0.45','-movflags','+faststart',str(ROOT/'preview.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for k in range(round(duration*FPS)):
            proc.stdin.write(frame(k).tobytes())
    if proc.returncode:
        raise SystemExit(proc.returncode)
