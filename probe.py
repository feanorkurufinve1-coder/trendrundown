# проверка источников радара с серверов GitHub: что открывается, что говорит robots.txt, терпит ли Google частые вопросы
import json, re, sys, time, urllib.request, urllib.parse, urllib.error, gzip, io
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
def get(u, n=400000):
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(r, timeout=30) as f:
            b = f.read(n)
            if f.headers.get("Content-Encoding") == "gzip": b = gzip.GzipFile(fileobj=io.BytesIO(b)).read(n*6)
            return f.status, b.decode("utf-8", "replace")
    except urllib.error.HTTPError as e: return e.code, ""
    except Exception as e: return -1, str(e)[:120]
for h in ("virlo.ai", "tokchart.com", "knowyourmeme.com", "newengen.com", "trendtemplate.com", "maketrendai.com", "trends.google.com"):
    s, t = get("https://%s/robots.txt" % h); print("ROBOTS", h, s, " | ".join(x.strip() for x in t.splitlines() if re.match(r"(?i)(user-agent: \*|disallow|allow|crawl)", x.strip()))[:500])
for u in ("https://virlo.ai/trends", "https://virlo.ai/tools/trending-tiktok-sounds", "https://virlo.ai/data/trending-songs-on-instagram", "https://virlo.ai/instagram-trends",
          "https://tokchart.com/", "https://knowyourmeme.com/memes.rss", "https://knowyourmeme.com/memes/submissions", "https://knowyourmeme.com/memes/trending",
          "https://trends.google.com/trending/rss?geo=US", "https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics?limit=25",
          "https://mastodon.social/api/v1/trends/statuses?limit=5", "https://api.urbandictionary.com/v0/words_of_the_day", "https://trendrundown.com/llms.txt"):
    s, t = get(u); print("PAGE", s, len(t), u, "|", re.sub(r"\s+", " ", re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", t))[:260])
s, t = get("https://virlo.ai/trends")
for m in list(re.finditer(r'href="(/trends/[a-z0-9-]+)"', t))[:6]: print("LINK", m.group(1), re.sub(r"\s+", " ", t[m.start():m.start()+700])[:700])
print("JSONLD", len(re.findall(r'application/ld\+json', t)), re.findall(r'(?s)application/ld\+json[^>]*>(.{0,900})', t)[:2])
s, t = get("https://virlo.ai/tools/trending-tiktok-sounds"); print("SOUNDS", s, re.sub(r"\s+", " ", re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", t))[:2500])
# подсказки Google: 380 запросов подряд, пауза 0,15 с
A = "abcdefghijklmnopqrstuvwxyz"; P = [a + c for a in ("what is the ", "why is everyone ", "why are people saying ", "tiktok ", "viral ", "new tiktok trend ", "is the ", "what does the ", "what song is ", "who sings ", "who started the ", "tiktok dance ", "tiktok song ", "what is the trend where ") for c in A]
ok = bad = 0; t0 = time.time(); codes = {}
for i, p in enumerate(P):
    s, t = get("https://suggestqueries.google.com/complete/search?client=chrome&hl=en&gl=us&q=" + urllib.parse.quote(p))
    codes[s] = codes.get(s, 0) + 1
    if s == 200: ok += 1
    else: bad += 1
    if p in ("what song is t", "who sings t", "who started the t", "tiktok dance t", "tiktok song t", "what is the trend where t"): print("SUG", p, json.loads(t)[1][:8] if s == 200 else s)
    time.sleep(0.15)
print("GOOGLE", len(P), "ok", ok, "bad", bad, codes, "сек", round(time.time() - t0))
