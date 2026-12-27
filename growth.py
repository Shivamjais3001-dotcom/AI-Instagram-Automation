"""Nightly strategy. Keep all numeric audience insights in memory only."""
import json
import math
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median

IST = timezone(timedelta(hours=5, minutes=30))
FILE = Path("out/strategy.json")
HOOKS = ("#TechSawaal", "#TechUpdate")
CUTS = ("#QuickCuts", "#TechExplained")
TOPICS = ("#AIBrief", "#ToolBrief", "#TechBrief")
SLOTS = ("morning", "noon", "afternoon", "dusk", "evening")


def measurements(post):
    result = {}
    for row in post.get("metrics") or []:
        try:
            if row.get("value") is None: continue
            value = float(row["value"])
            if math.isfinite(value) and value >= 0:
                result[row["type"]] = value
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    length = post.get("duration")
    if length and 20 <= length <= 43 and "averageTimeWatched" in result:
        result["watch_fraction"] = min(1, result["averageTimeWatched"] / length)
    if result.get("reach", 0) >= 100:
        if "follows" in result:
            result["conversion"] = 1000 * result["follows"] / result["reach"]
        if {"shares", "saves"} <= result.keys():
            result["utility"] = 1000 * (result["shares"] + result["saves"]) / result["reach"]
    return result


def preference(rows, tags, metrics):
    # Only compare the same measure across formats with enough separate Reels.
    for key, margin in metrics:
        values = {tag: [m[key] for labels,m in rows if tag in labels and key in m]
                  for tag in tags}
        if min(map(len, values.values())) < 3:
            continue
        scores = {tag: median(v) for tag,v in values.items()}
        first, second = sorted(tags, key=scores.get, reverse=True)[:2]
        if scores[first] - scores[second] >= max(margin, .1 * scores[second]):
            return first
    return None


