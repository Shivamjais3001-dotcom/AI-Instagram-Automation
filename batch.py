"""One Buffer snapshot for planning. Read the live account again before every upload."""
import os
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime
import daily
import recovery
import licensed

ROOT=Path("out/daily")


def plan_batch():
    live=recovery.rolling() and bool(os.getenv("BUFFER_API_KEY"))
    if not live:
        daily.plan(recovery.slot_for(datetime.now(daily.IST)))
        return
    snapshot=daily.account()
    deadline=time.monotonic()+850
    for index in range({"schedule":3,"workflow_dispatch":2}.get(os.getenv("GITHUB_EVENT_NAME"),1)):
        if time.monotonic()>=deadline:
            break
        daily.OUT=ROOT if not index else ROOT/f"next{index}"
        daily.plan(None,snapshot)
        if not (daily.OUT/"plan.json").exists():
            break
        data=daily.load_plan()
        story=data["story"]
        snapshot[1].append(dict(media_product_type="REELS",sent=False,metrics=[],
            caption=data["script"]["lines"][0]+" #Brief"+data["slot"].title()+" "+story["link"]+" "+story["footage"],
            timestamp=data["target"]))
        if datetime.fromisoformat(data["target"]).timestamp()-time.time()<2400:
            break


def process(mode):
    if mode=="post" and (not recovery.live_event() or os.getenv("AUTO_PUBLISH")!="yes"):
        raise RuntimeError("Publishing disabled")
    ready=0
    for name in (".","next1","next2"):
        daily.OUT=ROOT/name
        if not (daily.OUT/"plan.json").exists():
            continue
        movie=daily.OUT/"reel.mp4"
        if mode=="render":
            try:
                subprocess.run([sys.executable,"personal_voice.py"],env=dict(os.environ,REEL_ITEM=name),
                               check=True,timeout=1050)
                (daily.OUT/"verified").touch()
                ready+=1
            except (subprocess.SubprocessError,OSError):
                print("::warning::Render or voice check failed",name)
            continue
        if not (daily.OUT/"verified").exists():
            continue
        if mode=="verify":
            licensed.quality(movie)
        elif mode=="post":
            data=daily.load_plan()
            now=datetime.now(daily.IST)
            if data.get("target") and (data["slot"],datetime.fromisoformat(data["target"])) not in recovery.candidates(now):
                print("::warning::Slot expired before upload",data["slot"])
                continue
            print("Submitting verified plan",data["day"],data["slot"],flush=True)
            daily.post()
        ready+=1
    if not ready:
        raise RuntimeError("No verified Reel ready")


if __name__=="__main__":
    if sys.argv[1]=="plan":
        plan_batch()
    else:
        process(sys.argv[1])
