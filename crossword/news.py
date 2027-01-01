"""Collect one day of news.

Free sources, all fetched over plain HTTPS and all keyed by date:

* The papers' own feeds (The Hindu, Hindustan Times, NDTV) for each section.
  These are the daily pull: run it today and you get today's paper. They only
  carry the last day or so, which is why the next source exists.
* Google News search results for a topic, restricted to one day with the
  after:/before: operators. This is what reaches back to an exact past day.
* The English Wikipedia current-events page for the day. Gives one sentence per
  story with the news article it cites, and the article text is fetched from
  that citation where the publisher allows it.

Everything is cached under data/news/<date>.json so a run can be repeated, or
made offline, without touching the network.
"""
import datetime
import html
import gzip
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from email.utils import parsedate_to_datetime

from . import text

UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/120.0 Safari/537.36")
CONTACT = "dubdub-crossword-assignment/1.0 (mdusmanmd50@gmail.com)"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

TOPIC_QUERIES = {
    "sports": ["cricket", "football", "tennis", "hockey", "olympics", "test match",
               "world cup", "league", "badminton", "athletics"],
    "entertainment": ["film", "music", "bollywood", "television", "box office",
                      "web series", "album", "actor"],
    "current_affairs": ["politics", "business", "technology", "economy", "parliament",
                        "supreme court", "startup", "artificial intelligence"],
}

TOPIC_WORDS = {
    "sports": ["cricket", "football", "hockey", "tennis", "badminton", "olympic", "match",
               "series", "wicket", "goal", "league", "cup", "tournament", "coach", "squad",
               "batsman", "bowler", "striker", "athlete", "medal", "sport"],
    "entertainment": ["film", "movie", "bollywood", "music", "album", "song", "actor",
                      "actress", "celebrity", "box office", "trailer", "series", "cinema",
                      "singer", "director", "screen", "ott", "star"],
    "current_affairs": ["politic", "election", "parliament", "minister", "government",
                        "economy", "economic", "business", "market", "company", "technology",
                        "tech", "court", "law", "policy", "trade", "bank", "budget", "bill",
                        "party", "leader", "summit", "deal", "stake", "ai "],
}

SECTION_TOPIC = [
    ("sports", "sports"),
    ("arts and culture", "entertainment"),
    ("business and economy", "current_affairs"),
    ("politics and elections", "current_affairs"),
    ("science and technology", "current_affairs"),
    ("international relations", "current_affairs"),
    ("armed conflicts and attacks", "current_affairs"),
    ("disasters and accidents", "current_affairs"),
    ("law and crime", "current_affairs"),
    ("health and environment", "current_affairs"),
]

BLOCKED_BODY_DOMAINS = {"reuters.com", "bloomberg.com", "ft.com", "wsj.com", "nytimes.com"}


def _get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-IN,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return resp.geturl(), raw.decode("utf-8", "ignore")


