# условия сайтов-трекеров (можно ли читать программой) и ещё несколько страниц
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
def txt(s): return re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<(script|style|noscript|svg).*?</\1>|<[^>]+>", " ", s))).strip()
for u in ("https://virlo.ai/terms", "https://virlo.ai/terms-of-service", "https://virlo.ai/legal/terms", "https://tokchart.com/terms", "https://tokchart.com/terms-of-service", "https://tokchart.com/api-terms", "https://trendtemplate.com/terms", "https://maketrendai.com/terms", "https://meme.com/terms", "https://meme.com/terms-of-service", "https://remakethetrend.com/terms/", "https://www.makeviral.ai/terms", "https://viralaivideo.io/terms", "https://knowyourmeme.com/terms-of-service", "https://virlo.ai/llms.txt", "https://tokchart.com/llms.txt", "https://trendtemplate.com/llms.txt", "https://maketrendai.com/llms.txt", "https://meme.com/llms.txt", "https://remakethetrend.com/llms.txt"):
    s, t = get(u); x = txt(t); print("TERMS", s, len(x), u)
    if s == 200:
        if u.endswith("llms.txt"): print("   ", x[:900])
        for m in list(re.finditer(r"(?i)[^.]{0,260}\b(scrap\w*|robots?\b|spiders?|crawl\w*|automated (?:means|system|access)|data mining|cite|attribution)[^.]{0,260}\.", x))[:5]: print("   >", m.group(0).strip()[:520])
    time.sleep(.5)
def slim(s):
    s = re.sub(r"(?s)<(script|style|svg|noscript).*?</\1>|<!--.*?-->", "", s)
    s = re.sub(r'\s(class|style|srcset|src|data-[a-z-]+|aria-[a-z-]+|width|height|loading|decoding|role|target|rel|sizes|fetchpriority|id|tabindex)="[^"]*"', "", s)
    s = re.sub(r"<(/?)(span|div|p|b|strong|em|i|small|img|picture|source|button|figure)\b[^>]*>", "·", s)
    return re.sub(r"(·\s*)+", "· ", re.sub(r"\s+", " ", html.unescape(s)))
s, t = get("https://meme.com/"); x = slim(t); i = x.lower().find("just in"); print("MEME", x[i-100:i+2500]); j = x.lower().find("best new memes"); print("MEME2", x[j:j+900])
for u in ("https://tokchart.com/index.md", "https://tokchart.com/tiktok-trending-songs", "https://tokchart.com/about-to-blow-up", "https://tokchart.com/radar/early-finds", "https://tokchart.com/us/tiktok-songs", "https://tokchart.com/tiktok-trending-songs/us"):
    s, t = get(u); print("TOK", s, len(t), u, "|", (t[:1500] if u.endswith(".md") else txt(t)[600:2600]))
s, t = get("https://tokchart.com/"); print("TOKLINKS", sorted(set(re.findall(r'href="(https://tokchart.com/[^"#?]*(?:songs|sounds)[^"#?]*)"', t)))[:60])
