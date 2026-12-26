# что люди уже спрашивают в Google про даты января–июня 2027 (для заготовок)
import json, time, urllib.request, urllib.parse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
def sug(q):
    u = "https://suggestqueries.google.com/complete/search?client=chrome&hl=en&gl=us&q=" + urllib.parse.quote(q)
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=20) as r:
        d = json.loads(r.read().decode("utf-8", "replace")); return [s for s in d[1] if not s.startswith("http")]
Q = """super bowl 2027 | super bowl 2027 meme | super bowl memes | super bowl commercials 2027 | super bowl halftime show 2027 | why is the super bowl | what is the super bowl | super bowl tiktok | super bowl on valentine's day
valentines day tiktok | valentine's day trend | valentines day trend 2027 | valentines day meme | valentines day 2027 | galentines | galentines day | palentine's day | single awareness day | boo basket | burr basket | valentine basket trend
groundhog day meme | groundhog day 2027 | quitters day | quitters day 2027 | blue monday 2027 | blue monday meme | january 2027 tiktok | january 14 2027 | january 2027 trend | tiktok trends january 2027 | in and out list 2027 | ins and outs 2027 | 2027 trends | new year new me | what is trending in 2027
february 2027 | february 2027 calendar | february 2027 meme | february tiktok trend | feb 14 2027 | lunar new year 2027 | pi day 2027 | march 2027 | april fools 2027 | april fools pranks tiktok | it's gonna be may | may the 4th | 6 7 day | june 7 2027 | 6 7 day 2027 | what day is 6 7 day | star wars day 2027
national | tiktok january | what is january 14 | what is happening on january | what happens on february | why is everyone talking about january | why is everyone talking about february | is february 2027 | new tiktok trend january | 2027 memes | meme of january 2027 | new slang 2027 | slang 2027 | gen alpha slang 2027 | tiktok trends 2027 | dance trends 2027 | viral 2027 | what will be trending in 2027 | oscars 2027 memes | grammys 2027 | met gala 2027 | gta 6 memes | world cup | olympics 2027 | eclipse 2027 | leap year 2027 | friday the 13th 2027 | pie day | white rabbit"""
for q in [x.strip() for l in Q.splitlines() for x in l.split("|")]:
    try: print("Q", q, "=>", sug(q)[:12])
    except Exception as e: print("Q", q, "ERR", e)
    time.sleep(.2)
