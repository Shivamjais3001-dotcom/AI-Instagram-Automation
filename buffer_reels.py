"""Buffer transport. Only final MP4s leave the runner."""
import base64
import json
import os
import re
import time
from pathlib import Path
from datetime import datetime, timedelta, timezone
from main import call
from recovery import live_event


def auth():
    return {"Authorization": "Bearer " + os.environ["BUFFER_API_KEY"]}


def query(body):
    # Retry reads only. A lost createPost response could already have queued the Reel.
    for delay in (0, 5, 20):
        if delay:
            time.sleep(delay)
        try:
            response = call("https://api.buffer.com", {**auth(), "Content-Type": "application/json"},
                            json.dumps({"query": body}).encode())
            break
        except OSError as exc:
            if body.lstrip().startswith("mutation") or delay==20 or getattr(exc,"code",500) < 500:
                raise
    if response.get("errors") or not response.get("data"):
        raise RuntimeError("Buffer query failed. Check permissions and schema.")
    return response["data"]


def channel_query(org):
    return "{channels(input:{organizationId:"+json.dumps(org)+"}){id service name isDisconnected isLocked}}"


def account():
    handle = os.environ["IG_HANDLE"].strip().lstrip("@").casefold()
    if not handle:
        raise ValueError("Instagram handle missing")
    # Reuse only the IDs inside one isolated job. Never upload this file.
    tmp=os.getenv("RUNNER_TEMP")
    cache=Path(tmp)/"reel-channel.json" if tmp and os.getenv("GITHUB_ACTIONS")=="true" and handle=="freeg_yan01" else None
    known=None
    if cache and cache.exists():
        known=json.loads(cache.read_text())
    if known:
        org,channel=known
    else:
        orgs=query("{account{organizations{id}}}")["account"]["organizations"]
        matches=[]
        for entry in orgs:
            channels=query(channel_query(entry["id"]))["channels"]
            for c in channels:
                if c["service"]=="instagram" and c["name"].lstrip("@").casefold()==handle:
                    if c["isDisconnected"] or c["isLocked"]:
                        raise ValueError("Instagram channel unavailable")
                    matches.append((entry["id"],c["id"]))
        if len(matches)!=1:
            raise ValueError("Expected one matching Instagram channel")
        org,channel=matches[0]
    base=("posts(first:50,input:{organizationId:"+json.dumps(org)+
          ",filter:{channelIds:["+json.dumps(channel)+"]}}){edges{node{id text status sentAt dueAt createdAt externalLink}}}")
    fields=base.replace("createdAt","createdAt assets{... on VideoAsset{video{durationMs}}} metrics{type value}")
    if live_event() or (os.getenv("ROLLING_QUEUE")=="yes" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("BUFFER_API_KEY")):
        fields+=" pending:"+base.replace("filter:{channelIds:", "filter:{status:[scheduled] channelIds:")
    if known:
        fields+=" "+channel_query(org)[1:-1]
    result=query("{"+fields+"}")
    if known and not any(c["id"]==channel and c["service"]=="instagram" and
            c["name"].lstrip("@").casefold()==handle and not c["isDisconnected"] and not c["isLocked"]
            for c in result["channels"]):
        raise ValueError("Instagram channel changed")
    if cache and not known:
        cache.write_text(json.dumps([org,channel]))
    posts=result["posts"]
    pending=result["pending"] if "pending:" in fields else {"edges":[]}
    by_id = {e["node"]["id"]:e for e in pending["edges"]}
    by_id.update({e["node"]["id"]:e for e in posts["edges"]})
    print("Buffer Instagram channel verified.")
    media = []
    for edge in by_id.values():
        p = edge["node"]
        if p.get("status") in ("failed","draft"):
            continue
        if "#Brief" in (p["text"] or ""):
            if p["status"]=="scheduled" and not p.get("dueAt"):
                raise RuntimeError("Queued post missing due time")
            duration = next((a["video"]["durationMs"] for a in p.get("assets") or []
                             if a and a.get("video") and a["video"].get("durationMs")), None)
            if duration and duration > 1000:
                duration /= 1000
            media.append(dict(id=p["id"], external_link=p.get("externalLink"), sent=bool(p["sentAt"] and p["status"]=="sent"), duration=duration, caption=p["text"], media_product_type="REELS", metrics=p.get("metrics") or [],
                              timestamp=p["sentAt"] or p["dueAt"] or p["createdAt"]))
    return (org,channel), media, None


