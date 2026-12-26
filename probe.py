# открытые машинные источники: карта новых мемов meme.com, JSON TrendTemplate (CC BY 4.0), ленты RSS, чарты Shazam и Apple
import re, time, urllib.request, urllib.error, gzip, io, html, json
from urllib import robotparser
from urllib.parse import urlparse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
def get(u, n=4000000):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            b = f.read(n)
            if f.headers.get("Content-Encoding") == "gzip": b = gzip.GzipFile(fileobj=io.BytesIO(b)).read(n*3)
            return f.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return -1, str(e)[:120]
def txt(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<(script|style|noscript|svg).*?</\1>|<[^>]+>", " ", s))).strip()
RP = {}
def rob(u):
    h = urlparse(u).netloc
    if h not in RP:
        s, t = get("https://%s/robots.txt" % h); rp = robotparser.RobotFileParser(); rp.parse(t.splitlines() if s == 200 else []); RP[h] = rp
    return RP[h].can_fetch("*", u)
s, t = get("https://meme.com/sitemap-recent.xml"); print("MEME", s, len(t), re.sub(r"\s+", " ", t[:1500])); print("N", len(re.findall("<loc>", t)))
s, t = get("https://trendtemplate.com/tiktok-ai-trends/2026-12-26.json"); print("TT", s, len(t), t[:2200])
s, t = get("https://meme.com/memes/brooklyn-sweater-trend/md"); print("MD", s, len(t), re.sub(r"\s+", " ", t[:700]))
for u in """https://www.shazam.com/services/charts/csv/top-200/united-states
https://www.shazam.com/services/charts/csv/viral/world
https://rss.applemarketingtools.com/api/v2/us/music/most-played/25/songs.json
https://www.dexerto.com/feed/
https://www.dexerto.com/tiktok/feed/
https://www.dailydot.com/feed/
https://mashable.com/feeds/rss/all
https://www.hercampus.com/feed/
https://www.distractify.com/rss
https://www.newsweek.com/rss
https://www.indy100.com/feeds/feed.rss
https://www.ladbible.com/feed
https://www.tubefilter.com/feed/
https://www.boredpanda.com/feed/
https://routenote.com/radar/feed/
https://on4t.com/feed/
https://www.today.com/feeds/rss
https://parade.com/feed
https://www.buzzfeed.com/index.xml
https://knowyourmeme.com/memes.rss
https://thetab.com/feed
https://www.snopes.com/feed/
https://leadstories.com/atom.xml
https://www.distractify.com/viral-news
https://newengen.com/feed/
https://www.reddit.com/r/OutOfTheLoop/.rss
https://ads.tiktok.com/business/creativecenter/inspiration/popular/hashtag/pc/en
https://api.wikimedia.org/feed/v1/wikipedia/en/featured/2026/12/25""".split():
    r = rob(u); s, t = get(u); print("FEED", s, len(t), "robots", r, u, "|", [txt(x)[:85] for x in re.findall(r"(?s)<item.*?<title>(.*?)</title>", t)[:7]] or re.sub(r"\s+", " ", t[:260]))
    time.sleep(.6)
