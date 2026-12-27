# -*- coding: utf-8 -*-
"""
Радар интернет-трендов для trendrundown.com  (программа для ноутбука, отдельная от остальных).

ЧТО ДЕЛАЕТ. Ищет то, о чём сейчас «говорит весь интернет»: новые словечки, мемы, челленджи, тренды TikTok —
то, что люди потом гуглят как «what does X mean» / «what is the X trend». Смотрит сразу в несколько мест
(«этажи») и считает трендом то, что всплыло в нескольких:

  1. Подсказки Google  — каждый день спрашивает ~1000 начал фраз («what does ab…», «what is the a…», «why is everyone
                         saying…») и запоминает все подсказки. Фраза, которой вчера не было, = люди начали это искать.
  2. Подсказки YouTube — то же для видео-трендов и челленджей.
  3. Reddit            — разделы и поиск, где люди просят объяснить тренд, слово, шутку (только открытые RSS-ленты).
  4. Urban Dictionary  — подтверждение, что это сленг, и насколько он свежий.
  5. Know Your Meme    — новые и растущие мемы.
  6. Google Trends     — что сегодня ищут в США (общая лента).
  7. Bluesky           — темы, которые сейчас обсуждают.
  8. Википедия и поиск — есть ли уже хорошее объяснение (конкуренция).

СЮЖЕТЫ (1.8): все новые подсказки группирует по предмету и оценивает, выстрелит ли тема: сколько вариантов запроса,
сколько прибавилось за сутки, в скольких разных видах запросов она есть. Лучшие — в начале списка «stories» (high).

Потом оценивает каждого кандидата (сколько этажей подтвердили, насколько он новый, растёт ли, есть ли уже
сильные объяснения), собирает по лучшим контекст (что пишут на Reddit) и отправляет на сайт: laptop/radar.json.
Страницы по ним пишет Claude в ежедневной задаче.

Нужно: Python 3.8+, файл token (тот же ключ GitHub, что у сборщика) в этой папке. Ничего нигде не публикует,
паролей не нужно. Запуск: start_radar.bat. Окно не закрывать.
"""
import base64, gzip, html, io, json, os, random, re, sys, time, traceback
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

VERSION = "1.11"
# 1.10 (07.12.2026): по недельному разбору «почему пропустили» (tasklog/weekly/2026-12-07.md). (1) Мемы, которые ищут без
# вопроса («jason two apples», «one day little viking», «i hate chess meme»), радар не видел — 4 из 10 выстреливших трендов
# недели. Новый источник: НОВЫЕ записи Know Your Meme (разделы «новые», «на проверке», «предложенные») — по каждой спрашиваем
# Google («<название>», «<название> meme»); если ищут — ранний тренд наверху кандидатов и в списке early, плюс список kym_new.
# (2) Наверху сильных сюжетов были погода и спорт («what is a tornado watch», «sec championship», «почему все на NFR в
# жёлтом») — теперь не сюжеты и не ранние; не ранние и «rip <имя>», «error code …», казни. (3) Наша страница не узнавалась
# при опечатке («is the greeter in villa real» при странице про Greeter in Gilla) — слова от 5 букв сравниваем с точностью
# до одной буквы.
# 1.9 (03.12.2026): чистка сюжетов. За 1–3.12 радар отметил 47 «сильных» сюжетов, половина — вопросы о покупках и
# расписаниях: «is the ps5 pro worth it», «is the power out in my area», «is the voice live on peacock tonight» (их принесло
# начало «is the …» из 1.8: из 292 таких фраз про «правда ли» — около 50), Spotify Wrapped, подарки на день рождения в DQ,
# «настоящее имя Джона Уэйна», законопроект в Индии. Теперь из «is the …» берём только «правда ли / фейк / ИИ / мем» и споры
# «X или Y» («is the kool aid man the jar or the liquid»); покупки, выходы серий, сбои приложений, сезонное, спорт, деньги и
# политика, другие страны и вопросы о личной жизни в сюжеты не идут; сюжет, где под одним словом разные темы
# («car»: «угнать машину в GTA 6» + «закон о детских креслах»), сильным не бывает. Запреты: «gayest» и похожие формы.
# 1.8.1 (01.12.2026): первый проход 1.8 на ноутбуке — в ранних трендах «deepam controversy» (религиозный праздник),
# в сильных сюжетах — талисманы и счёт команд («what is wake forest mascot», «what is the bills record»): отсеиваем.
# 1.8 (01.12.2026): СЮЖЕТЫ (stories) — новые поисковые подсказки, сгруппированные по предмету, с оценкой «потенциала».
# Разбор истории радара: Jupiter Incident (66 читателей из ChatGPT за неделю) с первого часа был виден в ДВУХ видах
# запросов сразу («tiktok jupiter incident» + «what is the jupiter incident»), потом вариантов стало 12; слух про 17 ноября
# за сутки вырос с 1 до 13 вариантов. Угасшие тренды почти все начинались с одного варианта одного вида и не росли.
# Но радар 1.7 дробил Jupiter на 4 слабых кандидата («jupiter», «jupiter 2011», «jupiter incident»…) и полтора дня не
# показывал его в кандидатах вовсе (слово «incident» не считалось трендом). Теперь: сюжеты с ростом и разными видами запросов
# наверху (potential high), подсказки «what is the X incident/lore/story…» разбираются, новое начало
# «is the …» (вымышленные истории проверяют вопросом «is the X real»), запреты дополнены множественным числом
# («muslims», «christians») и религиозными праздниками.
# 1.7 (28.11.2026): question_groups — группы одинаковых вопросов из растущих запросов Google Trends (второй сборщик присылает
# laptop/latest.json): «did bronson reed die» ×24, «is bo jackson from ohio state related to bo jackson» ×12. Радар только
# находит и считает; решает и пишет Claude («он должен искать, а ты решать и писать» — владелец, 28.11).
# 1.6 (28.11.2026): меньше мусора в «ранних трендах» — Mastodon связывается с подсказкой только по фразе целиком (а не по двум
# общим словам); термины из работы/спорта/финансов (overtime, cash app, mlb standings, last name) не ранние; сокращения из 2–4 букв
# ранние только с другим подтверждением; то, про что на сайте уже есть страница, помечается covered=<адрес>; варианты одной
# истории склеиваются (same_as); «prayers» и похожее — в запретах.
# 1.11 (27.12.2026): радар переехал в закрытый репозиторий (решение владельца: как он устроен — коммерческая тайна). Результат
# отправляем туда и обновления берём оттуда, тем же ключом из файла token. Ключ туда не пускает — работаем по-старому.
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "radar_state.json")
LOG = os.path.join(HERE, "radar_log.txt")
TOP_TXT = os.path.join(HERE, "radar_top.txt")
OUT_JSON = os.path.join(HERE, "radar.json")
REPO = "feanorkurufinve1-coder/trendrundown"
HOME_REPO = "feanorkurufinve1-coder/trendrundown-radar"      # закрытая папка радара
REPO_PATH = "laptop/radar.json"

CYCLE_HOURS = 4            # как часто просыпаться (Reddit, быстрые источники и быстрый обход подсказок — каждый раз)
SWEEP_HOURS = 20           # полный обход подсказок Google — не чаще раза в 20 часов
FRESH_DAYS = 7             # сколько дней фраза считается «новой»
KEEP_PHRASE_DAYS = 60
MAX_CANDIDATES = 70        # сколько кандидатов отправлять на сайт
ENRICH_TOP = 40            # по скольким лучшим собирать подтверждения (Urban Dictionary, Википедия)
SERP_TOP = 25              # по скольким проверять конкурентов в поиске
COMMENTS_TOP = 8           # по скольким читать обсуждение на Reddit

QUICK = "--quick" in sys.argv          # короткий проверочный прогон
ONCE = "--once" in sys.argv or QUICK
NO_UPLOAD = "--no-upload" in sys.argv

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/126.0.0.0 Safari/537.36")
UA_BOT = "windows:trendrundown.trendradar:v%s (personal research script)" % VERSION

LETTERS = "abcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"

# ---------- что спрашиваем у подсказок: (начало фразы, чем продолжать, семейство) ----------
def build_prefixes():
    p = []
    for a in LETTERS:                                   # what does ab… mean  — главный источник сленга
        for b in LETTERS:
            p.append(("what does " + a + b, "slang"))
    for c in DIGITS:
        p.append(("what does " + c, "slang"))
    for c in LETTERS:
        p.append(("what does the " + c, "slang"))
        p.append(("what is the " + c, "trend"))         # what is the … trend / challenge / meme
        p.append(("what is " + c, "trend"))
        p.append(("why is everyone saying " + c, "saying"))
        p.append(("why is everyone " + c, "saying"))
        p.append(("why are people saying " + c, "saying"))
        p.append(("why are people " + c, "saying"))
        p.append(("tiktok " + c, "tiktok"))
        p.append(("new tiktok trend " + c, "tiktok"))
        p.append(("viral " + c, "tiktok"))
        p.append(("what does it mean when someone says " + c, "saying"))
        p.append(("is the " + c, "real"))                # 1.8: «is the jupiter incident real» — так проверяют выдуманные истории
    for s in ("what does", "what is the", "why is everyone saying", "why is everyone", "why are people saying",
              "tiktok trend", "new trend", "new slang", "gen z slang", "gen alpha slang", "brainrot words",
              "what does the", "meaning of the", "viral trend", "new meme", "what is the new"):
        p.append((s + " ", "seed"))
    return p


YT_PREFIXES = ([("tiktok trend " + c, "yt") for c in LETTERS] + [("new trend " + c, "yt") for c in LETTERS]
               + [("what is the " + c, "yt") for c in LETTERS])

# ---------- Reddit: разделы и поиск, где просят объяснить ----------
REDDIT_FEEDS = [
    ("r", "OutOfTheLoop"), ("r", "PeterExplainsTheJoke"), ("r", "ExplainTheJoke"), ("r", "GenZ"), ("r", "GenAlpha"),
    ("r", "teenagers"), ("r", "Teachers"), ("r", "TikTokCringe"), ("r", "tiktok"), ("r", "slang"),
    ("r", "KnowYourMeme"), ("r", "NoStupidQuestions"), ("r", "youngpeopleyoutube"), ("r", "internetculture"),
    ("search", 'title:"what does" mean'), ("search", 'title:"why is everyone"'), ("search", "tiktok trend explain"),
    ("search", 'title:"what is the" trend'), ("search", 'title:"what does" slang'),
]

# слова в подсказке, по которым «what is the X …» считаем трендом
# хвосты подсказок, по которым видно, что слово — именно интернет-сленг, а не обычный термин
SLANG_MARK = re.compile(r"(?i)\b(in text|in a text|in slang|slang|on tiktok|tiktok|on snapchat|snapchat|on instagram|on ig|in chat|"
                        r"in texting|texting|gen z|gen alpha|from a girl|from a guy|from a boy|urban dictionary|brainrot|meme|in gaming|"
                        r"on twitter|on discord|in roblox|on social media)\b")
TREND_WORDS = ("trend", "challenge", "meme", "tiktok", "filter", "dance", "sound", "song on tiktok", "theory", "test",
               "method", "rule", "core", "aesthetic", "era", "brainrot", "slang", "emoji", "prank", "hack", "game on tiktok")

# ---------- что пропускаем (запреты владельца сайта: пошлое, религия, незаконное, опасное) ----------
BLOCK = re.compile(r"(?i)\b(sex|sexual|sexy|porn|nsfw|nude|naked|onlyfans|fetish|kink|boob|dick|cock|pussy|cum|horny|"
                   r"fuck|shit|bitch|slut|whore|hentai|milf|dildo|anal|blowjob|goon|gooning|thot|orgasm|penis|vagina|"
                   r"gods?|jesus|bibles?|biblical|christ|christians?|christianity|church(?:es)?|islam\w*|muslims?|allah|quran|hindus?|hinduism|"
                   r"buddh\w*|jews?|jewish|judaism|religions?|religious|mosques?|synagogues?|ramadan|hanukk?ah|diwali|passover|"
                   r"yom kippur|rosh hashanah|nativity|rosary|psalms?|gospel|advent(?! calendars?)|mormons?|mormonism|"
                   r"latter-day|scientology|amish|evangelicals?|vatican|rabbis?|imams?|sermons?|baptism|exorcism|priests?|nuns?|"
                   r"deepam|karthigai|puja|pooja|navratri|kumbh|hajj|umrah|ash wednesday|good friday|palm sunday|bar mitzvah|"
                   r"bat mitzvah|ganesh chaturthi|durga|"
                   r"gay\w*|lesbians?|bisexuals?|queers?|lgbtq?|transgenders?|"
                   r"torah|prayers?|pray|prays|praying|amen|hallelujah|pastors?|pope|catholics?|catholicism|satan\w*|demons?|spiritually|"
                   r"spiritual|spirituality|angel numbers?|"
                   r"weed|cocaine|meth|fentanyl|heroin|xanax|percs?|lean drink|cartel|glock|suicide|kys|self harm|rape|"
                   r"nazi|hitler|kkk)\b")
STOP_TERMS = set("tiktok trend trends meme memes slang youtube instagram snapchat facebook twitter discord reddit roblox fortnite "
                 "minecraft google iphone android emoji text texting chat video videos song songs dance challenge viral "
                 "ukraine russia israel gaza china america usa trump biden".split())
