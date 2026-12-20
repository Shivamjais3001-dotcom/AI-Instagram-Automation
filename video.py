"""Render four vertical cards with timed progress and an AAC soundtrack."""
import subprocess
import tempfile
import wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
ACCENT = "#BCFF66"


def card(text, source, i, path):
    im = Image.new("RGB", (720, 1280), "#10132A")
    d = ImageDraw.Draw(im)
    def label(x, y, s, size, color="white"):
        d.text((x,y), s, fill=color, font=ImageFont.truetype(FONT, size))
    label(56, 166, "TECH   /   BRIEF", 24, ACCENT)
    label(540, 166, f"0{i+1} / 04", 21)
    for j in range(4):
        d.rounded_rectangle((56+j*149,226,191+j*149,234),4,
                            fill=ACCENT if j <= i else "#414567")
    for j in range(9):
        x = 65 + j*15
        d.ellipse((x,285+j*4,x+130,415-j*4),outline=ACCENT if j==i*2 else "#787CFB",width=3)
    label(56, 458, ["HEADLINE","CONTEXT","IMPACT","TAKEAWAY"][i],22,"#ABB4FC")
    for size in range(60, 26, -1):
        font = ImageFont.truetype(FONT, size)
        lines = [""]
        for word in text.split():
            trial = (lines[-1]+" "+word).strip()
            if font.getlength(trial)>550:
                lines.append(word)
            else:
                lines[-1]=trial
        if len(lines)*(size+14)<=430 and all(font.getlength(l)<=550 for l in lines):
            break
    else:
        raise ValueError("Script too long for the card")
    for j,line in enumerate(lines):
        label(54,510+j*(size+14),line,size)
    label(56,970,source,23,ACCENT)
    label(56,1012,"DEMO  /  OFFLINE" if source=="Demo" else "AI NARRATION",18,"#ABB4FC")
    im.save(path)


def render(lines, source, audio, output):
    with tempfile.TemporaryDirectory() as tmp:
        args = ["ffmpeg","-loglevel","error","-y"]
        filters=[]
        total=0
        for i,line in enumerate(lines):
            path = Path(tmp)/f"{i}.png"
            card(line,source,i,path)
            seconds=4
            if audio:
                with wave.open(str(audio[i])) as w:
                    seconds=w.getnframes()/w.getframerate()
            total+=seconds
            args+=["-loop","1","-framerate","25","-t",str(seconds),"-i",str(path)]
            filters.append(f"[{i}:v]setpts=PTS-STARTPTS[v{i}]")
        if not 4<=total<=60:
            raise ValueError("Unexpected audio length")
        if audio:
            for a in audio:
                args+=["-i",str(a)]
            filters.append("[4:a][5:a][6:a][7:a]concat=n=4:v=0:a=1[a]")
        else:
            args+=["-f","lavfi","-i","anullsrc=r=48000:cl=stereo"]
            filters.append("[4:a]anull[a]")
        filters.append("[v0][v1][v2][v3]concat=n=4:v=1:a=0[v]")
        subprocess.run(args+["-filter_complex",";".join(filters),"-map","[v]","-map","[a]",
                             "-t",str(total),"-c:v","libx264","-preset","veryfast","-pix_fmt",
                             "yuv420p","-c:a","aac","-ar","48000","-movflags","+faststart",
                             str(output)],check=True)
