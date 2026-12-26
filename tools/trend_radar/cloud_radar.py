#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ОБЛАЧНЫЙ РАДАР trendrundown (решение владельца 26.12.2026: «радар в облако и дальше будильник»).

Работает на серверах GitHub каждые 15 минут (.github/workflows/radar.yml), ноутбук не нужен, денег не стоит.
Старый радар на ноутбуке (trend_radar.py) не трогаем: отсюда берём его проверенные разборщики и фильтры.

Что делает за один запуск (3–5 минут):
1. Подсказки Google и YouTube: самые «горячие» начала фраз — каждый раз, остальные по кругу (около 400 вопросов за запуск,
   с паузами). Для каждой фразы помнит время первого появления и сколько раз её начало уже спрашивали ДО этого:
   новой считается только та, которой точно раньше не было.
2. Сайты, которые сами считают тренды TikTok и Reels и разрешают читать себя программам (robots.txt проверяется каждый день):
   meme.com, TrendTemplate (данные CC BY 4.0), MakeTrendAI, Remake the Trend, ViralAIVideo, On4t, New Engen, Virlo,
   Know Your Meme. Берём только названия, адреса и стадию. Новое название — новый тренд.
   Tokchart и MakeViral в своих правилах программы запрещают — их радар не трогает.
3. Для каждого нового названия спрашивает подсказки Google: начали ли его искать.
4. Заголовки изданий (RSS): кто уже объяснил — чтобы видеть, успеваем ли мы первыми.
5. Песни: названия из подборок и новые запросы про песни и танцы.
6. Даты: что люди ждут или чего боятся «на такое-то число» (слухи про 14 января, 17 ноября, 2 августа) — их ищут заранее.
7. Сводит всё в список «сильных» тем и решает, будить ли Claude (будильник).