HEALTH = re.compile(r"(?i)\b(blood|urine|symptoms?|disease|cancer|tumou?r|diagnos\w*|infection|virus|syndrome|disorder|"
                    r"pain|ache|creatinine|eosinophils?|cholesterol|glucose|insulin|platelets?|lymphocytes?|hemoglobin|"
                    r"thyroid|liver|kidney|biopsy|mri|ct scan|x-?ray|ultrasound|test results?|lab results?|pregnan\w*|"
                    r"medication|dosage|mg|side effects?|mammograms?|vaccines?|used for|shoulder|surgery|therapy|vitamins?|rash|fever|covid|flu|std|hiv|adhd|autism|bipolar|depression|anxiety)\b")
# 1.6 (28.11): рабочие, спортивные, финансовые и бытовые термины — люди их ищут, но это не интернет-тренд
# («what does nq overtime hours mean», «pay over time on cash app», «xw l in mlb standings», «arnold schwarzenegger's last name»)
JARGON = re.compile(r"(?i)\b(in (?:the )?(?:mlb|nba|nfl|nhl|wnba|ncaa|baseball|football|basketball|hockey|soccer|golf|tennis|"
                    r"standings|box score|fantasy|stocks?|trading|crypto|finance|banking|real estate|insurance|court|law|legal|"
                    r"military|army|navy|math|chemistry|physics|biology|accounting|payroll|construction|nursing|aviation|"
                    r"cooking|recipes?|knitting|crochet|sewing|poker|chess)|"
                    r"on (?:a |the |my )?(?:cash ?app|venmo|paypal|zelle|klarna|afterpay|paycheck|pay ?stub|check|receipt|car|"
                    r"tires?|bill|w-?2|1099|taxes|lease|credit report|bank statement|transcript|resume|label|weather app)|"
                    r"overtime|last name|first name|surname|middle name|stand for in)\b")
LINK_STOP = set("what does mean meaning with that this they them their there about from have been being were will would could "
                "should people everyone saying says said just like really when where which while going thing things meme memes "
                "trend trends tiktok deal whats explain someone anyone know think today right water movie movies music video videos "
                "game games world year years money phone school house president america american".split())
GENERIC = set("it this that he she they you i we a an the my your his her their its mean means meaning word slang "
              "someone something everyone people text mean in when if and or to of on do does did go get be say saying are is was were "
              "have has at by for with from so no yes not just like all".split())
BIG_EXPLAINERS = ("knowyourmeme.", "dictionary.com", "urbandictionary.", "merriam-webster.", "wikipedia.org", "today.com",
                  "parents.com", "usatoday.", "nytimes.", "forbes.", "yahoo.", "distractify.", "dexerto.", "cnn.",
                  "people.com", "buzzfeed.", "mashable.", "theguardian.", "bbc.", "nbcnews.", "cbsnews.", "newsweek.",
                  "businessinsider.", "wired.", "vox.com", "indy100.", "hitc.com", "later.com", "cosmopolitan.")


# =====================================================================================================
#  служебное
# =====================================================================================================
def log(msg):
    line = "%s  %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    try:
        print(line, flush=True)
    except Exception:
        print(line.encode("ascii", "replace").decode(), flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def now_utc():
    return datetime.now(timezone.utc)


def now_iso():
    return now_utc().isoformat(timespec="seconds")


def today():
    return now_utc().strftime("%Y-%m-%d")


def days_ago(day):
    try:
        return (now_utc().date() - datetime.strptime(day[:10], "%Y-%m-%d").date()).days
    except Exception:
        return 9999


def load_state():
    try:
        st = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        st = {}
    st.setdefault("phrases", {})        # фраза -> [первый день, последний день, сколько дней видели, оценка, начало-источник]
    st.setdefault("prefix_first", {})   # начало фразы -> день, когда его впервые обошли (чтобы не считать старое новым)
    st.setdefault("posts", {})          # адрес поста Reddit -> запись
    st.setdefault("terms", {})          # ключ термина -> {first, last, days}
    st.setdefault("last_sweep", "")
    st.setdefault("sweeps", 0)
    st.setdefault("cursor", 0)          # с какого начала продолжать обход, если прервали
    st.setdefault("clusters_first", {})  # 1.7: ключ группы вопросов -> день, когда её впервые увидели
    st.setdefault("stories", {})         # 1.8: главное слово сюжета -> {first, hist: [[время, вариантов], ...]}
    return st


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


CTX = [None]


def opener():
    """Свежие сертификаты (на старых Windows свои устарели). Пакет certifi ставится один раз сам."""
    if CTX[0] is None:
        import ssl
        try:
            import certifi
        except ImportError:
            import subprocess
            log("Ставлю свежие сертификаты (один раз)...")
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "certifi"], check=False)
                import certifi
            except Exception:
                certifi = None
        CTX[0] = ssl.create_default_context(cafile=certifi.where()) if certifi else False
    if CTX[0]:
        return urllib.request.build_opener(urllib.request.HTTPSHandler(context=CTX[0]))
    return urllib.request.build_opener()


class Blocked(Exception):
    """Источник просит подождать (429/403) — на этот раз его пропускаем."""


def fetch(url, data=None, ua=UA, tries=3, limit=3000000, accept=None, timeout=35):
    """Скачать как текст. Обрывы интернета пережидаем; 429/403 — Blocked; прочие ошибки сайта — наружу."""
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers={
            "User-Agent": ua, "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip",
            "Accept": accept or "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.9,*/*;q=0.5"})
        try:
            with opener().open(req, timeout=timeout) as r:
                raw = r.read(limit)
                if r.headers.get("Content-Encoding") == "gzip":
                    raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read(limit)
                m = re.search(r"charset=([\w-]+)", r.headers.get("Content-Type", ""))
                try:
                    return raw.decode(m.group(1) if m else "utf-8", "replace")
                except LookupError:
                    return raw.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 403, 202):
                raise Blocked("ошибка %s" % e.code)
            raise
        except Exception as e:
            last = e
            if attempt == tries - 1:
                raise
            time.sleep([8, 25, 60][attempt])
    raise last


def strip_tags(s):
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s or "")
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


class Health(dict):
    """Отчёт о каждом источнике — уходит на сайт, чтобы было видно, что работает, а что нет."""

    def ok(self, name, n, note=""):
        self[name] = {"ok": True, "n": n, "note": note[:200]}
        log("  %-16s получено: %s %s" % (name, n, note[:90]))

    def fail(self, name, err, n=0):
        self[name] = {"ok": False, "n": n, "err": str(err)[:240]}
        log("  %-16s НЕ ПОЛУЧЕНО: %s" % (name, str(err)[:140]))


# =====================================================================================================
#  разбор фраз: что именно люди хотят понять
# =====================================================================================================
def clean_term(t):
    t = html.unescape(t or "").strip().strip("\"'“”‘’`*.,!?:;()[]{}").strip()
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?i)^(the |a |an )?(term|word|phrase|slang|expression|saying|emoji|acronym|abbreviation|meme|joke) ", "", t)
    return t.strip().strip("\"'“”‘’`").strip()


def term_key(t):
    return re.sub(r"[^a-z0-9]+", "", t.lower())


def norm_text(t):
    """Текст в виде «слово слово слово» — для поиска фразы целиком."""
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower().replace("'", "").replace("’", "")).strip()


SIG_STOP = set("why who what whats how when where which does did do is are was were the a an to of in on for and or "
               "people everyone everybody saying say says said mean means meaning trend trends meme memes tiktok "
               "explained explain about this that it its new viral".split())


def stem(w):
    # 1.8: «tides» и «tide» дают одно и то же (раньше «tid» и «tide» — варианты одного сюжета не сходились); «huss» не режем
    if len(w) > 5 and w.endswith("ing"):
        w = w[:-3]
    elif len(w) > 4 and w.endswith("ed"):
        w = w[:-2]
    elif len(w) > 4 and re.search(r"(ss|x|z|ch|sh)es$", w):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    if w.endswith("e") and len(w) > 4:
        w = w[:-1]
    return w


MONTH_ABBR = {"jan": "january", "feb": "february", "mar": "march", "apr": "april", "jun": "june", "jul": "july",
              "aug": "august", "sep": "september", "sept": "september", "oct": "october", "nov": "november", "dec": "december"}


def sig_words(t):
    """Значимые слова фразы (с простой обрезкой окончаний): «be prepared for 90 days» -> {prepar, 90, day}.
    1.8: «nov 17th» и «november 17» дают одно и то же: {november, 17}."""
    out = set()
    for w in norm_text(t).split():
        w = MONTH_ABBR.get(w, w)
        m = re.match(r"^(\d+)(?:st|nd|rd|th)$", w)
        if m:
            w = m.group(1)
        if w in SIG_STOP or w in GENERIC or (len(w) < 3 and not w.isdigit()):
            continue
        out.add(stem(w))
    return out


def good_term(t):
    if not t or len(t) > 42 or len(t.split()) > 5:
        return False
    k = term_key(t)
    if len(k) < 2 or k.isdigit() and len(k) > 4:
        return False
    words = re.findall(r"[a-z0-9']+", t.lower())
    if not words or all(w in GENERIC for w in words):
        return False
    if k.isalpha() and len(k) < 3:
        return False
    if HEALTH.search(t):
        return False
    if words[0] in ("it", "this", "that", "he", "she", "they", "you", "i", "we", "my", "your", "if", "when", "someone"):
        return False
    return True


P_MEAN = re.compile(r"(?i)^what does (?:the )?(.+?) (?:mean|stand for)\b(?: .+)?$")
P_MEAN_ANY = re.compile(r"(?i)what does (?:the )?[\"“']?(.+?)[\"”']? (?:even |actually |really )?(?:mean|stand for)\b")
P_TREND = re.compile(r"(?i)^what(?: is|'s|s) (?:the |this |that |a |an )?(.+?) (trend|challenge|meme|filter|dance|sound|theory|"
                     r"test|method|rule|aesthetic|prank|hack)\b")
P_TREND_ANY = re.compile(r"(?i)what(?: is|'s|s) (?!up with|going on|the deal|happening)(?:the |this |that |a |an )?[\"“']?(.+?)[\"”']? (trend|challenge|meme|filter|"
                         r"dance|thing|joke|sound|theory)\b")
P_SAYING = re.compile(r"(?i)why (?:is|are) (?:everyone|everybody|people|kids|teens|students|gen ?z|gen ?alpha|my students|my kids)"
                      r" (?:saying|talking about|posting about|posting|doing|obsessed with|calling|using|commenting|spamming|joking about|"
                      r"freaking out about|panicking about|afraid of|mad at|upset with|angry at|boycotting|hating on) (.+?)\??$")
P_DEAL = re.compile(r"(?i)what(?:'s| is|s) (?:the deal|up|going on|happening) with (?:the |this |that |all the |all these |these )?"
                    r"(.+?)(?: (?:trend|trends|meme|memes|thing|joke|jokes|videos|posts|craze|stuff|sound|challenge)\b.*)?\??$")
P_QUOTED = re.compile(r"[\"“]([^\"“”]{2,40})[\"”]")
P_TIKTOK = re.compile(r"(?i)^(?:new )?tiktok (?:trend )?(.+) (trend|challenge|meaning|filter|dance|sound)(?: (?:explained|meaning|tiktok|20\d\d))?$")
# 1.8: выдуманные истории и сюжеты — «what is the jupiter incident», «what is the backrooms lore»: слово остаётся в термине
STORY_WORDS = ("incident", "lore", "story", "conspiracy", "mystery", "experiment", "tape", "tapes", "footage", "hoax", "rumor",
               "blackout", "boycott", "drama", "controversy", "glitch", "copypasta", "audio")
P_STORY = re.compile(r"(?i)^what(?: is|'s|s) (?:the |this |that |a |an )?(.+? (?:%s))\b" % "|".join(STORY_WORDS))
# 1.9: с начала «is the …» берём только проверки «правда ли» («is the jupiter incident real / ai», «is the nfl scripted»,
# «is the tiktok pro rewards legit») и споры «X или Y» («is the kool aid man the jar or the liquid»). Остальное оттуда —
# покупки, расписания, сбои, школьные вопросы («is the ps5 pro worth it», «is the voice on tonight», «is the sky blue»).
REAL_Q = re.compile(r"(?i)\b(real|fake|true|hoax|scam|staged|legit|myth|rumou?rs?|debunked|prank|conspiracy|cgi|scripted|"
                    r"photoshopped|ai generated|made by ai|incident|lore|meme|trend|challenge|theory|creepypasta)\b|\bai$|"
                    r"\b\w+ or (?:the |a |an )?\w+")
REAL_NOT = re.compile(r"(?i)\b(true story|based on|better|worse|cheaper|faster|stronger|bigger|smaller|worth|on netflix|"
                      r"on hulu|on peacock|on tubi|on prime|on disney|on max|on youtube tv)\b")


def real_question(q):
    return bool(REAL_Q.search(q)) and not REAL_NOT.search(q)