def analyse(media, now):
    rows, seen, cohorts = [], set(), [[], []]
    for post in media:
        if not post.get("sent") or post.get("media_product_type","REELS")!="REELS" or not post.get("id") or post["id"] in seen:
            continue
        seen.add(post["id"])
        try:
            age = (now - datetime.fromisoformat(post["timestamp"].replace("Z","+00:00"))).total_seconds()/86400
        except (ValueError,KeyError,AttributeError,TypeError):
            continue
        if not 1 <= age < 15:
            continue
        m = measurements(post)
        if "follows" in m:
            cohorts[int((age-1)//7)].append(m["follows"])
        if m.get("reach", 0) >= 100:
            rows.append((set(post["caption"].split()), m))
    # With at least three readings, try a specific follow invitation on low growth.
    current, previous = cohorts
    invite = len(current)>=3 and (sum(current)==0 or
             (len(previous)>=3 and sum(current)/len(current) < .8*sum(previous)/len(previous)))
    signals = [("conversion", .5), ("utility", 1), ("watch_fraction", .05)]
    return {"day":now.date().isoformat(),
            "invite":invite,
            "hook":preference(rows, HOOKS, signals),
            "cut":preference(rows, CUTS, [signals[2], signals[1], signals[0]]),
            "topic":preference(rows, TOPICS, signals),
            "follows_by_publish_week":[sum(v) if v else None for v in cohorts],
            "watch_samples":sum("watch_fraction" in m for _,m in rows)}


def nightly():
    from buffer_reels import account
    _, media, _ = account()
    result = analyse(media, datetime.now(IST))
    # Never persist the post data, watch times, follower counts or account identifiers.
    safe = {k:result[k] for k in ("day","hook","cut","topic")}
    safe["invite"]=result["invite"]
    FILE.parent.mkdir(parents=True,exist_ok=True)
    FILE.write_text(json.dumps(safe))
    summary = ["## Reel analysis", "Only sent Reels aged 1–14 days are compared.",
               "Follow metrics available" if result["follows_by_publish_week"][0] is not None else "Waiting for follow metrics",
               "Watch data available" if result["watch_samples"] else "Waiting for watch data"]
    summary += [k.title() + " — " + (safe[k] or "keep testing") for k in ("hook","cut","topic")]
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"],"a") as f:
            f.write("\n\n".join(summary)+"\n")
    print("Nightly analysis completed. No publishing.")


def feedback(media, now):
    """Use live, age-matched samples. Never infer a zero from a missing metric."""
    groups = {0: [], 1: [], 2: []}
    seen = set()
    recent = []
    available = set()
    for post in media:
        if not post.get("sent") or post.get("media_product_type","REELS") != "REELS":
            continue
        if not post.get("id") or post["id"] in seen:
            continue
        try:
            stamp = datetime.fromisoformat(post["timestamp"].replace("Z","+00:00"))
            age = (now-stamp).total_seconds()/86400
        except (AttributeError,KeyError,ValueError,TypeError):
            continue
        if not 1 <= age < 15:
            continue
        seen.add(post["id"])
        values = measurements(post)
        available.update(values)
        tags = set(post.get("caption","").split())
        row = (age,tags,values)
        groups[0 if age<3 else 1 if age<7 else 2].append(row)
        recent.append(row)
    recent.sort(key=lambda row:row[0])
    # Match by age band before comparing relative exposure across formats.
    relative = []
    dip = None
    for group in groups.values():
        group.sort(key=lambda row:row[0])
        for key in ("views","reach"):
            cohort = [(tags,m[key]) for _,tags,m in group if key in m]
            if len(cohort)<6:
                continue
            baseline = median(v for _,v in cohort)
            if baseline>0:
                relative.extend((tags,{"exposure":min(4,v/baseline)}) for tags,v in cohort)
            previous = median(v for _,v in cohort[3:6])
            if dip is None:
                dip=previous>=10 and median(v for _,v in cohort[:3]) < .7*previous
            break

    watch = [m["watch_fraction"] for _,_,m in recent[:3] if "watch_fraction" in m]
    weak_watch = len(watch)==3 and median(watch)<.35
    low_follows = (len(recent)>=3 and all(m.get("follows")==0 for _,_,m in recent[:3]))
    state = ("retention" if weak_watch else "discovery" if dip else
             "conversion" if low_follows else "explore")
    def winner(tags):
        return preference(relative,tags,[("exposure",.20)])
    return dict(state=state, hook=winner(HOOKS),cut=winner(CUTS),topic=winner(TOPICS),
                last_hook=next((t for t in HOOKS if recent and t in recent[0][1]),None),
                last_cut=next((t for t in CUTS if recent and t in recent[0][1]),None),
                signals=sorted(available & {"views","reach","watch_fraction","follows","saves","shares"}))


def apply_edit(style,edit):
    # Creator examples guide composition. The actual pacing follows our measured test.
    quick=style["cut"]==CUTS[0]
    edit["pace"]="snappy" if quick else "steady"
    if style["state"]=="retention":
        edit.update(framing="detail",transition="cut",opening=.80)
    elif style["state"]=="discovery":
        edit.update(opening=1.05,reverse_cover=True)
    if style["state"]=="conversion":
        edit["takeaway"]=True
    return edit


def choose(slot, media, now, measured_at=None):
    measured_at = measured_at or now
    report = feedback(media,measured_at)
    result = {}
    try:
        cached = json.loads(FILE.read_text())
        if isinstance(cached,dict) and cached.get("day") in {str(now.date()), str(now.date()-timedelta(days=1))}:
            result = cached
    except (OSError, ValueError):
        pass
    if media or not result:
        result = analyse(media,measured_at)
    if media:
        available={m["type"] for p in media if p.get("sent") for m in (p.get("metrics") or [])
                   if isinstance(m,dict) and m.get("type") in ("views","reach","follows","saves","shares","averageTimeWatched") and m.get("value") is not None}
        print("Buffer fields present:",",".join(sorted(available)) or "none")
    for key in ("hook","cut","topic"):
        result[key]=result.get(key) or report[key]
    print("Available mature metrics:", ",".join(report["signals"]) or "waiting")
    print("Editing experiment:", report["state"])
    i = now.date().toordinal()*len(SLOTS) + (SLOTS.index(slot) if slot in SLOTS else 0)
    def variant(key, options, cycle):
        best = result.get(key)
        if best not in options:
            return options[(i//cycle)%2]
        # Reserve one slot in five for the alternate format.
        return options[1-options.index(best)] if i%5 == (cycle-1) else best
    hook,cut=variant("hook",HOOKS,1),variant("cut",CUTS,2)
    state=report["state"]
    if state=="discovery" and not result.get("hook") and report["last_hook"]:
        hook=HOOKS[1-HOOKS.index(report["last_hook"])]
    if state=="retention" and not result.get("cut"):
        cut=CUTS[1] if report["last_cut"]==CUTS[0] else CUTS[0]
    return {"invite":(result.get("invite") is True or state=="conversion") and i%3!=0,
            "state":state, "hook":hook, "cut":cut,
            "topic":result.get("topic") if result.get("topic") in TOPICS and (not media or i%5!=3) else None}


if __name__=="__main__":
    nightly()
