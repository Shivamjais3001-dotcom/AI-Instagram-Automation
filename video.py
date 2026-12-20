"""Motion graphics for a 9:16 tech news brief. No online asset dependencies."""
import math
import subprocess
import wave
from array import array
from functools import lru_cache
from math import cos, sin, pi
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 25
MINT, SKY, WHITE = "#9FFFD0", "#73CFFF", "#F3F8FF"
INK, GRAY = "#061221", "#98B0CA"
CX, CY = 350, 414


@lru_cache(maxsize=90)
def font(size, mono=False):
    face = "DejaVuSansMono" if mono else "DejaVuSans-Bold"
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + face + ".ttf", size)


def background(source):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    for r in range(500, 0, -2):
        k = (1-r/500)**2
        d.ellipse((CX-r,CY-r,CX+r,CY+r), fill=(6,18+int(65*k),33+int(92*k)))
    for x in range(30, W, 32):
        for y in range(222, 615, 32):
            d.point((x,y), fill="#476A83")
    for j in range(3):
        x=54+12*j
        d.polygon([(x,162),(x+9,162),(x+17,139),(x+8,139)], MINT)
    d.text((109,151),"TECH BRIEF",WHITE,font(26),anchor="lm")
    d.text((639,151),"AI  /  TECH",GRAY,font(19,True),anchor="rm")
    d.line((56,966,632,966),"#2C4056",2)
    d.text((56,995),source,WHITE,font(21),anchor="lm")
    tag = ("OFFLINE DEMO" if source=="Demo" else "AI VOICE")
    d.text((634,995),tag,MINT,font(17,True),anchor="rm")
    return im


def point(angle, radius):
    return (CX+cos(angle)*radius,CY+sin(angle)*radius)


def instrument(d, time, scene, p, aviation):
    # One continuous clock keeps the decorative dial moving across edits.
    for j in range(72):
        a = j*pi/36
        d.line((point(a,189),point(a,181 if j%6==0 else 186)), "#4A788E", 2)
    if aviation and scene in (0,1,3):
        for r in (46,92,138,171):
            d.ellipse((CX-r,CY-r,CX+r,CY+r),outline="#235574",width=2)
        for j in range(8):
            d.line((point(j*pi/4,0),point(j*pi/4,171)), "#245273")
        a = time*1.65
        for j in range(55):
            b=a-j*.013
            d.line(((CX,CY),point(b,170)),(28,126-j,129-j),3)
        d.line(((CX,CY),point(a,171)),MINT,3)
        for j in range(6):
            x,y=point(j*2.4+time*.04,75+16*j)
            d.ellipse((x-4,y-4,x+4,y+4),fill=SKY)
        angle=(-.48,.28,0,-.22)[scene]
        x,y=point(angle,230*p-115)
        def local(u,v):
            return (x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle))
        for j in range(1,int(p*14)+1):
            d.line((local(-35-j*12,0),local(-40-j*12,0)),MINT,3)
        half=[(39,0),(32,-5),(11,-6),(-7,-35),(-14,-35),(-6,-6),(-26,-4),(-32,-13),(-36,-13),(-32,0)]
        d.polygon([local(u,v) for u,v in half+[(u,-v) for u,v in half[::-1]]],WHITE)
    else:
        # Rotate an ellipsoid of points in 3D and project it onto the screen.
        tilt=.34*sin(time*.7)+.42
        for i in range(-10,11):
            lat=i*pi/22
            n=max(6,round(42*cos(lat)))
            for j in range(n):
                a=2*pi*j/n+time*.74
                x,y,z=cos(a)*cos(lat),sin(lat),sin(a)*cos(lat)
                scale=144/(1-.19*z)
                u=CX+scale*(x*cos(tilt)-y*sin(tilt))
                v=CY+scale*(x*sin(tilt)+y*cos(tilt))
                r=2+z
                d.ellipse((u-r,v-r,u+r,v+r),fill=MINT if z>.65 else SKY if z>0 else "#215371")
        orbit=[(CX+218*cos(a)+20*sin(a),CY-68*cos(a)+43*sin(a)) for a in (j*pi/90 for j in range(181))]
        d.line(orbit[:91],WHITE,2)
        u,v=orbit[int(time*50)%180]
        d.ellipse((u-7,v-7,u+7,v+7),fill=MINT)


