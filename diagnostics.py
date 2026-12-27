"""Read-only service checks. Never print responses, credentials, or media."""
import base64
import os
import subprocess
from datetime import datetime
from pathlib import Path
import daily
import licensed


def voice():
    sample = base64.b64decode(os.environ["VOICE_REF_B64"].strip(), validate=True)
    result = subprocess.run(["ffmpeg", "-v", "error", "-f", "ogg", "-i", "pipe:0",
                             "-t", "10", "-ar", "24000", "-ac", "1", "-f", "s16le", "pipe:1"],
                            input=sample, capture_output=True, check=True, timeout=15)
    return len(result.stdout) >= 48000 and any(result.stdout)


def buffer():
    import buffer_reels
    if os.getenv("IG_HANDLE", "").strip().lstrip("@").casefold() != "freeg_yan01":
        return False
    buffer_reels.account()
    buffer_reels.account()
    return True


def youtube():
    now = datetime.now(daily.IST)
    videos = licensed.discover(now, now)
    print("Eligible YouTube search results", len(videos))
    if videos:
        print("Matching licensed downloads", len(licensed.commons_matches([v["id"] for v in videos])))
    return True


def check(name, fn):
    try:
        status = "OK" if fn() else "NOT READY"
    except licensed.Reject as e:
        status = str(e)
    except Exception as e:
        status = type(e).__name__ + " " + str(getattr(e, "code", ""))
    line = "Service check " + name + " = " + status
    print(line, flush=True)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as f:
            print("- " + line, file=f)
    return status == "OK"


if __name__ == "__main__":
    import sys
    checks = {
        "voice_decode": voice,
        "buffer_read": buffer,
        "publishing_enabled": lambda: os.getenv("AUTO_PUBLISH") == "yes",
        "commons_read": lambda: isinstance(licensed.commons_matches(["zql48do23Sc"]), dict),
        "gemini": lambda: licensed.model([{"text":'Return exactly {"ready":true} as JSON.'}],0).get("ready") is True,
        "youtube": youtube,
    }
    results = [check(k, checks[k]) for k in sys.argv[1:]]
    if not all(results):
        raise SystemExit(1)
