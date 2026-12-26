# проверка трекеров трендов с серверов GitHub: какие страницы открываются и как в них лежит список
import json, re, time, urllib.request, urllib.error, gzip, io, html
from urllib.parse import urlparse
from urllib import robotparser
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
def get(u, n=3000000):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            b = f.read(n)
            if f.headers.get("Content-Encoding") == "gzip": b = gzip.GzipFile(fileobj=io.BytesIO(b)).read(n*3)
            return f.status, b.decode("utf-8", "replace"), f.geturl()
    except urllib.error.HTTPError as e: return e.code, "", u
    except Exception as e: return -1, str(e)[:120], u
def txt(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<(script|style|noscript|svg).*?</\1>|<[^>]+>", " ", s))).strip()
RP = {}
def allowed(u):
    h = urlparse(u).netloc
    if h not in RP:
        s, t, _ = get("https://%s/robots.txt" % h)
        rp = robotparser.RobotFileParser(); rp.parse(t.splitlines() if s == 200 else []); RP[h] = (rp, s)
    return RP[h][0].can_fetch("*", u), RP[h][1]
URLS = """https://virlo.ai/trends
https://virlo.ai/trending/memes
https://virlo.ai/instagram-trends
https://virlo.ai/tools/trending-tiktok-sounds
https://virlo.ai/data/trending-songs-on-instagram
https://tokchart.com/
https://tokchart.com/dashboard/countries/us
https://trendtemplate.com/tiktok-ai-trends
https://maketrendai.com/tiktok-trends
https://remakethetrend.com/trends/
https://www.makeviral.ai/templates
https://meme.com/
https://meme.com/memes
https://viralaivideo.io/trends
https://www.memish.app/
https://www.memish.app/dictionary
https://knowyourmeme.com/memes/submissions
https://knowyourmeme.com/memes/researching
https://knowyourmeme.com/newsfeed.rss
https://knowyourmeme.com/memes
https://trending.knowyourmeme.com/
https://newengen.com/insights/tiktok-trends/
https://on4t.com/blog
https://routenote.com/radar/
https://news.google.com/rss/search?q=%22tiktok%20trend%22%20when%3A1d&hl=en-US&gl=US&ceid=US%3Aen
https://www.bing.com/news/search?q=%22tiktok+trend%22&format=rss
https://www.reddit.com/r/OutOfTheLoop/new.json?limit=5
https://buffer.com/resources/trending-audio-instagram/
https://later.com/blog/tiktok-trends/
https://thetab.com/feed""".split()
for u in URLS:
    ok, rs = allowed(u); s, t, fin = get(u)
    print("PAGE", s, len(t), "robots:", ok, rs, u, ("-> " + fin) if fin != u else "")
    if s != 200: continue
    names = []
    for m in re.finditer(r'(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', t):
        try: d = json.loads(m.group(1))
        except Exception: continue
        st = [d]
        while st:
            x = st.pop(0)
            if isinstance(x, list): st += x
            elif isinstance(x, dict):
                if x.get("@type") == "ItemList": names.append(("ITEMLIST", x.get("name"), len(x.get("itemListElement") or []), json.dumps((x.get("itemListElement") or [])[:3])[:700]))
                st += [v for v in x.values() if isinstance(v, (dict, list))]
    for n in names[:4]: print("  LD", n)
    hs = [txt(m.group(2)) for m in re.finditer(r"(?s)<(h[1-4])[^>]*>(.*?)</\1>", t)]
    print("  H", len(hs), " | ".join(h[:80] for h in hs[:34]))
    if t.lstrip().startswith("<?xml") or "<rss" in t[:600]:
        print("  RSS", [txt(x)[:110] for x in re.findall(r"(?s)<title>(.*?)</title>", t)[:14]])
    print("  T", txt(t)[:900])
    time.sleep(1)
