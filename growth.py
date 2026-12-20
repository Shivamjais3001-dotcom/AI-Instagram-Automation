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
SLOTS = ("morning", "afternoon", "evening")


def measurements(post):
    result = {}
    for row in post.get("metrics") or []:
        try:
            value = float(row["value"])
            if math.isfinite(value) and value >= 0:
                result[row["type"]] = value
        except (KeyError, TypeError, ValueError):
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
        if not post.get("sent") or post["id"] in seen:
            continue
        seen.add(post["id"])
        age = (now - datetime.fromisoformat(post["timestamp"].replace("Z","+00:00"))).total_seconds()/86400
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


def choose(slot, media, now):
    result = {}
    try:
        cached = json.loads(FILE.read_text())
        if isinstance(cached,dict) and cached.get("day") in {str(now.date()), str(now.date()-timedelta(days=1))}:
            result = cached
    except (OSError, ValueError):
        pass
    if not result:
        result = analyse(media, now)
    i = now.date().toordinal()*3 + (SLOTS.index(slot) if slot in SLOTS else 0)
    def variant(key, options, cycle):
        best = result.get(key)
        if best not in options:
            return options[(i//cycle)%2]
        # Reserve one slot in five for the alternate format.
        return options[1-options.index(best)] if i%5 == (cycle-1) else best
    return {"invite":result.get("invite") is True and i%3!=0, "hook":variant("hook",HOOKS,1),"cut":variant("cut",CUTS,2),
            "topic":result.get("topic") if result.get("topic") in TOPICS else None}


if __name__=="__main__":
    nightly()