def typeset(text):
    words=text.split()
    for size in range(57, 17, -1):
        face=font(size)
        space=face.getlength(" ")
        widths=[face.getlength(w) for w in words]
        rows=[[]]
        x=0
        for i,w in enumerate(widths):
            if x+w>566:
                rows.append([])
                x=0
            rows[-1].append((i,x))
            x+=w+space
        if max(widths)<=566 and len(rows)*(size+8)<=260:
            break
    else:
        raise ValueError("Text too long for portrait title")
    return face, rows, words


def render(lines, source, audio, output, *, claim=False):
    if len(lines)!=4 or (audio and len(audio)!=4):
        raise ValueError("Expected four scenes")
    clips=[]
    durations=[]
    for i in range(4):
        if audio:
            with wave.open(str(audio[i])) as w:
                if w.getparams()[:3] != (1,2,24000):
                    raise ValueError("Expected mono 24 kHz signed 16-bit WAV")
                samples=array("h",w.readframes(w.getnframes()))
        else:
            samples=array("h",[0])*96000
        clips.append(samples)
        durations.append(len(samples)/24000)
    total=sum(durations)
    if not 4<=total<=60 or min(durations)<=0:
        raise ValueError("Unexpected audio length")
    story=" ".join(lines).lower()
    aviation=any(k in story for k in ("faa ", "air traffic", "aviation", "airport"))
    bg=background(source)
    args=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-s","720x1280",
          "-pix_fmt","rgb24","-r",str(FPS),"-i","pipe:0"]
    if audio:
        for path in audio:
            args+=["-i",str(path)]
        args+=["-filter_complex","[1:a][2:a][3:a][4:a]concat=n=4:v=0:a=1[a]","-map","0:v","-map","[a]"]
    else:
        args+=["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
    args+=["-t",str(total),"-c:v","libx264","-crf","18","-preset","veryfast","-pix_fmt","yuv420p",
           "-c:a","aac","-ar","48000","-movflags","+faststart",str(output)]
    start=0
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i,seconds in enumerate(durations):
            face,rows,words=typeset(lines[i])
            weights=[len(w)+2 for w in words]
            samples=clips[i]
            for f in range(round(start*FPS),round((start+seconds)*FPS)):
                t=f/FPS
                p=max(0,(t-start)/seconds)
                im=bg.copy()
                d=ImageDraw.Draw(im)
                instrument(d,t,i,p,aviation)
                for j in range(4):
                    x=56+146*j
                    d.rounded_rectangle((x,190,x+136,195),2,fill="#283C52")
                    if j<=i:
                        d.rounded_rectangle((x,190,x+136*(p if i==j else 1),195),2,fill=MINT)
                section=("WHISTLEBLOWER CLAIM" if claim or "whistleblower" in story else "HEADLINE","CONTEXT","IMPACT","TAKEAWAY")[i]
                d.text((56,645),f"0{i+1}  /  {section}",MINT,font(22,True),anchor="lm")
                for j in range(22):
                    a=int((t-start)*24000)+(j-11)*540
                    level=max(map(abs,samples[max(0,a):max(0,a+540)]),default=0)
                    h=2+int(14*math.sqrt(level/32768))
                    x=482+j*7
                    d.rounded_rectangle((x,645-h,x+3,645+h),1,SKY)
                # Approximate line emphasis by text length, not word-level alignment.
                passed=0
                for j,row in enumerate(rows):
                    end=passed+sum(weights[k] for k,_ in row)
                    active=passed<=p*sum(weights)<end
                    rise=max(0,1-max(0,t-start-j*.045)/.28)**3
                    y=687+j*(face.size+8)+round(28*rise)
                    for k,x in row:
                        d.text((54+x,y),words[k],MINT if active else WHITE,face,anchor="la")
                    passed=end
                if i and t-start<.26:
                    x=round(W*max(0,(t-start)/.26))
                    d.rectangle((x,0,W,H),INK)
                    d.rectangle((x,0,x+12,H),MINT)
                proc.stdin.write(im.tobytes())
            start+=seconds
        proc.stdin.close()
        if proc.wait():
            raise subprocess.CalledProcessError(proc.returncode,args)
