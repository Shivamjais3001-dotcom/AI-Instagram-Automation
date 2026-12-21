"""Original motion scenes. All coordinates refer to a 720 x 1280 edit."""
import math, subprocess, wave, random
from functools import lru_cache
from math import sin,cos,pi
from PIL import Image, ImageDraw, ImageFont, ImageColor

@lru_cache(160)
def font(size,mono=False):
    face='DejaVuSansMono' if mono else 'DejaVuSans-Bold'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+face+'.ttf',size)

def text(d,x,y,value,size,fill,width=590,mono=False,anchor='mm'):
    value=str(value)
    while size>10 and font(size,mono).getlength(value)>width:
        size-=1
    d.text((x,y),value,fill,font(size,mono),anchor=anchor)

def box(d,x,y,w,h,c,r=18,edge=None):
    d.rounded_rectangle((x,y,x+w,y+h),r,c,edge,3)

def dot(d,x,y,r,c):
    d.ellipse((x-r,y-r,x+r,y+r),c)

def wrap(s,limit):
    words=s.split()
    if len(words)<2 or len(s)<=limit:return [s]
    k=min(range(1,len(words)),key=lambda i:abs(len(" ".join(words[:i]))-len(" ".join(words[i:]))))
    return [" ".join(words[:k])," ".join(words[k:])]

dark='#101322'
white='#FFFDF5'
gray='#BEC9DF'
palette={
    'bill':('#07483D','#157C58','#EAFF74'),
    'pages':('#142774','#475FDA','#FFDA41'),
    'search':('#581837','#E45226','#FFF17D'),
    'split':('#291456','#6234AC','#AAFFDA'),
    'phone':('#10192D','#3A64A4','#97F2FF'),
    'space':('#060E27','#45244F','#FFAE68'),
    'silicon':('#06252D','#086961','#A5FFAB'),
    'studio':('#31103F','#952A61','#FFC48B'),
    'assistant':('#161B4C','#4847A3','#6FF6CC'),
    'update':('#072C55','#126598','#FFC661')
}

@lru_cache(12)
def backdrop(kind,seed):
    a,b,_=palette[kind]
    rng=random.Random(seed)
    im=Image.new("RGB",(720,1280),a)
    d=ImageDraw.Draw(im)
    x,y=rng.randint(155,565),rng.randint(420,710)
    c,e=map(ImageColor.getrgb,(a,b))
    for r in range(850,0,-3):
        dot(d,x,y,r,tuple(round(u+(v-u)*(1-r/850)**1.7) for u,v in zip(c,e)))
    for _ in range(5200):
        d.point((rng.randrange(720),rng.randrange(1280)),rng.choice([a,b]))
    if kind=='space':
        for _ in range(150):dot(d,rng.randrange(720),rng.randrange(1280),rng.random()*1.5,white)
    return im

def slip(d,k,p,a,title,lesson):
    # Scanner, printed bill and spreadsheet reconciliation.
    y=100+int(8*sin(5*p))
    box(d,105,y+13,380,345,dark,6)
    box(d,92,y,380,345,white,6)
    for x in range(92,460,16):
        d.polygon([(x,y+341),(x+8,y+354),(x+16,y+341)],white)
    text(d,282,y+35,'SAMPLE BILL' if lesson else 'RECEIPT',25,dark,300,True)
    d.line((117,y+67,447,y+67),dark,2)
    rows=[('Subtotal','500'),('Discount','-50'),('Total','450')] if lesson else [('Item','...'),('Tax','...'),('Total','...')]
    for j,(word,val) in enumerate(rows):
        v=y+106+59*j
        if j==2 and (k!=1 or p>.58):box(d,110,v-23,343,46,a,3)
        text(d,124,v,word,25,dark,195,False,'lm')
        text(d,438,v,val,31,dark,98,True,'rm')
    for j in range(76):
        x=131+4*j
        d.line((x,y+273,x,y+307),dark,1+(j*j+7*j)%3)
    if k<2:
        v=y+65+220*(.5-.5*cos(2*pi*p))
        box(d,60,v-6,446,12,'#0EF8CD',5)
        for x,s in [(62,1),(503,-1)]:
            for v0,m in [(y-13,1),(y+370,-1)]:
                d.line([(x+40*s,v0),(x,v0),(x,v0+30*m)],a,6)
    else:
        u=round(120*(1-min(1,p*4)))
        box(d,160+u,318,380,145,dark,19,a)
        text(d,350+u,354,'EXPENSE SHEET',22,a,290,True)
        text(d,350+u,410,'450' if lesson else title,48,white,328)