def parse_suggest(phrase):
    """Подсказка -> (термин, вид) или None."""
    q = phrase.strip().lower()
    if "it mean when" in q and "someone says" not in q:
        return None
    m = re.match(r"(?i)^what does it mean when someone says (.+)$", q)
    if m:
        return clean_term(m.group(1)), "slang"
    m = P_MEAN.match(q)
    if m:
        return clean_term(m.group(1)), "slang"
    m = P_TREND.match(q)
    if m:
        return clean_term(m.group(1)), m.group(2).lower()
    m = P_SAYING.match(q)
    if m:
        return clean_term(m.group(1)), "saying"
    m = P_TIKTOK.match(q)
    if m:
        return clean_term(m.group(1)), m.group(2).lower()
    m = P_STORY.match(q)
    if m:
        return clean_term(m.group(1)), "story"
    m = re.match(r"(?i)^(?:viral|new) (.+?) (trend|challenge|meme|dance)\b", q)
    if m:
        return clean_term(m.group(1)), m.group(2).lower()
    return None


def parse_title(title):
    """Заголовок поста Reddit -> [(термин, вид)]. Пусто, если не про «объясните»."""
    t = html.unescape(title or "").strip()
    out = []
    for rx, kind in ((P_MEAN_ANY, "slang"), (P_SAYING, "saying"), (P_DEAL, "deal")):
        m = rx.search(t)
        if m:
            out.append((clean_term(m.group(1)), kind))
    m = P_TREND_ANY.search(t)
    if m:
        out.append((clean_term(m.group(1)), m.group(2).lower()))
    if re.search(r"(?i)\b(mean|means|meaning|trend|meme|slang|saying|joke|explain|reference)\b", t):
        for m in P_QUOTED.finditer(t):
            out.append((clean_term(m.group(1)), "quoted"))
    seen, res = set(), []
    for term, kind in out:
        k = term_key(term)
        if k and k not in seen and good_term(term):
            seen.add(k)
            res.append((term, kind))
    return res


EXPLAIN_TITLE = re.compile(r"(?i)(what does [\"“'][^\"”']{2,40}[\"”'] mean|what'?s (up|the deal) with|why (is|are) (everyone|everybody|people|kids|my students)|"
                           r"\b(trend|meme|slang|saying|catchphrase)\b.*\?|out of the loop)")


# =====================================================================================================
#  ЭТАЖ 1–2: подсказки Google и YouTube
# =====================================================================================================
def suggest(prefix, yt=False):
    url = ("https://suggestqueries.google.com/complete/search?client=%s%s&hl=en&gl=us&q=%s"
           % ("firefox" if yt else "chrome", "&ds=yt" if yt else "", urllib.parse.quote(prefix)))
    d = json.loads(fetch(url, tries=2, timeout=20))
    sugs = d[1] if isinstance(d, list) and len(d) > 1 else []
    rel = []
    if isinstance(d, list) and len(d) > 4 and isinstance(d[4], dict):
        rel = d[4].get("google:suggestrelevance", []) or []
    out = []
    for i, s in enumerate(sugs):
        if isinstance(s, list):          # в некоторых форматах — [фраза, ...]
            s = s[0] if s else ""
        s = strip_tags(str(s)).lower()
        if 6 <= len(s) <= 90 and not re.search(r"[^\x20-\x7e]", s):
            out.append((s, rel[i] if i < len(rel) and isinstance(rel[i], int) else 0))
    return out


FAST_FAMILIES = ("trend", "saying", "tiktok", "seed", "yt", "real")


def sweep_suggest(st, health, fast=False):
    """Полный обход начал фраз (раз в сутки) или БЫСТРЫЙ (каждые 4 часа: только тренды, «почему все говорят», TikTok,
    YouTube — чтобы ловить тренд в момент зарождения). Полный можно прервать: продолжит с того же места."""
    prefixes = build_prefixes()
    plan = [(p, f, False) for p, f in prefixes] + [(p, f, True) for p, f in YT_PREFIXES]
    if fast:
        plan = [x for x in plan if x[1] in FAST_FAMILIES]
    if QUICK:
        plan = plan[::37][:30] + [("what does 6", "slang", False), ("what is the ", "seed", False)]
    start = st["cursor"] if not fast and 0 < st.get("cursor", 0) < len(plan) else 0
    day, got, new, fails, blocked = today(), 0, 0, 0, 0
    hname = "google_suggest_fast" if fast else "google_suggest"
    log("Подсказки Google/YouTube%s: начал фраз %d%s" % (" (быстрый обход)" if fast else "", len(plan),
                                                         (", продолжаю с %d" % start) if start else ""))
    i = start
    while i < len(plan):
        prefix, fam, yt = plan[i]
        try:
            res = suggest(prefix, yt)
            blocked = 0
        except Blocked as e:
            blocked += 1
            if blocked >= 4:
                if not fast:
                    st["cursor"] = i
                health.fail(hname, "Google просит подождать (%s) на %d из %d; продолжу в следующий раз" % (e, i, len(plan)), got)
                return False
            time.sleep(60 * blocked)
            continue
        except Exception as e:
            fails += 1
            res = []
            if fails >= 25 and got == 0:
                health.fail(hname, "не отвечает: %s" % str(e)[:120])
                return False
        pkey = ("yt:" if yt else "") + prefix
        first_cover = st["prefix_first"].setdefault(pkey, day)
        for s, rel in res:
            if fam == "real" and not real_question(s):
                continue                    # 1.9: «is the ps5 pro worth it» и т.п. — не храним
            rec = st["phrases"].get(s)
            if rec is None:
                st["phrases"][s] = [day, day, 1, rel, pkey, 1]
                if first_cover < day:
                    new += 1
            else:
                if rec[1] != day:
                    rec[2] += 1
                rec[1] = day
                rec[3] = max(rec[3], rel)
                if len(rec) < 6:
                    rec.append(1)
                rec[5] += 1
            got += 1
        i += 1
        if i % 100 == 0 and not fast:
            st["cursor"] = i
            save_state(st)
            log("  ...обошёл %d из %d начал, фраз собрано %d, новых %d" % (i, len(plan), got, new))
        time.sleep(random.uniform(0.25, 0.5) if QUICK else random.uniform(0.8, 1.6))
    if fast:
        health.ok(hname, got, "новых фраз %d" % new)
        return True
    st["cursor"] = 0
    st["last_sweep"] = now_iso()
    st["sweeps"] += 1
    if not st.get("baseline_day"):
        st["baseline_day"] = day            # всё, что увидели в первый обход, — «уже было», новым не считаем
    health.ok("google_suggest", got, "новых фраз %d, обход №%d" % (new, st["sweeps"]))
    return True


def phrase_is_fresh(rec):
    """Новая фраза: появилась недавно И её начало мы обходили раньше (иначе это просто первый обход)."""
    first, pkey = rec[0], rec[4]
    hits = rec[5] if len(rec) > 5 else rec[2]
    # Google подсказки «перемешивает»: фраза, мелькнувшая один раз, — шум. Новой считаем только ту, что
    # появилась после первого обхода её начала И держится — видна минимум в 2 отдельных проходах.
    return days_ago(first) <= FRESH_DAYS and STATE_REF["prefix_first"].get(pkey, first) < first and hits >= 2


STATE_REF = {"prefix_first": {}}


# =====================================================================================================
#  ЭТАЖ 3: Reddit (только открытые RSS-ленты)
# =====================================================================================================
ATOM = "{http://www.w3.org/2005/Atom}"


def reddit_rss(url):
    last = None
    for u, ua in ((url, UA), (url.replace("www.reddit.com", "old.reddit.com"), UA), (url, UA_BOT)):
        try:
            text = fetch(u, ua=ua, tries=2, accept="application/atom+xml,application/xml;q=0.9,*/*;q=0.8")
            if "<entry" in text:
                return text
            last = Blocked("пустой ответ")
        except Blocked as e:
            last = e
        time.sleep(random.uniform(5, 9))
    raise last or Blocked("нет ответа")


def parse_atom(text, sub=""):
    out = []
    try:
        root = ET.fromstring(text.encode("utf-8"))
    except Exception:
        return out
    for e in root.iter(ATOM + "entry"):
        link = e.find(ATOM + "link")
        cat = e.find(ATOM + "category")
        content = e.findtext(ATOM + "content") or ""
        snip = strip_tags(content)
        snip = re.sub(r"\s*submitted by\s+/u/\S+.*$", "", snip).strip()
        out.append({"t": strip_tags(e.findtext(ATOM + "title") or ""),
                    "sub": (cat.get("term") if cat is not None and cat.get("term") else sub),
                    "url": (link.get("href") if link is not None else "").split("?")[0],
                    "at": (e.findtext(ATOM + "published") or e.findtext(ATOM + "updated") or "")[:19],
                    "snip": snip[:420]})
    return out


def reddit_json(url, sub=""):
    """1.5: Reddit закрыл RSS 13.11.2026. Пробуем открытый JSON (может тоже закрыться — тогда этаж просто пропускается)."""
    d = json.loads(fetch(url, tries=1, accept="application/json"))
    out = []
    for ch in ((d.get("data") or {}).get("children") or []):
        x = ch.get("data") or {}
        if not x.get("title") or not x.get("permalink"):
            continue
        out.append({"t": strip_tags(x["title"]), "sub": x.get("subreddit") or sub,
                    "url": "https://www.reddit.com" + x["permalink"].split("?")[0],
                    "at": datetime.fromtimestamp(x.get("created_utc", 0), timezone.utc).isoformat()[:19],
                    "snip": strip_tags(x.get("selftext") or "")[:420]})
    return out


def collect_reddit(st, health):
    got, new, errs, blocked = 0, 0, [], 0
    feeds = REDDIT_FEEDS[:5] if QUICK else REDDIT_FEEDS
    for kind, name in feeds:
        if kind == "search":
            url = "https://www.reddit.com/search.json?q=%s&sort=new&t=week&limit=50&raw_json=1" % urllib.parse.quote(name)
        else:
            url = "https://www.reddit.com/r/%s/new.json?limit=50&raw_json=1" % name
        try:
            posts = reddit_json(url, name if kind == "r" else "")
            blocked = 0
        except Exception as e:
            errs.append("%s: %s" % (name, str(e)[:60]))
            blocked += 1
            if blocked >= 2:
                errs.append("Reddit закрыл открытый доступ (RSS — с 13.11.2026)")
                break                        # Reddit не пускает — не тратим время, дальше другие этажи
            time.sleep(random.uniform(5, 9))
            continue
        for p in posts:
            if not p["url"] or not p["t"]:
                continue
            got += 1
            if p["url"] not in st["posts"]:
                p["got"] = now_iso()
                p["src"] = name
                st["posts"][p["url"]] = p
                new += 1
        time.sleep(random.uniform(4, 7) if QUICK else random.uniform(18, 30))
    cut = (now_utc() - timedelta(days=14)).isoformat()
    st["posts"] = {u: p for u, p in st["posts"].items() if p.get("got", "") >= cut}
    if got:
        health.ok("reddit", got, "новых постов %d%s" % (new, ("; не открылись: " + "; ".join(errs[:4])) if errs else ""))
    else:
        health.fail("reddit", "; ".join(errs[:5]) or "нет данных")


MASTODON_HOSTS = ("mastodon.social", "mas.to", "mstdn.social")


def collect_mastodon(st, health):
    """1.5: замена Reddit — что сейчас в трендах Mastodon (открытое API, без ключей): популярные посты и ссылки.
    Кладём в ту же копилку постов, что и Reddit, с пометкой net=mastodon."""
    got, new, errs = 0, 0, []
    for host in MASTODON_HOSTS[:1] if QUICK else MASTODON_HOSTS:
        for kind in ("statuses", "links"):
            for off in (0, 20):
                try:
                    items = json.loads(fetch("https://%s/api/v1/trends/%s?limit=20&offset=%d" % (host, kind, off),
                                             tries=2, accept="application/json"))
                except Exception as e:
                    errs.append("%s %s: %s" % (host, kind, str(e)[:50]))
                    break
                for x in items or []:
                    if kind == "statuses":
                        if (x.get("language") or "en") != "en":
                            continue
                        text = strip_tags(x.get("content") or "")
                        url, at = x.get("url") or x.get("uri") or "", (x.get("created_at") or "")[:19]
                    else:
                        text = strip_tags((x.get("title") or "") + (". " + x["description"] if x.get("description") else ""))
                        url, at = x.get("url") or "", ""
                    if not url or len(text) < 12:
                        continue
                    got += 1
                    if url not in st["posts"]:
                        st["posts"][url] = {"t": text[:240], "sub": host, "url": url, "at": at, "snip": text[240:660],
                                            "got": now_iso(), "src": host, "net": "mastodon"}
                        new += 1
                time.sleep(random.uniform(1.5, 3))
    if got:
        health.ok("mastodon", got, "новых %d%s" % (new, ("; не открылись: " + "; ".join(errs[:3])) if errs else ""))
    else:
        health.fail("mastodon", "; ".join(errs[:4]) or "нет данных")


def reddit_comments(post_url):
    """Верхние ответы в обсуждении — чтобы понять, как люди сами объясняют тренд (JSON; после закрытия RSS)."""
    d = json.loads(fetch(post_url.rstrip("/") + ".json?limit=12&sort=top&raw_json=1", tries=1, accept="application/json"))
    out = []
    for ch in ((d[1].get("data") or {}).get("children") or []) if isinstance(d, list) and len(d) > 1 else []:
        s = strip_tags((ch.get("data") or {}).get("body") or "")
        if len(s) >= 40 and not s.lower().startswith(("i am a bot", "thank you for your submission", "friendly reminder", "welcome to")):
            out.append(s[:380])
        if len(out) >= 4:
            break
    return out


