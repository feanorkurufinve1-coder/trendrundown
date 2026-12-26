# как в страницах трекеров лежат цифры (стадия, авторы, видео в день): печатаем куски разметки без классов и стилей
import re, time, urllib.request, urllib.error, gzip, io, html, json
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
def slim(s):
    s = re.sub(r"(?s)<(script|style|svg|noscript).*?</\1>|<!--.*?-->", "", s)
    s = re.sub(r'\s(class|style|srcset|src|data-[a-z-]+|aria-[a-z-]+|width|height|loading|decoding|role|target|rel|sizes|fetchpriority|id|tabindex)="[^"]*"', "", s)
    s = re.sub(r"<(/?)(span|div|p|b|strong|em|i|small|img|picture|source|button|figure)\b[^>]*>", lambda m: "·" , s)
    return re.sub(r"(·\s*)+", "· ", re.sub(r"\s+", " ", html.unescape(s)))
def show(tag, s, pats, n=1500):
    s = slim(s)
    for p in pats:
        ms = list(re.finditer(p, s))
        print("##", tag, repr(p), len(ms))
        if ms: print("   ", s[max(0, ms[-1 if p.endswith("(?#last)") else 0].start()-150):ms[-1 if p.endswith("(?#last)") else 0].start()+n])
J = [("virlo", "https://virlo.ai/trends", [r"creators", r"TikTok trends this week", r'href="/trends/whats-your-wish'], 1800),
     ("virlo-memes", "https://virlo.ai/trending/memes", [r"boom-clap-confetti-pop"], 900),
     ("virlo-ig", "https://virlo.ai/instagram-trends", [r'href="/trends/define-aura', r"haven.t reached Reels"], 1500),
     ("sounds", "https://virlo.ai/tools/trending-tiktok-sounds", [r"German Flow", r"Which TikTok sounds are breaking out", r"original sound"], 2200),
     ("igsongs", "https://virlo.ai/data/trending-songs-on-instagram", [r"<table", r"breaking out"], 2000),
     ("trendtemplate", "https://trendtemplate.com/tiktok-ai-trends", [r"Latest ranking", r"What changed since", r"Cooling off"], 2200),
     ("maketrend", "https://maketrendai.com/tiktok-trends", [r"New videos / day"], 2600),
     ("meme", "https://meme.com/", [r"JUST IN", r"BEST NEW MEMES", r"POPULAR THIS WEEK"], 1800),
     ("kym", "https://knowyourmeme.com/memes/submissions", [r'Submission', r'href="/memes/[a-z0-9-]+"(?#last)'], 1800),
     ("tokchart", "https://tokchart.com/", [r"songs are trending today", r'href="[^"]*(?:chart|song|blow|radar|united)[^"]*"', r"Today.s chart"], 2600),
     ("viralai", "https://viralaivideo.io/trends", [r"All trend pages"], 900)]
for tag, u, pats, n in J:
    s, t = get(u); print("=====", tag, s, len(t), u)
    if s == 200: show(tag, t, pats, n)
    if tag == "tokchart": print("LINKS", sorted(set(re.findall(r'href="(https://tokchart.com/[^"#?]+)"', t)))[:70])
    if tag in ("virlo",):
        i = t.find("creators"); print("RAW", len(re.findall(r'"(?:creators|creator_count|posts_7d|stage|spotted)[a-zA-Z_0-9]*"', t)), re.sub(r"\s+", " ", t[t.find("self.__next_f"):][:300]))
    time.sleep(1)
