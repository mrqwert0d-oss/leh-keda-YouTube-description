#!/usr/bin/env python3
"""تحديث كروت الفيديوهات في index.html من فيد قناة ليه كده على يوتيوب."""

import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

CHANNEL_ID = "UCBm2PiA74l9yNQyZPAEjSFg"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=" + CHANNEL_ID
PAGE = "index.html"

MONTHS = [
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر",
]
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
VIDEOS_RE = re.compile(r"(var VIDEOS = )(\[[^\n]*\])(;)")
DATE_RE = re.compile(r"(الفيديوهات محدّثة النهارده )(\d+ [^\n.]*?)(\.| والأفكار)")

def clean_title(raw):
    return re.sub(r"\s+", " ", raw.split("#")[0]).strip()

def arabic_date(iso, with_year=False):
    from datetime import datetime
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if with_year:
        return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)
    return "%d %s" % (d.day, MONTHS[d.month - 1])

def fetch_feed():
    req = urllib.request.Request(FEED, headers={"User-Agent": "leh-keda-page/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

def main():
    with open(PAGE, encoding="utf-8") as fh:
        page = fh.read()

    match = VIDEOS_RE.search(page)
    if not match:
        print("لم أجد var VIDEOS في index.html", file=sys.stderr)
        return 1

    videos = json.loads(match.group(2))
    known = {v["href"].rstrip("/").split("/")[-1] for v in videos}

    root = ET.fromstring(fetch_feed())
    entries = []
    for entry in root.findall("a:entry", NS):
        vid = entry.find("yt:videoId", NS).text.strip()
        title = clean_title(entry.find("a:title", NS).text or "")
        published = entry.find("a:published", NS).text
        entries.append((published, vid, title))

    entries.sort(key=lambda e: e[0])
    added = []
    for published, vid, title in entries:
        if vid in known:
            continue
        videos.append({
            "title": title,
            "href": "https://youtube.com/shorts/" + vid,
            "date": arabic_date(published),
        })
        known.add(vid)
        added.append(title)

    if not added:
        print("مفيش فيديو جديد.")
        return 0

    new_array = json.dumps(videos, ensure_ascii=False, separators=(",", ":"))
    page = VIDEOS_RE.sub(lambda m: m.group(1) + new_array + m.group(3), page, count=1)

    newest = entries[-1][0]
    page = DATE_RE.sub(
        lambda m: m.group(1) + arabic_date(newest, with_year=True) + m.group(3), page, count=1
    )

    with open(PAGE, "w", encoding="utf-8") as fh:
        fh.write(page)

    print("اتضاف %d فيديو: %s" % (len(added), " | ".join(added)))
    return 0

if __name__ == "__main__":
    sys.exit(main())