# =====================================================================================================
#  ЭТАЖИ 4–7: Urban Dictionary, Know Your Meme, Google Trends, Bluesky
# =====================================================================================================
def ud_wotd(health):
    try:
        d = json.loads(fetch("https://api.urbandictionary.com/v0/words_of_the_day", tries=2))
        items = d.get("list", []) if isinstance(d, dict) else []
        out = [{"word": clean_term(x.get("word", "")), "date": (x.get("written_on") or "")[:10]} for x in items if x.get("word")]
        health.ok("urban_wotd", len(out))
        return out
    except Exception as e:
        health.fail("urban_wotd", e)
        return []


def ud_define(term):
    """Есть ли такой сленг и насколько он свежий. Сами определения не берём — только суть в 160 знаков для отбора."""
    d = json.loads(fetch("https://api.urbandictionary.com/v0/define?term=" + urllib.parse.quote(term), tries=2))
    items = [x for x in (d.get("list", []) if isinstance(d, dict) else [])
             if term_key(x.get("word", "")) == term_key(term)]
    if not items:
        return None
    top = max(items, key=lambda x: x.get("thumbs_up", 0))
    gist = re.sub(r"[\[\]]", "", strip_tags(top.get("definition", "")))[:160]
    return {"n": len(items), "newest": max((x.get("written_on") or "")[:10] for x in items),
            "oldest": min((x.get("written_on") or "9999")[:10] for x in items),
            "up": top.get("thumbs_up", 0), "gist": "" if BLOCK.search(gist) else gist}


KYM_SECTION = {}   # 1.10: адрес записи KYM -> из какого раздела она пришла (new / researching / submissions / trending …)


def kym(health):
    """Новые и растущие мемы. Сайт иногда закрыт от программ — тогда просто без него."""
    out, err = {}, ""
    for url, sec in (("https://knowyourmeme.com/memes.rss", "new"), ("https://knowyourmeme.com/newsfeed.rss", "news"),
                     ("https://knowyourmeme.com/memes/trending", "trending"), ("https://knowyourmeme.com/memes", "memes"),
                     ("https://knowyourmeme.com/memes/researching", "researching"),
                     ("https://knowyourmeme.com/memes/submissions", "submissions")):
        try:
            text = fetch(url, tries=1, timeout=25)
        except Exception as e:
            err = str(e)[:80]
            continue
        if "<item" in text:
            for m in re.finditer(r"(?is)<item>(.*?)</item>", text):
                t = re.search(r"(?is)<title>(.*?)</title>", m.group(1))
                l = re.search(r"(?is)<link>(.*?)</link>", m.group(1))
                if t and l:
                    title = strip_tags(re.sub(r"(?s)<!\[CDATA\[(.*?)\]\]>", r"\1", t.group(1)))
                    link = strip_tags(l.group(1))
                    out[link] = title
                    KYM_SECTION.setdefault(link.rstrip("/"), sec)
        else:
            for m in re.finditer(r'href="(/memes/[a-z0-9-]+)"[^>]*>\s*(?:<[^>]+>\s*)*([^<]{3,70})<', text):
                if not re.search(r"/memes/(trending|popular|all|submissions|researching|newsworthy|deadpool|search|new)$", m.group(1)):
                    out["https://knowyourmeme.com" + m.group(1)] = strip_tags(m.group(2))
                    KYM_SECTION.setdefault("https://knowyourmeme.com" + m.group(1), sec)
        time.sleep(random.uniform(2, 4))
    if out:
        health.ok("knowyourmeme", len(out))
    else:
        health.fail("knowyourmeme", err or "не найдено ни одной записи")
    return out


KYM_NEW_MAX = 6                                     # сколько новых записей KYM за проход проверять в подсказках Google
KYM_FRESH = ("new", "researching", "submissions")   # разделы KYM с НОВЫМИ записями (trending и memes — бывают старые)
KYM_ENTRY = re.compile(r"^https://knowyourmeme\.com/memes/(?!people/|events/|sites/|subcultures/|cultures/)[a-z0-9-]+$")


def kym_name(title):
    """1.10: название записи KYM -> запрос, как его наберут в Google («Jason's Two Apples» -> «jason's two apples»)."""
    t = re.sub(r"(?i)\s*\|\s*know your meme\s*$", "", title or "").strip().strip("\"'“”")
    if not (3 <= len(t) <= 60) or re.search(r"[^\x20-\x7e]", t):
        return ""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", t.lower())).strip()


def kym_new(st, extra, pages, health):
    """1.10: НОВЫЕ записи Know Your Meme — отдельный источник ранних трендов. Мемы, которые ищут без вопроса
    («jason two apples», «one day little viking», «i hate chess meme»), радар по подсказкам «what is / why is everyone …»
    не видел (разбор 07.12: 4 из 10 выстреливших трендов недели). Новая запись в разделах «новые», «на проверке»,
    «предложенные» — ранний признак, ещё не разобранный; проверяем, ищут ли её в Google («<название>», «<название> meme»).
    Люди, события, сайты и запретное не берём; то, про что уже есть наша страница, — тоже."""
    items = extra.get("kym") or {}
    seen = st.setdefault("kym_seen", {})
    first_run = not seen                 # первый проход 1.10: всё, что уже лежит на KYM, запоминаем, но не предлагаем
    now = now_iso()
    fresh = []
    for url, title in items.items():
        u = url.rstrip("/")
        if u in seen:
            continue
        seen[u] = now
        if first_run or KYM_SECTION.get(u) not in KYM_FRESH or not KYM_ENTRY.match(u):
            continue
        q = kym_name(title)
        tw = sig_words(q)
        if not q or not tw or story_junk(q) or NOT_EARLY_TERMS.search(q):
            continue
        if any(all(fz_in(x, aw) for x in tw) for slug, sw, aw in pages or []):
            continue
        fresh.append((u, q))
    cut = (now_utc() - timedelta(days=60)).isoformat(timespec="seconds")
    st["kym_seen"] = {u: t for u, t in seen.items() if t >= cut}
    res = []
    for u, q in fresh[:KYM_NEW_MAX]:
        found = []
        for pre in (q, q + " meme"):
            try:
                for s, rel in suggest(pre):
                    if s.startswith(q) and s not in found and not BLOCK.search(s):
                        found.append(s)
            except Exception:
                pass
            time.sleep(random.uniform(1, 2))
        res.append({"term": q, "url": u, "section": KYM_SECTION.get(u, ""), "suggest": found[:6]})
    if first_run:
        health.ok("kym_new", 0, "первый проход: запомнил %d записей KYM, новые — со следующего прохода" % len(seen))
    else:
        health.ok("kym_new", len(res), "новых записей KYM: %d, их ищут в Google: %d"
                  % (len(res), sum(1 for r in res if r["suggest"])))
    return res


KYM_SECTION_RU = {"new": "новая запись", "researching": "запись «на проверке»", "submissions": "предложенная запись"}


def kym_candidates(res, top_score):
    """1.10: новые записи KYM, которые уже ищут в Google, — в формате кандидатов (наверх списка, early)."""
    out = []
    for r in res:
        if not r["suggest"]:
            continue
        out.append({"term": r["term"], "kind": "meme", "score": round(max(top_score, 10.0), 1), "layers": ["google", "kym"],
                    "why": ["РАННИЙ ТРЕНД: %s на Know Your Meme — ещё не разобрана; мемы, которые ищут без вопроса, радар по "
                            "подсказкам не видит" % KYM_SECTION_RU.get(r["section"], "новая запись"),
                            "в подсказках Google: " + "; ".join("«%s»" % s for s in r["suggest"][:4])],
                    "first_seen": now_iso(), "days_seen": 1,
                    "suggest": [{"q": s, "first": today(), "new": True} for s in r["suggest"][:6]],
                    "reddit": [], "early": True, "kym": r["url"]})
    return out


def google_trends(health):
    try:
        text = fetch("https://trends.google.com/trending/rss?geo=US", tries=2)
        out = []
        for m in re.finditer(r"(?is)<item>(.*?)</item>", text):
            t = re.search(r"(?is)<title>(.*?)</title>", m.group(1))
            tr = re.search(r"(?is)<ht:approx_traffic>(.*?)</ht:approx_traffic>", m.group(1))
            news = re.findall(r"(?is)<ht:news_item_title>(.*?)</ht:news_item_title>", m.group(1))
            if t:
                out.append({"q": strip_tags(t.group(1)).lower(), "traffic": strip_tags(tr.group(1)) if tr else "",
                            "news": [strip_tags(n)[:120] for n in news[:2]]})
        if not out:
            raise ValueError("лента пустая")
        health.ok("google_trends", len(out))
        return out
    except Exception as e:
        health.fail("google_trends", e)
        return []


def bluesky(health):
    try:
        d = json.loads(fetch("https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics?limit=25", tries=2))
        out = []
        for key in ("topics", "suggested"):
            for x in (d.get(key) or []):
                name = x.get("topic") or x.get("displayName") or ""
                if name:
                    out.append(name.strip())
        if not out:
            raise ValueError("нет тем")
        health.ok("bluesky", len(out))
        return out
    except Exception as e:
        health.fail("bluesky", e)
        return []


# =====================================================================================================
#  ЭТАЖ 8: есть ли уже объяснение (Википедия, поиск)
# =====================================================================================================
def wiki_title(term):
    d = json.loads(fetch("https://en.wikipedia.org/w/api.php?action=query&list=search&srlimit=3&format=json&srsearch="
                         + urllib.parse.quote(term), ua=UA_BOT, tries=2))
    for x in d.get("query", {}).get("search", []):
        if term_key(x.get("title", "")).startswith(term_key(term)) or term_key(term) in term_key(x.get("title", "")):
            return x["title"]
    return ""


def serp(q):
    """Кто сейчас отвечает на вопрос в поиске (DuckDuckGo, обычная страница). None — поиск просит подождать."""
    try:
        page = fetch("https://html.duckduckgo.com/html/", data=urllib.parse.urlencode({"q": q, "kl": "us-en"}).encode(), tries=2)
    except Blocked:
        return None
    if "result__a" not in page:
        return None if ("anomaly" in page or "challenge" in page) else []
    out = []
    for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"', page):
        u = html.unescape(m.group(1))
        if "uddg=" in u:
            u = urllib.parse.unquote(re.search(r"uddg=([^&]+)", u).group(1))
        host = urllib.parse.urlparse(u).netloc.lower().replace("www.", "")
        if host and host not in out:
            out.append(host)
    return out[:10]