def _ist_date(stamp):
    try:
        dt = parsedate_to_datetime(stamp)
    except (TypeError, ValueError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(IST).date().isoformat()


def _rss_items(xml):
    out = []
    for chunk in re.findall(r"<item>(.*?)</item>", xml, re.S):
        def field(tag):
            m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", chunk, re.S)
            return m.group(1) if m else ""
        title = field("title")
        title = re.sub(r"^\s*<!\[CDATA\[(.*?)\]\]>\s*$", r"\1", title, flags=re.S)
        source = re.sub(r"<[^>]+>", "", field("source"))
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        out.append({
            "title": html.unescape(re.sub(r"\s+", " ", title)).strip(),
            "link": field("link").strip(),
            "published": field("pubDate").strip(),
            "publisher": re.sub(r"<[^>]+>", "", source).strip(),
        })
    return out


# Real newspaper feeds, one per section. These carry the last day or so, which is
# what makes a daily run a daily pull from the papers themselves; Google News
# search is what reaches back to an exact past day.
NEWSPAPER_FEEDS = {
    "sports": [
        "https://www.thehindu.com/sport/feeder/default.rss",
        "https://www.hindustantimes.com/feeds/rss/sports/rssfeed.xml",
        "https://feeds.feedburner.com/ndtvsports-latest",
    ],
    "entertainment": [
        "https://www.thehindu.com/entertainment/feeder/default.rss",
        "https://www.hindustantimes.com/feeds/rss/entertainment/rssfeed.xml",
        "https://feeds.feedburner.com/ndtvmovies-latest",
    ],
    "current_affairs": [
        "https://www.thehindu.com/news/national/feeder/default.rss",
        "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml",
        "https://www.thehindu.com/news/international/feeder/default.rss",
    ],
}

NEWSPAPER_NAMES = {
    "thehindu.com": "The Hindu",
    "hindustantimes.com": "Hindustan Times",
    "feedburner.com": "NDTV",
    "ndtv.com": "NDTV",
}


def newspaper(day, limit=40, pause=0.3):
    """The day's stories straight from the papers' own feeds."""
    items = []
    seen = set()
    for topic, feeds in NEWSPAPER_FEEDS.items():
        kept = 0
        for url in feeds:
            try:
                _, xml = _get(url, timeout=20)
            except (urllib.error.URLError, TimeoutError, OSError):
                continue
            time.sleep(pause)
            host = urllib.parse.urlparse(url).netloc.replace("www.", "")
            publisher = next((name for key, name in NEWSPAPER_NAMES.items() if host.endswith(key)), host)
            for row in _rss_items(xml):
                if _ist_date(row["published"]) != day:
                    continue
                low = row["title"].lower()
                if not row["title"] or low in seen:
                    continue
                if topic != "current_affairs" and not any(word in low for word in TOPIC_WORDS[topic]):
                    continue
                seen.add(low)
                items.append({
                    "id": f"n{len(items)}",
                    "kind": "newspaper",
                    "topic": topic,
                    "title": row["title"],
                    "summary": "",
                    "body": "",
                    "source": {"title": row["title"], "url": row["link"],
                               "publisher": row["publisher"] or publisher},
                    "published_date": day,
                })
                kept += 1
                if kept >= limit:
                    break
    return items


def headlines(day, limit=100, pause=0.4):
    """Real headlines for the day, per topic, from Google News search."""
    items = []
    seen = set()
    for topic, queries in TOPIC_QUERIES.items():
        start = datetime.date.fromisoformat(day)
        rows = []
        for query in queries:
            params = {"q": f"{query} after:{start.isoformat()} before:{(start + datetime.timedelta(days=1)).isoformat()}",
                      "hl": "en-IN", "gl": "IN", "ceid": "IN:en"}
            url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(params)
            try:
                _, xml = _get(url, timeout=25)
            except (urllib.error.URLError, TimeoutError, OSError):
                continue
            time.sleep(pause)
            rows.extend(_rss_items(xml))
        kept = 0
        for row in rows:
            if _ist_date(row["published"]) != day:
                continue
            if not row["title"] or row["title"].lower() in seen:
                continue
            low = row["title"].lower()
            if topic != "current_affairs" and not any(word in low for word in TOPIC_WORDS[topic]):
                continue
            seen.add(low)
            items.append({
                "id": f"h{len(items)}",
                "kind": "headline",
                "topic": topic,
                "title": row["title"],
                "summary": "",
                "body": "",
                "source": {"title": row["title"], "url": row["link"], "publisher": row["publisher"]},
                "published_date": day,
            })
            kept += 1
            if kept >= limit:
                break
    return items


def _ce_page(day):
    d = datetime.date.fromisoformat(day)
    page = "Portal:Current_events/%d_%s_%02d" % (d.year, d.strftime("%B"), d.day)
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode({
        "action": "parse", "page": page, "prop": "wikitext", "format": "json",
        "formatversion": "2", "maxlag": "5"})
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": CONTACT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            if "error" in payload:
                return ""
            return payload.get("parse", {}).get("wikitext", "")
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                time.sleep(3 + attempt * 4)
                continue
            return ""
        except (urllib.error.URLError, TimeoutError, OSError, ValueError):
            time.sleep(2)
    return ""


def digest(day):
    """The day's current-events bullets, each with the article it cites."""
    wikitext = _ce_page(day)
    if not wikitext:
        return []
    out = []
    topic = "current_affairs"
    for line in wikitext.splitlines():
        heading = re.match(r"^'''(.+?)'''$", line.strip())
        if heading:
            name = heading.group(1).strip().lower()
            topic = next((t for key, t in SECTION_TOPIC if key in name), "other")
            continue
        bullet = re.match(r"^\*{2,}(.+)$", line)
        if not bullet:
            continue
        raw = bullet.group(1)
        cites = re.findall(r"\[(https?://[^\s\]]+)\s*(?:\(([^)]*)\))?\]", raw)
        clean = text.strip_wiki(re.sub(r"\[https?://[^\s\]]+\s*(?:\([^)]*\))?\]", "", raw))
        clean = re.sub(r"\s+", " ", clean).strip()
        if len(clean) < 40:
            continue
        url, publisher = (cites[0] if cites else ("", ""))
        out.append({
            "id": f"d{len(out)}",
            "kind": "digest",
            "topic": topic if topic != "other" else "current_affairs",
            "title": clean[:110],
            "summary": clean,
            "body": "",
            "source": {"title": clean[:110], "url": url, "publisher": publisher},
            "published_date": day,
        })
    return out


def _article_body(url, timeout=15):
    host = urllib.parse.urlparse(url).netloc.lower()
    if any(host.endswith(bad) for bad in BLOCKED_BODY_DOMAINS):
        return ""
    try:
        _, html = _get(url, timeout=timeout)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return ""
    html = re.sub(r"<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<footer.*?</footer>", " ",
                  html, flags=re.S | re.I)
    paras = []
    for chunk in re.findall(r"<p[^>]*>(.*?)</p>", html, re.S):
        clean = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", chunk)).strip()
        if len(clean) > 70:
            paras.append(clean)
    return " ".join(paras)[:2600]


def attach_bodies(items, per_topic=4, pause=0.5):
    picked = {}
    for item in items:
        if item["kind"] != "digest" or not item["source"]["url"]:
            continue
        if picked.get(item["topic"], 0) >= per_topic:
            continue
        body = _article_body(item["source"]["url"])
        time.sleep(pause)
        if body:
            item["body"] = body
            picked[item["topic"]] = picked.get(item["topic"], 0) + 1
    return items


def _clean(data):
    """Feeds carry HTML entities and stray markup; a clue should never see them."""
    for item in data.get("items", []):
        for field in ("title", "summary", "body"):
            if item.get(field):
                value = item[field]
                for _ in range(3):
                    cleaned = html.unescape(value)
                    if cleaned == value:
                        break
                    value = cleaned
                item[field] = value
    return data


def load_day(day, cache_dir="data/news", refresh=False, with_bodies=True):
    path = os.path.join(cache_dir, f"{day}.json")
    if os.path.exists(path) and not refresh:
        with open(path, encoding="utf-8") as fh:
            return _clean(json.load(fh))
    items = newspaper(day) + headlines(day) + digest(day)
    if with_bodies:
        attach_bodies(items)
    for item in items:
        item["published_date"] = day
    data = _clean({"date": day, "items": items})
    os.makedirs(cache_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False)
    return data


def summarise(data):
    counts = {}
    for item in data["items"]:
        counts.setdefault(item["topic"], {"items": 0, "with_body": 0})
        counts[item["topic"]]["items"] += 1
        if item["body"]:
            counts[item["topic"]]["with_body"] += 1
    return counts


if __name__ == "__main__":
    import sys
    for arg in sys.argv[1:]:
        data = load_day(arg)
        print(arg, summarise(data))