def document(d,k,p,a,title,lesson):
    for j in range(4,0,-1):
        x=75+j*10+int(sin(p*6)*j*2)
        box(d,x,55+j*9,366,383,'#98AFE6',9,dark)
    box(d,75,55,366,383,white,9)
    box(d,94,74,80,40,'#DB3835',8)
    text(d,134,94,'PDF',22,white)
    text(d,415,96,'12 / 200' if lesson and k>=2 else 'DOC',22,dark,160,True,'rm')
    for j in range(9):
        if j in (4,5):continue
        box(d,105,140+j*29,300-(j*97)%107,9,'#C8CDDD',3)
    box(d,93,246,round(320*min(1,.18+p*2)),62,a,4)
    if k>=2:text(d,252,277,'15 March' if lesson else title,32,dark,300)
    if k<=1:
        x=232+int(46*cos(5*p))
        d.line((x+55,319,x+130,394),dark,27)
        dot(d,x,265,89,dark);dot(d,x,265,78,a)
        text(d,x,265,'?' if not k else 'FIND',72,dark,126)
    else:
        box(d,224,376,316,85,dark,14)
        text(d,382,418,'PAGE 12' if lesson else 'SOURCE',30,a,271,True)

def sneaker(d,k,p,a,title,lesson):
    box(d,30,49,497,76,white,36)
    dot(d,69,82,17,dark);dot(d,69,82,12,white)
    d.line((81,94,96,109),dark,6)
    term='Daudne ke joote' if lesson else title
    text(d,118,86,term[:max(1,int(len(term)*min(1,.35+p*2)))],34,dark,373,False,'lm')
    if lesson:
        y=round(20*sin(p*6))
        d.ellipse((62,338,497,377),'#6F2533')
        def shape(points,c):d.polygon([(x,v+y) for x,v in points],c)
        shape([(59,310),(83,190),(145,222),(196,214),(229,166),(328,246),(464,285),(504,313),(475,340),(89,345)],white)
        shape([(76,215),(132,248),(252,254),(355,302),(63,305)],'#ED643F')
        shape([(56,291),(232,312),(472,300),(504,313),(481,340),(94,354),(52,329)],dark)
        d.line((90,319+y,270,334+y,462,318+y),a,10)
        for j in range(5):
            d.line((197+j*20,228+y+j*9,232+j*21,201+y+j*12),dark,8)
        text(d,276,429,['Running shoes','Meaning match','Running > Formal','Size + budget'][k],40,white,478)
    else:
        for j in range(3):
            y=153+104*j
            box(d,51,y,450,88,a if j==int(p*3)%3 else white,14)
            text(d,90,y+44,str(j+1),30,dark)
            for n in range(2):box(d,135,y+21+23*n,260-45*n+j*26,11,'#394158',5)

