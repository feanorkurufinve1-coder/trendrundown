import json, time, urllib.request, urllib.parse
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
def sug(q, yt=False):
    u = "https://suggestqueries.google.com/complete/search?client=" + ("firefox&ds=yt" if yt else "chrome") + "&hl=en&gl=us&q=" + urllib.parse.quote(q)
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=20) as r:
        d = json.loads(r.read().decode("utf-8", "replace")); return [s for s in d[1] if not s.startswith("http")]
Q = """february 13 2027 | february 13 2027 tiktok | what happens on february 13 2027 | what will happen on february 13 2027 | feb 13 2027 | time traveler 2027 | tiktok time traveler 2027 | time traveler tiktok | only survivor 2027 | unicosobreviviente | unico sobreviviente | unicosobreviviente 2027 | last man on earth tiktok | guy stuck in 2027 | man stuck in 2027 | man living in 2027 tiktok | javier tiktok 2027 | 2027 survivor tiktok | lone survivor 2027
simpsons predictions 2027 | simpsons 2027 | did the simpsons predict 2027 | what did the simpsons predict for 2027 | simpsons predictions for january 2027 | simpsons predictions 2027 real | what is going to happen in 2027 | what will happen in 2027 | what is supposed to happen in 2027 | why is everyone talking about 2027 | 2027 theory | 2027 conspiracy | 2027 alien | 2027 aliens | 2027 end of the world | is the world ending in 2027 | world ending 2027 | 2027 predictions | 2027 predictions tiktok | ai 2027 | what is ai 2027 | ai 2027 real | is ai 2027 real
august 2 2027 | august 2 2027 eclipse | will the world go dark | world go dark 2027 | world going dark august 2 2027 | will the world go dark in 2027 | six minutes of darkness | will the earth go dark | is the world going dark | eclipse august 2 2027 usa
super bowl logo theory | super bowl logo theory 2027 | super bowl logo colors 2027 | super bowl 2027 logo color theory | super bowl 61 logo | super bowl lxi logo | super bowl logo color theory | super bowl script theory | super bowl logo conspiracy | super bowl 2027 logo colors | is the super bowl scripted | what is the super bowl logo theory
february 26 2027 | what is happening on february 26 | why is everyone talking about february 26th | february 26 tiktok | january 21 2027 | january 23 2027 | january 16 2027 | january 6 2027 | january 20 2027 | january 9 2027 | january 24 2027 | january 2 2027 | january 1 2027 | january 27 2027 | 1/1/27 | 1/27/27 | 2/7/27 | 7/27/27 | 2027 palindrome | palindrome dates 2027
galentine's day meaning | what is galentine's day | when is galentine's day 2027 | valentines tiktok trends | valentine's day tiktok trends 2027 | what is a love basket | valentine's day basket trend | what is a cupid basket | national boyfriend day 2027 | national girlfriend day 2027 | national sibling day 2027 | national best friend day 2027 | friday the 13th 2027 how many | what is the first day of 2027 | first meme of 2027 | first tiktok of 2027 | first song of 2027 | what song to play at midnight 2027 | new years tiktok 2027 | new year trend tiktok 2027"""
for q in [x.strip() for l in Q.splitlines() for x in l.split("|")]:
    try: print("Q", q, "=>", sug(q)[:12])
    except Exception as e: print("Q", q, "ERR", e)
    time.sleep(.15)
for q in ["february 13 2027", "2027 time traveler", "unico sobreviviente", "simpsons predictions 2027", "2027 predictions", "ai 2027", "august 2 2027", "super bowl logo theory", "stuck in 2027", "2027 meme"]:
    try: print("Y", q, "=>", sug(q, True)[:12])
    except Exception as e: print("Y", q, "ERR", e)