# =====================================================================================================
#  сведение этажей и оценка
# =====================================================================================================
def build_candidates(st, extra):
    """Собирает всех кандидатов из всех этажей. extra: {'ud': [...], 'kym': {...}, 'trends': [...], 'bsky': [...]}"""
    STATE_REF["prefix_first"] = st["prefix_first"]
    C = {}

    def cand(term, kind):
        k = term_key(term)
        c = C.get(k)
        if c is None:
            c = C[k] = {"key": k, "forms": {}, "kinds": {}, "suggest": [], "reddit": [], "layers": set(),
                        "fresh": 0, "fresh2": 0, "rel": 0, "blocked": False}
        c["forms"][term] = c["forms"].get(term, 0) + 1
        c["kinds"][kind] = c["kinds"].get(kind, 0) + 1
        return c

    # --- подсказки ---
    for phrase, rec in st["phrases"].items():
        if days_ago(rec[1]) > 3:                       # сейчас этой подсказки уже нет
            continue
        parsed = parse_suggest(phrase)
        if not parsed:
            continue
        term, kind = parsed
        if kind in ("trend",) and not any(w in phrase for w in TREND_WORDS):
            continue
        if not good_term(term):
            continue
        c = cand(term, kind)
        c["n_sug"] = c.get("n_sug", 0) + 1
        if JARGON.search(phrase):
            c["n_jargon"] = c.get("n_jargon", 0) + 1
        yt = str(rec[4]).startswith("yt:")
        c["layers"].add("youtube" if yt else "google")
        fresh = phrase_is_fresh(rec)
        c["suggest"].append({"q": phrase, "first": rec[0], "days": rec[2], "new": fresh, "yt": yt})
        m = SLANG_MARK.search(phrase.replace(term.lower(), " ", 1))
        if m:
            c.setdefault("marks", set()).add(m.group(1).lower())
        c["rel"] = max(c["rel"], rec[3] or 0)
        if fresh:
            c["fresh"] += 1
            if rec[2] >= 2:
                c["fresh2"] += 1
        if BLOCK.search(phrase):
            c["blocked"] = True

    # --- Reddit ---
    week = (now_utc() - timedelta(days=7)).isoformat()
    for p in st["posts"].values():
        if p.get("got", "") < week:
            continue
        for term, kind in parse_title(p["t"]):
            c = cand(term, kind)
            c["layers"].add(p.get("net", "reddit"))
            c["reddit"].append({"t": p["t"][:200], "sub": p.get("sub", ""), "url": p["url"], "at": p.get("at", ""),
                                "snip": p.get("snip", "")[:300]})
            if BLOCK.search(p["t"]):
                c["blocked"] = True

    # --- связь «подсказка Google ↔ пост Reddit» по общим словам (air fryers are bad ↔ What's the deal with "air fryer" memes?) ---
    def words_of(t):
        return set(w[:-1] if w.endswith("s") and len(w) > 4 else w
                   for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) >= 4 and w not in LINK_STOP)
    posts = [(p, words_of(p["t"])) for p in st["posts"].values() if p.get("got", "") >= week and not BLOCK.search(p["t"])]
    for c in list(C.values()):
        if ("reddit" in c["layers"] or "mastodon" in c["layers"]) or not c["suggest"]:
            continue
        term = max(c["forms"].items(), key=lambda z: z[1])[0]
        tw = words_of(term)
        if not tw:
            continue
        nterm = " " + norm_text(term) + " "
        for p, pw in posts:
            if p.get("net") == "mastodon":
                # 1.6: Mastodon — обычные разговоры, а не вопросы «объясните». По двум общим словам их связывать нельзя
                # (28.11 «pay over time» склеился с постом про плейлист «over seven hours», и шум стал «ранним трендом»).
                # Связываем, только если вся фраза стоит в посте целиком.
                if len(c["key"]) < 5 or nterm not in " " + norm_text(p["t"] + " " + p.get("snip", "")) + " ":
                    continue
                ok = True
            else:
                common = tw & pw
                ok = len(common) >= 2 or (len(tw) == 1 and common and len(next(iter(tw))) >= 5 and EXPLAIN_TITLE.search(p["t"]))
            if ok:
                c["layers"].add(p.get("net", "reddit"))
                c["reddit"].append({"t": p["t"][:200], "sub": p.get("sub", ""), "url": p["url"], "at": p.get("at", ""),
                                    "snip": p.get("snip", "")[:300], "linked": True})
                if len(c["reddit"]) >= 4:
                    break

    # --- Urban Dictionary: слово дня ---
    for w in extra.get("ud", []):
        if good_term(w["word"]):
            c = cand(w["word"], "slang")
            c["layers"].add("urban")
            c["ud_wotd"] = w["date"]

    # --- Know Your Meme ---
    for url, title in extra.get("kym", {}).items():
        k = term_key(title)
        if k in ("memes", "meme", "all", "images", "videos", "news", "editorials", "trending", "popular", "newest", "episodes"):
            continue
        if k in C:
            C[k]["layers"].add("kym")
            C[k]["kym"] = url
        elif good_term(title) and len(extra.get("kym", {})) <= 80:
            c = cand(title, "meme")
            c["layers"].add("kym")
            c["kym"] = url

    # --- Google Trends и Bluesky: только подтверждают уже найденное ---
    tr = extra.get("trends", [])
    for c in C.values():
        k = c["key"]
        if len(k) < 4:
            continue
        for t in tr:
            if k == term_key(t["q"]) or (len(k) >= 6 and k in term_key(t["q"])):
                c["layers"].add("trends")
                c["trends"] = t["q"] + (" (" + t["traffic"] + ")" if t["traffic"] else "")
                break
        for b in extra.get("bsky", []):
            if k == term_key(b) or (len(k) >= 6 and k in term_key(b)):
                c["layers"].add("bluesky")
                c["bluesky"] = b
                break

    # --- история термина ---
    day = today()
    out = []
    for k, c in C.items():
        term = max(c["forms"].items(), key=lambda z: (z[1], -len(z[0])))[0]
        if BLOCK.search(term):
            c["blocked"] = True
        h = st["terms"].get(k)
        if h is None:
            h = st["terms"][k] = {"first": day, "last": day, "days": 1}
        elif h["last"] != day:
            h["last"] = day
            h["days"] += 1
        c["term"] = term
        c["kind"] = max(c["kinds"].items(), key=lambda z: z[1])[0]
        c["first_seen"] = h["first"]
        c["days_seen"] = h["days"]
        out.append(c)
    return out


def score(c, sweeps, baseline=""):
    """Оценка: чем выше, тем вероятнее, что это свежий тренд без хорошего объяснения."""
    layers = len(c["layers"])
    marks = c.get("marks") or ()
    s = 3.0 * layers
    why = ["этажей: %d (%s)" % (layers, ", ".join(sorted(c["layers"])))]
    if c["fresh"]:
        add = 2.0 * min(c["fresh2"], 3) + 1.0 * min(c["fresh"] - c["fresh2"], 3)
        s += add
        why.append("новых подсказок: %d (из них держатся 2+ дня: %d)" % (c["fresh"], c["fresh2"]))
    rd = len(c["reddit"])
    if rd:
        subs = len(set(p["sub"] for p in c["reddit"]))
        s += min(rd, 4) + (1 if subs >= 2 else 0)
        why.append("постов на Reddit за неделю: %d в %d разделах" % (rd, subs))
    ud = c.get("ud")
    if ud:
        if days_ago(ud["oldest"]) <= 120:
            s += 3
            why.append("сленг новый: первое определение %s" % ud["oldest"])
        elif days_ago(ud["newest"]) <= 45:
            s += 1.5
            why.append("сленг снова пишут: свежее определение %s" % ud["newest"])
        else:
            old_years = days_ago(ud["oldest"]) / 365.0
            s -= 4 if old_years >= 3 else 2
            why.append("сленг старый (с %s)" % ud["oldest"])
    if c.get("ud_wotd"):
        s += 1
    if sweeps >= 2 and baseline and c["first_seen"] > baseline and days_ago(c["first_seen"]) <= FRESH_DAYS:
        s += 2
        why.append("впервые замечен %s" % c["first_seen"])
    if c["rel"] >= 900:
        s += 1
    if marks:
        s += min(len(marks), 4) * 0.7
        why.append("ищут как сленг: " + ", ".join(sorted(marks)[:4]))
    if "kym" in c["layers"]:
        s += 2
        why.append("есть в Know Your Meme")
    if c.get("wiki"):
        s -= 2
        why.append("есть статья Википедии: " + c["wiki"])
    big = c.get("big")
    if big is not None:
        s -= min(len(big), 6) * 0.5
        why.append("сильных объяснений в поиске: %d" % len(big) if big else "сильных объяснений в поиске нет")
        if not big:
            s += 2
    # РАННИЙ ТРЕНД: только что появился (новая подсказка или первый раз замечен за 2 дня) + его начали обсуждать,
    # а сильных объяснений в поиске ещё нет — писать надо сейчас, до того как он станет общеизвестным
    recent_posts = sum(1 for p in c["reddit"] if days_ago(p.get("at", "")[:10]) <= 2)
    just_born = any(x.get("new") and days_ago(x.get("first", "")) <= 2 for x in c["suggest"]) or \
        (baseline and c["first_seen"] > baseline and days_ago(c["first_seen"]) <= 2)
    big_n = len(c["big"]) if c.get("big") is not None else 0
    solid = layers >= 2 or recent_posts >= 2 or c["fresh"] >= 2 or (ud and days_ago(ud["oldest"]) <= 120)
    if c["kind"] in ("slang", "quoted") and not solid and len(marks) < 1:
        just_born = False        # одиночное «what does X mean» без других подтверждений — обычно просто слово из словаря
    # 1.6: термин из работы, спорта, финансов («overtime hours», «pay over time on cash app», «xw l in mlb standings») — не тренд
    jargon = c.get("n_sug", 0) > 0 and c.get("n_jargon", 0) >= c["n_sug"]
    if jargon:
        s -= 4
        why.append("похоже на термин из работы/спорта/финансов, а не на интернет-тренд")
    # 1.6: сокращение из 2–4 букв (ijs, ijk, wrd, ddd, hbic, tpms) почти всегда старый текстовый сленг или термин: Google просто
    # начал показывать подсказку. Ранним считаем, только если есть другое подтверждение: Know Your Meme, свежие посты или новое
    # определение в Urban Dictionary.
    short_abbr = len(c["key"]) <= 4 and c["key"].isalpha()
    if short_abbr and not ("kym" in c["layers"] or recent_posts >= 1 or (ud and days_ago(ud["oldest"]) <= 120)):
        just_born = False
    c["early"] = bool(just_born and (c["fresh"] or recent_posts >= 2 or layers >= 2) and big_n <= 1 and not jargon
                      and c["key"] not in STOP_TERMS and not (ud and days_ago(ud["oldest"]) > 365)
                      and not STORY_SKIP3.search(c["term"]) and not NOT_EARLY_TERMS.search(c["term"]))     # 1.10
    if c["early"] and solid:
        s += 2
        why.insert(0, "подтверждён несколькими сигналами")
    if c["early"]:
        s += 3
        why.insert(0, "РАННИЙ ТРЕНД: только появился, сильных объяснений ещё нет")
    if c["key"] in STOP_TERMS:
        s -= 10
    if len(c["key"]) <= 3 and c["layers"] <= {"google", "youtube"} and not c["fresh"]:
        s -= 3                                           # короткие сокращения из подсказок без других подтверждений — обычно старый текстовый сленг
    if layers == 1 and not c["fresh"] and len(marks) < 2 and c["layers"] <= {"google", "youtube"}:
        s -= 3                                           # один слабый сигнал — почти наверняка шум или старое
    c["score"] = round(s, 1)
    c["why"] = why
    return c["score"]


def enrich(cands, st, health):
    """Подтверждения для лучших: Urban Dictionary, Википедия, поиск, обсуждение на Reddit."""
    top = cands[:6 if QUICK else ENRICH_TOP]
    n_ud = n_wiki = 0
    err_ud = err_wiki = ""
    for c in top:
        try:
            c["ud"] = ud_define(c["term"])
            n_ud += 1
        except Exception as e:
            err_ud = str(e)[:100]
        time.sleep(random.uniform(0.8, 1.5))
        try:
            c["wiki"] = wiki_title(c["term"])
            n_wiki += 1
        except Exception as e:
            err_wiki = str(e)[:100]
        time.sleep(random.uniform(0.6, 1.2))
    (health.ok("urban_define", n_ud) if n_ud else health.fail("urban_define", err_ud or "не запрашивал"))
    (health.ok("wikipedia", n_wiki) if n_wiki else health.fail("wikipedia", err_wiki or "не запрашивал"))
    for c in top:
        score(c, st["sweeps"], st.get("baseline_day", ""))
    top.sort(key=lambda c: -c["score"])

    n = 0
    for c in top[:3 if QUICK else SERP_TOP]:
        if c["kind"] in ("slang", "saying", "quoted"):
            q = "what does %s mean" % c["term"]
        elif c["kind"] in ("story", "tiktok"):
            q = "what is the %s" % c["term"]                 # 1.8: «what is the jupiter incident»
        else:
            q = "what is the %s %s" % (c["term"], c["kind"] if c["kind"] in ("trend", "challenge", "meme", "filter", "dance", "sound")
                                       else "trend")
        res = serp(q)
        if res is None:
            health.fail("search", "поиск просит подождать после %d запросов" % n, n)
            break
        c["serp"] = res
        c["big"] = [h for h in res if any(b in h for b in BIG_EXPLAINERS)]
        n += 1
        time.sleep(random.uniform(3, 5) if QUICK else random.uniform(9, 16))
    else:
        health.ok("search", n)

    n, err = 0, ""
    for c in [c for c in top if any("reddit.com" in p["url"] for p in c["reddit"])][:2 if QUICK else COMMENTS_TOP]:
        try:
            c["comments"] = reddit_comments(next(p["url"] for p in c["reddit"] if "reddit.com" in p["url"]))
            n += 1
        except Exception as e:
            err = str(e)[:80]
            break
        time.sleep(random.uniform(5, 8) if QUICK else random.uniform(20, 32))
    if n or not err:
        health.ok("reddit_comments", n)
    else:
        health.fail("reddit_comments", err)


SITE_LIST = "https://trendrundown.com/llms.txt"
NOT_EARLY_ANYMORE = ("РАННИЙ ТРЕНД", "подтверждён несколькими сигналами")


def our_pages(health):
    """1.6: страницы, которые уже есть на сайте (список llms.txt): [(slug, слова адреса, слова адреса+заголовка)].
    Чтобы не предлагать снова то, про что мы уже написали. Не получилось — пустой список, радар работает как раньше."""
    try:
        txt = fetch(SITE_LIST + "?t=%d" % int(time.time()), tries=2, accept="text/plain")
    except Exception as e:
        health.fail("our_pages", "список страниц сайта не получен: %s" % str(e)[:80])
        return []
    out = []
    for m in re.finditer(r"^- \[(.+?)\]\(https?://[^)\s]*/x/([a-z0-9-]+)(?:\.html)?\)", txt, re.M):
        title, slug = m.group(1), m.group(2)
        sw = sig_words(slug.replace("-", " "))
        out.append((slug, sw, sw | sig_words(title)))
    (health.ok("our_pages", len(out)) if out else health.fail("our_pages", "в списке нет страниц"))
    return out


