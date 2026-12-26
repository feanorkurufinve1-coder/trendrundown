"""Разбор посетителей trendrundown.com за 14 дней: цифры для отчёта.
Вход: a.json — ответы Google Analytics (tools/stats/audience.py в репозитории сайта), без Казахстана (владелец и проверки).
Живые люди: из ИИ, поиска, соцсетей и по ссылкам — все; из прямых заходов — только те, кто читал дольше 10 секунд или
открыл 2+ страницы, потому что остальные прямые заходы почти целиком роботы.
"""
import glob, json, os, re, sys, collections, datetime
from urllib.parse import urlparse
SRC, OUT, REPO = sys.argv[1], sys.argv[2], sys.argv[3]      # REPO — папка репозитория сайта (даты выхода страниц)
A = json.load(open(SRC)); CODE = open(os.path.abspath(__file__), encoding="utf-8").read(); os.makedirs(OUT, exist_ok=True)
DIR = ("Direct", "Unassigned"); C = collections.Counter; D0 = A["_d14"][0].replace("-", "")
GROUP = {"AI Assistant": "ai", "Organic Search": "search", "Organic Social": "social", "Direct": "direct", "Unassigned": "direct"}
def live(ch, m): return m[1] if ch in DIR else m[2]          # m = сеансы, читавшие, люди, секунды, просмотры
def save(name, rows, what):
    meta = [{"label": "visitors.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Откуда", "value": "Google Analytics, " + what}, {"label": "Снято", "value": A["_made"]}]
    json.dump({"rows": rows, "meta": meta}, open(os.path.join(OUT, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("==", name); [print("  ", r) for r in rows[:30]]
def path(u): return (urlparse(u).path.rstrip("/") or "/")

# --- недели по источникам
end = datetime.date.fromisoformat(A["_d14"][1]); weeks = []
RU = ["", "янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]
for i in (3, 2, 1, 0):
    b = end - datetime.timedelta(days=7 * i); a = b - datetime.timedelta(days=6); x = C()
    for r in A["day_ch"]:
        d = datetime.date(int(r[0][:4]), int(r[0][4:6]), int(r[0][6:]))
        if a <= d <= b: x[GROUP.get(r[1], "links")] += live(r[1], r[2:])
    lab = f"{a.day}–{b.day} {RU[b.month]}" if a.month == b.month else f"{a.day} {RU[a.month]} – {b.day} {RU[b.month]}"
    weeks.append({"week": lab, "total": int(sum(x.values())), **{k: int(x[k]) for k in ("ai", "direct", "search", "social", "links")}})
save("weeks", weeks, "живые люди по дням, сложенные по неделям")

# --- источники (сумма по дням за 14 дней)
NAME = {"chatgpt.com": "ChatGPT", "openai": "ChatGPT", "(direct)": "Напрямую", "bing": "Bing", "cn.bing.com": "Bing", "duckduckgo": "DuckDuckGo",
        "yahoo": "Yahoo", "ecosia.org": "Ecosia", "google": "Google", "instagram.com": "Instagram", "l.instagram.com": "Instagram",
        "l.meta.ai": "Meta AI", "tldrmarketing": "Рассылка TLDR Marketing"}
def nm(s): return NAME.get(s) or ("Facebook" if "facebook" in s else "Yahoo" if "search.yahoo" in s else "Остальные")
s = collections.defaultdict(lambda: [0] * 6)
for r in A["source_day"]:
    if r[0] >= D0: s[nm(r[1])][0] += live(r[2], r[3:])
q = collections.defaultdict(lambda: [0] * 4); us = collections.defaultdict(C)
for r in A["source"]:
    x = q[nm(r[0])]; x[0] += r[3]; x[1] += r[4]; x[2] += r[6]
for r in A["source_country"]: us[nm(r[0])][r[1] == "United States"] += live(r[2], r[3:])
tot = sum(live(r[1], r[2:]) for r in A["day_ch"] if r[0] >= D0); rows = []
s["Остальные"][0] = tot - sum(x[0] for k, x in s.items() if k != "Остальные")      # остаток, чтобы сумма сходилась с итогом
for k, x in sorted(s.items(), key=lambda kv: (kv[0] == "Остальные", -kv[1][0])):
    rows.append({"source": k, "live": int(x[0]), "share": round(100 * x[0] / tot, 1), "read_pct": None if k == "Напрямую" else round(100 * q[k][1] / q[k][0]),
                 "sec": round(q[k][2] / max(1, q[k][1])), "us_pct": round(100 * us[k][True] / max(1, sum(us[k].values())))})
save("sources", rows, "источники за 14 дней")

# --- два главных источника рядом: ИИ и поиск
def grp(name, dims, pick):
    o = collections.defaultdict(C)
    for r in A[name]:
        c = r[dims - 1]; g = GROUP.get(c, "links"); o[g][pick(r)] += live(c, r[dims:])
    return o
cn, ag, dv = grp("country_ch", 2, lambda r: r[0]), grp("age_ch", 2, lambda r: r[0]), grp("device_ch", 2, lambda r: r[0])
two = []
for g, lab in (("ai", "ИИ-чаты"), ("search", "Поиск"), ("social", "Соцсети")):
    ses = eng = sec = vw = 0
    for r in A["day_ch"]:
        if r[0] >= D0 and GROUP.get(r[1], "links") == g: ses += r[2]; eng += r[3]; sec += r[5]; vw += r[6]
    known = {k: v for k, v in ag[g].items() if k != "unknown"}; t = sum(known.values())
    two.append({"group": lab, "read_pct": round(100 * eng / ses), "sec": round(sec / eng), "pages": round(vw / ses, 2),
                "us_pct": round(100 * cn[g]["United States"] / sum(cn[g].values())), "phone_pct": round(100 * dv[g]["mobile"] / sum(dv[g].values())),
                "young_pct": round(100 * (known.get("18-24", 0) + known.get("25-34", 0)) / t) if t > 100 else None,
                "age45_pct": round(100 * sum(known.get(k, 0) for k in ("45-54", "55-64", "65+")) / t) if t > 100 else None, "age_n": int(t)})
save("groups", two, "сравнение источников: страна, возраст, чтение")

# --- возраст, пол, устройства, страны
allage = C(); allsex = C()
for r in A["age_ch"]: allage[r[0]] += live(r[1], r[2:])
for r in A["gender_ch"]: allsex[r[0]] += live(r[1], r[2:])
kn = sum(v for k, v in allage.items() if k != "unknown")
save("ages", [{"age": k.replace("-", "–"), "people": int(allage[k]), "pct": round(100 * allage[k] / kn)} for k in ("18-24", "25-34", "35-44", "45-54", "55-64", "65+")],
     "возраст за 28 дней; Google знает его у %d из %d человек" % (kn, sum(allage.values())))
alld = C(); allc = C()
for r in A["device_ch"]: alld[r[0]] += live(r[1], r[2:])
for r in A["country_ch"]: allc[r[0]] += live(r[1], r[2:])
CRU = {"United States": "США", "South Korea": "Южная Корея", "India": "Индия", "United Kingdom": "Британия", "Canada": "Канада", "Germany": "Германия", "China": "Китай", "Japan": "Япония"}
ct = sum(allc.values()); top = [{"country": CRU[k], "pct": round(100 * allc[k] / ct, 1)} for k in CRU]
save("countries", top + [{"country": "Другие страны", "pct": round(100 - sum(r["pct"] for r in top), 1)}], "страны за 14 дней")

# --- часы (по Нью-Йорку -> Караганда +10)
h = C()
for r in A["hour_country"]:
    if r[1] == "United States": h[int(r[0])] += live(r[2], r[3:])
save("hours", [{"ny": i, "krg": (i + 10) % 24, "people": int(h[i])} for i in range(24)], "люди из США по часам за 14 дней")

# --- страницы входа
T = {"/x/whats-trending-on-tiktok-right-now": "Тренды TikTok сейчас", "/x/what-does-24-25-26-mean": "Что значит 24/25/26", "/x/whats-trending-on-the-internet-today": "Что в тренде сегодня",
     "/x/new-memes-this-week": "Новые мемы недели", "/": "Главная", "/x/what-is-the-abeto-christmas-tree": "Ёлка Abeto", "/x/what-is-the-viral-black-and-white-photo-trend": "Чёрно-белые ИИ-фото",
     "/x/what-is-third-option-theory": "Third option theory", "/x/trending-instagram-reels-right-now": "Тренды Reels сейчас", "/x/new-years-eve-tiktok-trends": "Новогодние тренды TikTok",
     "/x/what-is-happening-on-tiktok-january-14-2027": "TikTok 14 января", "/x/biggest-memes-of-2026": "Главные мемы 2026"}
lp = C(); ls = C(); le = C()
for r in A["landing_ch"]:
    k = path(r[0]) if r[0].startswith("/") else r[0]; lp[k] += live(r[1], r[2:])
    if r[1] not in DIR: ls[k] += r[2]; le[k] += r[3]
lt = sum(lp.values())
save("pages", [{"page": T.get(k, k), "live": int(v), "pct": round(100 * v / lt, 1), "read_pct": round(100 * le[k] / max(1, ls[k]))} for k, v in lp.most_common(13) if k in T], "страницы входа за 14 дней")

# --- живые подборки: человек в день (24–25 декабря) и сколько даёт обычная статья за первую неделю
LT = {"/x/whats-trending-on-tiktok-right-now": "TikTok сейчас", "/x/trending-instagram-reels-right-now": "Reels сейчас", "/x/whats-trending-on-the-internet-today": "Интернет сегодня",
      "/x/new-years-eve-tiktok-trends": "Новый год в TikTok", "/x/new-memes-this-week": "Мемы недели", "/x/viral-challenges-right-now": "Челленджи", "/x/viral-ai-trends-right-now": "ИИ-тренды", "/x/new-slang-words-this-week": "Сленг недели"}
ld = collections.defaultdict(C)
for r in A["landing_day"]: ld[path(r[1])][r[0]] += live(r[2], r[3:])
save("lists", sorted([{"list": v, "per_day": round((ld[k]["20261224"] + ld[k]["20261225"]) / 2)} for k, v in LT.items()], key=lambda r: -r["per_day"]), "живые подборки: человек в день, среднее за 24–25 декабря")
wk = []
for fn in glob.glob(os.path.join(REPO, "manual", "*.json")):
    m = json.load(open(fn, encoding="utf-8")); k = "/x/" + os.path.basename(fn)[:-5]; d0 = (m.get("first") or m.get("made") or "")[:10]
    if "2026-12-08" <= d0 <= "2026-12-19" and k not in LT:
        a = datetime.date.fromisoformat(d0); wk.append(sum(ld[k][(a + datetime.timedelta(days=i)).strftime("%Y%m%d")] for i in range(7)))
MED = sorted(wk)[len(wk) // 2]

# --- что читают: доля тех, кто читал дольше 10 секунд, по видам страниц (без прямых заходов)
def typ(k):
    n = k.replace("/x/", "")
    if k == "/": return "Главная страница"
    if k in LT: return "Живые подборки"
    if n.endswith("of-2026"): return "Итоги 2026 года"
    if re.match(r"(what-does|why-|is-|are-|when-|what-happened|what-is-happening)", n): return "Вопросы: что значит, почему, правда ли"
    if re.match(r"what-is-the-.*(trend|dance|filter|sound|challenge)", n): return "Видеоформаты, танцы, фильтры"
ty = collections.defaultdict(lambda: [0, 0, 0])
for r in A["landing_ch"]:
    t = typ(path(r[0])) if r[0].startswith("/") and r[1] not in DIR else None
    if t: ty[t][0] += r[2]; ty[t][1] += r[3]; ty[t][2] += r[5]
save("likes", sorted([{"kind": k, "read_pct": round(100 * x[1] / x[0]), "visits": int(x[0]), "sec": round(x[2] / x[1])} for k, x in ty.items()], key=lambda r: -r["read_pct"]), "доля читавших дольше 10 секунд по видам страниц")

# --- сезонные страницы (Рождество, Новый год, «24/25/26»): уйдут в январе
SEAS = ("24-25-26", "christmas", "santa", "jingle", "new-years-eve", "goodbye-2026", "merry-chrysler", "of-2026", "2026-exit", "resolution", "vision-board", "havent-done-much")
W1 = (end - datetime.timedelta(days=6)).strftime("%Y%m%d"); sea = alln = 0
for k, v in ld.items():
    n = sum(x for d, x in v.items() if d >= W1); alln += n
    if any(w in k for w in SEAS): sea += n

# --- клики дальше: просмотры и переходы без прямых заходов
LIVE = {"/x/whats-trending-on-tiktok-right-now", "/x/whats-trending-on-the-internet-today", "/x/new-memes-this-week", "/x/trending-instagram-reels-right-now",
        "/x/new-slang-words-this-week", "/x/viral-ai-trends-right-now", "/x/new-years-eve-tiktok-trends", "/x/viral-challenges-right-now"}
def kind(p): return "Главная и раздел" if p in ("/", "/trends") else "Живые подборки" if p in LIVE else "Статьи и обзоры" if p.startswith("/x/") else "Другое"
vw = C(); ck = C(); to = C()
for r in A["page_dev"]:
    if r[2] not in DIR: vw[kind(path(r[0])), r[1]] += r[3]
for r in A["flow_dev"]:
    a, b = path(r[0]), path(r[1])
    if a != b and r[3] not in DIR: ck[kind(a), r[2]] += r[4]; to[kind(a), kind(b)] += r[4]
save("clicks", [{"kind": k, "phone": round(100 * ck[k, "mobile"] / vw[k, "mobile"]), "desktop": round(100 * ck[k, "desktop"] / vw[k, "desktop"]),
                 "views": int(sum(vw[k, d] for d in ("mobile", "desktop", "tablet")))} for k in ("Главная и раздел", "Живые подборки", "Статьи и обзоры")], "просмотры и переходы дальше за 14 дней")
print("из статей в живые подборки:", int(to["Статьи и обзоры", "Живые подборки"]))

# --- самые частые переходы между страницами (без прямых заходов: там роботы)
FN = {**T, "/trends": "Раздел трендов", "/x/what-is-the-doomsday-you-like-that-trend": "Doomsday", "/x/why-is-everyone-talking-about-buckets": "Почему все говорят про вёдра", "/x/what-is-the-panem-today-panem-tomorrow-trend": "Panem"}
fl = C()
for r in A["flow_dev"]:
    a, b = path(r[0]), path(r[1])
    if a != b and r[3] not in DIR: fl[a, b] += r[4]
save("paths", [{"path": FN.get(a, a) + " → " + FN.get(b, b), "clicks": int(v)} for (a, b), v in fl.most_common(7)], "переходы между страницами за 14 дней")

# --- кнопки: сколько людей видели и нажали (12–25 декабря; кнопки «Поделиться», «Копировать», «Случайный» стоят с 24–25 декабря)
ev = C()
for r in A["events_ch"]: ev[r[0]] += r[3]
save("buttons", [{"button": n, "people": int(ev[k])} for n, k in (("Видели плеер озвучки", "audio_seen"), ("Нажали «слушать»", "audio_play"), ("Слушали дольше 30 секунд", "audio_30s"),
      ("Нажали кнопку к живому списку", "feat_live"), ("Вернулись кнопкой к списку", "feat_back"), ("В списках: нажали название", "feat_title"), ("В списках: нажали картинку", "feat_pic"), ("В списках: нажали «Full explainer»", "feat_full"), ("Нажали «Поделиться»", "share_click"), ("Нажали «Случайный тренд»", "feat_random"), ("Скопировали подпись", "feat_copy"), ("Перешли по ссылке на другой сайт", "click"))], "нажатия на кнопки, людей")

# --- итоговая строка
f = {}
for r in A["funnel"]["rows"]: f[r["dimensionValues"][0]["value"][:1], r["dimensionValues"][1]["value"]] = float(r["metricValues"][0]["value"])
nd = ("AI Assistant", "Organic Search", "Organic Social", "Referral"); s1, s2 = (sum(f.get((n, c), 0) for c in nd) for n in "12")
nr = C()
for r in A["newret_ch"]: nr[r[0]] += live(r[1], r[2:])
sc = C(); un = C()
for r in A["page_dev"]:
    if r[2] not in DIR: un[r[1]] += r[4]; sc[r[1]] += r[6]
mh = me = 0
for r in A["h_country"]:
    if r[2] in DIR and r[1] != "desktop": mh += r[3]
for r in A["h_country_all"]:
    if r[2] in DIR and r[1] != "desktop": me += r[4]
cnt = sum(live(r[1], r[2:]) for r in A["day_ch"] if r[0] in ("20261224", "20261225"))
ai_live = sum(r[4] for r in A["landing_ch"] if r[1] == "AI Assistant" and path(r[0]) in LIVE); ai_all = sum(r[4] for r in A["landing_ch"] if r[1] == "AI Assistant")
dt = sum(lp[k] for k in ("/x/what-does-24-25-26-mean", "/x/what-is-happening-on-tiktok-january-14-2027"))
ad = C()
for r in A["ai_day_dev"]: ad[r[0], r[1]] += r[4]
wkend = (ad["20261219", "desktop"] + ad["20261220", "desktop"]) / 2; wkday = sum(ad["202612%d" % d, "desktop"] for d in (16, 17, 18, 21, 22, 23)) / 6
prev = sum(live(r[1], r[2:]) for r in A["day_ch"] if r[0] < D0); now = sum(live(r[1], r[2:]) for r in A["day_ch"] if r[0] >= D0); rd = sum(r[3] for r in A["day_ch"] if r[0] >= D0)
save("total", [{"live": int(now), "prev": int(prev), "times": round(now / prev), "read": int(rd), "read_pct": round(100 * rd / now), "one_page_pct": round(100 * (1 - s2 / s1)),
                "return_pct": round(100 * nr["returning"] / sum(nr.values())), "end_phone_pct": round(100 * sc["mobile"] / un["mobile"]), "end_desktop_pct": round(100 * sc["desktop"] / un["desktop"]),
                "undercount_pct": round(100 * (mh - me) / cnt), "phone_pct": round(100 * alld["mobile"] / sum(alld.values())), "desktop_pct": round(100 * alld["desktop"] / sum(alld.values())),
                "men_pct": round(100 * allsex["male"] / (allsex["male"] + allsex["female"])), "ai_lists_pct": round(100 * ai_live / ai_all), "dated_live": int(dt), "dated_pct": round(100 * dt / lt),
                "article_to_list": int(to["Статьи и обзоры", "Живые подборки"]), "article_views": int(sum(vw["Статьи и обзоры", d] for d in ("mobile", "desktop", "tablet"))),
                "ai_desktop_weekday": round(wkday), "ai_desktop_weekend": round(wkend), "per_day": round(weeks[3]["total"] / 7), "per_day_after": round(weeks[3]["total"] / 7 * (1 - sea / alln)), "grow": weeks[3]["total"] - weeks[2]["total"], "grow_search": weeks[3]["search"] - weeks[2]["search"], "seasonal_pct": round(100 * sea / alln),
                "median_article": int(MED), "articles_n": len(wk), "reels_d1": int(ld["/x/trending-instagram-reels-right-now"]["20261224"]), "reels_d2": int(ld["/x/trending-instagram-reels-right-now"]["20261225"]),
                "phone_goes": round(100 * sum(ck[k, "mobile"] for k in ("Главная и раздел", "Живые подборки", "Статьи и обзоры")) / sum(vw[k, "mobile"] for k in ("Главная и раздел", "Живые подборки", "Статьи и обзоры"))),
                "desktop_goes": round(100 * sum(ck[k, "desktop"] for k in ("Главная и раздел", "Живые подборки", "Статьи и обзоры")) / sum(vw[k, "desktop"] for k in ("Главная и раздел", "Живые подборки", "Статьи и обзоры"))),
                "age_known": int(kn), "age_all": int(sum(allage.values()))}], "итоги за 14 дней")
