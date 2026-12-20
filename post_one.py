"""Publish one selected preview exactly as reviewed, when explicitly enabled."""
import os
from pathlib import Path
import subprocess
from lessons import LESSONS
from main import graph,publish

def post_one(slug, root):
    choice=next(item for item in LESSONS if item['slug']==slug)
    folder=Path(root)/slug
    path=folder/"reel.mp4"
    if (folder/"speech.wav").exists() and "AI-generated visuals" not in (folder/"caption.txt").read_text():
        raise ValueError("Old graphics. Generate a fresh lesson preview before posting.")
    caption=(folder/"caption.txt").read_text()
    if choice["url"] not in caption or not caption.startswith(" ".join(choice["script"])):
        raise ValueError("Preview does not match this lesson")
    length=float(subprocess.check_output(["ffprobe","-v","error","-show_entries",
                    "format=duration","-of","csv=p=0",str(path)]))
    if not 20<length<=60.1:
        raise ValueError("Invalid duration")
    uid=os.environ["IG_USER_ID"]
    if not uid.isdigit():
        raise ValueError("Numeric professional account ID required")
    recent=graph(uid+"/media?fields=caption&limit=50")["data"]
    if any(choice["url"] in m.get("caption","") for m in recent):
        print("Already posted recently")
        return
    publish(uid,path,caption)

if __name__=="__main__":
    post_one(os.environ["LESSON"],"reviewed")
