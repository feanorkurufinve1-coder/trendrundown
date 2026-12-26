# что сами трекеры разрешают программам: открытые данные Virlo (robots.txt отдельно разрешает /api/data/), лицензии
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
s, t = get("https://virlo.ai/robots.txt"); print("ROB", t[:1200].replace("\n", " | "))
s, t = get("https://virlo.ai/llms.txt")
for ln in t.splitlines():
    if re.search(r"(?i)api/data|licen|cite|citation|attribut|CC BY|free|dataset|json|csv|reuse", ln): print("VL", ln[:700])
s, t = get("https://virlo.ai/trends"); x = txt(t)
for m in re.finditer(r"(?i)[^.]{0,250}(licen[sc]e|cite this|free to use|creative commons|CC BY|download|\.json|\.csv|reuse)[^.]{0,250}\.", x): print("VT", m.group(0).strip()[:500])
print("VTAPI", sorted(set(re.findall(r'["\'(](/api/data/[^"\'\\)<> ]+)', t)))[:20])
for u in ("https://virlo.ai/tools/trending-tiktok-sounds", "https://virlo.ai/data/trending-songs-on-instagram", "https://virlo.ai/instagram-trends", "https://virlo.ai/data"):
    s, t = get(u); x = txt(t); print("P", s, u, sorted(set(re.findall(r'["\'(](?:https://virlo.ai)?(/api/data/[^"\'\\)<> ]+)', t)))[:12])
    for m in list(re.finditer(r"(?i)[^.]{0,250}(licen[sc]e|cite this|free to use|creative commons|CC BY|with credit|link back|reuse)[^.]{0,250}\.", x))[:4]: print("   >", m.group(0).strip()[:500])
s, t = get("https://trendtemplate.com/tiktok-ai-trends"); x = txt(t); i = x.find("Cite this data"); print("TT", x[i-900:i+900])
s, t = get("https://maketrendai.com/tiktok-trends"); x = txt(t); i = x.find("How this chart works"); print("MT", x[i:i+1500])
s, t = get("https://meme.com/robots.txt"); print("MEMEROB", t[:900].replace("\n", " | "))
s, t = get("https://meme.com/"); i = t.find("JUST IN"); i = i if i > 0 else t.lower().find("just in"); print("MEMERAW", i, re.sub(r'\s(class|style|srcset|src|sizes)="[^"]*"', "", re.sub(r"\s+", " ", t[i:i+4200]))[:2600])
