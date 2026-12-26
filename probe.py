import urllib.request, re
UA = "Mozilla/5.0 (compatible; trendrundown-radar/1.0; +https://trendrundown.com)"
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=25) as r: return r.read().decode("utf-8","replace")
for s in ["spongebob-big-guy-pants-okay","february-26th-slime-ya-hb","fashion-show-front-row","goku-saves","rally-me-my-xmen","36-year-old-who-looks-17"]:
    try:
        t=get("https://meme.com/memes/%s/md"%s); print("=====",s,len(t)); print("\n".join("M| "+x for x in t.splitlines()[:45])[:2600])
    except Exception as e: print("=====",s,"ERR",e)
h=get("https://meme.com/")
i=h.find("JUST"); print("H|", re.sub(r"\s+"," ",re.sub(r"<svg.*?</svg>","",h[i:i+6000],flags=re.S))[:2500])
sm=get("https://meme.com/sitemap-recent.xml"); print("S|", re.sub(r"\s+"," ",sm)[:1500])
