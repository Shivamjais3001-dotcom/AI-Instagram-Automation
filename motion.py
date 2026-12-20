"""Portrait photo essays with illustrative interfaces and pause-aware subtitles."""
import math
from pathlib import Path
import subprocess
import wave
from array import array
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps

FPS=25
W,H=720,1280
PAPER="#FAF8F2"
DARK="#101115"


@lru_cache(maxsize=128)
def font(size, mono=False):
    face='DejaVuSansMono' if mono else 'DejaVuSans-Bold'
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/'+face+'.ttf',size)


def put(draw,x,y,text,size,color,width=550,mono=False):
    while size>12 and font(size,mono).getlength(text)>width:
        size-=1
    draw.text((x,y),text,font=font(size,mono),fill=color,anchor="lm")


def split(text,limit=24):
    chunks=[]
    for word in text.split():
        if chunks and len(chunks[-1])+1+len(word)<=limit and not chunks[-1].endswith(('.', '?', '!')):
            chunks[-1]+=' '+word
        else:
            chunks.append(word)
    for j in range(len(chunks)-1,0,-1):
        if len(chunks[j])<=8 and len(chunks[j-1])+len(chunks[j])<=31:
            chunks[j-1:j+1]=[' '.join(chunks[j-1:j+1])]
    return chunks


def timeline(script,samples):
    # Find quiet positions near estimated phrase breaks. No transcript service.
    seconds=len(samples)/24000
    pauses=[i/24000 for i in range(0,len(samples)-960,480)
            if max(map(abs,samples[i:i+960]))<420]
    segments=[(i,c) for i,line in enumerate(script) for c in split(line)]
    weights=[len(c)+2*c.count(' ')+4*c.endswith(('.', '?')) for _,c in segments]
    at=[0.]
    for j in range(1,len(weights)):
        expected=seconds*sum(weights[:j])/sum(weights)
        window=.52 if segments[j][0]!=segments[j-1][0] else .26
        nearest=min(pauses,key=lambda p: abs(expected-p),default=expected)
        at.append(max(at[-1]+.34,nearest if abs(nearest-expected)<window else expected))
    return list(zip(at,segments))


def example(item,scene,p):
    dimg=Image.new("RGBA",(612,255))
    d=ImageDraw.Draw(dimg)
    d.rounded_rectangle((0,0,611,254),radius=24,fill=PAPER)
    label,title,detail=item["panels"][scene]
    d.ellipse((26,25,41,40),fill="#355CFF")
    put(d,55,33,label,19,"#454758",485,True)
    put(d,515,33,f"{scene+1}/4",18,"#636575",80,True)
    d.line((24,62,584,62),"#D5D5D9",2)
    put(d,27,114,title,44,DARK,546)
    d.rounded_rectangle((25,163,583,227),12,fill="#E7EAF1")
    d.rounded_rectangle((25,163,25+max(2,558*min(p*2.5,1)),227),12,fill=item["accent"])
    put(d,42,195,detail,26,DARK,520)
    return dimg


def produce(item, folder):
    with wave.open(str(folder/'speech.wav')) as s:
        if s.getparams()[:3]!=(1,2,24000):
            raise ValueError('Mono PCM 24 kHz required')
        samples=array('h',s.readframes(s.getnframes()))
    seconds=len(samples)/24000
    if not 20<seconds<=60:
        raise ValueError("Narration must be over 20 seconds and at most one minute")
    from cues import reviewed
    item["timing"]=reviewed(folder/"speech.wav")
    events=timeline(item['script'],samples)
    if item.get("timing"):
        # Manually reviewed cue points apply only to the matching take.
        events=[(t,(i,phrase)) for i,group in enumerate(item["timing"]) for t,phrase in group]
    starts=[next(t for t,(i,_) in events if i==k) for k in range(4)]+[seconds]
    accent=item['accent']
    photo=Path(__file__).with_name("scenes.webp")
    with Image.open(photo) as sheet:
        col,row=item.get('photo_index',3)%2,item.get('photo_index',3)//2
        w,h=sheet.width//2,sheet.height//2
        # Keep a few pixels clear of the boundary between illustrations.
        original=sheet.crop((col*w+5,row*h+5,(col+1)*w-5,(row+1)*h-5))
        bg=ImageOps.fit(original.convert('RGB'),(872,816),Image.Resampling.LANCZOS)
    mask=Image.new("L",(1,744))
    mask.putdata([int(218*max(0,1-y/420)+255*max(0,(y-395)/348)**1.45) for y in range(744)])
    mask=mask.resize((720,744))
    tint=Image.new("RGB",(720,744),DARK)
    path=folder/'reel.mp4'
    args=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-s','720x1280','-pix_fmt','rgb24',
          '-r','25','-i','pipe:0','-i',str(folder/'speech.wav'),'-c:v','libx264','-preset','veryfast',
          '-crf','20','-pix_fmt','yuv420p','-c:a','aac','-ar','48000','-movflags','+faststart',str(path)]
    index=0
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for f in range(math.ceil(seconds*FPS)):
            t=f/FPS
            while index+1<len(events) and events[index+1][0]<=t:
                index+=1
            start,(scene,words)=events[index]
            dt=t-starts[scene]
            p=dt/max(.01,starts[scene+1]-starts[scene])
            x=round(12+126*(p if scene%2==0 else 1-p))
            y=round(35+27*math.sin(t*.5))
            im=Image.new('RGB',(W,H),DARK)
            im.paste(bg.crop((x,y,x+720,y+744)))
            im.paste(tint,(0,0),mask)
            d=ImageDraw.Draw(im)
            d.rounded_rectangle((50,142,244,187),22,fill=accent)
            put(d,69,165,"TECH BRIEF",23,DARK,164)
            put(d,267,165,item['topic'],22,PAPER,361,True)
            if scene==0 and dt<2.4:
                for k,part in enumerate(split(item['title'],16)):
                    w=min(586,round(font(62).getlength(part))+34)
                    top=398+k*80
                    d.rounded_rectangle((49,top,49+w,top+76),12,fill=DARK)
                    put(d,62,top+37,part,62,accent if k==0 else PAPER,w-24)
            else:
                delay=dt-2.4 if scene==0 else dt
                panel=example(item,scene,p)
                im.paste(panel,(44,421+round(90*max(0,1-delay/.28)**3)),panel)
            for j in range(4):
                a=52+147*j
                d.rounded_rectangle((a,719,a+137,725),3,fill='#474952')
                if j<=scene:
                    d.rounded_rectangle((a,719,a+max(2,137*(1 if j<scene else p)),725),3,fill=accent)
            row=words.split()
            mid=min(range(1,len(row)),key=lambda k:abs(len(' '.join(row[:k]))-len(' '.join(row[k:]))),default=1)
            two=[' '.join(row[:mid]),' '.join(row[mid:])] if len(words)>13 else [words]
            for k,phrase in enumerate(two):
                put(d,50,824+78*k+round(14*max(0,1-(t-start)/.13)**2),phrase,64,
                    accent if k==len(two)-1 else PAPER,571)
            put(d,53,1015,item['source'],22,'#B7BDCB',280)
            put(d,380,1015,'AI VOICE + VISUALS',20,'#B7BDCB',260,True)
            proc.stdin.write(im.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")