def tiles(d,k,p,a,title,lesson):
    text(d,277,75,('TRAIN      TEST' if k==3 else 'DATASET') if lesson else title,32,white,500,True)
    for j in range(40):
        x=61+(j%8)*54
        y=125+54*(j//8)
        test=j%8>=6
        if k==3:x+=int((22 if test else -13)*min(1,p*4))
        if k==2 and test:x-=int(278*sin(pi*p)**2)
        box(d,x,y,44,44,'#FF9189' if test else a,8)
        if j%9==0:text(d,x+22,y+22,'?',25,dark)
    text(d,277,445,('Split first' if k==3 else 'Data leakage?') if lesson else 'TRAIN / TEST',39,white,460)

def orbit(d,k,p,a,title,lesson):
    dot(d,190,590,390,a)
    for j in range(32):
        dot(d,190,602+j*4,390,('#3674A4' if j<6 else '#122846'))
    for j in range(7):
        u=151+j*62
        d.arc((190-u,211,190+u,1000),202,332,'#609BC6',2)
    d.arc((-270,105,899,739),205,334,white,3)
    b=pi*(1.3+.36*p)
    x=314+584*cos(b);y=422+317*sin(b)
    box(d,x-33,y-26,66,52,white,6)
    for s in (-1,1):
        box(d,x+s*78-37,y-17,74,34,'#18568C',3,a)
    text(d,268,365,title,36,white,444)

def silicon(d,k,p,a,title,lesson):
    for j in range(14):
        for u,v in [(1,0),(-1,0),(0,1),(0,-1)]:
            x=275+135*u+(j-6.5)*18*v
            y=257+135*v+(j-6.5)*18*u
            r=60+47*sin(j)**2
            d.line((x,y,x+r*u,y+r*v),'#63A6A0',3)
            q=(p*3+j*.17)%1
            dot(d,x+r*u*q,y+r*v*q,4,a)
    for r,c in [(147,dark),(135,a),(130,'#18304A')]:
        box(d,275-r,257-r,2*r,2*r,c,15)
    for j in range(16):
        box(d,163+j%4*57,146+j//4*57,49,49,'#305267' if j!=int(p*16) else a,6)
    box(d,143,221,264,74,dark,6)
    text(d,275,258,title,31,white,249)

def device(d,k,p,a,title,lesson):
    box(d,121,13,320,492,dark,42,'#D6E4F2')
    box(d,135,27,292,464,'#243255',32)
    box(d,227,38,103,24,dark,12)
    if k%2==0:
        for j in range(9):
            x=158+j%3*85
            y=104+j//3*83
            box(d,x,y,69,69,[a,'#90A8F3',white,'#F96951'][j%4],17)
            dot(d,x+34,y+34,15+(j%3)*3,dark)
        y=342+round(20*cos(p*5))
        box(d,65,y,423,94,white,23)
        text(d,276,y+47,title,35,dark,385)
    else:
        for j in range(3):
            x=59+(j%2)*90
            y=99+j*113-int(p*20)
            box(d,x,y,350,95,a if j==k%3 else white,25)
            text(d,x+175,y+48,title if j==k%3 else '.  .  .',33,dark,315)
    box(d,219,464,123,6,white,3)

def timeline(d,k,p,a,title,lesson):
    box(d,28,49,495,407,dark,24)
    for j in range(8):
        y=213+int(30*sin(p*7+j*.7))
        box(d,55+j*57,y-65,42,135,[a,'#F87788','#AA83F9'][j%3],14)
    box(d,49,75,452,66,dark,10)
    text(d,276,105,title,34,white,417)
    for j in range(3):
        box(d,57+j*148,314,139,49,[a,'#FF8C85','#A488EB'][j],6)
    for j in range(68):
        v=4+abs(int(25*sin(j*2)*cos(.07*j)))
        d.line((60+j*6.4,402-v,60+j*6.4,402+v),a,4)
    x=60+p*430
    d.line((x,291,x,440),white,5);dot(d,x,291,8,white)

def chat(d,k,p,a,title,lesson):
    for j in range(3):
        y=59+131*j-int(14*p)
        x=29+72*(j%2)
        active=(k%3==j)
        box(d,x,y,421,108,a if active else white,31)
        if active:text(d,x+210,y+55,title,35,dark,381)
        else:
            for n in range(2):
                box(d,x+33,y+34+26*n,int((300-77*n)*min(1,p*3+.25)),11,'#B6BFD0',5)
    for j in range(3):dot(d,246+j*27,475+5*sin(p*13+j),8,a)

DRAW=dict(pages=document,bill=slip,search=sneaker,split=tiles,phone=device,
          assistant=chat,space=orbit,silicon=silicon,studio=timeline,update=device)

def insert(d,kind,k,p,a,title,lesson,seed):
    # Second shot in a beat: zoom into the step or its consequence.
    labels={
        "bill":[("SUBTOTAL","500"),("DISCOUNT","-50"),("TOTAL","450")],
        "pages":[("DOCUMENT","Handbook.pdf"),("PAGE","12"),("DEADLINE","15 March")],
        "search":[("QUERY","Daudne ke joote"),("MATCH","Running shoes"),("FILTER","Size + budget")],
        "split":[("TRAIN","10"),("TEST","90"),("BOTH","Mean = 50")]}
    if lesson:
        for i,(tag,value) in enumerate(labels[kind]):
            active=i==min(2,int(p*3))
            x=50+int(21*active)
            y=63+i*137
            box(d,x+6,y+11,436,112,dark)
            box(d,x,y,436,112,a if active else white)
            text(d,x+23,y+30,tag,20,dark,350,True,'lm')
            text(d,x+22,y+74,value,39,dark,385,False,'lm')
    elif (k+seed)%2:
        box(d,33,96,490,320,white,26)
        for j in range(3):dot(d,68+25*j,132,7,[dark,'#FC6855','#29B58D'][j])
        d.line((33,164,522,164),dark,3)
        for i,row in enumerate(wrap(title,15)):
            text(d,275,260+i*67,row,51,dark,436)
        x=380-int(87*p);y=367-int(37*p)
        d.polygon([(x,y),(x+15,y+63),(x+28,y+43),(x+59,y+40)],dark)
    else:
        for j,part in enumerate(wrap(title,14)):
            y=200+95*j
            box(d,22,y-46,round(510*min(1,p*5+.12)),87,a if j else white,7)
            text(d,277,y,part,58,dark,488)


def frame(edit,sections,cues,name,duration,t):
    k=max(j for j,s in enumerate(sections) if s[0]<=t)
    start,title=sections[k]
    end=sections[k+1][0] if k+1<len(sections) else duration
    age=t-start
    p=min(1,age/max(.01,end-start))
    cover=t<edit.get('opening',1.25)
    kind=edit['shots'][k]
    seed=edit['seed']
    a=palette[kind][2]
    im=backdrop(kind,seed).copy()
    d=ImageDraw.Draw(im)
    layer=Image.new('RGBA',(560,530))
    threshold=.45 if edit['pace']=='snappy' else .59
    detail_shot=not cover and p>=threshold and (k in (1,2) or (not edit['lesson'] and (k+seed)%3==0))
    if detail_shot:
        insert(ImageDraw.Draw(layer),kind,k,(p-threshold)/(1-threshold),a,title,edit['lesson'],seed)
    else:
        DRAW[kind](ImageDraw.Draw(layer),k,1 if cover and kind=='search' else p,a,title,edit['lesson'])
    detail=edit['framing']=='detail'
    cut=p>threshold
    zoom=.96+.06*p+.085*(cut != detail) if not cover else .91+.04*t
    if not detail_shot and (seed+k)%3==0 and kind not in ('space','split'):
        layer=layer.rotate(4*sin(4*p+1),Image.Resampling.BICUBIC)
    layer=layer.resize((round(560*zoom),round(530*zoom)),Image.Resampling.BICUBIC)
    flip=kind in ('bill','search','space') if cover else ((seed+k)%3==0)
    if cover and edit.get('reverse_cover'):
        flip=not flip
    y=(500 if flip else 676) if cover else 513
    x=346+int(9*sin(4*p+seed%12))
    im.paste(layer,(x-layer.width//2,y-layer.height//2),layer)
    if cover:
        hero,sub=edit['cover']
        rows=wrap(hero,17)
        y=782 if flip else (232 if len(rows)>1 else 278)
        for j,line in enumerate(rows):
            text(d,347,y+78*j,line,77,white,587)
        y+=78*len(rows)
        text(d,347,y,sub,43,a,554)
        text(d,347,1014,'@'+name.lstrip('@'),22,white,400,True)
    else:
        if k==3 and edit.get("takeaway"):
            text(d,346,182,"Try this  /  "+title,35,a,550)
        elif edit["lesson"] or kind in ("bill","pages","split","search"):
            text(d,346,182,title,37,a,550)
        else:
            text(d,346,182,edit["cover"][1],27,a,510,True)
        j=max(i for i,c in enumerate(cues) if c[0]<=t)
        since,phrase=cues[j]
        rows=wrap(phrase,17)
        y=877-34*(len(rows)-1)+int(10*max(0,1-(t-since)*7))
        for i,line in enumerate(rows):
            text(d,344,y+i*70,line,55,a if i==len(rows)-1 else white,565)
        text(d,54,1023,'@'+name.lstrip('@'),19,white,370,True,'lm')
        for i in range(4):
            box(d,475+i*40,1021,32,5,a if i<=k else gray,2)
        if k and edit['transition']=='wipe' and age<.24:
            u=int(age/.24*920)
            d.polygon([(u-200,0),(u,0),(u-84,1280),(u-284,1280)],a)
    return im

def render(audio,destination,cues,sections,name,edit):
    with wave.open(str(audio)) as w:
        assert w.getparams()[:3]==(1,2,48000)
        duration=w.getnframes()/48000
    assert cues[0][0]==sections[0][0]==0 and cues[-1][0]<duration
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','25','-i','pipe:0','-i',str(audio),'-map','0:v:0','-map','1:a:0','-map_metadata','-1','-vf','scale=1080:1920:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-preset','veryfast','-crf','17','-c:a','aac','-b:a','176k','-movflags','+faststart',str(destination)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for n in range(math.ceil(duration*25)):
            im=frame(edit,sections,cues,name,duration,n/25)
            p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('FFmpeg failed')