Память радара — state.json.gz (кэш GitHub Actions, раз в сутки копия в ветке radar). Результат — radar.json в ветке radar.
Запуск: python3 cloud_radar.py [--baseline] [--no-alarm] --state <папка> --out <папка> --repo <папка репозитория>
"""
import gzip, io, json, os, random, re, sys, time, urllib.request, urllib.error, urllib.parse
from datetime import datetime, timedelta, timezone
from urllib import robotparser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import trend_radar as R  # noqa: E402

VERSION = "c1.6"


def arg(name, default=""):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv and sys.argv.index(name) + 1 < len(sys.argv) else default


STATE_DIR = arg("--state", "radar_state")
OUT_DIR = arg("--out", "radar_out")
REPO_DIR = arg("--repo", os.path.dirname(os.path.dirname(HERE)))
BASELINE = "--baseline" in sys.argv
NO_ALARM = "--no-alarm" in sys.argv
FORCE_ALARM = "--force-alarm" in sys.argv        # проверка будильника вручную: сигнал на лучшую тему, даже если она не сильная
R.LOG = os.path.join(OUT_DIR, "log.txt")           # журнал радара — в папку результата, а не рядом с программой

PAUSE = (0.10, 0.20)            # пауза между вопросами к Google, секунд
SUGGEST_SECONDS = 1500 if BASELINE else 200
B_PER_RUN, C_PER_RUN, D_PER_RUN, WATCH_PER_RUN, NAMES_PER_RUN = 92, 122, 8, 50, 22
LEARN_HOURS = 20                # первые 20 часов по каждому началу фразы — запоминание, новым ничего не считаем
MIN_COVERS = 3                  # и начало должно быть спрошено хотя бы 3 раза до появления новой фразы
STRONG_MIN, ALARM_MIN = 7.0, 12.0
ALARMS_PER_DAY, ALARM_GAP_MIN, PAGES_PER_DAY = 6, 60, 10
A2 = [a + b for a in R.LETTERS for b in R.LETTERS]


# =====================================================================================================
#  что спрашиваем у Google
# =====================================================================================================
SEEDS = ["what does ", "what is the ", "why is everyone saying ", "why is everyone ", "why are people saying ",
         "tiktok trend ", "new trend ", "new slang ", "gen z slang ", "gen alpha slang ", "brainrot words ", "what does the ",
         "meaning of the ", "viral trend ", "new meme ", "what is the new ", "what is the trend ", "new tiktok ", "viral tiktok ",
         "trending song ", "tiktok song ", "tiktok dance ", "tiktok dance trend ", "who started the ", "why is everyone boycotting ",
         "why are people boycotting ", "everyone on tiktok is ", "tiktok filter ", "ai trend ", "capcut template ", "new filter ",
         "what is everyone ", "why is my fyp ", "what are the trending ", "what are people ", "what song is trending ", "what dance is trending ", "what does it mean when kids say ", "meme meaning ", "what is this trend "]
TIER_A = [("what is the ", "trend"), ("why is everyone ", "saying"), ("tiktok ", "tiktok"), ("viral ", "tiktok"),
          ("why are people saying ", "saying")]
TIER_B = [("what is ", "trend"), ("why is everyone saying ", "saying"), ("why are people ", "saying"),
          ("new tiktok trend ", "tiktok"), ("what does it mean when someone says ", "saying"), ("is the ", "real"),
          ("what does the ", "slang"), ("tiktok song ", "song"), ("tiktok dance ", "dance"), ("how to do the ", "dance"),
          ("who started the ", "dance")]
TIER_C = [("what is the ", "trend"), ("viral ", "tiktok"), ("tiktok ", "tiktok"), ("why is everyone ", "saying")]


MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
DATE_SEEDS = ["will the world go dark on ", "will the world end on ", "is the world going dark on ", "is the internet shutting down on ",
              "is tiktok shutting down on ", "is something happening on ", "why is everyone scared of ", "what is supposed to happen in ",
              "%d theory", "%d conspiracy", "%d tiktok", "%d meme", "what is supposed to happen in %d", "why is everyone talking about %d",
              "simpsons predictions %d", "time traveler %d", "new year %d tiktok"]
DATE_FORMS = ["what is happening on %s ", "what will happen on %s ", "what happens on %s ", "why is everyone talking about %s ", "tiktok %s ",
              "%s tiktok trend", "what is happening on %s 1", "what is happening on %s 2", "what is happening on %s 3"]


def plan_dates():
    """Начала фраз про даты: ближайшие 9 месяцев и общие вопросы про год (в ноябре–декабре — про следующий)."""
    m, y = R.now_utc().month, R.now_utc().year + (1 if R.now_utc().month >= 11 else 0)
    months = [MONTHS[(m - 1 + i) % 12] for i in range(9)]
    return [(x % y if "%d" in x else x, "date", False, x) for x in DATE_SEEDS] + \
           [(f % mo, "date", False, f) for mo in months for f in DATE_FORMS]


def plan_all():
    """Все начала фраз: (фраза, семейство, YouTube?, основа без последних букв)."""
    seeds = [(s, "seed", False, s) for s in SEEDS]
    a = [(p + c, f, False, p) for p, f in TIER_A for c in R.LETTERS]
    b = [(p + c, f, False, p) for p, f in TIER_B for c in R.LETTERS] + [(p, f, True, p[:-1]) for p, f in R.YT_PREFIXES]
    c = [("what does " + x, "slang", False, "what does ") for x in A2 + list(R.DIGITS)] + \
        [(p + x, f, False, p) for p, f in TIER_C for x in A2]
    random.Random(26).shuffle(c)
    return seeds, a, b, c


SEED_PLAN, A_PLAN, B_PLAN, C_PLAN = plan_all()
D_PLAN = plan_dates()
ALL_PLAN = SEED_PLAN + A_PLAN + B_PLAN + C_PLAN + D_PLAN
BASE_OF = {("yt:" if yt else "") + p: base for p, f, yt, base in ALL_PLAN}


# --- подменяем в старом радаре то, что в облаке работает иначе ---
R.build_prefixes = lambda: [(p, f) for p, f, yt, base in ALL_PLAN if not yt]
R.FAM_NAME.update({"song": "песни TikTok", "dance": "танцы", "date": "вопросы про дату"})


def now_min():
    return int(time.time() // 60)


def iso_min(m):
    return datetime.fromtimestamp(m * 60, timezone.utc).strftime("%Y-%m-%dT%H:%M")


def hours_between(a, b):
    if isinstance(a, int) and isinstance(b, int):
        return (b - a) / 60.0
    try:
        return (datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds() / 3600.0
    except Exception:
        return 0.0


def ago_h(t):
    if isinstance(t, int):
        return (now_min() - t) / 60.0
    return hours_between(t, R.now_iso()) if t else 1e9


def is_fresh(rec):
    """Новая фраза в облаке: появилась за 7 дней; её начало до этого спрашивали не меньше 3 раз и 20 часов подряд,
    и фразы не было; после появления видна минимум дважды с разницей от 25 минут (иначе это случайное мелькание)."""
    if len(rec) < 10 or R.days_ago(rec[0]) > R.FRESH_DAYS:
        return False
    return rec[8] >= MIN_COVERS and rec[9] >= LEARN_HOURS and rec[5] >= 2 and hours_between(rec[6], rec[7]) >= 0.4


R.phrase_is_fresh = is_fresh

# сезонные слова сами по себе не мусор, если спрашивают «почему все говорят…» или есть слово «тренд / мем / танец»
SOFT = re.compile(r"(?i)\b(christmas|xmas|new year'?s?(?: eve| day)?|holidays?|thanksgiving|halloween|valentine'?s?(?: day)?|"
                  r"super bowl|tickets?|world cup)\b")
_junk = R.story_junk


def story_junk(q, fam=""):
    if SOFT.search(q) and (fam in ("saying", "tiktok", "dance", "song") or R.TRENDISH.search(q)):
        return _junk(SOFT.sub(" ", q), fam)
    return _junk(q, fam)


R.story_junk = story_junk
BAD = re.compile(r"(?i)(shit|fuck|bitch|porn|\bnude|nsfw|nigg|\brap(?:e|ist)\b|suicid|kill(?:ed|er|ing)?\b|murder|\bdead\b|\bdies\b|"
                 r"\bdied\b|\bdeath|stabb|shooting|epstein|trump|melania|biden|israel|gaza|palestin|ukrain|putin|"
                 r"\bice raid|abortion|cancer|overdose|kiss cam|\bvance\b|\bkirk\b|george floyd|\bmaga\b|democrat|republican|\bracis|slave|"
                 r"boobs?\b|\bbutt\b|booty|twerk|lingerie|onlyfans)")


def taboo(name):
    return bool(R.BLOCK.search(name) or BAD.search(name) or R.HEALTH.search(name) or R.NOT_EARLY_TERMS.search(name))


# =====================================================================================================
#  память
# =====================================================================================================
def load_state():
    st = {}
    p = os.path.join(STATE_DIR, "state.json.gz")
    try:
        st = json.loads(gzip.open(p, "rt", encoding="utf-8").read())
        R.log("Память радара: %d фраз, %d начал" % (len(st.get("phrases", {})), len(st.get("pc", {}))))
    except Exception as e:
        R.log("Памяти нет (%s) — начинаю с нуля" % str(e)[:80])
    for k, v in (("phrases", {}), ("prefix_first", {}), ("posts", {}), ("terms", {}), ("clusters_first", {}), ("stories", {}),
                 ("pc", {}), ("rot", {"b": 0, "c": 0}), ("watch", {}), ("trk", {}), ("trk_first", {}), ("due", {}), ("gc", {}),
                 ("news", {}), ("songs", {}), ("ud", {}), ("wk", {}), ("rob", {}), ("alarmed", {}), ("alarm_log", []),
                 ("cache", {}), ("kym_seen", {}), ("strong_first", {}), ("runs", 0), ("sweeps", 0), ("last_sweep", ""), ("cursor", 0)):
        st.setdefault(k, v)
    if not st.get("born"):
        st["born"] = R.now_iso()
        st["baseline_day"] = R.today()
    for src, box in st["trk"].items():                   # всё, что нашли в первый час чтения сайта, — «уже было»
        for r in box.values():
            if not r.get("b") and hours_between(st["trk_first"].get(src) or st["born"], r["f"]) < 0.5:
                r["b"] = True
    return st


def save_state(st):
    os.makedirs(STATE_DIR, exist_ok=True)
    p = os.path.join(STATE_DIR, "state.json.gz")
    with gzip.open(p + ".tmp", "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(st, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def trim_state(st):
    """Не даём памяти расти: фразы, которых не видно 45 дней, и старые записи выбрасываем."""
    cut = (R.now_utc() - timedelta(days=45)).strftime("%Y-%m-%d")
    st["phrases"] = {q: r for q, r in st["phrases"].items() if r[1] >= cut}
    st["terms"] = {k: h for k, h in st["terms"].items() if h["last"] >= cut}
    for k, days in (("news", 6), ("strong_first", 30), ("alarmed", 30)):
        c = (R.now_utc() - timedelta(days=days)).isoformat(timespec="seconds")
        st[k] = {u: v for u, v in st[k].items() if (v["f"] if isinstance(v, dict) else v) >= c}
    c = (R.now_utc() - timedelta(days=40)).isoformat(timespec="seconds")
    for src in st["trk"]:
        st["trk"][src] = {k: v for k, v in st["trk"][src].items() if v["l"] >= c}
    c = (R.now_utc() - timedelta(days=8)).isoformat(timespec="seconds")
    st["gc"] = {k: v for k, v in st["gc"].items() if v["t"] >= c}
    st["songs"] = {k: v for k, v in st["songs"].items() if v["l"] >= (R.now_utc() - timedelta(days=40)).isoformat(timespec="seconds")}
    now = R.now_iso()
    st["watch"] = {k: v for k, v in st["watch"].items() if v > now}
    for k in ("ud", "wk"):
        st[k] = {t: v for t, v in st[k].items() if v[0] >= (R.now_utc() - timedelta(days=7)).strftime("%Y-%m-%d")}
    st["alarm_log"] = st["alarm_log"][-60:]


# =====================================================================================================
#  подсказки
# =====================================================================================================
def add_phrases(st, prefix, fam, yt, res):
    """Записать ответ Google. Возвращает, сколько фраз появилось впервые (после обучения)."""
    now, day = now_min(), R.today()
    pkey = ("yt:" if yt else "") + prefix
    pc = st["pc"].setdefault(pkey, [now, 0])
    st["prefix_first"].setdefault(pkey, day)
    age = hours_between(pc[0], now)
    born = 0
    for s, rel in res:
        if fam == "real" and not R.real_question(s):
            continue
        rec = st["phrases"].get(s)
        if rec is None:
            st["phrases"][s] = [day, day, 1, rel, pkey, 1, now, now, pc[1], round(age, 1)]
            if pc[1] >= MIN_COVERS and age >= LEARN_HOURS:
                born += 1
            continue
        while len(rec) < 6:
            rec.append(1)
        if len(rec) < 10:                       # запись из истории ноутбука: когда-то уже была — новой не считаем
            rec += [now, now, 0, 0]
        if rec[1] != day:
            rec[2] += 1
        rec[1], rec[3], rec[7] = day, max(rec[3], rel), now
        rec[5] += 1
    pc[1] += 1
    if born:
        st["watch"][pkey] = (R.now_utc() + timedelta(hours=2)).isoformat(timespec="seconds")
    return born


class Google:
    """Счётчик вопросов к Google: общий предел времени и вежливая остановка, если Google просит подождать."""
    def __init__(self, seconds):
        self.t0, self.limit, self.ok, self.bad, self.blocked, self.stop = time.time(), seconds, 0, 0, 0, ""

    def ask(self, prefix, yt=False):
        if self.stop:
            return None
        if time.time() - self.t0 > self.limit:
            self.stop = "время вышло"
            return None
        try:
            res = R.suggest(prefix, yt)
            self.ok += 1
            time.sleep(random.uniform(*PAUSE))
            return res
        except R.Blocked as e:
            self.blocked += 1
            if self.blocked >= 2:
                self.stop = "Google просит подождать (%s)" % e
            else:
                time.sleep(15)
        except Exception as e:
            self.bad += 1
            if self.bad >= 12 and self.bad > self.ok:
                self.stop = "Google не отвечает: %s" % str(e)[:80]
        return None


def take(plan, start, n):
    return [plan[(start + i) % len(plan)] for i in range(min(n, len(plan)))]


def sweep(st, g, health):
    """Горячие начала — каждый раз, остальные по кругу; начала, где появилось новое, два часа проверяем каждый запуск."""
    if BASELINE:
        plan = ALL_PLAN
    else:
        rb, rc, rd = st["rot"]["b"], st["rot"]["c"], st["rot"].get("d", 0)
        if not st.get("dates_read"):                       # первый раз — все вопросы про даты сразу, чтобы не ждать круга
            plan = SEED_PLAN + A_PLAN + take(B_PLAN, rb, B_PER_RUN) + D_PLAN
            st["dates_read"] = R.now_iso()
        else:
            plan = SEED_PLAN + A_PLAN + take(B_PLAN, rb, B_PER_RUN) + take(C_PLAN, rc, C_PER_RUN) + take(D_PLAN, rd, D_PER_RUN)
        have = {("yt:" if x[2] else "") + x[0] for x in plan}
        extra = [x for x in B_PLAN + C_PLAN if ("yt:" if x[2] else "") + x[0] in st["watch"]
                 and ("yt:" if x[2] else "") + x[0] not in have]
        plan = plan + extra[:WATCH_PER_RUN]
        st["rot"] = {"b": (rb + B_PER_RUN) % len(B_PLAN), "c": (rc + C_PER_RUN) % len(C_PLAN), "d": (rd + D_PER_RUN) % len(D_PLAN)}
    n0, born, done = len(st["phrases"]), 0, 0
    for prefix, fam, yt, base in plan:
        res = g.ask(prefix, yt)
        if g.stop:
            break
        if res is not None:
            born += add_phrases(st, prefix, fam, yt, res)
            done += 1
    if BASELINE and done >= len(plan) * 0.9:
        st["sweeps"] += 1
        st["last_sweep"] = R.now_iso()
    note = "начал %d из %d, фраз в памяти %d (+%d), новых %d" % (done, len(plan), len(st["phrases"]), len(st["phrases"]) - n0, born)
    (health.ok("google_suggest", done, note + ("; " + g.stop if g.stop else "")) if done else
     health.fail("google_suggest", g.stop or "нет ответов"))


# =====================================================================================================
#  сайты-трекеры: названия новых трендов
# =====================================================================================================
def allowed(st, url):
    """robots.txt каждого сайта читаем раз в сутки; закрыл страницу для программ — не берём."""
    host = urllib.parse.urlparse(url).netloc
    rec = st["rob"].get(host)
    if not rec or ago_h(rec["f"]) > 24:
        try:
            txt = R.fetch("https://%s/robots.txt" % host, tries=1, timeout=20, accept="text/plain")
        except urllib.error.HTTPError as e:
            txt = "" if e.code in (404, 410) else "User-agent: *\nDisallow: /"
        except Exception:
            txt = rec["t"] if rec else "User-agent: *\nDisallow: /"
        rec = st["rob"][host] = {"f": R.now_iso(), "t": txt[:20000]}
    rp = robotparser.RobotFileParser()
    rp.parse(rec["t"].splitlines())
    return rp.can_fetch("*", url)


def page(st, url, accept=None):
    if not allowed(st, url):
        raise R.Blocked("robots.txt не разрешает")
    return R.fetch(url, tries=1, timeout=30, limit=6000000, accept=accept)


def ld_lists(text):
    """Списки ItemList из разметки schema.org: [(название списка, [(имя, адрес)])]."""
    out = []
    for m in re.finditer(r'(?s)<script[^>]*application/ld\+json[^>]*>(.*?)</script>', text):
        try:
            st = [json.loads(m.group(1))]
        except Exception:
            continue
        while st:
            x = st.pop(0)
            if isinstance(x, list):
                st += x
            elif isinstance(x, dict):
                if x.get("@type") == "ItemList":
                    rows = []
                    for it in x.get("itemListElement") or []:
                        if not isinstance(it, dict):
                            continue
                        inner = it.get("item") if isinstance(it.get("item"), dict) else {}
                        name = it.get("name") or inner.get("name") or ""
                        by = inner.get("byArtist") if isinstance(inner.get("byArtist"), dict) else {}
                        if name:
                            rows.append((R.strip_tags(name), it.get("url") or inner.get("url") or "", by.get("name", "")))
                    out.append((str(x.get("name") or ""), rows))
                st += [v for v in x.values() if isinstance(v, (dict, list))]
    return out


def tables(text):
    """Таблицы страницы: [(подпись, [[(текст ячейки, первая ссылка)]])]."""
    out = []
    for t in re.findall(r"(?is)<table\b.*?</table>", text):
        cap = re.search(r"(?is)<caption\b[^>]*>(.*?)</caption>", t)
        rows = []
        for r in re.findall(r"(?is)<tr\b.*?</tr>", t):
            cells = []
            for c in re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", r):
                h = re.search(r'href="([^"]+)"', c)
                cells.append((R.strip_tags(c), h.group(1) if h else ""))
            rows.append(cells)
        out.append((R.strip_tags(cap.group(1)) if cap else "", rows))
    return out


def num(s):
    m = re.search(r"([\d.,]+)\s*([KkMm]?)", s or "")
    if not m:
        return 0
    try:
        return int(float(m.group(1).replace(",", "")) * {"k": 1e3, "m": 1e6}.get(m.group(2).lower(), 1))
    except Exception:
        return 0


# каждая функция возвращает [{"n": название, "u": адрес, "s": стадия, "k": вес сигнала 0..3, "d": дата с сайта, "x": сила}]
def src_meme(st):
    t = page(st, "https://meme.com/")
    out = []
    for m in re.finditer(r'(?s)<a[^>]*href="/memes/([a-z0-9-]+)"[^>]*>(.*?)</a>', t):
        name = R.strip_tags(m.group(2))
        a = re.match(r"^(.*?)\s*(\d+)\s*([mhd]) ago$", name)
        if a:
            out.append({"n": a.group(1).strip(), "u": "https://meme.com/memes/" + m.group(1), "s": "just added", "k": 1})
    seen = {x["u"] for x in out}
    sm = page(st, "https://meme.com/sitemap-recent.xml", accept="application/xml")
    for m in re.finditer(r"<loc>https://meme\.com/memes/([a-z0-9-]+)</loc>", sm):
        u = "https://meme.com/memes/" + m.group(1)
        if u not in seen:
            out.append({"n": m.group(1).replace("-", " "), "u": u, "s": "just added", "k": 1})
    m = re.search(r"(?s)TRENDING.*?(?=JUST)", t) or None
    if m:
        for a in re.finditer(r'(?s)<a[^>]*href="/memes/([a-z0-9-]+)"[^>]*>(.*?)</a>', m.group(0)):
            name = re.sub(r"^#?\d+\s*", "", R.strip_tags(a.group(2)))
            if 3 <= len(name) <= 60:
                out.append({"n": name, "u": "https://meme.com/memes/" + a.group(1), "s": "trending", "k": 2})
    return out


DAY_RE = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d\d)\b")


def meme_born(text):
    """meme.com каждый час дописывает в словарь СТАРЫЕ мемы. Когда мем появился на самом деле, видно из его страницы:
    самая ранняя дата года, указанного в строке Date (сначала в разделе Origin)."""
    y = re.search(r"\*\*Date:\*\*\s*[^\n]*?(20\d\d)", text)
    y = int(y.group(1)) if y else 0
    o = re.search(r"(?s)## Origin(.*?)(?=\n## |\Z)", text)
    for part in ((o.group(1) if o else ""), text):
        days = []
        for m in DAY_RE.finditer(part):
            try:
                d = datetime(int(m.group(3)), MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)))
            except ValueError:
                continue
            if not y or d.year == y:
                days.append(d.strftime("%Y-%m-%d"))
        if days:
            return min(days)
    return "%d-07-01" % y if y and y < R.now_utc().year else ""


def date_memes(st, limit=12):
    """Для новых названий с meme.com читаем их страницу (/md — версия для программ) и узнаём настоящий возраст мема."""
    n = 0
    for r in sorted(st["trk"].get("meme.com", {}).values(), key=lambda r: r["f"], reverse=True):
        if r.get("b") or r.get("md") or ago_h(r["f"]) > 96 or taboo(r["n"]):
            continue
        if n >= limit:
            break
        n += 1
        try:
            born = meme_born(page(st, r["u"] + "/md", accept="text/markdown,text/plain,*/*"))
        except Exception:
            r["md_try"] = r.get("md_try", 0) + 1
            if r["md_try"] < 3:
                continue
            born = ""
        r["md"] = True
        if born:
            r["d"] = born
        time.sleep(0.5)
    return n


def src_trendtemplate(st):
    err = None
    for back in (0, 1):
        day = (R.now_utc() - timedelta(days=back)).strftime("%Y-%m-%d")
        u = "https://trendtemplate.com/tiktok-ai-trends/%s.json" % day
        try:
            d = json.loads(page(st, u, accept="application/json"))
        except Exception as e:
            err = e
            continue
        out = []
        for r in d.get("rows") or []:
            out.append({"n": r.get("name", ""), "u": r.get("exampleUrl") or d.get("source", ""), "s": r.get("stage") or "",
                        "k": 3 if (r.get("rank") or 99) <= 6 else 2, "d": r.get("firstSeen") or "", "x": r.get("aiAccounts24h") or 0,
                        "note": "%s accounts and %s views in 24 h (TrendTemplate, CC BY 4.0)" % (r.get("aiAccounts24h"), r.get("aiViews24h")),
                        "song": r.get("soundName") or ""})
        return out
    raise err or ValueError("нет данных")


def src_maketrend(st):
    t = page(st, "https://maketrendai.com/tiktok-trends")
    out = []
    parts = re.split(r"(?is)<h3\b[^>]*>", t)[1:]
    for p in parts:
        name, _, rest = p.partition("</h3>")
        rest = R.strip_tags(rest[:4000])
        m = re.search(r"([\d.,]+[KM]?)\s*/\s*day", rest)
        if not m:
            continue
        tail = rest[m.end():m.end() + 70]
        a = re.search(r"([▲▼↑↓+−-])\D{0,4}?([\d,]+)\s*%", tail)
        stage = re.search(r"(?i)\b(rising|past peak|peak|tracking|new)\b", tail)
        up = (1 if a.group(1) in "▲↑+" else -1) * int(a.group(2).replace(",", "")) if a else 0
        if not out:
            R.log("  maketrend, первая строка: %r" % tail)
        n = num(m.group(1))
        out.append({"n": R.strip_tags(name), "u": "https://maketrendai.com/tiktok-trends", "s": (stage.group(1) if stage else "").lower(),
                    "k": 3 if n >= 2000 and up >= 30 else (2 if n >= 800 else 1), "x": n,
                    "note": "%s new videos a day, %+d%% vs last 7 days (MakeTrend AI)" % (m.group(1), up)})
    return out


def src_remake(st):
    t = page(st, "https://remakethetrend.com/trends/")
    ls = max(ld_lists(t), key=lambda z: len(z[1]), default=("", []))[1]
    return [{"n": n, "u": u, "s": "new" if i < 12 else "", "k": 2} for i, (n, u, by) in enumerate(ls[:45])]


def src_viralai(st):
    t = page(st, "https://viralaivideo.io/trends")
    return [{"n": R.strip_tags(m.group(2)), "u": "https://viralaivideo.io" + m.group(1), "s": "new", "k": 1, "d": m.group(3)}
            for m in re.finditer(r'(?s)<li><a href="(/trends/[a-z0-9-]+)"[^>]*>(.*?)</a>.{0,120}?datetime="([\d-]+)"', t)][:30]


def src_on4t(st):
    t = page(st, "https://on4t.com/blog/")
    out = []
    for m in re.finditer(r'(?s)<h[1-3][^>]*>\s*<a[^>]*href="(https://on4t\.com/blog/[^"]+)"[^>]*>(.*?)</a>', t):
        title = R.strip_tags(m.group(2))
        n = re.match(r"(?i)^what (?:is|are|does) (?:the )?[\"“]?(.+?)[\"”]?(?: mean\b.*| (?:ai )?trend\b.*| on tiktok.*|\?.*)$", title)
        if n:
            out.append({"n": n.group(1), "u": m.group(1), "s": "explained", "k": 1})
    return out


def src_newengen(st):
    t = page(st, "https://newengen.com/insights/tiktok-trends/")
    out = []
    for name, rows in ld_lists(t):
        if "Top" in name and "Trends" in name:
            out += [{"n": n, "u": "https://newengen.com/insights/tiktok-trends/", "s": "weekly list", "k": 1} for n, u, by in rows]
        elif "Sounds" in name:
            note_songs(st, "newengen", [(n, by) for n, u, by in rows])
    return out


def src_virlo(st):
    """Только названия, адреса и стадия (цифры Virlo не публикуем — для них есть их страница)."""
    out = {}
    t = page(st, "https://virlo.ai/trends")
    for cap, rows in tables(t):
        if "trends this week" not in cap.lower():
            continue
        for c in rows[1:]:
            if len(c) >= 4 and c[0][1].startswith("/trends/"):
                stage, n, ch = c[1][0].lower(), num(c[2][0]), c[3][0].lower()
                out[c[0][1]] = {"n": c[0][0], "u": "https://virlo.ai" + c[0][1], "s": stage,
                                "k": 3 if stage in ("fresh", "rising") and n >= 80 else (2 if stage in ("fresh", "rising") else 1)}
    for url in ("https://virlo.ai/trending/memes", "https://virlo.ai/instagram-trends"):
        time.sleep(1.5)
        t = page(st, url)
        for m in re.finditer(r'(?s)<li\b(?:(?!</li>).)*?<h3[^>]*>\s*<a[^>]*href="(/trends/[a-z0-9-]+)"[^>]*>(.*?)</a>', t):
            stage = re.search(r"(?i)>\s*(new|fresh|rising|peaking|fading)\s*<", m.group(0))
            s = stage.group(1).lower() if stage else ""
            out.setdefault(m.group(1), {"n": R.strip_tags(m.group(2)), "u": "https://virlo.ai" + m.group(1),
                                        "s": s, "k": 2 if s in ("new", "fresh", "rising") else 1})
    return list(out.values())


def src_kym(st):
    items = R.kym(st["_health"])
    st["cache"]["kym"] = items
    st["cache"]["kym_sec"] = dict(R.KYM_SECTION)
    out = []
    for u, t in items.items():
        if not R.KYM_ENTRY.match(u.rstrip("/")) or R.KYM_SECTION.get(u.rstrip("/")) not in R.KYM_FRESH:
            continue
        t = re.sub(r"(?i)\s*\|\s*know your meme\s*$", "", t)
        if R.term_key(t) in ("meme", "memes", "image", "images", "video", "event", "person", "site", "culture", "subculture"):
            t = u.rstrip("/").rsplit("/", 1)[-1].replace("-", " ")        # в меню сайта подпись ссылки — просто «Meme»
        out.append({"n": t, "u": u, "s": R.KYM_SECTION.get(u.rstrip("/"), ""), "k": 3})
    return out


def src_virlo_songs(st):
    """Песни из подборок (только название, исполнитель и с каким трендом связана)."""
    t = page(st, "https://virlo.ai/tools/trending-tiktok-sounds")
    rows = []
    for cap, rs in tables(t):
        if "trending songs on TikTok right now" in cap:
            rows = [(re.sub(r"^\d+\.\s*", "", c[0][0]), c[1][0], c[3][0] if len(c) > 3 else "") for c in rs[1:] if len(c) >= 2]
    note_songs(st, "tiktok", rows)
    time.sleep(2)
    t = page(st, "https://virlo.ai/data/trending-songs-on-instagram")
    n = len(rows)
    for cap, rs in tables(t):
        if "trending on Instagram Reels right now" in cap:
            rows = [(re.sub(r"^\d+\.\s*", "", c[0][0]), c[1][0], "") for c in rs[1:] if len(c) >= 2]
            note_songs(st, "reels", rows)
            n += len(rows)
    st["_song_n"] = n
    return []


def note_songs(st, where, rows):
    now = R.now_iso()
    first = "songs:" + where not in st["trk_first"]
    st["trk_first"].setdefault("songs:" + where, now)
    for i, r in enumerate(rows):
        title, artist, trend = r[0], r[1], (r[2] if len(r) > 2 else "")
        if not title or re.match(r"(?i)^(original sound|оригинальный звук|son original|sonido original)", title):
            continue
        k = where + "|" + R.term_key(title)[:40] + "|" + R.term_key(artist)[:24]
        rec = st["songs"].setdefault(k, {"t": title[:90], "a": artist[:60], "w": where, "f": now, "l": now, "b": first, "p": []})
        rec["l"] = now
        rec["p"] = (rec["p"] + [i + 1])[-20:]
        if trend and trend not in ("–", "-"):
            rec["tr"] = trend[:80]


#            имя            функция          часов между чтениями
SOURCES = [("meme.com", src_meme, 0.45), ("trendtemplate", src_trendtemplate, 1), ("maketrend", src_maketrend, 2),
           ("kym", src_kym, 1), ("on4t", src_on4t, 1), ("virlo", src_virlo, 2), ("remake", src_remake, 2),
           ("viralai", src_viralai, 2), ("newengen", src_newengen, 6), ("virlo_songs", src_virlo_songs, 4)]


def due(st, name, hours):
    t = st["due"].get(name)
    return BASELINE or not t or ago_h(t) >= hours - 0.12


def read_trackers(st, health):
    st["_health"] = health
    for name, fn, hours in SOURCES:
        if not due(st, name, hours):
            continue
        try:
            items = fn(st)
        except Exception as e:
            health.fail("t:" + name, "%s: %s" % (type(e).__name__, str(e)[:120]))
            if ago_h(st["due"].get(name)) > hours:
                st["due"][name] = R.now_iso()
            continue
        st["due"][name] = R.now_iso()
        now, first = R.now_iso(), name not in st["trk_first"]
        st["trk_first"].setdefault(name, now)
        box, new = st["trk"].setdefault(name, {}), 0
        for x in items:
            nm = re.sub(r"\s+", " ", x["n"]).strip(" .\"“”")
            if not (3 <= len(nm) <= 80):
                continue
            k = R.term_key(nm)[:60]
            if not k:
                continue
            rec = box.get(k)
            if rec is None:
                rec = box[k] = {"n": nm, "u": x["u"], "f": now, "b": first}
                new += 0 if first else 1
            rec.update({"l": now, "s": x.get("s", ""), "k": x.get("k", 1), "x": x.get("x", 0)})
            for z in ("d", "note", "song"):
                if x.get(z):
                    rec[z] = x[z]
        health.ok("t:" + name, len(items) or st.pop("_song_n", 0), "новых названий %d%s" % (new, " (первое чтение: запомнил)" if first else ""))
        time.sleep(1)
    try:
        n = date_memes(st)
        if n:
            fresh = [r["n"] for r in st["trk"].get("meme.com", {}).values() if not r.get("b") and r.get("d") and R.days_ago(r["d"]) <= 10]
            R.log("  meme.com: возраст проверил у %d, свежих мемов %d%s" % (n, len(fresh), (": " + ", ".join(fresh[:5])) if fresh else ""))
    except Exception as e:
        R.log("  meme.com: возраст не проверил (%s)" % str(e)[:80])
    st.pop("_health", None)


# =====================================================================================================
#  заголовки изданий: кто уже объяснил
# =====================================================================================================
FEEDS = [("dexerto", "https://www.dexerto.com/feed/", 0.45), ("dexerto", "https://www.dexerto.com/tiktok/feed/", 0.45),
         ("knowyourmeme", "https://knowyourmeme.com/newsfeed.rss", 0.9), ("dailydot", "https://www.dailydot.com/feed/", 0.9),
         ("mashable", "https://mashable.com/feeds/rss/all", 0.9), ("hercampus", "https://www.hercampus.com/feed/", 0.9),
         ("distractify", "https://www.distractify.com/rss", 0.9),
         ("indy100", "https://www.indy100.com/feeds/feed.rss", 0.9), ("thetab", "https://thetab.com/feed", 0.9),
         ("buzzfeed", "https://www.buzzfeed.com/index.xml", 1.9), ("snopes", "https://www.snopes.com/feed/", 1.9),
         ("leadstories", "https://leadstories.com/atom.xml", 1.9), ("parade", "https://parade.com/feed", 1.9),
         ("routenote", "https://routenote.com/radar/feed/", 1.9)]


def parse_feed(text):
    out = []
    for m in re.finditer(r"(?is)<(item|entry)\b.*?</\1>", text):
        b = re.sub(r"(?s)<!\[CDATA\[(.*?)\]\]>", r"\1", m.group(0))
        t = re.search(r"(?is)<title\b[^>]*>(.*?)</title>", b)
        l = re.search(r"(?is)<link\b[^>]*>([^<]+)</link>", b) or re.search(r'(?is)<link\b[^>]*href="([^"]+)"', b)
        if t and l:
            out.append((R.strip_tags(t.group(1)), R.strip_tags(l.group(1)).split("?")[0]))
    return out


def read_news(st, health):
    got, new, bad = 0, 0, []
    for name, url, hours in FEEDS:
        if not due(st, "f:" + url, hours):
            continue
        st["due"]["f:" + url] = R.now_iso()
        try:
            rows = parse_feed(page(st, url, accept="application/rss+xml,application/xml;q=0.9,*/*;q=0.5"))
        except Exception as e:
            bad.append("%s (%s)" % (name, str(e)[:40]))
            continue
        for t, u in rows[:80]:
            got += 1
            if t and u not in st["news"]:
                st["news"][u] = {"t": t[:180], "f": R.now_iso(), "s": name}
                new += 1
        time.sleep(0.5)
    if got or not bad:
        health.ok("news_feeds", got, "новых заголовков %d%s" % (new, ("; не открылись: " + ", ".join(bad)) if bad else ""))
    else:
        health.fail("news_feeds", ", ".join(bad))


# =====================================================================================================
#  сравнение названий и наши страницы
# =====================================================================================================
NAME_STOP = {R.stem(x) for x in ("ai trend trends dance dances challenge filter video videos photo photos template effect lip sync lipsync tiktok "
             "meme memes slideshow edit edits sound song audio generator viral viral's new make making how one from your you with "
             "and the for this that what who when where why are was were not but all out get got just like into onto it's its it "
             "reels instagram youtube capcut version style duo trio group").split()}


def core(name):
    w = {R.stem(x) for x in R.norm_text(name).split() if len(x) > 1 or x.isdigit()}
    c = {x for x in w if x not in NAME_STOP and x not in R.GENERIC and (len(x) > 2 or x.isdigit())}
    return c or w


def same(a, b):
    """Одно и то же название у двух сайтов: общие значимые слова (с одной опечаткой)."""
    if not a or not b:
        return False
    inter = [x for x in a if R.fz_in(x, b)]
    m = min(len(a), len(b))
    if m == 1:
        x = next(iter(a if len(a) == 1 else b))
        return a == b or (len(inter) == 1 and len(x) >= 6 and not x.isdigit() and max(len(a), len(b)) <= 3)
    return len(inter) >= 2 and len(inter) >= 0.6 * m


LIST_SLUG = re.compile(r"^(internet-trends-this-week|whats-trending|trending-|viral-challenges-right|new-memes|new-slang|biggest-|most-viral|"
                       r"what-were|2026-trends|best-|top-|ai-trends|what-is-trending|tiktok-trends-of)")


ALIASES = {}     # другие имена тренда со страницы: то, что стоит в кавычках в вопросах и ответе, и запросы из поля radar


def alias_sets(p):
    texts = [q.get("q", "") for q in p.get("faq") or [] if isinstance(q, dict)] + [p.get("title", ""), p.get("answer", ""), p.get("subject", "")]
    names = []
    for t in texts:
        names += re.findall(r'["“]([^"”]{6,90})["”]', t) + re.findall(r"(?:^|(?<=\s))['‘]([^'’]{6,90})['’](?=[\s?.,!]|$)", t)
    names += (p.get("radar") or {}).get("phrases") or []
    out = []
    for x in names:
        w = core(x)
        if len(w) >= 2 and w not in out:
            out.append(w)
    return out[:20]


def our_pages(health):
    """Наши страницы из папки manual/: [(адрес, слова адреса, все слова)] + что уже стоит пунктом в живых подборках."""
    pages, listed, today_n = [], [], 0
    d = os.path.join(REPO_DIR, "manual")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if not f.endswith(".json"):
            continue
        try:
            p = json.load(open(os.path.join(d, f), encoding="utf-8"))
        except Exception:
            continue
        slug = f[:-5]
        if (p.get("first") or "")[:10] == R.today():
            today_n += 1
        if p.get("live") or p.get("pinned") or LIST_SLUG.match(slug):
            body = p.get("body") or ""
            body = body if isinstance(body, str) else "\n\n".join(str(x) for x in body)
            for m in re.finditer(r"(?m)^\s*(?:\*\*)?\d+\.\s+(.{3,90}?)(?:\*\*)?\.\s", body):
                listed.append((slug, core(m.group(1))))
            continue
        sw = core(slug.replace("-", " "))
        aw = sw | core(p.get("title", "")) | core(p.get("query", "")) | core(p.get("subject", ""))
        ALIASES[slug] = alias_sets(p)
        pages.append((slug, sw, aw))
    (health.ok("our_pages", len(pages), "сегодня новых %d" % today_n) if pages else health.fail("our_pages", "папка manual/ не найдена"))
    return pages, listed, today_n


DF = {}          # сколько раз слово встречается в подсказках Google: «york» — частое, «whoopty» — редкое


def count_words(st):
    DF.clear()
    for q in st["phrases"]:
        for x in {R.stem(w) for w in q.split()}:
            DF[x] = DF.get(x, 0) + 1


def covered_by(words, pages):
    for slug, sw, aw in pages:
        if not words:
            return ""
        if len(words) == 1:
            if R.fz_in(next(iter(words)), sw) and len(sw) <= 3:
                return slug
        else:
            miss = [x for x in words if not R.fz_in(x, aw)]
            hit = len(words) - len(miss)
            if hit >= 2 and (hit >= 0.75 * len(words) or (hit >= 0.6 * len(words) and all(DF.get(x, 0) >= 25 for x in miss))):
                return slug
            for al in ALIASES.get(slug, ()):
                n = sum(1 for x in words if R.fz_in(x, al))
                if n >= 2 and n >= 0.75 * len(words) and n >= 0.5 * len(al):
                    return slug
    return ""


# =====================================================================================================
#  начали ли искать новое название в Google
# =====================================================================================================
ASK_WORDS = re.compile(r"(?i)\b(trend|tiktok|memes?|dance|challenge|filter|meaning|explained|tutorial|song|sound|audio|lyrics|original|"
                       r"template|capcut|viral|instagram|reels)\b")


def query_of(name):
    q = re.sub(r"[^a-z0-9' ]+", " ", name.lower().replace("’", "'"))
    q = re.sub(r"\b(ai|trend|trends|template|slideshow|lip sync|video)\b", " ", q)
    return re.sub(r"\s+", " ", q).strip()


def ask_names(st, g, health, rows):
    """rows: [(ключ, название, слова)] — от самых новых. Спрашиваем подсказки, помним, сколько их было раньше."""
    n = 0
    for key, name, words in rows:
        rec = st["gc"].get(key)
        if rec and ago_h(rec["t"]) < (1.5 if ago_h(rec["f"]) < 24 else 5):
            continue
        if n >= NAMES_PER_RUN or g.stop:
            break
        q = " ".join(query_of(name).split()[:6])
        if len(q) < 4:
            continue
        found = []
        for pre in (q, "what is the " + " ".join(q.split()[:4])):
            for s, rel in g.ask(pre) or []:
                sw = core(s)
                hit = sum(1 for x in words if R.fz_in(x, sw))
                if s not in found and hit >= min(len(words), 2) and hit >= 0.6 * len(words) and not taboo(s):
                    found.append(s)
        n += 1
        ask = [s for s in found if ASK_WORDS.search(s)]
        old = rec or {"f": R.now_iso(), "h": []}
        old.update({"t": R.now_iso(), "n": len(found), "a": len(ask), "ex": (ask + [s for s in found if s not in ask])[:8]})
        old["h"] = (old["h"] + [[R.now_iso(), len(found), len(ask)]])[-14:]
        st["gc"][key] = old
    health.ok("google_names", n, "проверил названий: %d" % n)


# =====================================================================================================
#  сильные темы и будильник
# =====================================================================================================
SRC_RU = {"meme.com": "meme.com", "trendtemplate": "TrendTemplate", "maketrend": "MakeTrend AI", "kym": "Know Your Meme", "on4t": "On4t",
          "virlo": "Virlo", "remake": "Remake the Trend", "viralai": "ViralAIVideo", "newengen": "New Engen"}
TRENDWORD = re.compile(r"(?i)\b(trend|meme|challenge|dance|filter|tiktok|viral|lore|incident|theory|hoax|prank|sound|song|brainrot|slang)\b")
SAYING = re.compile(r"(?i)^why (?:is|are) (?:everyone|people|kids) (?:saying|commenting|posting|spamming|doing|calling|dancing|filming|wearing|"
                    r"boycotting|obsessed with)\b")


def google_subjects(st, stories):
    """Сюжеты из подсказок Google, похожие на интернет-тренд: [(название, слова, сюжет)]."""
    out = []
    for s in stories:
        ex = s.get("examples") or []
        if s.get("covered") or s.get("mixed") or taboo(" ".join(ex)):
            continue
        marks = sum(1 for q in ex if TRENDWORD.search(q) or SAYING.search(q))
        if not marks:
            continue
        rec = st["phrases"].get(s["subject"]) or [None] * 10
        base = BASE_OF.get(str(rec[4] or ""), "")
        name = s["subject"][len(base):].strip() if base and s["subject"].startswith(base) else s["subject"]
        out.append((name or s["subject"], set(s.get("core") or []) | core(name), s, marks))
    return out


def strong_topics(st, stories, pages, listed):
    """Сводим сайты-трекеры, Google и Know Your Meme в темы и считаем силу каждой."""
    now = R.now_iso()
    items = []
    for src, box in st["trk"].items():
        for k, r in box.items():
            if r.get("b") or ago_h(r["f"]) > 96 or taboo(r["n"]):
                continue
            if r.get("d") and R.days_ago(r["d"]) > 10:          # сайт сам пишет, что тренд старше 10 дней
                continue
            if src == "meme.com" and not r.get("md"):            # возраст мема ещё не узнали
                continue
            w = core(r["n"])
            if w:
                fresh_meme = src == "meme.com" and r.get("d")        # мем с подтверждённой свежей датой — уже не просто «добавили в словарь»
                items.append({"src": src, "name": r["n"], "w": w, "f": r["f"], "k": max(r.get("k", 1), 2) if fresh_meme else r.get("k", 1), "s": r.get("s", ""), "u": r["u"],
                              "note": r.get("note", ""), "song": r.get("song", ""), "key": src + "|" + k})
    for name, w, s, marks in google_subjects(st, stories):
        rec = st["phrases"].get(s["subject"]) or []
        items.append({"src": "google", "name": name, "w": w, "f": iso_min(rec[6]) + ":00+00:00" if len(rec) > 6 else now, "k": 2, "s": s["potential"],
                      "u": "", "story": s, "marks": marks, "key": "google|" + s["key"]})
    # одна тема — все записи с похожим названием
    groups = []
    for it in sorted(items, key=lambda x: (-x["k"], x["f"])):
        for gr in groups:
            if any(same(it["w"], z["w"]) for z in gr):
                gr.append(it)
                break
        else:
            groups.append([it])
    olds = [(s, core(r["n"])) for s, box in st["trk"].items() for r in box.values() if r.get("b")]
    news = [(n, core(n["t"])) for n in st["news"].values()]
    out = []
    for gr in groups:
        srcs = {}
        for z in gr:
            if z["src"] not in srcs or z["k"] > srcs[z["src"]]["k"]:
                srcs[z["src"]] = z
        lead = max(gr, key=lambda z: (z["src"] != "google", z["k"], -len(z["name"])))
        w = lead["w"]
        first = min(z["f"] for z in gr)
        pts, why = 0.0, []
        sites = [s for s in srcs if s != "google"]
        if sites == ["meme.com"] and "google" not in srcs and len(w) == 1:      # словарная статья («Twitter», «Eminem»), а не тренд
            continue
        for s in sites:
            pts += {3: 4, 2: 3, 1: 1.5}[srcs[s]["k"]]
        if sites:
            why.append("новое на: " + ", ".join("%s%s" % (SRC_RU.get(s, s), (" (%s)" % srcs[s]["s"]) if srcs[s]["s"] else "") for s in sites))
        if len(sites) >= 2:
            pts += 3
        if len(sites) >= 3:
            pts += 2
        # старые записи об этом же (значит, тренд уже был раньше): сильно не считаем
        old = [s for s, ow in olds if same(w, ow)]
        gcs = [st["gc"][z["key"]] for z in gr if z["key"] in st["gc"]]
        ask, grow, ex = 0, 0, []
        for c in gcs:
            ask = max(ask, c["a"])
            h = c["h"]
            grow = max(grow, c["n"] - h[0][1]) if len(h) > 1 else grow
            ex += [e for e in c["ex"] if e not in ex]
        if ask >= 5:
            pts += 4
            why.append("в Google уже спрашивают: %d вариантов" % ask)
        elif ask >= 2:
            pts += 2.5
            why.append("в Google начали спрашивать: %d варианта" % ask)
        if grow >= 2:
            pts += 2
            why.append("подсказок прибавилось на %d" % grow)
        if "google" in srcs:
            s = srcs["google"]["story"]
            pts += {"high": 6, "medium": 3.5, "low": 1.5}[s["potential"]] + min(srcs["google"]["marks"], 4) * 0.7
            if s["potential"] == "high":
                pts += min(max(s["growth"], 0), 8) * 0.4 + (1 if len(s["families"]) >= 3 else 0)
            why.append("новые запросы в Google: %d, за сутки %+d" % (s["n"], s["growth"]))
            ex = s["examples"][:6] + [e for e in ex if e not in s["examples"]]
            if any("boycott" in q for q in s["examples"]):
                pts += 2
        age = ago_h(first)
        if age <= 24:
            pts += 2
        elif age > 60:
            pts -= 3
        if old:
            pts -= 5
            why.append("раньше уже было на: " + ", ".join(sorted({SRC_RU.get(s, s) for s in old})))
        said = [n for n, nw in news if len(w) >= 2 and sum(1 for x in w if R.fz_in(x, nw)) >= max(2, 0.75 * len(w))]
        by = sorted({n["s"] for n in said})
        if len(by) >= 3:
            pts -= 4
        if by:
            why.append("уже писали: " + ", ".join(by[:6]))
        cov = next((c for c in (covered_by(z["w"], pages) for z in gr) if c), "")
        lst = sorted({slug for slug, lw in listed if same(w, lw)})
        key = " ".join(sorted(w))[:80]
        st["strong_first"].setdefault(key, first)
        out.append({"subject": lead["name"], "key": key, "points": round(pts, 1), "first_seen": first, "hours": round(age, 1),
                    "why": why, "sites": [{"site": SRC_RU.get(s, s), "name": srcs[s]["name"], "url": srcs[s]["u"], "stage": srcs[s]["s"],
                                           **({"note": srcs[s]["note"]} if srcs[s]["note"] else {}),
                                           **({"song": srcs[s]["song"]} if srcs[s]["song"] else {})} for s in sites],
                    "google": ex[:10], "written_by": by, "headlines": [n["t"] for n in said[:3]],
                    **({"covered": cov} if cov else {}), **({"in_lists": lst} if lst else {})})
    out.sort(key=lambda x: (bool(x.get("covered")), -x["points"]))
    return out


def gaps_now(st, pages, listed):
    """Что прямо сейчас стоит на сайтах-трекерах, а нашей страницы нет (в том числе то, что появилось до запуска радара).
    Готовый список «о чём ещё можно написать» для заданий."""
    groups = []
    for src, box in st["trk"].items():
        for k, r in box.items():
            if ago_h(r["l"]) > 9 or taboo(r["n"]) or r.get("s") in ("fading", "cooling", "past peak") or src == "kym" and r.get("b"):
                continue
            if src == "meme.com" and (not r.get("md") and r.get("s") != "trending" or r.get("d") and R.days_ago(r["d"]) > 45):
                continue
            w = core(r["n"])
            it = {"src": src, "r": r, "w": w, "key": src + "|" + k}
            for g in groups:
                if any(same(w, z["w"]) for z in g):
                    g.append(it)
                    break
            else:
                groups.append([it])
    out = []
    for g in groups:
        lead = max(g, key=lambda z: (z["r"].get("k", 1), -len(z["r"]["n"])))
        sites = sorted({z["src"] for z in g})
        if any(covered_by(z["w"], pages) for z in g) or (sites == ["meme.com"] and len(lead["w"]) == 1):
            continue
        gc = [st["gc"][z["key"]] for z in g if z["key"] in st["gc"]]
        ask = max([c["a"] for c in gc] or [0])
        pts = sum({3: 3, 2: 2, 1: 1}[max(z["r"].get("k", 1) for z in g if z["src"] == s)] for s in sites) + 2 * (len(sites) - 1) + min(ask, 6) * 0.7
        lst = sorted({slug for slug, lw in listed if same(lead["w"], lw)})
        out.append({"name": lead["r"]["n"], "points": round(pts, 1), "first": min(z["r"]["f"] for z in g)[:16],
                    "sites": [{"site": SRC_RU.get(z["src"], z["src"]), "name": z["r"]["n"], "url": z["r"]["u"], "stage": z["r"].get("s", ""),
                               **({"note": z["r"]["note"]} if z["r"].get("note") else {})} for z in g][:6],
                    "google": [e for c in gc for e in c["ex"]][:6], **({"in_lists": lst} if lst else {}),
                    "_k": lead["key"], "_w": lead["w"]})
    out.sort(key=lambda x: -x["points"])
    return out


MON = {m[:3]: i + 1 for i, m in enumerate(MONTHS)}
DATE_RE = re.compile(r"(?i)\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?\b")
DATE_RE2 = re.compile(r"(?i)\b(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b")
DATE_JUNK = re.compile(r"(?i)weather|forecast|holiday|zodiac|horoscope|astrolog|calendar|tamil|telugu|hindi|panchang|tithi|nakshatra|muhurt|\bmoon\b|"
                       r"sunset|sunrise|how many|day of the week|\bnfl\b|\bnba\b|\bmlb\b|\bnhl\b|\bufc\b|football|basketball|soccer|\bgames?\b|"
                       r"schedule|concert|cruise|near me|birthday|\bborn\b|birthstone|numerolog|tarot|minimum wage|medicaid|medicare|\btax|\birs\b|"
                       r"social security|school|\bbank|\bstock|jordan|pokemon|\blego\b|ticket|flight|hotel|\bwwe\b|\bsnow\b|in history")
RUMOR = re.compile(r"(?i)tiktok|meme|trend|dark|blackout|world|earth|alien|\bufo|asteroid|theory|conspir|internet|shut|\bban|delet|happening|"
                   r"will happen|to happen|talking about|scared|rumou?r|\breal\b|predict|simpsons|time travel|viral|why|\bend(?:ing)?\b")


def date_topics(st):
    """Вопросы людей про будущие даты, собранные по дате: где много слухов — там нужна страница заранее."""
    now = R.now_utc()
    asked = {}
    for q, r in st["phrases"].items():
        if R.days_ago(r[1]) > 3 or DATE_JUNK.search(q) or taboo(q) or not RUMOR.search(q):
            continue
        m = DATE_RE.search(q)
        mo, d = (MON[m.group(1).lower()], int(m.group(2))) if m else (0, 0)
        if not m:
            m = DATE_RE2.search(q)
            mo, d = (MON[m.group(2).lower()], int(m.group(1))) if m else (0, 0)
        y = re.search(r"\b(20\d\d)\b", q)
        y = int(y.group(1)) if y else 0
        if not 1 <= d <= 31 or not mo:
            continue
        when = None
        for yy in ([y] if y else [now.year, now.year + 1]):        # год не назван — ближайшая такая дата впереди
            try:
                t = datetime(yy, mo, d, tzinfo=timezone.utc)
            except ValueError:
                continue
            if not y and -90 <= (t - now).days < -1:        # эта дата только что прошла — досматривают старый слух
                break
            if -1 <= (t - now).days <= 330:
                when = t
                break
        if when:
            asked.setdefault(when.strftime("%Y-%m-%d"), []).append((q, r, bool(y)))
    text = {}
    d0 = os.path.join(REPO_DIR, "manual")
    for f in sorted(os.listdir(d0)) if os.path.isdir(d0) else []:
        try:
            p = json.load(open(os.path.join(d0, f), encoding="utf-8")) if f.endswith(".json") else {}
        except Exception:
            continue
        if p and not p.get("live") and not p.get("pinned"):
            text[f[:-5]] = " ".join([f[:-5].replace("-", " "), str(p.get("title", "")), str(p.get("query", ""))]).lower()
    out = []
    for day, rows in asked.items():
        t = datetime.fromisoformat(day)
        names = [t.strftime("%B %-d").lower(), t.strftime("%b. %-d").lower(), t.strftime("%b %-d").lower()]
        cov = next((sl for sl, x in text.items() if any(re.search(re.escape(n) + r"(?!\d)", x) for n in names)), "")
        fresh = [q for q, r, y in rows if is_fresh(r)]
        this_year = sum(1 for q, r, y in rows if y)
        rows.sort(key=lambda z: (not is_fresh(z[1]), not z[2], -z[1][5]))
        out.append({"date": day, "asked": len(rows), "with_year": this_year, "new": len(fresh),
                    "phrases": [q for q, r, y in rows][:10], **({"covered": cov} if cov else {})})
    out.sort(key=lambda x: (-(x["with_year"] * 2 + x["new"] * 3 + x["asked"]), x["date"]))
    return out[:15]


def pick_alarm(st, strong, today_n, gaps=()):
    """Кого будить: сильная новая тема, про которую у нас ещё нет страницы. Не чаще раза в час и 6 раз в сутки."""
    now = R.now_iso()
    day = [a for a in st["alarm_log"] if ago_h(a["t"]) < 24]
    pick = [x for x in strong if x["points"] >= ALARM_MIN and not x.get("covered") and x["hours"] <= 60 and len(x["written_by"]) < 3
            and (len(x["sites"]) >= 2 or (x["sites"] and x["google"]) or len(x["google"]) >= 3)
            and not any(same(set(x["key"].split()), set(k.split())) for k in st["alarmed"])]
    why = ""
    if NO_ALARM:
        why = "выключен"
    elif ago_h(st["born"]) < 1.5:
        why = "радар только запомнил, что уже было"
    elif today_n >= PAGES_PER_DAY:
        why = "сегодня уже %d новых страниц" % today_n
    elif len(day) >= ALARMS_PER_DAY:
        why = "за сутки уже %d сигналов" % len(day)
    elif day and ago_h(day[-1]["t"]) * 60 < ALARM_GAP_MIN:
        why = "прошлый сигнал был меньше часа назад"
    if FORCE_ALARM and not pick:
        why = ""
        pick = [x for x in strong if not x.get("covered") and x["key"] not in st["alarmed"]][:1] or \
               [{"subject": x["name"], "key": " ".join(sorted(core(x["name"]))), "points": x["points"], "first_seen": x["first"],
                 "hours": round(ago_h(x["first"] + ":00+00:00"), 1), "why": ["проверка будильника вручную"], "sites": x["sites"],
                 "google": x["google"], "written_by": []} for x in gaps[:1]]
    if pick and not why:
        pick = pick[:3]
        for x in pick:
            st["alarmed"][x["key"]] = now
        a = {"t": now, "id": now[:16].replace(":", "").replace("-", ""), "topics": pick}
        st["alarm_log"].append({"t": now, "id": a["id"], "s": [x["subject"] for x in pick]})
        return a, ""
    return None, why if pick else ""


def issue_alarm(a):
    """Будильник: одна постоянная заметка (issue) в репозитории. Меняем текст и заново ставим метку alarm —
    это событие и запускает задание Claude. Письма при этом никому не уходят."""
    tok, repo = os.environ.get("GITHUB_TOKEN", ""), os.environ.get("GITHUB_REPOSITORY", R.REPO)
    if not tok:
        return "нет доступа"

    def api(method, path, body=None):
        req = urllib.request.Request("https://api.github.com/repos/%s/%s" % (repo, path), method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json",
                                              "User-Agent": "trendrundown-radar", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=40) as r:
            t = r.read().decode()
            return json.loads(t) if t else None
    try:
        found = [x for x in api("GET", "issues?state=open&labels=radar&per_page=20") if x["title"].startswith("Radar alarm")]
        lines = ["Alarm %s (UTC %s)" % (a["id"], a["t"][:16]), ""]
        for x in a["topics"]:
            lines.append("- **%s** — %s points, first seen %s h ago" % (re.sub(r"[@#`*_\[\]<>]", " ", x["subject"]), x["points"], x["hours"]))
        lines += ["", "Details: branch `radar`, file alarms.json"]
        body = "\n".join(lines)
        if found:
            n = found[0]["number"]
            api("PATCH", "issues/%d" % n, {"body": body})
        else:
            n = api("POST", "issues", {"title": "Radar alarm", "body": body, "labels": ["radar"]})["number"]
        try:
            api("DELETE", "issues/%d/labels/alarm" % n)
        except urllib.error.HTTPError as e:
            if e.code not in (404, 410):
                raise
        time.sleep(2)
        api("POST", "issues/%d/labels" % n, {"labels": ["alarm"]})
        return "сигнал отправлен (issue %d)" % n
    except urllib.error.HTTPError as e:
        return "ошибка GitHub %s: %s" % (e.code, e.read()[:200].decode("utf-8", "replace"))
    except Exception as e:
        return "ошибка: %s" % str(e)[:160]


# =====================================================================================================
#  сводка (тот же вид, что laptop/radar.json, плюс новое)
# =====================================================================================================
def thin_hist(st):
    """Старый радар хранит 14 последних замеров сюжета (по одному за 4 часа). У нас замер каждые 15 минут —
    оставляем не чаще одного за 100 минут, чтобы хватало на сутки."""
    for h in st["stories"].values():
        hist, keep = h.get("hist") or [], []
        for e in hist[:-1]:
            if not keep or hours_between(keep[-1][0], e[0]) >= 1.65:
                keep.append(e)
        h["hist"] = keep + hist[-1:]


def enrich_light(st, cands, health):
    """Urban Dictionary и Википедия для лучших кандидатов; ответы помним неделю, за запуск — не больше 8 новых слов."""
    n = 0
    for c in cands[:40]:
        k = c["key"]
        if k in st["ud"] and k in st["wk"]:
            c["ud"], c["wiki"] = st["ud"][k][1], st["wk"][k][1]
            continue
        if n >= (3 if BASELINE else 8):
            continue
        n += 1
        try:
            c["ud"] = R.ud_define(c["term"])
            st["ud"][k] = [R.today(), c["ud"]]
        except Exception:
            pass
        try:
            c["wiki"] = R.wiki_title(c["term"])
            st["wk"][k] = [R.today(), c["wiki"]]
        except Exception:
            pass
        time.sleep(0.6)
    health.ok("definitions", n)


def make_pack(st, health, started, g):
    if due(st, "quick", 0.9):
        st["cache"].update({"ud": R.ud_wotd(health), "trends": R.google_trends(health), "bsky": R.bluesky(health)})
        st["due"]["quick"] = R.now_iso()
    extra = {"ud": st["cache"].get("ud") or [], "kym": st["cache"].get("kym") or {}, "trends": st["cache"].get("trends") or [],
             "bsky": st["cache"].get("bsky") or []}
    R.KYM_SECTION.update(st["cache"].get("kym_sec") or {})
    pages, listed, today_n = our_pages(health)
    count_words(st)
    st["posts"] = {}
    cands = [c for c in R.build_candidates(st, extra) if not c["blocked"]]
    base = st.get("baseline_day", "")
    for c in cands:
        R.score(c, max(st["sweeps"], 2), base)
    cands.sort(key=lambda c: -c["score"])
    enrich_light(st, cands, health)
    for c in cands[:200]:
        R.score(c, max(st["sweeps"], 2), base)
    cands = sorted(cands[:200], key=lambda c: -c["score"])
    R.mark_covered_and_same(cands, pages)
    qgroups = st["cache"].get("qgroups") or []
    if due(st, "qgroups", 0.9):
        try:
            made = json.load(open(os.path.join(REPO_DIR, "laptop", "latest.json"), encoding="utf-8")).get("made", "")
            old_h = ago_h(made if re.search(r"(Z|[+-]\d\d:\d\d)$", str(made)) else str(made)[:19] + "+00:00")
        except Exception:
            old_h = 1e9
        try:
            qgroups = R.question_clusters(st, health, pages) if old_h <= 30 else []
            if old_h > 30:
                health.fail("question_groups", "ноутбук молчит %s ч" % (int(old_h) if old_h < 1e6 else "?"))
        except Exception as e:
            health.fail("question_groups", str(e)[:120])
        st["cache"]["qgroups"], st["due"]["qgroups"] = qgroups, R.now_iso()
    try:
        stories = R.story_clusters(st, health, pages, extra, qgroups)
        thin_hist(st)
        R.link_stories(cands, stories)
    except Exception as e:
        health.fail("stories", "%s: %s" % (type(e).__name__, str(e)[:120]))
        stories = []
    kn = st["cache"].get("kym_new") or []
    if st["cache"].get("kym") and due(st, "kym_new", 0.9):
        try:
            fresh = R.kym_new(st, extra, pages, health)
            now = R.now_iso()
            kn = [dict(x, seen=now) for x in fresh] + [x for x in kn if ago_h(x.get("seen")) < 48]
        except Exception as e:
            health.fail("kym_new", str(e)[:120])
        st["cache"]["kym_new"], st["due"]["kym_new"] = kn[:30], R.now_iso()
    kc = R.kym_candidates(kn, cands[0]["score"] if cands else 10.0)
    cands.sort(key=lambda c: -c["score"])

    # новые названия у трекеров → начали ли их искать
    fresh_names = []
    for src, box in st["trk"].items():
        for k, r in box.items():
            if not r.get("b") and ago_h(r["f"]) <= 96 and not taboo(r["n"]) and not (r.get("d") and R.days_ago(r["d"]) > 10):
                fresh_names.append((r["f"], r.get("k", 1), src + "|" + k, r["n"], core(r["n"])))
    fresh_names.sort(key=lambda z: z[0], reverse=True)
    fresh_names.sort(key=lambda z: -(z[1] + (2 if ago_h(z[0]) < 6 else 0)))
    gaps = gaps_now(st, pages, listed)
    rows = [(k, n, w) for f, kk, k, n, w in fresh_names]
    ask_names(st, g, health, rows + [(x["_k"], x["name"], x["_w"]) for x in gaps[:60] if x["_k"] not in {r[0] for r in rows}])
    gaps = [{k: v for k, v in x.items() if k[0] != "_"} for x in gaps_now(st, pages, listed)[:30]]
    strong = strong_topics(st, stories, pages, listed)
    alarm, why_not = pick_alarm(st, strong, today_n, gaps)

    def slim(c):
        sg = sorted(c["suggest"], key=lambda x: (not x["new"], x["first"]))
        d = {"term": c["term"], "kind": c["kind"], "score": c["score"], "layers": sorted(c["layers"]), "why": c["why"],
             "first_seen": c["first_seen"], "days_seen": c["days_seen"],
             "suggest": [{"q": x["q"], "first": x["first"], "new": x["new"]} for x in sg[:6]]}
        if c.get("early"):
            d["early"] = True
        for k in ("covered", "same_as", "story", "ud", "kym", "trends", "bluesky", "wiki"):
            if c.get(k):
                d[k] = c[k]
        return d

    fam_of = R.prefix_family()
    fresh = [(q, r) for q, r in st["phrases"].items() if is_fresh(r) and R.days_ago(r[1]) <= 2 and not R.BLOCK.search(q)
             and not BAD.search(q) and not R.HEALTH.search(q)]
    fresh.sort(key=lambda z: z[1][6], reverse=True)
    fam = lambda r: "youtube" if str(r[4]).startswith("yt:") else fam_of.get(str(r[4]), "")
    newp = [(q, r) for q, r in fresh if not story_junk(q, fam(r))]
    song_q = [(q, r) for q, r in fresh if fam(r) in ("song", "dance") or re.search(r"(?i)\b(song|dance|sound|audio)\b", q)]
    learned = sum(1 for v in st["pc"].values() if v[1] >= MIN_COVERS and ago_h(v[0]) >= LEARN_HOURS)
    songs = {}
    for w in ("tiktok", "reels", "newengen"):
        rows = [r for r in st["songs"].values() if r["w"] == w and ago_h(r["l"]) < 30]
        rows.sort(key=lambda r: r["p"][-1] if r["p"] else 99)
        songs[w] = [{"song": r["t"], "artist": r["a"], "place": r["p"][-1] if r["p"] else None, "first": r["f"][:10],
                     **({"new": True} if not r.get("b") and ago_h(r["f"]) < 72 else {}), **({"trend": r["tr"]} if r.get("tr") else {})}
                    for r in rows[:25]]
    now_lists = {}
    for src, box in st["trk"].items():
        rows = [r for r in box.values() if ago_h(r["l"]) < 8 and not taboo(r["n"])]
        rows.sort(key=lambda r: (r.get("b", False), -r.get("k", 1), -r.get("x", 0)))
        now_lists[SRC_RU.get(src, src)] = [{"name": r["n"], "url": r["u"], "stage": r.get("s", ""), "first": r["f"][:16],
                                            **({"new": True} if not r.get("b") and ago_h(r["f"]) < 48 else {}),
                                            **({"note": r["note"]} if r.get("note") else {})} for r in rows[:25]]
    pack = {
        "made": R.now_iso(), "version": VERSION, "where": "cloud",
        "run": {"started": started, "minutes": round((time.time() - R.T0[0]) / 60, 1), "runs": st["runs"], "born": st["born"],
                "phrases_known": len(st["phrases"]), "starts_known": len(st["pc"]), "starts_learned": learned, "starts_total": len(ALL_PLAN),
                "google_questions": g.ok, "google_stop": g.stop, "pages_today": today_n,
                "note": "" if learned >= 0.8 * len(ALL_PLAN) else "Радар ещё запоминает, что уже было в Google: новые запросы (stories, "
                        "new_phrases) заработают в полную силу через сутки после запуска; сайты-трекеры (strong) работают сразу."},
        "health": dict(health),
        "alarm": {"now": bool(alarm), "why_not": why_not, "last_24h": [a for a in st["alarm_log"] if ago_h(a["t"]) < 24]},
        "strong": [x for x in strong if not x.get("covered") and x["points"] >= STRONG_MIN][:25],
        "covered_rising": [x for x in strong if x.get("covered") and x["points"] >= 5][:10],
        "gaps": gaps,
        "early": ([c["term"] for c in kc] + [c["term"] for c in cands if c.get("early")])[:15],
        "hot": [s["subject"] for s in stories if s["potential"] == "high" and not s.get("covered")][:10],
        "stories": stories, "question_groups": qgroups, "candidates": kc + [slim(c) for c in cands[:45]],
        "kym_new": kn[:20],
        "new_phrases": [{"q": q, "first": iso_min(r[6]), "hits": r[5], "fam": fam(r)} for q, r in newp[:200]],
        "songs": songs, "song_questions": [{"q": q, "first": iso_min(r[6]), "hits": r[5]} for q, r in song_q[:60]],
        "dates": date_topics(st),
        "sites_now": now_lists,
        "google_trends": extra["trends"][:20], "bluesky": extra["bsky"][:20],
        "headlines": [{"t": n["t"], "s": n["s"], "u": u} for u, n in sorted(st["news"].items(), key=lambda z: z[1]["f"], reverse=True)
                      if re.search(r"(?i)\b(trend|meme|viral|tiktok|slang|mean(?:s|ing)?|explained|challenge|dance|why (?:is|are) everyone)\b", n["t"])
                      and not taboo(n["t"])][:40],
        "credits": "TrendTemplate data: CC BY 4.0, https://trendtemplate.com/tiktok-ai-trends"}
    return pack, alarm


def seed_from_history(st):
    """Первый запуск: фразы, которые уже видел радар на ноутбуке, помечаем как известные."""
    try:
        d = json.load(open(os.path.join(REPO_DIR, "laptop", "radar.json"), encoding="utf-8"))
    except Exception:
        return
    n = 0
    for q, first in [(x["q"], x["first"]) for x in d.get("new_phrases", [])] + \
                    [(s["q"], s["first"]) for c in d.get("candidates", []) for s in c.get("suggest", [])]:
        if q not in st["phrases"]:
            st["phrases"][q] = [first, first, 1, 0, "laptop", 1]
            n += 1
    R.log("Из истории ноутбука: %d фраз" % n)


def ring():
    """Отдельный шаг после выкладки результата в ветку: иначе Claude проснётся раньше, чем файл обновится."""
    p = os.path.join(OUT_DIR, "ring.json")
    if not os.path.exists(p):
        print("сигнала нет")
        return
    print(issue_alarm(json.load(open(p, encoding="utf-8"))))
    os.remove(p)


def main():
    if "--ring" in sys.argv:
        return ring()
    os.makedirs(OUT_DIR, exist_ok=True)
    R.T0[0] = time.time()
    started = R.now_iso()
    st, health = load_state(), R.Health()
    if not st["runs"]:
        seed_from_history(st)
    st["runs"] += 1
    R.log("Облачный радар %s, запуск №%d%s" % (VERSION, st["runs"], " (запоминание)" if BASELINE else ""))
    g = Google(SUGGEST_SECONDS)
    read_trackers(st, health)
    read_news(st, health)
    sweep(st, g, health)
    g.limit += 60                       # проверка новых названий — отдельная минута
    if g.stop == "время вышло":
        g.stop = ""
    pack, alarm = make_pack(st, health, started, g)
    trim_state(st)
    ap = os.path.join(OUT_DIR, "alarms.json")               # последние 20 сигналов (прошлый файл кладёт сюда radar.yml)
    try:
        alarms = json.load(open(ap, encoding="utf-8"))
    except Exception:
        alarms = []
    if alarm:
        alarms = (alarms + [alarm])[-20:]
        json.dump(alarms, open(ap, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(alarm, open(os.path.join(OUT_DIR, "ring.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        R.log("БУДИЛЬНИК: %s" % ", ".join(x["subject"] for x in alarm["topics"]))
    save_state(st)
    json.dump(pack, open(os.path.join(OUT_DIR, "radar.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    R.log("Готово за %.1f мин. Сильных тем %d: %s" % ((time.time() - R.T0[0]) / 60, len(pack["strong"]),
                                                    " | ".join("%s (%.0f)" % (x["subject"], x["points"]) for x in pack["strong"][:8])))
    bad = [k for k, v in health.items() if not v["ok"]]
    if bad:
        R.log("Не ответили: " + ", ".join(bad))


if __name__ == "__main__":
    main()