def publish(target, path, caption, target_time=None):
    if os.getenv("AUTO_PUBLISH") != "yes" or not live_event():
        raise ValueError("Scheduled publication disabled")
    org, channel = target
    if not 0 < path.stat().st_size <= 100_000_000 or path.name != "reel.mp4":
        raise ValueError("Expected final Reel under 100 MB")
    def encode(s):
        return base64.b64encode(s.encode()).decode()
    video = path.read_bytes()
    asset = call("https://uploads.buffer.com/uploads", {
        **auth(), "Tus-Resumable": "1.0.0", "Upload-Length": str(len(video)),
        "Content-Type": "application/offset+octet-stream",
        "Upload-Metadata": "filename " + encode(path.name) + ",organizationId " + encode(org)
    }, video)
    if asset.get("type") != "video" or asset.get("status") != "ready":
        raise RuntimeError("Video not ready")
    earliest = datetime.now(timezone.utc) + timedelta(minutes=5)
    due = max(earliest, target_time.astimezone(timezone.utc)) if target_time else earliest
    post = query('''mutation { createPost(input:{
        schedulingType:automatic mode:customScheduled
        metadata:{instagram:{type:reel shouldShareToFeed:true isAiGenerated:true}}
        channelId:%s text:%s dueAt:%s assets:[{video:{id:%s metadata:{thumbnailOffset:400}}}]
    }) { ... on PostActionSuccess {post{id channelId status dueAt}} ... on MutationError {message} } }''' %
        tuple(json.dumps(v) for v in (channel, caption, due.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                                      asset["id"])))["createPost"]
    if not post.get("post", {}).get("id"):
        raise RuntimeError("Buffer did not confirm scheduling")
    print("Buffer scheduled one Reel. Delivery is not yet confirmed.",flush=True)
    if due > earliest + timedelta(seconds=15):
        created=post["post"]
        if created.get("channelId")==channel and created.get("status")=="scheduled" and created.get("dueAt"):
            stamp=datetime.fromisoformat(created["dueAt"].replace("Z","+00:00"))
            if abs((stamp-due).total_seconds())<2:
                print("Buffer queue verified for",stamp.isoformat(),"Delivery pending.")
                return
        return verify_queue(created["id"], channel, due)
    verify_delivery(post["post"]["id"], channel)


def verify_queue(post_id, channel, due):
    for wait in (0, 5, 15):
        if wait:
            time.sleep(wait)
        post=query("{post(input:{id:"+json.dumps(post_id)+"}){id channelId status dueAt}}")["post"]
        if not post:
            continue
        if post["id"]!=post_id or post["channelId"]!=channel or post["status"]=="failed":
            raise RuntimeError("Unexpected queued Reel or channel")
        if post["status"]=="scheduled" and post.get("dueAt"):
            stamp=datetime.fromisoformat(post["dueAt"].replace("Z","+00:00"))
            if abs((stamp-due).total_seconds())<2:
                print("Buffer queue verified for", stamp.isoformat(), "Delivery pending.")
                return
    raise RuntimeError("Queue unverified. Inspect Buffer before retrying.")


def verify_delivery(post_id, channel):
    """Poll only the submitted post. Never resubmit a delayed Reel."""
    for delay in (330, 60, 120, 180):
        time.sleep(delay)
        try:
            post = query("{post(input:{id:" + json.dumps(post_id) +
                         "}){id channelId status sentAt externalLink}}")["post"]
        except (OSError, RuntimeError):
            continue
        if not post or post["id"] != post_id or post["channelId"] != channel:
            raise RuntimeError("Unable to verify the expected Buffer post and channel")
        if post["status"] == "failed":
            raise RuntimeError("Delivery failed. Check Buffer before retrying.")
        link = (post.get("externalLink") or "").split("?")[0].split("#")[0]
        if post["status"] == "sent" and post.get("sentAt") and re.fullmatch(
                r"https://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:reel|p|reels)/[\w-]+/?", link):
            print("Buffer confirmed Instagram delivery", link)
            return link
    raise RuntimeError("Delivery unconfirmed. Check the Buffer queue before retrying.")
