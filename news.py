"""Read RSS and Atom. Keep headlines published in the last 24 hours."""
import re
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import unescape
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

FEEDS = {
    "OpenAI": "https://openai.com/news/rss.xml",
    "Google AI": "https://blog.google/technology/ai/rss/",
    "TechCrunch": "https://techcrunch.com/category/artificial-intelligence/feed/",
    "The Verge": "https://www.theverge.com/rss/index.xml",
    "MIT Tech Review": "https://www.technologyreview.com/feed/",
}


def clean(text):
    return " ".join(re.sub("<[^>]*>", " ", unescape(text)).split())


def parse(data, source, now):
    for item in ET.fromstring(data).iter():
        if item.tag.split("}")[-1] not in ("item", "entry"):
            continue
        fields = {e.tag.split("}")[-1]: (e.get("href") or e.text or "").strip()
                  for e in item}
        stamp = fields.get("pubDate") or fields.get("published") or fields.get("date", "")
        try:
            try:
                date = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            except ValueError:
                date = parsedate_to_datetime(stamp)
            if not date.tzinfo or not timedelta() <= now-date <= timedelta(days=1):
                continue
            link = fields.get("link", "").split("?")[0].split("#")[0]
            if not link.startswith("https://") or not urlsplit(link).hostname:
                continue
        except (TypeError, ValueError, OverflowError):
            continue
        title = clean(fields.get("title", ""))
        summary = clean(fields.get("description") or fields.get("summary", ""))
        if title and summary:
            yield dict(source=source, title=title[:200], summary=summary[:650],
                       link=link, date=date.astimezone(timezone.utc).isoformat())


def unique(stories):
    seen = set()
    for s in sorted(stories, key=lambda x: x["date"], reverse=True):
        keys = {s["link"], re.sub(r"\W", "", s["title"].casefold())}
        if not keys & seen:
            seen.update(keys)
            yield s


def collect():
    rows = []
    now = datetime.now(timezone.utc)
    for source, url in FEEDS.items():
        try:
            with urlopen(Request(url, headers={"User-Agent": "TechBriefRSS/1.0"}), timeout=15) as r:
                rows.extend(parse(r.read(8_000_000), source, now))
        except (OSError, ET.ParseError, ValueError) as exc:
            print(source, type(exc).__name__)
    if not rows:
        raise RuntimeError("No recent items. Check the feed dates and connections.")
    return list(unique(rows))
