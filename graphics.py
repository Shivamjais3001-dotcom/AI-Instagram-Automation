"""Audio and vector graphics only. No visual media inputs."""
import math, wave, subprocess
from functools import lru_cache
from math import sin,cos,pi
from PIL import Image,ImageDraw,ImageFont
from array import array

@lru_cache(None)
def font(s,mono):
    family="DejaVuSansMono" if mono else "DejaVuSans-Bold"
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+family+'.ttf',s)

def label(d,x,y,s,size,color,limit=600,mono=False,anchor='mm'):
    while size>11 and font(size,mono).getlength(s)>limit: size-=1
    d.text((x,y),s,color,font(size,mono),anchor=anchor)

mint='#B7FF69'
sky='#66E6FC'
paper='#F5F6EE'
ink='#080D18'
def base():
    im=Image.new('RGB',(720,1280),ink)
    d=ImageDraw.Draw(im)
    for r in range(440,0,-2):
        k=(1-r/440)**2
        d.ellipse((345-r,452-r,345+r,452+r),fill=(8,13+int(k*58),24+int(k*77)))
    for x in range(28,710,30):
        for y in range(222,714,30):
            d.point((x,y),fill='#355168')
    for j in range(3):
        x=57+j*13
        d.polygon([(x,175),(x+8,175),(x+18,147),(x+10,147)],mint)
    label(d,112,161,'TECH BRIEF',28,paper,260,False,'lm')
    label(d,639,162,'AI  +  TECH',20,sky,200,True,'rm')
    return im

def orb(d,t,amp):
    for layer in range(23):
        a=(layer-11)*pi/24
        n=int(54*cos(a))+3
        for j in range(n):
            b=2*pi*j/n+.46*t
            x=cos(b)*cos(a)
            y=sin(a)
            z=sin(b)*cos(a)
            r=(165+6*sin(a*6+t*2)+amp*6)/(1-.21*z)
            u=345+r*(x*.91-y*.41)
            v=438+r*(x*.41+y*.91)
            dot=2+.9*z
            d.ellipse((u-dot,v-dot,u+dot,v+dot),fill=mint if z>.64 else sky if z>0 else '#346381')
    for j in range(2):
        path=[(345+242*cos(i*pi/90),438+(1 if j else -1)*76*cos(i*pi/90)+42*sin(i*pi/90)) for i in range(91)]
        d.line(path,fill='#A2CBEA',width=2)
        u,v=path[int(29*t+40*j)%91]
        d.ellipse((u-6,v-6,u+6,v+6),fill=paper)

def chip(d,t):
    for j in range(9):
        for sx,sy in [(1,0),(-1,0),(0,1),(0,-1)]:
            offset=23*(j-4)
            x,y=345+sx*127+sy*offset,445+sy*127+sx*offset
            length=54+((j*19)%74)
            step=(t*.68+j*.24)%1
            d.line((x,y,x+sx*length,y+sy*length),fill='#3A7081',width=3)
            x+=sx*step*length
            y+=sy*step*length
            d.ellipse((x-4,y-4,x+4,y+4),fill=sky)
    for r,c in [(133,sky),(127,'#123949'),(113,'#296475'),(108,ink)]:
        d.rounded_rectangle((345-r,445-r,345+r,445+r),27,fill=c)
    label(d,345,444,'AI',115,mint)

def receipt(d,t):
    d.rounded_rectangle((69,290,290,605),17,fill=paper)
    label(d,179,335,'RECEIPT',25,ink,180,True)
    for j,(name,price) in enumerate([('Books','300'),('Pens','50'),('Total','350')]):
        y=399+60*j
        if j==2:d.rounded_rectangle((80,y-24,279,y+24),6,fill=mint)
        label(d,96,y,name,21,ink,90,False,'lm')
        label(d,266,y,price,22,ink,74,True,'rm')
    y=358+198*min(1,t/2.8)
    if t<2.8:d.line((50,y,309,y),fill='#3D8DFF',width=6)
    d.line((311,445,377,445),fill=mint,width=4)
    d.polygon([(365,435),(383,445),(365,455)],mint)
    d.rounded_rectangle((400,341,633,554),17,fill='#122F3B',outline=sky,width=2)
    label(d,516,384,'EXPENSES',23,sky,206,True)
    d.line((418,419,615,419),fill='#396174',width=2)
    label(d,516,481,'350' if t>2.5 else '.'*(1+int(3*t)%3),64,paper,190)

def network(d,t):
    nodes=[[(108+119*j,441+63*(k-(n-1)/2)) for k in range(n)] for j,n in enumerate([3,5,6,5,2])]
    for j in range(4):
        for a,(x,y) in enumerate(nodes[j]):
            for b,(u,v) in enumerate(nodes[j+1]):
                d.line((x,y,u,v),'#275067',2)
                if (a+b+j)%3==0:
                    q=(t*.65-j*.23+b*.31)%1
                    s,r=x+(u-x)*q,y+(v-y)*q
                    d.ellipse((s-3,r-3,s+3,r+3),fill=mint)
    for j,col in enumerate(nodes):
        for k,(x,y) in enumerate(col):
            d.ellipse((x-11,y-11,x+11,y+11),fill=mint if j in (0,4) else '#123450',outline=sky,width=3)

def render(audio,destination,cues,sections,name='TECH BRIEF'):
    with wave.open(str(audio)) as w:
        assert w.getparams()[:3]==(1,2,48000)
        samples=array('h',w.readframes(w.getnframes()))
    duration=len(samples)/48000
    assert cues[0][0]==sections[0][0]==0 and cues[-1][0]<duration
    bg=base()
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','25','-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','17','-c:a','aac','-b:a','176k','-movflags','+faststart',str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for n in range(math.ceil(duration*25)):
            t=n/25
            start,kind,title=max((s for s in sections if s[0]<=t),key=lambda s:s[0])
            _,text=max((s for s in cues if s[0]<=t),key=lambda s:s[0])
            im=bg.copy()
            d=ImageDraw.Draw(im)
            i=n*1920
            amp=max(map(abs,samples[i:i+1920]),default=0)/32768
            if kind=='orb':orb(d,t,amp)
            elif kind=='chip':chip(d,t)
            elif kind=='receipt':receipt(d,t-start)
            else:network(d,t)
            label(d,344,683,title,34,paper,578)
            label(d,630,1075,'AI VOICE',15,sky,190,True,'rm')
            d.rounded_rectangle((54,746,632,750),2,fill='#243749')
            d.rounded_rectangle((54,746,56+576*t/duration,750),2,fill=sky)
            parts=text.split()
            if font(55,False).getlength(text)>569 and len(parts)>1:
                k=min(range(1,len(parts)),key=lambda j:abs(len(' '.join(parts[:j]))-len(' '.join(parts[j:]))))
                rows=[' '.join(parts[:k]),' '.join(parts[k:])]
            else:rows=[text]
            for j,row in enumerate(rows):
                label(d,344,868+(j-(len(rows)-1)/2)*73,row,58,mint if j==len(rows)-1 else paper,566)
            label(d,56,1018,name.upper(),21,paper,337,True,'lm')
            for j in range(31):
                a=i+(j-15)*650
                h=2+int(13*(max(map(abs,samples[max(a,0):max(0,a+650)]),default=0)/32768)**.5)
                x=417+7*j
                d.rounded_rectangle((x,1018-h,x+3,1018+h),1,fill=sky)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('FFmpeg failed')