def mark_covered_and_same(cands, pages):
    """1.6: (1) про что уже есть наша страница — не «ранний тренд», а отметка covered=<адрес>;
    (2) варианты одной истории («be prepared for 90 days», «prep for 90 days», «keep kids home tomorrow» и
    «keep your kids home tomorrow») — ранним остаётся только лучший, у остальных same_as=<лучший>."""
    for c in cands:
        if not pages:
            break
        toks = norm_text(c["term"]).split()
        tw = sig_words(c["term"])
        for slug, sw, aw in pages:
            # одно слово («huss») — только если оно целиком стоит в адресе страницы; фраза — если все её значимые слова
            # (минимум 2) есть в адресе или заголовке. Иначе «to stock up» совпало бы с «snap stocking rules».
            # 1.8: «huss huss huss» — одно значимое слово, хоть и повторено: ищем его в адресе страницы
            # 1.10: слова от 5 букв — с точностью до одной буквы (опечатки в подсказках: «villa» вместо «gilla»)
            if fz_in(toks[0], set(slug.split("-"))) if len(toks) == 1 else (
                    (len(tw) == 1 and all(fz_in(x, sw) for x in tw)) or (len(tw) >= 2 and all(fz_in(x, aw) for x in tw))):
                c["covered"] = slug
                c["score"] = round(c["score"] - 5, 1)
                c["why"] = ["уже есть наша страница: /x/" + slug] + [x for x in c["why"] if not x.startswith(NOT_EARLY_ANYMORE)]
                c["early"] = False
                break
    def same(w, sw):
        return bool(w and sw and (len(w & sw) >= 2 or w <= sw or sw <= w))

    # сначала — истории, про которые уже есть страница: их варианты («prep for 90 days») тоже не ранние
    done = [(c["term"], sig_words(c["term"])) for c in cands if c.get("covered")]
    seen = []
    for c in cands:
        if not c.get("early"):
            continue
        w = sig_words(c["term"])
        cov = next((t for t, sw in done if same(w, sw)), None)
        dup = cov or next((t for t, sw in seen if same(w, sw)), None)
        if dup:
            c["early"] = False
            c["same_as"] = dup
            c["score"] = round(c["score"] - 3, 1)
            c["why"] = ["та же история, что «%s»%s" % (dup, " (про неё уже есть наша страница)" if cov else "")] + \
                [x for x in c["why"] if not x.startswith(NOT_EARLY_ANYMORE)]
        else:
            seen.append((c["term"], w))


LATEST_URL = "https://raw.githubusercontent.com/%s/main/laptop/latest.json" % REPO
# 1.7: вопросы, которые не годятся в страницы: расписания и счёт, где смотреть, таблицы, погода, рецепты, цены;
# и вопросы о личном (ориентация) — их не пишем вообще
Q_SKIP = re.compile(r"(?i)\b(what time|when does|when is|what channel|where to watch|how to watch|watch live|live stream|"
                    r"streaming on|score|odds|spread|standings|posiciones|tickets?|weather|forecast|near me|recipe|"
                    r"price of|stock price|open today|hours today|gay|lesbian|lgbtq?|sexuality|bisexual|dating|race|ethnicity|"
                    r"nationality|religion|religious)\b|"
                    r"[áéíóúñ¿¡]|\b(de|contra|vs\.?)\b")
Q_STOP = set("what does is are was were the a an to of in on for and or did does do how why who when where which "
             "stand definition meaning mean means related relate son daughter wife husband parents kids family brother sister "
             "age old height net worth birthday college high school draft projection time history weight loss today "
             "new news latest real true still alive dead".split())
Q_STOP |= {stem(x) for x in Q_STOP}
Q_DEF = re.compile(r"(?i)\b(stand for|stands for|definition|meaning|what is an? )\b")
Q_ASK = re.compile(r"(?i)(did|is|are|was|were|why|what|how|who|does|do|when|will|has)\b")


def question_clusters(st, health, pages):
    """1.7: «Сам ищет, Claude решает и пишет» (решение владельца 28.11). Берёт растущие запросы Google Trends, которые
    присылает второй сборщик на ноутбуке (laptop/latest.json в репозитории), и собирает ГРУППЫ одинаковых вопросов об одном
    новом предмете: «did bronson reed die», «did wwe bronson reed die», «bronson reed death»… Чем больше вариантов, тем
    сильнее интерес. Сама ничего не решает: отдаёт группы на сайт, страницы пишет Claude."""
    try:
        d = json.loads(fetch(LATEST_URL + "?t=%d" % int(time.time()), tries=2, accept="application/json"))
    except Exception as e:
        health.fail("question_groups", "не получил laptop/latest.json: %s" % str(e)[:80])
        return []
    made = str(d.get("made", ""))[:16]
    rows = []
    for x in d.get("rising") or []:
        if isinstance(x, dict) and x.get("q"):
            rows.append((x["q"], str(x.get("growth", "")), False))
    for q in d.get("new_rising") or []:
        if isinstance(q, str):
            rows.append((q, "", True))
    for x in d.get("new_sugg") or []:
        if isinstance(x, dict) and x.get("s"):
            rows.append((x["s"], "", True))
    seen_q, groups = set(), []
    for q, growth, new in rows:
        qn = norm_text(q)
        if not qn or qn in seen_q or Q_SKIP.search(q) or BLOCK.search(q) or HEALTH.search(q):
            continue
        seen_q.add(qn)
        w = {x for x in sig_words(q) if x not in Q_STOP}
        if len(w) < 1:
            continue
        for g in groups:
            if len(w & g["core"]) >= 2 or (len(w) == 1 and w <= g["core"]) or (len(g["core"]) == 1 and g["core"] <= w):
                g["q"].append(q)
                g["words"].update(w)
                g["new"] += 1 if new else 0
                g["breakout"] += 1 if growth.lower() == "breakout" else 0
                break
        else:
            groups.append({"core": set(w), "words": set(w), "q": [q], "new": 1 if new else 0,
                           "breakout": 1 if growth.lower() == "breakout" else 0})
    out = []
    day = today()
    for g in groups:
        if len(g["q"]) < 5:
            continue
        # слова, которые есть в большинстве вариантов, — это и есть предмет вопроса
        cnt = {}
        for q in g["q"]:
            for x in set(sig_words(q)):
                cnt[x] = cnt.get(x, 0) + 1
        core = sorted([x for x, n in cnt.items() if n * 2 >= len(g["q"]) and x not in Q_STOP], key=lambda x: -cnt[x])[:4]
        if not core:
            continue
        key = " ".join(sorted(core))
        first = st["clusters_first"].setdefault(key, day)
        cov = None
        cw = set(core)
        for slug, sw, aw in pages:
            # главное слово группы обязательно должно быть в странице: иначе «bo jackson ohio state» совпало бы
            # со страницей про шутку «Ohio isn't a state»
            if core[0] in aw and ((len(cw) == 1 and cw <= sw) or len(cw & aw) >= min(3, len(cw))):
                cov = slug
                break
        ex = sorted(g["q"], key=len)
        # подпись по-человечески: самый короткий вариант, где есть все главные слова (а не обрезанные «reed bronson»)
        full = [q for q in ex if cw <= set(sig_words(q))]
        label = (full or ex)[0]
        kind = "definition" if sum(1 for q in g["q"] if Q_DEF.search(q)) * 10 >= len(g["q"]) * 7 else "question"
        out.append({"subject": label, "key": key, "type": kind, "n": len(g["q"]), "new_variants": g["new"],
                    "breakout": g["breakout"], "first_seen": first, "fresh": days_ago(first) <= 2,
                    "examples": sorted(g["q"], key=lambda q: (not Q_ASK.match(q), len(q)))[:8],
                    **({"covered": cov} if cov else {})})
    cut = (now_utc() - timedelta(days=30)).strftime("%Y-%m-%d")
    st["clusters_first"] = {k: v for k, v in st["clusters_first"].items() if v >= cut}
    out.sort(key=lambda c: (-(not c.get("covered")), -c["fresh"], -c["n"]))
    health.ok("question_groups", len(out), "из %d запросов сборщика (%s)" % (len(rows), made))
    return out[:25]


# =====================================================================================================
#  1.8: СЮЖЕТЫ — новые подсказки, сгруппированные по предмету, с оценкой «выстрелит ли»
# =====================================================================================================
STORY_TOP = 20
STORY_ANCHOR_MAX = 150    # слово годится в ключ сюжета, если во всей базе подсказок (60 дней) встречается не чаще
STORY_STOP = set("talk talking post posting doing calling going wear wearing mad upset angry afraid scared panic panicking freak "
                 "freaking worried joke joking hate hating complain complaining disappointed obsessed boycott boycotting quit "
                 "quitting leaving delete deleting buy buying real true fake happen happening happened deal thing things call "
                 "called name video videos song songs youtube today tonight tomorrow yesterday week now still again anymore back "
                 "really actually even after before right wrong good bad best worst first last next big little "
                 "incident story stories lore theory conspiracy mystery explained explanation "
                 # сбои и служебное приложений: «tiktok broken», «tiktok server status», «tiktok shop online» — не сюжет
                 "down broken error errors issue issues crash crashing outage server status working shop login app download "
                 "account live followers coins ban banned online downloader profile picture pfp username bio password stand "
                 # 1.9: общие глаголы — не предмет сюжета («can»: «tiktok trends you can do» + «you can see everything»)
                 "can cant could would should will wont need needs want wants make makes made use used using see look "
                 "world ever dont doesnt didnt isnt arent wasnt there theres off getting play playing played love friend "
                 "friends boy boys girl girls guy guys man men woman women kid kids game games gen alpha dictionary "
                 "january february march april may june july august september october november december 2025 2026 2027".split())
STORY_STOP |= {stem(x) for x in STORY_STOP}
# прохождение игр: «what is the last mission of chapter 3», «what is the gta 6 update» — вопросы игроков, а не тренд
GAME_HOWTO = re.compile(r"(?i)\b(missions?|chapter \d+|level \d+|bosse?s?|walkthrough|cheats?|cheat codes?|updates?|patch|patch notes|"
                        r"dlc|achievements?|trophy|trophies|unlock\w*|save file|true ending|secret ending|good ending|bad ending|"
                        r"easter eggs?|side quests?|quests?|weapons?|fastest way|best way|how to get|money in|safe codes?|codes?|"
                        r"combination|heart rate|blood pressure|bmi|resting)\b")
# сезонное, бытовое и личное — люди ищут, но это не интернет-тренд (иначе «what is the full moon tonight called» — 13 вариантов)
STORY_SKIP = re.compile(r"(?i)\b(weather|forecast|score|odds|spread|tickets?|price|stock price|stock market|near me|open today|"
                        r"open on|open now|closed today|closed on|hours today|store hours|recipes?|"
                        r"calories|thanksgiving|black friday|cyber monday|christmas|xmas|halloween|new years?|easter|valentine\w*|"
                        r"full moon|moon tonight|moon called|beaver moon|eclipse|daylight saving|holiday|veterans day|"
                        r"memorial day|labor day|super bowl|dating|divorce|net worth|wife|husband|girlfriend|boyfriend|"
                        r"difference between|how much|how many|how long|how to|zodiac|horoscope|"
                        r"in line|lining up|lined up|camping at|camping out|line at|lines at|mascots?|standings|roster|"
                        r"depth chart)\b|(?<!world )\brecord$|"
                        r"^what(?: is|'s) (?:the )?.{2,40} on$")          # «what is dwts on» — где смотреть, а не тренд
# 1.9: покупки («worth it», «good car», «cruelty free», что дают в кафе на день рождения), выходы и расписания («out yet»,
# «new season», «on netflix»), сбои («app down», «in my area»), ежегодное и сезонное (Spotify Wrapped, white elephant, Санта),
# спорт (плей-офф, форма), вопросы о людях («real name», «for a living», «related to»), деньги и политика (G20, Trump Accounts,
# пособия), другие страны (законопроект в Индии) — люди это ищут, но это не интернет-тренд и не наш читатель
STORY_SKIP2 = re.compile(r"(?i)\b(worth it|worth buying|worth watching|worth the money|better than|good car|good phone|"
                         r"good beginner|for beginners|cruelty free|waterproof|same size|credit cards?|gift ideas?|gifts?|"
                         r"coupons?|promo codes?|discounts?|for (?:your |my |their )?birthdays?|come with|comes with|on sale|"
                         r"in stock|sold out|restock\w*|out yet|come out|comes out|coming out|release date|coming back|renewed|"
                         r"new season|next season|season \d+|episodes?|on netflix|on hulu|on peacock|on tubi|on prime|on disney|"
                         r"on max|on youtube tv|what channel|on tv|live tonight|on tonight|"
                         r"in my area|down right now|still down|(?:app|website|site|network|store|server|servers) down|"
                         r"not working|no internet|internet issues|tap to retry|"
                         r"wrapped|recap|year in review|white elephant|secret santa|gift exchange|ugly sweaters?|stocking stuffers?|"
                         r"advent calendars?|elf on the shelf|the elf|santa|north pole|reindeer|tooth fairy|travel tuesday|"
                         r"giving tuesday|small business saturday|resolutions?|"
                         r"playoffs?|bowl games?|uniforms?|jerseys?|quarterback|head coach|game today|playing today|"
                         r"real name|full name|called now|for a living|related to|how old|married|"
                         r"g20|g7|summit|tariffs?|stimulus|ssi|snap benefits|food stamps|ebt|irs|tax refunds?|social security|"
                         r"medicare|medicaid|401k|trump accounts?|shutdown|housing market|interest rates?|mortgages?|"
                         r"india|indian|pakistan|bangladesh|nepal|sri lanka|nigeria|kenya|philippines|lok sabha|rajya sabha|"
                         r"delimitation|aadhaar|rupees?|crore|lakh)\b")
# 1.10: погода и спорт, которые проходили мимо STORY_SKIP («what is a tornado watch», «what is the sec championship game»,
# «why is everyone at the nfr wearing yellow» — 3 из 5 сильных сюжетов 07.12)
STORY_SKIP3 = re.compile(r"(?i)\b(tornado(?:es)?|hurricanes?|blizzards?|snow ?storms?|winter storms?|ice storms?|snow days?|"
                         r"storm warnings?|flood (?:watch|warning)s?|wind chill|freeze warnings?|frost advisory|heat advisory|"
                         r"weather alerts?|polar vortex|atmospheric river|nor'?easter|lake effect|"
                         r"championships?|title game|national finals|nfr|rodeos?|bull riding|heisman|transfer portal|"
                         r"college football|college basketball|cfp|world series|stanley cup|march madness|nfl|nba|mlb|nhl|"
                         r"wnba|ncaa|nascar|grand prix|formula 1|ufc)\b")
# 1.10: не ранний тренд — смерть человека («rip marlon»), ошибки приложений («error code 267»), казни и похороны
NOT_EARLY_TERMS = re.compile(r"(?i)(^rip\b|\berror codes?\b|\bexecution|\bfiring squad\b|\bobituar|\bfuneral\b)")


def _one_letter_apart(a, b):
    """1.10: слова отличаются ровно одной буквой — заменой, лишней или пропущенной («villa» и «gilla»)."""
    la, lb = len(a), len(b)
    if abs(la - lb) > 1 or a == b:
        return a == b
    if la == lb:
        return sum(1 for x, y in zip(a, b) if x != y) == 1
    if la > lb:
        a, b, la = b, a, lb
    i = 0
    while i < la and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def fz_in(w, words):
    """1.10: слово есть среди слов — или есть слово с опечаткой в одну букву (только слова от 5 букв, не числа)."""
    if w in words:
        return True
    if len(w) < 5 or w.isdigit():
        return False
    return any(len(x) >= 5 and not x.isdigit() and _one_letter_apart(w, x) for x in words)


# «what is the new star wars movie going to be about», «what is hunting wives about» — о чём фильм или сериал, не тренд
PLOT_Q = re.compile(r"(?i)^what(?: is|'s) .{2,60} about(?: on \w+)?$")
TRENDISH = re.compile(r"(?i)\b(trend|meme|challenge|incident|lore|rumou?r|hoax|conspiracy|theory|controversy|drama|tiktok|viral)\b")


def story_junk(q, fam=""):
    """1.9: фраза не годится в сюжет (запреты, здоровье, бытовое, покупки, расписания, спорт, деньги, вопросы о людях…)."""
    if fam == "real" and not real_question(q):
        return True
    if PLOT_Q.match(q) and not TRENDISH.search(q):
        return True
    return bool(BLOCK.search(q) or HEALTH.search(q) or STORY_SKIP.search(q) or STORY_SKIP2.search(q) or JARGON.search(q)
                or Q_SKIP.search(q) or GAME_HOWTO.search(q) or STORY_SKIP3.search(q))


FAM_NAME = {"slang": "what does …", "trend": "what is …", "saying": "why is everyone …", "tiktok": "tiktok …",
            "real": "is the … real", "seed": "самое короткое начало", "youtube": "YouTube"}


def prefix_family():
    d = {p: f for p, f in build_prefixes()}
    return d


def story_clusters(st, health, pages, extra, qgroups):
    """1.8: «Сам ищет, Claude решает и пишет». Все НОВЫЕ подсказки (появились за неделю и держатся) группирует по предмету —
    по общему редкому слову («jupiter») или двум общим словам («fortnite … ending»). У сюжета считает: сколько вариантов,
    сколько прибавилось за сутки, в скольких видах запросов он есть (what is / why is everyone / tiktok / YouTube / is the … real),
    были ли такие запросы раньше. Так выглядел Jupiter Incident в первые часы: два вида запросов сразу, потом 12 вариантов."""
    fam_of = prefix_family()
    STORY_INFO.clear()
    fresh = []
    for q, r in st["phrases"].items():
        if not (phrase_is_fresh(r) and days_ago(r[1]) <= 2):
            continue
        if story_junk(q, fam_of.get(str(r[4]), "")):
            continue
        w = {x for x in sig_words(q) if x not in STORY_STOP}
        if w:
            fresh.append((q, r, w))
    if not fresh:
        health.ok("stories", 0, "новых подсказок нет")
        return []
    fresh_q = set(q for q, r, w in fresh)
    df, old_ix = {}, {}
    for i, q in enumerate(st["phrases"]):
        ws = sig_words(q)
        for x in ws:
            df[x] = df.get(x, 0) + 1
            if q not in fresh_q:
                old_ix.setdefault(x, set()).add(i)
    # Каждая фраза — к своему самому РЕДКОМУ слову («jupiter»): варианты одного сюжета сходятся, а частые слова («world»,
    # «oldest») не склеивают всё подряд. Если и самое редкое слово частое — ключ из двух самых редких слов.
    groups = {}
    for q, r, w in fresh:
        ws = sorted([x for x in w if not x.isdigit()], key=lambda x: (df.get(x, 0), -len(x))) or sorted(w)
        key = ws[0] if (len(ws) == 1 or df.get(ws[0], 0) <= STORY_ANCHOR_MAX) else " ".join(sorted(ws[:2]))
        groups.setdefault(key, []).append((q, r, w))
    # «what is the november 17 blackout» (ключ blackout) и «why is everyone afraid of nov 17» (ключ 17) — один сюжет:
    # группу, где КАЖДАЯ фраза содержит ключ большей группы, вливаем в неё
    for k in sorted(groups, key=lambda k: len(groups[k])):
        items = groups.get(k)
        if not items:
            continue
        best = None
        for k2, items2 in groups.items():
            if k2 == k or " " in k2 or len(items2) < len(items) or df.get(k2, 0) > STORY_ANCHOR_MAX:
                continue
            if all(k2 in w for q, r, w in items) and (best is None or len(items2) > len(groups[best])):
                best = k2
        if best:
            groups[best].extend(groups.pop(k))

    now = now_utc()
    day_ago = (now - timedelta(hours=20)).isoformat(timespec="seconds")
    kym_titles = [(u, sig_words(t)) for u, t in (extra.get("kym") or {}).items()]
    out = []
    for gkey, items in groups.items():
        cnt = {}
        for q, r, w in items:
            for x in w:
                cnt[x] = cnt.get(x, 0) + 1
        core = sorted([x for x, c in cnt.items() if c * 2 >= len(items)], key=lambda x: (df.get(x, 0), -len(x)))
        if not core:
            core = sorted(cnt, key=lambda x: (-cnt[x], df.get(x, 0)))[:1]
        anchor = gkey.split()[0] if " " not in gkey else sorted(gkey.split(), key=lambda x: df.get(x, 0))[0]
        core2 = set(gkey.split()) if " " in gkey else ({anchor} | set(x for x in core[:2] if x != anchor))
        nv = len(items)
        first = min(r[0] for q, r, w in items)
        fams = set()
        for q, r, w in items:
            pk = str(r[4])
            fams.add("youtube" if pk.startswith("yt:") else fam_of.get(pk, "trend"))
        # были ли такие запросы раньше (за 60 дней): «what is jupiter» про планету — да, «jupiter incident» — нет
        olds = None
        for x in core2:
            s_ = old_ix.get(x, set())
            olds = set(s_) if olds is None else olds & s_
        old_n = len(olds or ())
        novelty = nv / float(nv + old_n)
        # рост: сколько вариантов было сутки назад (по прошлым проходам радара)
        h = st["stories"].get(gkey)
        if h is None:
            h = st["stories"][gkey] = {"first": now_iso(), "hist": []}
        prev = None
        for t, k in h["hist"]:
            if t <= day_ago:
                prev = k
        growth = (nv - prev) if prev is not None else sum(1 for q, r, w in items if days_ago(r[0]) <= 1)
        h["hist"] = (h["hist"] + [[now_iso(), nv]])[-14:]
        h["last"] = now_iso()

        pts, why = 1.5 * min(nv, 15), ["вариантов запроса: %d" % nv]
        # 1.9: разные темы под одним словом («car»: «steal cars in gta6» + «car seat law in california») — не один сюжет.
        # Фраза «своя», если кроме ключа в ней нет редких слов или хоть одно редкое слово есть и в другой фразе группы.
        kw = set(gkey.split())
        extras = [set(x for x in sig_words(q) if x not in kw and x not in STORY_STOP and df.get(x, 0) <= STORY_ANCHOR_MAX)
                  for q, r, w in items]
        lone = sum(1 for i, e in enumerate(extras) if e and not any(e & extras[j] for j in range(len(extras)) if j != i))
        mixed = nv >= 2 and lone * 2 > nv
        if mixed:
            pts -= 6
            why.append("под одним словом «%s» разные темы — это не один сюжет" % anchor)
        if growth >= 2:
            pts += 2 * min(growth, 8)
            why.append("за сутки +%d" % growth)
        if len(fams) >= 2:
            pts += 4 * min(len(fams) - 1, 3)
            why.append("в разных видах запросов: " + ", ".join(FAM_NAME.get(f, f) for f in sorted(fams)))
        if "seed" in fams:
            pts += 5
            why.append("в подсказках на самое короткое начало — запросов очень много")
        if "tiktok" in fams:
            pts += 3
            why.append("ищут вместе с TikTok")
        if "youtube" in fams:
            pts += 2
            why.append("есть в подсказках YouTube")
        if "real" in fams:
            pts += 2
            why.append("проверяют, правда ли это («is the … real»)")
        if old_n == 0:
            pts += 2
            why.append("раньше таких запросов не было")
        elif novelty < 0.3:
            pts -= 6
            why.append("тема давняя: старых запросов %d" % old_n)
        if days_ago(first) >= 4 and growth <= 0:
            pts -= 3
            why.append("не растёт")
        d = {"subject": "", "key": gkey, "core": core[:3], "n": nv, "growth": growth, "families": sorted(fams),
             "first_seen": first, "fresh": days_ago(first) <= 2, "old_queries": old_n}
        for g in qgroups or []:
            gw = set(g.get("key", "").split()) | sig_words(g.get("subject", ""))
            if anchor in gw:
                pts += 5
                why.append("растёт и в Google Trends: «%s» ×%d" % (g.get("subject", ""), g.get("n", 0)))
                d["trends"] = g.get("subject", "")
                break
        for u, tw in kym_titles:
            if anchor in tw and (len(core2) == 1 or core2 <= tw):
                d["kym"] = u
                why.append("уже есть в Know Your Meme")
                break
        for slug, sw, aw in pages or []:
            # 1.10: с опечаткой в одну букву тоже («greeter in villa» — наша страница про Greeter in Gilla)
            if fz_in(anchor, sw) and (len(core2) == 1 or all(fz_in(x, aw) for x in core2)):
                d["covered"] = slug
                why.insert(0, "уже есть наша страница: /x/" + slug)
                break
        # high — только если сюжет растёт прямо сейчас (прибавились варианты за сутки или он появился вчера-сегодня сразу в
        # нескольких вариантах): иначе это просто давно известная тема с новыми формулировками
        rising = growth >= 2 or (days_ago(first) <= 1 and nv >= 2)
        d["potential"] = "high" if pts >= 14 and novelty >= 0.3 and rising and not mixed else ("medium" if pts >= 8 else "low")
        if mixed:
            d["mixed"] = True
        d["points"] = round(pts, 1)
        d["why"] = why
        ex = sorted(items, key=lambda z: (z[1][0], -len(z[0])), reverse=True)
        full = [q for q, r, w in items if core2 <= w] or [q for q, r, w in items]
        d["subject"] = sorted(full, key=lambda q: (not re.match(r"(?i)(what|why|is|who|how|did)\b", q), len(q)))[0]
        STORY_INFO[gkey] = {"anchor": anchor, "core": set(core2), "vocab": set().union(*(sig_words(q) for q, r, w in items))}
        d["examples"] = [q for q, r, w in ex[:8]]
        out.append(d)
    cut = (now - timedelta(days=10)).isoformat(timespec="seconds")
    st["stories"] = {k: v for k, v in st["stories"].items() if v.get("last", v.get("first", "")) >= cut}
    rank = {"high": 0, "medium": 1, "low": 2}
    out.sort(key=lambda d: (rank[d["potential"]], bool(d.get("covered")), -d["points"]))
    hi = sum(1 for d in out if d["potential"] == "high")
    health.ok("stories", len(out), "из %d новых подсказок; сильных (high): %d" % (len(fresh), hi))
    return out[:STORY_TOP]


STORY_INFO = {}


def link_stories(cands, stories):
    """1.8: кандидат — часть сильного сюжета («jupiter 2011», «jupiter incident» -> сюжет «jupiter»): отмечаем и поднимаем.
    Кандидат из одного слова («kings») к сюжету из двух («king tides») не цепляем; остальные слова кандидата должны быть в сюжете."""
    strong = [s for s in stories if s["potential"] in ("high", "medium")]
    for c in cands:
        tw = sig_words(c["term"])
        for s in strong:
            info = STORY_INFO.get(s["key"])
            if not info or info["anchor"] not in tw:
                continue
            rest = tw - {info["anchor"]}
            if (not rest and len(info["core"]) > 1) or not rest <= info["vocab"]:
                continue
            c["story"] = s["subject"]
            if s["potential"] == "high":
                c["score"] = round(c["score"] + 3, 1)
                c["why"] = ["часть растущего сюжета «%s» (вариантов %d)" % (s["subject"], s["n"])] + c["why"]
            break


def make_pack(st, health, started):
    extra = {"ud": ud_wotd(health), "kym": kym(health), "trends": google_trends(health), "bsky": bluesky(health)}
    cands = build_candidates(st, extra)
    skipped = sum(1 for c in cands if c["blocked"])
    cands = [c for c in cands if not c["blocked"]]
    for c in cands:
        score(c, st["sweeps"], st.get("baseline_day", ""))
    cands.sort(key=lambda c: -c["score"])
    enrich(cands, st, health)
    for c in cands:
        score(c, st["sweeps"], st.get("baseline_day", ""))
    cands.sort(key=lambda c: -c["score"])
    pages = our_pages(health)
    mark_covered_and_same(cands, pages)
    try:
        qgroups = question_clusters(st, health, pages)
    except Exception as e:                      # новая часть не должна ронять весь проход
        health.fail("question_groups", "ошибка: %s" % str(e)[:120])
        qgroups = []
    try:
        stories = story_clusters(st, health, pages, extra, qgroups)
        link_stories(cands, stories)
    except Exception as e:                      # 1.8: новая часть не должна ронять весь проход
        health.fail("stories", "ошибка: %s" % str(e)[:120])
        log(traceback.format_exc()[-600:])
        stories = []
    cands.sort(key=lambda c: -c["score"])
    try:
        kn = kym_new(st, extra, pages, health)          # 1.10: новые записи Know Your Meme, которые уже ищут в Google
    except Exception as e:                              # новая часть не должна ронять весь проход
        health.fail("kym_new", "ошибка: %s" % str(e)[:120])
        log(traceback.format_exc()[-600:])
        kn = []
    kc = kym_candidates(kn, cands[0]["score"] if cands else 10.0)

    def slim(c):
        sg = sorted(c["suggest"], key=lambda x: (not x["new"], x["first"]), reverse=False)
        d = {"term": c["term"], "kind": c["kind"], "score": c["score"], "layers": sorted(c["layers"]), "why": c["why"],
             "first_seen": c["first_seen"], "days_seen": c["days_seen"],
             "suggest": [{"q": x["q"], "first": x["first"], "new": x["new"]} for x in sg[:8]],
             "reddit": sorted(c["reddit"], key=lambda p: p.get("at", ""), reverse=True)[:5]}
        if c.get("marks"):
            d["marks"] = sorted(c["marks"])
        if c.get("early"):
            d["early"] = True
        for k in ("covered", "same_as", "story", "ud", "ud_wotd", "kym", "trends", "bluesky", "wiki", "serp", "big", "comments"):
            if c.get(k):
                d[k] = c[k]
        return d

    used = set(p["url"] for c in cands[:MAX_CANDIDATES] for p in c["reddit"])
    loose = [p for p in st["posts"].values() if p["url"] not in used and EXPLAIN_TITLE.search(p["t"]) and not BLOCK.search(p["t"])]
    loose.sort(key=lambda p: p.get("at", ""), reverse=True)
    fam_of = prefix_family()
    newp = [(q, r) for q, r in st["phrases"].items() if phrase_is_fresh(r) and days_ago(r[1]) <= 2 and not BLOCK.search(q)
            and not HEALTH.search(q) and not re.search(r"(?i)\b(score|net worth|weather|price of|stock price|in math|zodiac)\b", q)
            and not (fam_of.get(str(r[4])) == "real" and not real_question(q))          # 1.9
            and not STORY_SKIP3.search(q)]                                               # 1.10: погода и спорт
    newp.sort(key=lambda z: (z[1][0], z[1][2]), reverse=True)
    return {"made": now_iso(), "version": VERSION,
            "run": {"started": started, "minutes": round((time.time() - T0[0]) / 60, 1), "sweeps": st["sweeps"],
                    "last_sweep": st["last_sweep"], "phrases_known": len(st["phrases"]), "posts_known": len(st["posts"]),
                    "candidates_total": len(cands), "skipped_by_rules": skipped,
                    "note": ("Первый обход: «новые подсказки» появятся со второго дня, пока оценка по остальным этажам."
                             if st["sweeps"] < 2 else "")},
            "health": dict(health),
            "early": ([c["term"] for c in kc] + [c["term"] for c in cands if c.get("early")])[:15],
            "hot": [s["subject"] for s in stories if s["potential"] == "high" and not s.get("covered")][:10],
            "stories": stories,
            "question_groups": qgroups,
            "candidates": kc + [slim(c) for c in cands[:MAX_CANDIDATES]],
            "kym_new": kn,                                  # 1.10: все новые записи KYM этого прохода (suggest пустой — пока не ищут)
            "reddit_questions": [{"t": p["t"][:200], "sub": p.get("sub", ""), "url": p["url"], "at": p.get("at", "")} for p in loose[:120]],
            "new_phrases": [{"q": q, "first": r[0], "days": r[2],
                             "fam": "youtube" if str(r[4]).startswith("yt:") else fam_of.get(str(r[4]), "")} for q, r in newp[:250]]}


T0 = [time.time()]


def write_top(pack):
    try:
        with open(TOP_TXT, "w", encoding="utf-8") as f:
            f.write("Радар трендов %s — лучшие кандидаты (%s)\n\n" % (VERSION, pack["made"][:16].replace("T", " ")))
            if pack.get("stories"):
                f.write("Сюжеты (новые запросы по одному предмету; high — похоже, выстрелит):\n")
                for s in pack["stories"][:12]:
                    f.write("  %-6s %-40s вариантов %2d, за сутки %+d%s\n" % (
                        s["potential"], s["subject"][:40], s["n"], s["growth"],
                        ("  уже есть: " + s["covered"]) if s.get("covered") else ""))
                f.write("\n")
            for i, c in enumerate(pack["candidates"][:40], 1):
                f.write("%2d. %-28s оценка %5.1f  [%s]\n      %s\n" % (i, c["term"], c["score"], c["kind"], "; ".join(c["why"])))
            if pack.get("question_groups"):
                f.write("\nГруппы одинаковых вопросов (Google Trends):\n")
                for g in pack["question_groups"][:15]:
                    f.write("  %-32s вариантов %3d%s%s\n" % (g["subject"], g["n"], "  НОВАЯ" if g.get("fresh") else "",
                                                            ("  уже есть: " + g["covered"]) if g.get("covered") else ""))
            if pack.get("kym_new"):
                f.write("\nНовые записи Know Your Meme (* — уже ищут в Google):\n")
                for r in pack["kym_new"]:
                    f.write("  %s %-40s %s\n" % ("*" if r["suggest"] else " ", r["term"][:40], r["url"]))
            f.write("\nИсточники:\n")
            for k, v in pack["health"].items():
                f.write("  %-16s %s\n" % (k, ("да, %s" % v["n"]) if v["ok"] else ("НЕТ: " + v.get("err", ""))))
    except Exception:
        pass


def token():
    """Ключ GitHub из файла token (тот же, что у сборщика). Нет файла или в нём не ключ — пустая строка."""
    names = [n for n in os.listdir(HERE) if n.lower().startswith("token")]
    if not names:
        return ""
    tok = re.sub(r"\s+", "", open(os.path.join(HERE, names[0]), encoding="utf-8-sig").read())
    return tok if tok.startswith(("github_pat_", "ghp_")) else ""


def upload(pack):
    tok = token()
    if not tok:
        log("Отправка: не нашёл ключ GitHub в файле token в этой папке — скопируй файл сюда из папки сборщика трендов.")
        return False
    if put_file(HOME_REPO, pack, tok, "в закрытую папку"):
        return True
    log("Отправка: в закрытую папку не получилось — отправляю по-старому, в папку сайта.")
    return put_file(REPO, pack, tok, "на сайт")


def put_file(repo, pack, tok, where):
    url = "https://api.github.com/repos/%s/contents/%s" % (repo, REPO_PATH)
    hdr = {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json", "User-Agent": "trendrundown-radar"}
    body = json.dumps(pack, ensure_ascii=False).encode("utf-8")
    for attempt in range(4):
        try:
            sha = None
            try:
                with opener().open(urllib.request.Request(url + "?ref=main", headers=hdr), timeout=60) as r:
                    sha = json.loads(r.read().decode("utf-8")).get("sha")
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
            payload = {"message": "trend radar %s" % datetime.now().strftime("%Y%m%d_%H%M"),
                       "content": base64.b64encode(body).decode(), "branch": "main",
                       "committer": {"name": "trendrundown-laptop", "email": "laptop@trendrundown.com"}}
            if sha:
                payload["sha"] = sha
            req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="PUT",
                                         headers=dict(hdr, **{"Content-Type": "application/json"}))
            with opener().open(req, timeout=90) as r:
                r.read()
            log("Отправлено %s (laptop/radar.json, %d КБ)." % (where, len(body) // 1024))
            return True
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                log("Отправка %s: ключ не подходит (ошибка %s)." % (where, e.code))
                return False
            time.sleep(15)                   # 409 — папка в эту секунду сама обновлялась, пробуем ещё
        except Exception as e:
            log("Отправка %s: %s" % (where, str(e)[:120]))
            time.sleep(20)
    return False


RAW_URL = "https://raw.githubusercontent.com/%s/main/tools/trend_radar/trend_radar.py" % REPO


def self_update():
    """Если на сайте лежит более новая версия программы — скачивает её и перезапускается. Ничего настраивать не нужно."""
    code, tok = "", token()
    if tok:                                  # сначала — закрытая папка (там новые версии), потом старое место
        try:
            req = urllib.request.Request("https://api.github.com/repos/%s/contents/tools/trend_radar/trend_radar.py?ref=main" % HOME_REPO,
                                         headers={"Authorization": "Bearer " + tok, "Accept": "application/vnd.github.raw+json",
                                                  "User-Agent": "trendrundown-radar"})
            with opener().open(req, timeout=60) as r:
                code = r.read().decode("utf-8")
        except Exception as e:
            log("Проверка обновления: закрытая папка не открылась (%s)." % str(e)[:60])
    if not code:
        try:
            code = fetch(RAW_URL + "?t=%d" % int(time.time()), tries=2, accept="text/plain")
        except Exception as e:
            log("Проверка обновления: не получилось (%s) — работаю на текущей версии." % str(e)[:80])
            return
    m = re.search(r'^VERSION = "([\d.]+)"', code, re.M)
    if not m or "def main()" not in code:
        return
    new = tuple(int(x) for x in m.group(1).split("."))
    cur = tuple(int(x) for x in VERSION.split("."))
    if new <= cur:
        return
    try:
        compile(code, "trend_radar.py", "exec")
    except SyntaxError:
        log("Новая версия %s повреждена — пропускаю." % m.group(1))
        return
    me = os.path.abspath(__file__)
    try:
        os.replace(me, me + ".old")
    except Exception:
        pass
    with open(me, "w", encoding="utf-8") as f:
        f.write(code)
    log("Обновился до версии %s, перезапускаюсь..." % m.group(1))
    os.execv(sys.executable, [sys.executable, me] + sys.argv[1:])


def cycle(st):
    T0[0] = time.time()
    started = now_iso()
    health = Health()
    log("Начинаю проход. Смотрю Reddit и Mastodon...")
    collect_reddit(st, health)
    collect_mastodon(st, health)
    save_state(st)
    need_sweep = QUICK or not st["last_sweep"] or st.get("cursor") or \
        (now_utc() - datetime.fromisoformat(st["last_sweep"])).total_seconds() >= SWEEP_HOURS * 3600
    if need_sweep:
        sweep_suggest(st, health)
        save_state(st)
    else:
        health["google_suggest"] = {"ok": True, "n": 0, "note": "полный обход уже был (%s)" % st["last_sweep"][:16]}
        sweep_suggest(st, health, fast=True)
        save_state(st)
    log("Свожу этажи вместе и проверяю лучших...")
    pack = make_pack(st, health, started)
    cut = (now_utc() - timedelta(days=KEEP_PHRASE_DAYS)).strftime("%Y-%m-%d")
    st["phrases"] = {q: r for q, r in st["phrases"].items() if r[1] >= cut}
    st["terms"] = {k: h for k, h in st["terms"].items() if h["last"] >= cut}
    save_state(st)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(pack, f, ensure_ascii=False, indent=1)
    write_top(pack)
    top = pack["candidates"][:8]
    log("Готово за %.0f мин. Кандидатов %d. Лучшие: %s" % (pack["run"]["minutes"], pack["run"]["candidates_total"],
                                                         " | ".join("%s (%.0f)" % (c["term"], c["score"]) for c in top)))
    bad = [k for k, v in health.items() if not v["ok"]]
    if bad:
        log("Не ответили источники: " + ", ".join(bad) + " — остальные работают, это не страшно.")
    if not NO_UPLOAD:
        upload(pack)
    return pack


def keep_awake():
    try:
        import ctypes
        if ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001):
            log("Сон компьютера отключён, пока открыто это окно.")
    except Exception:
        pass


def main():
    keep_awake()
    log("Радар трендов %s запущен. Окно не закрывай: проход каждые %d ч, первый займёт около 40–50 минут." % (VERSION, CYCLE_HOURS))
    st = load_state()
    while True:
        start = time.time()
        if not QUICK:
            self_update()
        try:
            cycle(st)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            log("ОШИБКА: " + str(e)[:300])
            try:
                with open(LOG, "a", encoding="utf-8") as f:
                    f.write(traceback.format_exc() + "\n")
            except Exception:
                pass
            try:
                save_state(st)
            except Exception:
                pass
        if ONCE:
            break
        rest = max(900, CYCLE_HOURS * 3600 - (time.time() - start))
        log("Следующий проход в %s." % (datetime.now() + timedelta(seconds=rest)).strftime("%H:%M"))
        time.sleep(rest)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
