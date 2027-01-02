# -*- coding: utf-8 -*-
"""
TrendRundown — генератор сайта трендов США.
Каждые 30 минут: берёт тренды Google (США) + свежие новости по каждой теме из Google News,
копит историю и строит готовый статический сайт в папке site/.
Нужен только Python 3.11 (сертификаты certifi ставятся сами).

Запуск: двойной щелчок. Один проход — RUN_ONCE = True, работать постоянно — False.
Посмотреть результат: открыть site/index.html в Chrome.
"""

# ====== НАСТРОЙКИ ======
SITE_NAME = "TrendRundown"
SITE_URL = "https://trendrundown.com"
TAGLINE = "Why it's trending — the short version"
GA_ID = "G-F166MQDSTT"                 # код Google Analytics (G-XXXXXXX), когда появится
# --- Реклама Google AdSense. Пока ADSENSE_CLIENT пустой — рекламы на сайте нет. ---
ADSENSE_CLIENT = "ca-pub-8060766747904555"        # ваш код издателя из AdSense, вида "ca-pub-1234567890123456"
# 24.12 (решение владельца): рекламу включаем ТОЛЬКО вместе с окном согласия для Европы (AdSense → Privacy & messaging →
# European regulations; окно должно закрывать и рекламу, и счётчик Google Analytics). Пока окна нет — False, и блоки не выводятся,
# даже если вписать номера. Автоматическую рекламу (Auto ads) в кабинете AdSense до этого тоже не включать.
EU_CONSENT_READY = False
AD_SLOTS = {               # номера рекламных блоков (data-ad-slot) из AdSense → Реклама → По рекламным блокам
    "in_article": "",      # страница темы: после первого абзаца сводки (тип «В статье»)
    "middle": "",          # страница темы: между «Trend data» и заголовками (тип «Медийная», адаптивный)
    "multiplex": "",       # страница темы: внизу, перед «Also trending» (тип «Мультиплекс»)
    "sidebar": "",         # страница темы на компьютере: справа, прилипает (тип «Медийная», 300x600)
    "home": "",            # главная: после главного тренда и между разделами (тип «Медийная»)
}
# Полоса внизу экрана на телефоне включается в AdSense: Реклама → Автоматическая реклама → «Якорные объявления».
CONTACT_EMAIL = "hello@trendrundown.com"
# издатель для разметки schema.org — с логотипом (иконка сайта), как требует Google для статей
PUBLISHER_LD = {"@type": "Organization", "name": "TrendRundown", "url": "https://trendrundown.com",
                "logo": {"@type": "ImageObject", "url": "https://trendrundown.com/icon-512.png", "width": 512, "height": 512}}


def crumbs_ld(*items):
    """Хлебные крошки для Google: [(название, адрес), ...]."""
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n_, "item": u_} for i, (n_, u_) in enumerate(items)]}
GEO = "US"
RUN_ONCE = True            # True — один проход и выход; False — обновлять каждые INTERVAL_MIN минут
INTERVAL_MIN = 15           # чем раньше страница появилась, тем больше трафика из Google
HOLD_HOURS = 24             # сколько часов тема держится на главной после выхода из трендов
HALF_LIFE_H = 6             # вес темы на главной падает вдвое каждые 6 часов после выхода из трендов
MAX_NEWS_QUERIES = 25      # сколько тем за проход дополнять новостями из Google News
KEEP_DAYS = 120            # сколько дней хранить архив
AI_MODEL = "claude-haiku-5-5"   # модель для сводок
AI_PER_RUN = 15            # сколько сводок писать за проход (экономия)
CATS = {                   # разделы сайта: тема попадает в один из них (решает ИИ)
    "sports": "Sports", "entertainment": "Entertainment", "politics": "Politics", "business": "Business & Money",
    "tech": "Tech & Science", "world": "World", "lifestyle": "Lifestyle", "other": "More news",
}
ONLY_WITH_SUMMARY = True  # публиковать только темы со сводкой ИИ (защита от санкций Google за «массовый контент»)
AUTO_EXPLAIN = False       # 11.11: автоматические пояснения выключены (287 страниц → 8 кликов за 28 дней, тянули сайт вниз)
AUDIO_ON = True            # 24.12: озвучка снова включена (решение владельца): пять женских голосов вразброс; была выключена 11.11
MAX_NEW_PER_DAY = 4        # сколько новых тем в сутки (по времени США) получают сводку и попадают на сайт — самые крупные
EXPLAIN = True             # объяснения: что люди начнут гуглить после новости (термины, законы, места, малоизвестные люди)
MAX_EXPLAINERS_PER_DAY = 10   # сколько новых объяснений в сутки
TREND_EXPLAIN_PER_RUN = 4     # пояснения о трендах, по которым новость не писалась (лимит новостей) — сколько за проход
EXPLAINERS_PER_TOPIC = 3      # не больше стольких объяснений из одной новости (включая пояснение о самом запросе)
MIN_FULL_ARTICLES = 2      # писать сводку, только если хотя бы столько статей удалось прочитать целиком (не одни заголовки)
MIN_OUTLETS = 3            # и только если о теме написали хотя бы столько разных изданий — качество, а не количество
DIG = True                 # «копать»: ИИ сам ищет в интернете предысторию и скрытую причину тренда
DIG_PER_DAY = 0            # для скольких самых крупных новых тем в сутки (поиск стоит денег: ~10-15 центов за тему)
DIG_SEARCHES = 8           # сколько поисковых запросов ИИ может сделать на одну тему
DIG_MODEL = AI_MODEL       # модель для расследования
RULES_V = 9                # версия правил для текстов; старые сводки переписываются постепенно
REWRITE_PER_RUN = 8        # сколько старых сводок переписывать за запуск
AI_REVIEW = True           # второй ИИ-«редактор» проверяет каждую сводку и объяснение перед публикацией и снимает плохие
INDEXNOW = True            # мгновенно сообщать Bing/Yahoo/DuckDuckGo о новых страницах
KEY_FILE = "anthropic_key.txt"  # файл с ключом API рядом с программой; нет файла — сайт работает без сводок
BLOCK_FILE = "blocklist.txt"    # ваши запреты: по одному слову/теме на строку — такие темы не публикуются и удаляются
STRICT_SOURCES = True      # True — только проверенные издания из списка TRUSTED
# =======================

import os, sys, re, json, ssl, time, html, math, subprocess, urllib.request, urllib.parse, urllib.error, base64, io, hashlib
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "topics.json")
OUT = os.path.join(HERE, "site")
LOG = os.path.join(HERE, "site_log.txt")
NS = {"ht": "https://trends.google.com/trending/rss"}


# ---------- сеть ----------
def make_ssl():
    try:
        import certifi
    except ImportError:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "certifi"])
            import certifi
        except Exception:
            certifi = None
    return ssl.create_default_context(cafile=certifi.where()) if certifi else ssl._create_unverified_context()


CTX = make_ssl()


def ensure_pillow():
    try:
        import PIL  # noqa
        return True
    except ImportError:
        try:
            print("Устанавливаю Pillow для картинок...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", "Pillow"])
            return True
        except Exception:
            return False


HAS_PIL = ensure_pillow()


def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"TrendRundownBot/1.0 ({SITE_URL}; {CONTACT_EMAIL})"})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read()


def log(msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S}  {msg}"
    print(line)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ---------- время США (Eastern), без внешних библиотек ----------
def _nth_sunday(year, month, n):
    d = datetime(year, month, 1)
    first = d + timedelta(days=(6 - d.weekday()) % 7)
    return first + timedelta(weeks=n - 1)


def to_et(dt_utc):
    y = dt_utc.year
    start = _nth_sunday(y, 3, 2).replace(hour=7, tzinfo=timezone.utc)    # 2:00 EST = 7:00 UTC
    end = _nth_sunday(y, 11, 1).replace(hour=6, tzinfo=timezone.utc)     # 2:00 EDT = 6:00 UTC
    dst = start <= dt_utc < end
    return dt_utc + timedelta(hours=-4 if dst else -5), ("EDT" if dst else "EST")


def fmt_et(iso, with_date=True):
    dt, z = to_et(datetime.fromisoformat(iso))
    t = dt.strftime("%I:%M %p").lstrip("0")
    return f"{dt.strftime('%b')} {dt.day}, {t} {z}" if with_date else f"{t} {z}"


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


# ---------- фильтр запрещённого ----------
# Темы и заголовки с такими словами не публикуются (закон + правила рекламы Google).
BLOCK_PATTERNS = [
    # взрослый контент
    r"porn", r"\bxxx\b", r"onlyfans", r"\bfansly\b", r"\bnude\w*", r"\btopless\b", r"\bexplicit (photos?|video|content|scene)",
    r"\bsex (scene|video|clip|act)", r"\bsexual(ly)? explicit", r"\berotic", r"\bstrip ?(club|per|tease)", r"\bfetish",
    r"\blingerie (photo|pic)", r"\bplayboy\b", r"\bcam ?girl", r"\bxvideos\b", r"\bpornhub\b", r"\bsextortion\b", r"\bnudes?\b", r"\bnaked\b", r"sex ?tape", r"\bescort", r"hentai", r"\bnsfw\b", r"\bleaked (photos|video|pics)",
    # наркотики (продажа/употребление), оружие
    r"buy (weed|cocaine|meth|fentanyl|drugs)", r"how to (make|cook) (meth|drugs|bomb|explosive)", r"\bdark ?web\b", r"ghost gun", r"3d[- ]printed gun",
    # экстремизм, терроризм, призывы
    r"\bisis\b propaganda", r"jihad(i)? recruit", r"manifesto", r"\bbeheading video", r"execution video", r"shooting (video|footage|livestream)",
    # суицид и самоповреждение (как инструкции/видео)
    r"suicide (method|video|note)", r"how to (kill|hurt) (yourself|myself)", r"self[- ]harm (video|method)",
    # азартные игры и мошенничество
    r"\bcasino bonus", r"free spins", r"betting tips", r"crypto giveaway", r"\bhack(ed)? account", r"\bcheat codes? generator",
    # насилие над детьми и пр.
    r"\bminor(s)? (nude|sexual)", r"\bchild (abuse|porn)",
    r"\bgoon(ing|er|ers)?\b", r"\bgyatt\b", r"\bthirst trap",
    # ПРАВИЛО ВЛАДЕЛЬЦА: никакой религии (ни одной), ни в темах, ни в пояснениях
    r"\breligio", r"\bgods?\b", r"\bjesus\b", r"\ballah\b", r"\bjehovah", r"\bbible", r"\bbiblical", r"\bqur'?an\b",
    r"\bkoran\b", r"\btorah\b", r"\bgospel", r"(?<!eric )\bchurch(es)?\b", r"\bmosques?\b", r"\bsynagogue", r"\bpope\b",
    r"\bvatican", r"\bcatholic", r"\bevangelical", r"\bchristianity\b", r"\bchristians\b", r"\bislam", r"\bmuslims?\b",
    r"\bjudaism\b", r"\bjews?\b", r"\bjewish\b", r"\bhindu", r"\bbuddhis", r"\bsikh", r"\bmormon", r"\bscientolog",
    r"\batheis", r"\bsatan", r"\bpastor\b", r"\bpriests?\b", r"\brabbi", r"\bimam\b", r"\bprophet", r"\bprayers?\b",
    r"\bramadan\b", r"\beid\b", r"\byom kippur", r"\brosh hashanah", r"\bhanukk?ah", r"\bpassover\b", r"\bdiwali\b",
    r"\bkali puja", r"\beaster\b(?! eggs?)", r"\blent\b(?= season)", r"\bholy\b", r"\bsaint (of|day)\b", r"\bheresy",
    # ПРАВИЛО ВЛАДЕЛЬЦА: никаких незаконных вещей — наркотики, пиратство, взлом, подделки, оружие своими руками
    r"\bcocaine\b", r"\bheroin\b", r"\bfentanyl\b", r"\bmeth(amphetamine)?\b", r"\bmdma\b", r"\becstasy pills?\b",
    r"\blsd\b", r"\bpsilocybin", r"magic mushroom", r"\bmarijuana\b", r"\bcannabis\b", r"\bweed\b(?! killer)", r"\bthc\b",
    r"\bkratom\b", r"\bdrug (dealer|deal|smuggling|cartel)", r"\btorrents?\b", r"pirate ?bay", r"\bpirated\b",
    r"\b(watch|stream) .{0,30}\bfree online\b", r"\b(123|f)movies\b", r"\bcracked (software|apk|game)", r"\bkeygen\b",
    r"\bhow to hack\b", r"\bfake ids?\b", r"\bcounterfeit", r"\bmoney laundering how",
]
_BLOCK_RE = re.compile("|".join(BLOCK_PATTERNS), re.I)

# Проверенные издания (по названию или домену). Местные ТВ-станции США (KTLA, WUSA9 и т.п.) пропускаются по позывным.
TRUSTED = {"associated press", "ap news", "reuters", "cnn", "nbc news", "cbs news", "abc news", "fox news", "npr", "pbs",
           "the new york times", "new york times", "the washington post", "washington post", "the wall street journal",
           "wall street journal", "usa today", "los angeles times", "chicago tribune", "the boston globe", "politico",
           "the hill", "axios", "bloomberg", "cnbc", "fortune", "forbes", "business insider", "the guardian", "bbc",
           "time", "newsweek", "the atlantic", "vox", "nbc sports", "espn", "cbs sports", "yahoo sports", "yahoo news",
           "yahoo finance", "the athletic", "sports illustrated", "fox sports", "nfl.com", "nba.com", "mlb.com",
           "people", "variety", "the hollywood reporter", "deadline", "rolling stone", "billboard", "entertainment weekly",
           "e! news", "today", "good morning america", "the verge", "techcrunch", "wired", "engadget", "cnet",
           "fox weather", "the weather channel", "accuweather", "nasa", "space.com", "scientific american", "national geographic",
           "marketwatch", "barron's", "the independent", "sky news", "al jazeera english", "abc7", "nbc4", "onefootball"}
_TV_RE = re.compile(r"^(k|w)[a-z]{2,3}(-?tv|\d{1,2}|-?\d{1,2}|\s|$)", re.I)


def user_blocks():
    try:
        with open(os.path.join(HERE, BLOCK_FILE), encoding="utf-8") as f:
            return [ln.strip().lower() for ln in f if ln.strip() and not ln.startswith("#")]
    except Exception:
        return []


# имена и названия, которые только похожи на религиозные слова (спортсмены, команды, игры)
_SAFE_RE = re.compile(r"(?i)caldwell-pope|gabriel jesus|jesus (luzardo|perdomo|sanchez|aguilar|made|tinoco)|islam makhachev|"
                      r"holy cross|god of war|gods? of the (north|ring)|easter egg|pope (francis )?(?=memes?)", re.I)


def bad_text(s, extra=()):
    s = _SAFE_RE.sub(" ", s or "")
    if _BLOCK_RE.search(s):
        return True
    low = s.lower()
    return any(b in low for b in extra)


def trusted(source, url=""):
    if not STRICT_SOURCES:
        return True
    n = (source or "").strip().lower()
    if n in TRUSTED or _TV_RE.match(n):
        return True
    host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
    return any(host == d or host.endswith("." + d) for d in
               ("apnews.com", "reuters.com", "cnn.com", "nbcnews.com", "cbsnews.com", "abcnews.go.com", "foxnews.com", "npr.org",
                "nytimes.com", "washingtonpost.com", "wsj.com", "usatoday.com", "latimes.com", "politico.com", "thehill.com",
                "axios.com", "bloomberg.com", "cnbc.com", "espn.com", "people.com", "variety.com", "bbc.com", "theguardian.com"))


# ---------- данные ----------
def slugify(s):
    s = s.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:70] or "topic"


SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "in", "of", "on", "or", "the", "to", "vs", "vs.", "via"}
# частые слова в названиях: «New Zealand Election» и «New Mexico vs Nevada» — не один сюжет (только для склейки тем)
MERGE_GENERIC = SMALL | {"new", "north", "south", "east", "west", "united", "state", "states", "city", "county", "day",
                         "game", "news", "live", "today", "election", "results", "open", "cup", "world", "university",
                         "college", "san", "los", "las", "st"}


ACRO = {"nfl", "nba", "mlb", "nhl", "ncaa", "ufc", "wwe", "fbi", "cia", "usa", "us", "uk", "ai", "ceo", "gop", "nasa", "sec",
        "irs", "tsa", "fda", "cdc", "espn", "nfc", "afc", "mls", "pga", "lpga", "doj", "ice", "tv", "mvp", "wnba", "nyc",
        "dc", "la", "nyse", "ipo", "uconn", "lsu", "ucla", "usc", "byu", "tcu", "smu", "cnn", "nbc", "abc", "cbs", "hbo",
        "psg", "losc", "aek", "psv", "az", "bvb", "rb", "ac", "fc", "sc", "afc", "uefa", "fifa", "f1", "nascar", "ufl"}


def nice_term(s):
    """'jonathan taylor' -> 'Jonathan Taylor', 'al-nassr vs neom' -> 'Al-Nassr vs Neom'."""
    out = []
    for i, w in enumerate(s.split()):
        if any(ch.isupper() for ch in w) or any(ch.isdigit() for ch in w):
            out.append(w)
        elif i > 0 and w in SMALL:
            out.append(w)
        elif w.strip(".,'") in ACRO:
            out.append(w.upper())
        else:
            out.append("-".join(x[:1].upper() + x[1:] for x in w.split("-")))
    return " ".join(out)


def term_from_titles(raw, titles):
    """Написание как в заголовках СМИ: 'psg - barcelona' -> 'PSG - Barcelona', 'aek' -> 'AEK'."""
    base = nice_term(raw).split()
    out = []
    for i, w in enumerate(raw.split()):
        if i > 0 and w.lower() in SMALL:
            out.append(w.lower()); continue
        votes = {}
        for ti in titles:
            for m in re.finditer(r"(?<![\w])" + re.escape(w) + r"(?![\w])", ti, re.I):
                v = m.group(0)
                if m.start() == 0 and v[:1].isupper() and v[1:].islower():
                    continue            # первое слово заголовка — не показатель
                votes[v] = votes.get(v, 0) + 1
        best = max(votes, key=votes.get) if votes else ""
        out.append(best if best and not best.islower() else base[i])
    return " ".join(out)


def nice_traffic(s):
    n = traffic_num(s)
    if n >= 1_000_000:
        return f"{n // 1_000_000}M+"
    if n >= 1000:
        return f"{n // 1000}K+"
    return s


def latin(s):
    """Только латиница — отсекаем иноязычные издания для американского сайта."""
    letters = [ch for ch in s if ch.isalpha()]
    return not letters or sum(1 for ch in letters if ord(ch) < 0x250) / len(letters) > 0.9


def traffic_num(s):
    m = re.match(r"([\d.,]+)\s*([KkMm]?)", (s or "").replace(",", ""))
    if not m:
        return 0
    v = float(m.group(1))
    return int(v * (1000 if m.group(2).lower() == "k" else 1_000_000 if m.group(2).lower() == "m" else 1))


def fetch_trends():
    root = ET.fromstring(get(f"https://trends.google.com/trending/rss?geo={GEO}"))
    out = []
    for it in root.iter("item"):
        term = (it.findtext("title") or "").strip()
        if not term:
            continue
        try:
            pub = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).replace(microsecond=0).isoformat()
        except Exception:
            pub = now_iso()
        news = []
        for n in it.findall("ht:news_item", NS):
            url = (n.findtext("ht:news_item_url", namespaces=NS) or "").strip()
            if url:
                news.append({"title": (n.findtext("ht:news_item_title", namespaces=NS) or "").strip(),
                             "url": url, "source": (n.findtext("ht:news_item_source", namespaces=NS) or "").strip(),
                             "time": pub})
        out.append({"term": term, "traffic": (it.findtext("ht:approx_traffic", namespaces=NS) or "").strip(),
                    "pub": pub, "news": news})
    return out


def fetch_news(term):
    q = urllib.parse.quote(f'"{term}" when:2d')
    root = ET.fromstring(get(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"))
    out = []
    for it in list(root.iter("item"))[:20]:
        title = (it.findtext("title") or "").strip()
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(" - " + source)]
        try:
            t = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc).replace(microsecond=0).isoformat()
        except Exception:
            t = now_iso()
        link = (it.findtext("link") or "").strip()
        if link and title:
            out.append({"title": title, "url": link, "source": source, "time": t})
    return out


def load_store():
    try:
        with open(DATA, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"topics": {}}


def tidy(st):
    for t in st["topics"].values():
        t.setdefault("raw", t["term"].lower())
        t["term"] = term_from_titles(t["raw"], [a["title"] for a in t["articles"]])
        t["traffic"] = [[a, b, nice_traffic(c)] for a, b, c in t["traffic"]]
        t["articles"] = [a for a in t["articles"] if latin(a["title"]) and latin(a["source"])]
    return st


def save_store(st):
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    tmp = DATA + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, DATA)


def merge_dupes(store):
    """Один и тот же сюжет под разными запросами ('Como vs Man Utd' и 'Como - Manchester United')
    склеиваем в одну страницу: меньшая тема становится псевдонимом большей."""
    topics = store["topics"]; alias = store.setdefault("alias", {})
    recent = [x for x in topics.values() if hours_since(x.get("last_seen", x["first_seen"])) <= 72]
    recent.sort(key=lambda x: (peak(x), len(x["articles"])), reverse=True)
    gone = set()
    for i, big in enumerate(recent):
        if big["slug"] in gone:
            continue
        bu = {a["url"] for a in big["articles"]}; bt = {a["title"].lower() for a in big["articles"]}
        bw = set(words(big.get("raw", big["term"]))) - MERGE_GENERIC
        for small in recent[i + 1:]:
            if small["slug"] in gone:
                continue
            su = {a["url"] for a in small["articles"]}; st = {a["title"].lower() for a in small["articles"]}
            sw = set(words(small.get("raw", small["term"]))) - MERGE_GENERIC
            if not (bw & sw):
                continue                                   # нет общего слова в запросах — разные сюжеты
            common = len(bu & su) + len(bt & st)
            bvocab = set(words(" ".join(bt))); svocab = set(words(" ".join(st)))
            same_words = (sw and sw <= bvocab) or (bw and bw <= svocab)   # слова одного запроса есть в заголовках другого
            close = abs((datetime.fromisoformat(big["first_seen"]) - datetime.fromisoformat(small["first_seen"])).total_seconds()) < 36 * 3600
            if not (common >= min(2, max(1, len(su))) or (same_words and close)):
                continue
            add_articles(big, small["articles"])
            big.setdefault("aliases", [])
            for n in [small["term"]] + small.get("aliases", []):
                if n not in big["aliases"] and n != big["term"]:
                    big["aliases"].append(n)
            big["last_seen"] = max(big.get("last_seen", ""), small.get("last_seen", ""))
            alias[small["slug"]] = big["slug"]
            for k, v in list(alias.items()):
                if v == small["slug"]:
                    alias[k] = big["slug"]
            gone.add(small["slug"])
            log(f"'{small['term']}' — тот же сюжет, что '{big['term']}': объединяю")
    for s in gone:
        topics.pop(s, None)
    cur = []
    for s in store.get("current", []):
        s = alias.get(s, s)
        if s in topics and s not in cur:
            cur.append(s)
    store["current"] = cur
    return len(gone)


def update(store):
    trends = fetch_trends()
    now = now_iso()
    topics = store["topics"]
    seen_now = []
    ub = user_blocks()
    for tr in trends:
        if bad_text(tr["term"], ub):
            log(f"тема заблокирована фильтром: {tr['term']}")
            continue
        slug = slugify(tr["term"])
        slug = store.get("alias", {}).get(slug, slug)      # уже объединённый сюжет
        t = topics.get(slug)
        if not t:
            t = topics[slug] = {"raw": tr["term"], "term": nice_term(tr["term"]), "slug": slug, "first_seen": tr["pub"], "articles": [], "traffic": [], "spikes": []}
        t["last_seen"] = now
        t["traffic"].append([now, traffic_num(tr["traffic"]), nice_traffic(tr["traffic"])])
        t["traffic"] = t["traffic"][-200:]
        day = tr["pub"][:10]
        if day not in t["spikes"]:
            t["spikes"].append(day)
        add_articles(t, tr["news"])
        seen_now.append(slug)
    for slug in seen_now:
        tt = topics[slug]
        tt["term"] = term_from_titles(tt.get("raw", tt["term"]), [a["title"] for a in tt["articles"]])
    # дополняем новостями из Google News самые свежие темы
    for slug in seen_now[:MAX_NEWS_QUERIES]:
        try:
            add_articles(topics[slug], fetch_news(topics[slug]["term"]))
            time.sleep(1.0)
        except Exception as e:
            log(f"новости по '{topics[slug]['term']}' не получены: {e}")
    # чистим старое
    cutoff = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    for slug in [s for s, t in topics.items() if t.get("last_seen", "") < cutoff]:
        topics.pop(slug)
    store["updated"] = now
    store["current"] = seen_now
    merge_dupes(store)
    return len(trends)


def add_articles(t, items):
    have = {a["url"] for a in t["articles"]}
    titles = {a["title"].lower() for a in t["articles"]}
    for a in items:
        if a["url"] in have or a["title"].lower() in titles:
            continue
        if not (latin(a["title"]) and latin(a["source"])):
            continue
        if bad_text(a["title"], user_blocks()) or not trusted(a["source"], a["url"]):
            continue
        t["articles"].append(a); have.add(a["url"]); titles.add(a["title"].lower())
    t["articles"].sort(key=lambda a: a["time"])
    t["articles"] = t["articles"][-60:]


# ---------- сводки ИИ: свой текст по фактам из нескольких источников ----------
CLOUD = bool(os.environ.get("GITHUB_ACTIONS"))   # программа запущена в облаке GitHub


API_OFF = True    # 12.11: платный ИИ сайта выключен полностью — баланс не тратим. Сайт только собирает данные,
                  # страницы пишет ежедневная задача (подписка Claude). Включить обратно: API_OFF = False


def api_key():
    if API_OFF:
        return ""
    if os.environ.get("ANTHROPIC_API_KEY"):
        return os.environ["ANTHROPIC_API_KEY"].strip()
    try:
        with open(os.path.join(HERE, KEY_FILE), encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def article_text(url):
    """Текст статьи только для чтения ИИ — не сохраняется и не публикуется."""
    if "news.google.com" in url:
        return ""
    try:
        raw = get(url, timeout=20).decode("utf-8", "ignore")
    except Exception:
        return ""
    raw = re.sub(r"(?is)<(script|style|noscript|header|footer|nav|aside)[^>]*>.*?</\1>", " ", raw)
    paras = [html.unescape(re.sub(r"<[^>]+>", " ", p)) for p in re.findall(r"(?is)<p[^>]*>(.*?)</p>", raw)]
    paras = [re.sub(r"\s+", " ", p).strip() for p in paras]
    paras = [p for p in paras if len(p) > 60]
    return " ".join(paras)[:3500]


def words(s):
    return re.findall(r"[a-z0-9']+", s.lower())


def copy_runs(text, sources, n=10, nums=True):
    """Сколько отдельных кусков текста совпадает с источниками (соседние совпадения — один кусок).
    nums=False — цифры не считаем (цены и даты совпадают неизбежно)."""
    words_ = words if nums else (lambda x: [w for w in words(x) if not re.search(r"\d", w)])
    src = set()
    for s in sources:
        w = words_(s)
        src.update(tuple(w[i:i + n]) for i in range(len(w) - n + 1))
    w = words_(text)
    pos = [i for i in range(len(w) - n + 1) if tuple(w[i:i + n]) in src]
    return sum(1 for k, i in enumerate(pos) if k == 0 or i > pos[k - 1] + n)


PROPER = ["Cyber Monday", "Black Friday", "Small Business Saturday", "Giving Tuesday", "Thanksgiving", "Christmas",
          "Halloween", "Veterans Day", "Election Day", "Super Bowl", "World Series", "TikTok", "YouTube", "iPhone", "iPad",
          "ChatGPT", "OpenAI", "Netflix", "Hulu", "Disney+", "HBO Max", "Prime Video", "NFL", "NBA", "MLB", "NHL", "WNBA",
          "NCAA", "MLS", "UFC", "WWE", "FIFA", "ESPN", "CNN", "NASA", "FBI", "CIA", "IRS", "FEMA", "GOP",
          "U.S.", "Supreme Court", "Congress", "Senate", "White House", "Republican", "Democrat", "Democratic"]
_PROPER_RE = [(re.compile(r"(?<![\w.])" + re.escape(p_) + r"(?![\w])", re.I), p_) for p_ in PROPER]
_Q_START = re.compile(r"(?i)^(what|who|whom|where|when|why|how|is|are|was|were|does|do|did|can|will|should)\b")


def cap_title(t):
    """Грамотный заголовок: заглавная первая буква, имена собственные с заглавной (Cyber Monday, TikTok, NFL),
    вопрос заканчивается «?», а не двоеточием («What is a telerally: …» → «What is a telerally? …»)."""
    t = re.sub(r"\s+", " ", (t or "").strip())
    if not t:
        return t
    for rx, good in _PROPER_RE:
        t = rx.sub(good, t)
    if _Q_START.match(t) and "?" not in t:
        m = re.search(r"\s*[:—–-]\s+", t)
        if m and m.start() > 6:
            t = t[:m.start()] + "? " + t[m.end():]
        elif len(t) < 80:
            t += "?"
    # «What is dark fleet tankers?» → «What are dark fleet tankers?» (множественное число, написано строчными)
    m = re.match(r"^(What|what) is ((?:[a-z][a-z-]* ){1,4}[a-z][a-z-]*?[^s\W]s)\?", t)
    if m and not re.search(r"(ss|us|is|ics|news|series|species)$", m.group(2)):
        t = "What are " + m.group(2) + t[m.end() - 1:]
    return t[:1].upper() + t[1:]


def copied(text, sources, n=8):
    """Есть ли в нашем тексте куски по n слов подряд из источников."""
    src = set()
    for s in sources:
        w = words(s)
        src.update(tuple(w[i:i + n]) for i in range(len(w) - n + 1))
    w = words(text)
    return [" ".join(g) for g in (tuple(w[i:i + n]) for i in range(len(w) - n + 1)) if g in src]


STYLE_1930 = """WRITING STYLE — an American newspaper correspondent of the 1930s (New York Times, AP wire), but clear to a reader today:
- Inverted pyramid. The first sentence carries who, what, where and when; later paragraphs add detail in falling order of importance.
- Short paragraphs of one or two sentences, as in a newspaper column.
- Sober and exact, but NOT an official bulletin: tell it like a good reporter explaining the story to a neighbor.
  Plain everyday words, sentences under 25 words. Past tense for events. No slang, no exclamation marks, no emojis,
  no hype words ("shocking", "slams", "epic", "fans are buzzing").
- Explain only jargon a typical American adult would not know, with a short generic definition (e.g. "injured reserve,
  the list of players sidelined for at least four games") — never with new facts about the people involved. Never explain
  what everyone knows (Apple, the NFL, soccer, Congress, an election).
- Never write about the sources themselves ("a headline says", "another outlet described", "that item is headline-only").
- Period touches used lightly: "was rushed to a hospital", "it was learned", "officials said last night", "the former champion".
  On second reference use the surname alone (no "Mr." or "Mrs.").
- Name days and dates exactly ("on Thursday", "Oct. 23"); never "recently".
- Plain modern words where an old word would confuse. Never use outdated terms for groups of people.
Example of the tone (invented, do not reuse): "Ric Flair, the wrestling champion of an earlier generation, was taken to a
hospital in Tampa on Thursday after a fall outside a restaurant. He had disclosed only days before that physicians were
treating him for blood clots in one leg." """

PROMPT = """You answer ONE question for a US website: WHY is this topic trending on Google right now? Find the cause.
- About crimes and people: write ONLY what the sources say, word it as "police said", "prosecutors allege", "was charged
  with", never call anyone guilty before a conviction, never name victims, witnesses, private persons or minors.
- NEVER mention religion in any way (no religion, church, faith, holy day, religious figure or belief) — leave such details out.
Compare all the sources: what single event or development made many people search for it at this moment?

ACCURACY COMES BEFORE STYLE. An editor will check every fact against the sources and reject the page for any slip:
- Copy every name, number, score, record, date and title EXACTLY as the sources give them. Never compute, convert or
  re-order them (do not turn a date into a weekday, do not add up series results, do not call something "first-ever",
  "only", "record" or "historic" unless a source says so).
- Do not add facts about people's careers, contracts, past seasons or history from your own memory — only from the sources.
  Your own knowledge is allowed ONLY for a generic one-line definition of a common term.
- If two sources disagree or a detail is unclear, leave the detail out.
- Short and correct beats long and colorful. When in doubt, leave it out.

Topic people are searching for: "{term}"
Search interest: {traffic}

Below are reports from news outlets. Use them ONLY as sources of facts.
Rules:
- Write entirely in your own words and your own structure. Never copy sentences or distinctive phrasing; never reuse more than 5 words in a row from any source. Do not quote unless a quote is essential; then keep it under 10 words and name who said it.
- Combine facts from several outlets into ONE story told directly, like a news anchor: "Ric Flair was taken to a hospital in Tampa
  on Thursday." Never "according to...", "X reported", "reports say", "headlines say", "per posts on Reddit", "the outlet said".
- Neutral, plain American English, no hype, no speculation, no opinions. If outlets disagree, say so. If something is unclear, say it is unclear.
- Never add facts that are not in the sources.
- "why" is the heart of the page: 1-2 sentences naming the concrete trigger and when it happened, e.g.
  "Ric Flair is trending after he was taken to a hospital in Tampa on Thursday following a fall." Use only facts from the
  sources; if the sources point to several triggers, name the main one and mention the second. Never guess at feelings
  ("fans are curious") — name the event.
- "summary" is CONTEXT, not a retelling: what led up to it, what it changes, what happens next — 2 short paragraphs.
- If there is a RESEARCH MEMO [R], use it to find the DEEPER cause: "behind" = 1-2 paragraphs on the story behind the trend
  (history, earlier events, connections) that most readers do not know. Only facts backed by its EVIDENCE lines; skip
  anything listed as unconfirmed. Without a memo, or if it found nothing deeper, "behind" is an empty string.
- Do NOT name news outlets, websites or social networks in the text ("according to ESPN", "Yahoo reported", "on Reddit"). The sources are listed under the article.
  If a claim is not confirmed, say so in plain words ("this has not been confirmed") instead of naming who said it.
  Only people in the story may be quoted ("Kerr said ..."), rarely.
- Many sources are headlines only. Then write shorter (80-120 words) and state only what the headlines say; never fill gaps.
- Apart from "why", do not write about searches or guess why people search.
- Set "safe": false if the topic is mainly about sexual or pornographic content, nudity or leaked intimate images, graphic violence or gore videos, terrorist or extremist propaganda, instructions for weapons, drugs, self-harm or crime, hate speech, gambling promotion, scams, or naming/accusing a private person (not a public figure) or identifying a minor in a crime. Ordinary news coverage of crime, accidents, politics or deaths reported by mainstream outlets is safe.

Also pick ONE category for the topic: sports, entertainment, politics, business, tech, world, lifestyle or other
(sports = games, players, leagues; entertainment = celebrities, music, TV, movies, games; business = companies, stocks, money, jobs;
tech = technology, science, health research, space; world = news outside the US; lifestyle = food, travel, weather, holidays, shopping).

For anything upcoming (release date, price, cast, line-up, specs): state it only if the sources say it is officially
announced; label rumors and leaks as unconfirmed, never as fact.

If the sources are NOT really about "{term}" (for example generic score pages, or a different team or person), set "on_topic": false
and do not guess what people meant. Never write about what "searches" are about.

Finally, predict FOLLOW-UP SEARCHES: after reading this news, what will ordinary Americans google next because they don't
know it or want to know more? An unfamiliar term, law or rule, place, organization, product, event, or a public figure most
people don't know well. Give 0-4 items. Rules: only things the sources explain or give facts about; never private individuals
(non-public people, victims, private suspects, minors); skip household names everyone already knows (e.g. Taylor Swift,
LeBron James, Apple, the NFL, Congress). "subject" = the thing itself as people would type it (1-5 words);
"query" = the exact search, e.g. "what is a continuing resolution", "who is sam laporta", "where is sinigaglia stadium".
TOP PRIORITY (this is where we win in Google): unfamiliar WORDS and TERMS from the story — new coinages and slang (e.g. \"telerally\"), jargon from politics, law, sports, finance, tech or science, acronyms, rule names, nicknames of movements. People google \"what is a X\", \"X meaning\", \"X definition\". THEN: brand-new names (a new product, event name, show, law, rookie, newcomer) that most of the internet has not explained
yet, and named FUTURE events the sources give a date for (a launch event, premiere, fight, hearing, vote, release). For a
future event set "date" (YYYY-MM-DD, only if the sources give it) — we publish an explainer before the day comes.

{style}

Return ONLY JSON:
{{"safe": true or false, "safety_reason": "if not safe, why", "on_topic": true or false, "dateline": "CITY, State abbreviation in 1930s newspaper form where the main event happened, e.g. 'TAMPA, Fla.' or 'WASHINGTON' or 'LONDON'; empty string if unclear", "why": "1-2 sentences: TERM is trending after/because <the concrete event and when>", "next": "one sentence on what happens next (next game, hearing, release date) if the sources say, else empty", "behind": "the story behind it from the research memo, or empty", "headline": "the concrete news that explains the searches, max 12 words — a fact, e.g. 'Barcelona beat PSG 3-1 in Paris' or 'Kickoff, TV channel and lineups for tonight's match'; never vague phrases like 'draws interest', 'trends', 'searches spike', 'ahead of'", "summary": "context, 2 short paragraphs, 90-160 words total, separated by \\n\\n", "key_points": ["3-5 short facts"], "unknown": "one sentence on what is not known yet, or empty string", "category": "one of the categories above", "followups": [{{"subject": "...", "query": "...", "kind": "term|law|place|organization|product|event|person|other"}}], "main_person": "if the searched term itself is a person's name, that person's FULL name; if the term is a team, club, company, place, show or thing, empty string; otherwise the FULL name of the ONE well-known public figure the story is mainly about, or empty string", "image_query": "2-4 plain English words to find a matching free photo of WHAT PEOPLE SEARCHED (the term above). Prefer objects, venues and scenes, not people (e.g. 'MMA octagon cage' rather than 'UFC fighters'). If the story is about a specific team, club, company, place, event, show or product, NAME IT (e.g. 'Real Madrid players', 'Santiago Bernabeu stadium', 'Tesla factory', 'Lambeau Field', 'Marine Corps Marathon runners'); only if it is about nothing specific, use a generic scene (e.g. 'judge gavel', 'stock market screen'). Never a private person"}}

SOURCES:
{sources}"""


AI_TOOL = {
    "name": "publish_explainer",
    "description": "Return the explainer for the trending topic.",
    "input_schema": {
        "type": "object",
        "properties": {
            "safe": {"type": "boolean"},
            "safety_reason": {"type": "string"},
            "why": {"type": "string"},
            "next": {"type": "string"},
            "behind": {"type": "string"},
            "dateline": {"type": "string"},
            "headline": {"type": "string"},
            "summary": {"type": "string"},
            "key_points": {"type": "array", "items": {"type": "string"}},
            "unknown": {"type": "string"},
            "category": {"type": "string", "enum": list(CATS)},
            "image_query": {"type": "string"},
            "main_person": {"type": "string"},
            "on_topic": {"type": "boolean"},
            "followups": {"type": "array", "items": {"type": "object", "properties": {
                "subject": {"type": "string"}, "query": {"type": "string"},
                "date": {"type": "string", "description": "for a future event: its date YYYY-MM-DD from the sources, else empty"},
                "kind": {"type": "string", "enum": ["term", "law", "place", "organization", "product", "event", "person", "other"]}},
                "required": ["subject", "query", "kind"]}},
        },
        "required": ["safe", "why", "headline", "summary", "key_points", "category"],
    },
}


def ai_call(prompt, key, tool=None, max_tokens=2000):
    """Запрос к Claude. Ответ приходит готовыми полями через инструмент — без разбора текста."""
    if API_OFF:
        raise RuntimeError("платный ИИ выключен (API_OFF)")
    tool = tool or AI_TOOL
    body = json.dumps({"model": AI_MODEL, "max_tokens": max_tokens, "tools": [tool],
                       "tool_choice": {"type": "tool", "name": tool["name"]},
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    for b in data.get("content", []):
        if b.get("type") == "tool_use" and isinstance(b.get("input"), dict):
            return _clean(b["input"])
    txt = "".join(b.get("text", "") for b in data.get("content", []))
    m = re.search(r"\{.*\}", txt, re.S)
    if m:
        return json.loads(m.group(0))
    raise RuntimeError(f"ответ без данных (stop_reason={data.get('stop_reason')}): {txt[:200]!r}")


RUN_SOURCES = {}   # тексты статей этого прохода — только в памяти, нужны для объяснений, не сохраняются


DIG_PROMPT = """You are an investigative researcher for a US website that explains WHY topics trend on Google.
"{term}" is trending in the US right now (about {traffic} searches). Headlines so far:
{headlines}

The obvious headline is rarely the whole story. DIG, using web search:
1. Pin down the exact trigger: what happened, when, and why it hit now.
2. Dig into the backstory: earlier events, history, old disputes, deals, rule changes, anniversaries, past controversies
   or long-running trends that set this up. Search for the history, not only today's news.
3. Find the connections an ordinary reader would miss: why this matters, who is affected, what it leads to next.
4. Check claims against more than one source. Separate confirmed facts from claims and from speculation.
Do at most {n} searches. Prefer established news outlets, official sources and encyclopedias. Ignore rumors and gossip sites.

Then write a research memo in plain English:
TRIGGER: ...
BACKSTORY: ... (the deeper cause, with dates)
CONNECTIONS: ...
WHAT'S NEXT: ...
UNCONFIRMED: ... (claims you could not confirm)
Every fact must come from a search result. If you found nothing deeper than the headline, say so plainly."""


def dig(t, key, prompt=None):
    """ИИ-исследователь с поиском в интернете: ищет предысторию и неочевидную причину тренда."""
    if API_OFF:
        raise RuntimeError("платный ИИ выключен (API_OFF)")
    if prompt is None:
        heads = "\n".join(f"- {a['source']}: {a['title']}" for a in t["articles"][-10:])
        traffic = t["traffic"][-1][2] if t["traffic"] else "unknown"
        prompt = DIG_PROMPT.format(term=t["term"], traffic=traffic, headlines=heads, n=DIG_SEARCHES)
    msgs = [{"role": "user", "content": prompt}]
    tools = [{"type": "web_search_20250305", "name": "web_search", "max_uses": DIG_SEARCHES,
              "user_location": {"type": "approximate", "country": "US"}}]
    blocks = []
    for _ in range(3):                       # pause_turn — продолжаем, пока ИИ не закончит
        body = json.dumps({"model": DIG_MODEL, "max_tokens": 3000, "tools": tools, "messages": msgs}).encode()
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=240, context=CTX) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            log(f"расследование '{t['term']}': HTTP {e.code}: {e.read().decode(errors='replace')[:200]}")
            return None
        except Exception as e:
            log(f"расследование '{t['term']}': {e}")
            return None
        blocks += data.get("content", [])
        if data.get("stop_reason") != "pause_turn":
            break
        msgs.append({"role": "assistant", "content": data["content"]})
    memo, evidence, links, seen = [], [], [], set()
    searches = 0
    for b in blocks:
        if b.get("type") == "server_tool_use":
            searches += 1
        if b.get("type") == "text":
            memo.append(b.get("text", ""))
            for c in b.get("citations") or []:
                url = c.get("url", "")
                if c.get("cited_text"):
                    evidence.append(f"{c.get('title', '')} ({url}): {c['cited_text']}")
                if url and url not in seen:
                    seen.add(url)
                    host = urllib.parse.urlparse(url).netloc.replace("www.", "")
                    links.append((host, c.get("title", "") or host, url))
    text = "".join(memo).strip()
    if len(text) < 200 or not evidence:
        log(f"расследование '{t['term']}': ничего надёжного не нашлось")
        return None
    log(f"расследование '{t['term']}': {searches} поисков, {len(links)} источников")
    return {"memo": text[:6000], "evidence": evidence[:40], "links": links[:10], "made": now_iso(), "searches": searches}

ASK_BAD = re.compile(r"(?i)nude|naked|sexy|hot\b|porn|leak|onlyfans|feet|address|phone number|net worth|dead|death|died|"
                     r"arrest|mugshot|wife|husband|girlfriend|boyfriend|gay|religion|stream free|reddit|twitter|tiktok")


def people_ask(term):
    """Что ещё американцы набирают в Google вместе с этим запросом (подсказки поиска) — наши собственные данные."""
    got = []
    for q in (term.lower(), "why is " + term.lower(), term.lower() + " news"):
        try:
            got += suggest(q)
        except Exception:
            pass
        time.sleep(0.3)
    key = [w for w in words(term) if len(w) > 2] or words(term)
    out = []
    for s in got:
        s = s.strip()
        if s.lower() != term.lower() and all(k in words(s) for k in key) and not ASK_BAD.search(s) and s not in out:
            out.append(s)
    return out[:8]


def write_summary(t, key, feedback="", do_dig=False):
    picks, outlets = [], set()
    # сначала статьи, которые можно прочитать целиком (ссылки Google News открываются только как заголовок)
    for a in sorted(t["articles"], key=lambda a: ("news.google.com" not in a["url"], a["time"]), reverse=True):
        if a["source"] in outlets:
            continue
        outlets.add(a["source"]); picks.append(a)
        if len(picks) >= 6:
            break
    if len(picks) < MIN_OUTLETS:
        t["thin_at"] = len(t["articles"])        # мало разных источников — ждём, пока напишут другие
        return None
    texts, blocks = [], []
    for i, a in enumerate(picks, 1):
        body = article_text(a["url"])
        texts.append(a["title"] + " " + body)
        blocks.append(f"[{i}] {a['source']} — {a['title']}\n"
                      + (body or "(HEADLINE ONLY — use only what this headline itself states; do not attribute any other detail to this outlet)"))
    full = sum(1 for x in texts if len(x) > 400)
    if full < MIN_FULL_ARTICLES:
        t["thin_at"] = len(t["articles"])        # вернёмся к теме, когда появятся новые статьи
        log(f"'{t['term']}': только заголовки, полных статей нет — пока не пишу")
        return None
    if do_dig and not t.get("dig"):
        d = dig(t, key)
        t["dig"] = d or {"none": True, "made": now_iso()}
    d = t.get("dig") or {}
    if d.get("memo"):
        blocks.append("[R] RESEARCH MEMO from web searches (facts below are backed by the quoted evidence):\n" + d["memo"]
                      + "\n\nEVIDENCE (quoted from the sources):\n" + "\n".join(d["evidence"]))
        texts.append(" ".join(x.split(": ", 1)[-1] for x in d["evidence"]))
    traffic = t["traffic"][-1][2] if t["traffic"] else "unknown"
    prompt = PROMPT.format(term=t["term"], traffic=traffic, sources="\n\n".join(blocks), style=STYLE_1930)
    if TITLE_LESSONS:
        prompt += "\n\n" + TITLE_LESSONS
    if feedback:
        prompt += ("\n\nAn editor rejected your previous draft for this reason: " + feedback
                   + "\nWrite a new draft that fixes this. When unsure about a detail, leave it out.")
    for attempt in range(3):
        try:
            out = ai_call(prompt, key)
        except Exception as e:
            log(f"ИИ не ответил по '{t['term']}': {e}")
            return None
        if out.get("on_topic") is False:
            log(f"'{t['term']}': статьи не про этот запрос (on_topic=false) — не публикую")
            t["blocked"] = "off-topic sources"
            return None
        if out.get("safe") is False:
            log(f"'{t['term']}': ИИ пометил тему как небезопасную ({out.get('safety_reason', '')}) — скрываю")
            t["blocked"] = "ai: " + str(out.get("safety_reason", ""))[:200]
            return None
        full = " ".join([out.get("why", ""), out.get("behind", ""), out.get("headline", ""), out.get("summary", ""), " ".join(out.get("key_points", [])), out.get("unknown", "")])
        hits = copied(full, texts)
        if not hits:
            for k in ("summary", "behind", "why", "next"):
                if isinstance(out.get(k), str):
                    out[k] = out[k].replace("\\n", "\n").strip()
            if re.search(r"(?i)sources? (do|does) not|not (stated|given|say|said)|no (date|details)|unclear", out.get("next", "")):
                out["next"] = ""
            meta = re.compile(r"(?i)\b(the|these|available|our) sources?\b|\bsource \[|\bheadlines? (say|says|only|alone)\b|according to coverage")
            for k in ("why", "behind", "summary"):
                v = out.get(k) or ""
                paras = []
                for para in v.split("\n\n"):
                    sents = re.split(r"(?<=[.!?])\s+", para)
                    keep = [x for x in sents if not meta.search(x)] or sents[:1]
                    paras.append(" ".join(keep))
                out[k] = "\n\n".join(p_ for p_ in paras if p_.strip())
            if out.get("category") in CATS:
                t["cat"] = out["category"]
            fu = []
            for f in out.pop("followups", None) or []:
                subj = re.sub(r"\s+", " ", str(f.get("subject", ""))).strip()
                if 2 < len(subj) <= 60 and latin(subj) and not bad_text(subj, user_blocks()):
                    d_ = str(f.get("date", "") or "")[:10]
                    fut = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d_)) and d_ >= to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
                    fu.append({"subject": subj, "query": str(f.get("query", ""))[:90].strip() or subj, "kind": f.get("kind", "other"),
                               "future": fut, "date": d_ if fut else ""})
            t["followups"] = fu[:4]
            mp = re.sub(r"[^\w .'\-]", "", str(out.pop("main_person", "") or "")).strip()
            t["main_person"] = mp[:60]; t["person_checked"] = 2
            iq = re.sub(r"[^A-Za-z0-9 \-]", "", str(out.pop("image_query", "") or "")).strip()
            if iq:
                t["image_query"] = iq[:50]; t["iq_v"] = 4
            RUN_SOURCES[t["slug"]] = {"texts": texts, "blocks": blocks,
                                      "links": [(a["source"], a["title"], a["url"]) for a in picks] + list(d.get("links", []))}
            if d.get("links"):
                out["dug"] = [list(x) for x in d["links"]]
            out["sources"] = [a["source"] for a in picks]
            out["asked"] = people_ask(t["term"])
            out["rules"] = RULES_V
            out["made"] = now_iso(); out["n_articles"] = len(t["articles"])
            return out
        log(f"'{t['term']}': найдено совпадение с источником ({hits[0]}…), переписываю")
        bad = "; ".join(f'"{h}"' for h in hits[:5])
        prompt += (f"\n\nYour previous draft repeated these word sequences from the sources: {bad}. "
                   "Write the whole explainer again and phrase those facts differently "
                   "(change word order, use other verbs, split or merge sentences).")
    log(f"'{t['term']}': сводка не прошла проверку на заимствования — не публикую")
    return None


CAT_TOOL = {"name": "set_categories", "description": "Category for each topic.",
            "input_schema": {"type": "object", "properties": {"items": {"type": "array", "items": {
                "type": "object", "properties": {"n": {"type": "integer"}, "category": {"type": "string", "enum": list(CATS)}},
                "required": ["n", "category"]}}}, "required": ["items"]}}


def classify_missing(store, key):
    """Темам, у которых уже есть сводка, но нет раздела — одним коротким запросом проставить раздел."""
    todo = [t for t in store["topics"].values() if t.get("ai") and t.get("cat") not in CATS][:40]
    if not todo:
        return 0
    lines = "\n".join(f"{i}. {t['term']} — {t['ai'].get('headline', '')}" for i, t in enumerate(todo))
    prompt = ("Assign one category to each trending US topic: sports, entertainment, politics, business, tech, world, "
              "lifestyle or other (sports = games, players, leagues; entertainment = celebrities, music, TV, movies, games; "
              "business = companies, stocks, money; tech = technology, science, health research; world = news outside the US; "
              "lifestyle = food, travel, weather, holidays, shopping).\n\n" + lines)
    try:
        out = ai_call(prompt, key, CAT_TOOL)
    except Exception as e:
        log(f"разделы не проставлены: {e}")
        return 0
    n = 0
    for it in out.get("items", []):
        i, c = it.get("n"), it.get("category")
        if isinstance(i, int) and 0 <= i < len(todo) and c in CATS:
            todo[i]["cat"] = c; n += 1
    return n


def mixed_order(topics):
    """Чередуем крупные и средние темы: по крупным конкурируют большие СМИ, по средним у нового сайта больше шансов."""
    s = sorted(topics, key=lambda x: x["traffic"][-1][1] if x["traffic"] else 0, reverse=True)
    half = (len(s) + 1) // 2
    big, mid = s[:half], s[half:]
    out = []
    for i in range(max(len(big), len(mid))):
        if i < len(big):
            out.append(big[i])
        if i < len(mid):
            out.append(mid[i])
    return out


REVIEW_PROMPT = """You are the fact-checking editor of a US news explainer website. Below is a DRAFT written by another AI and
the SOURCE reports it was based on. Give one of three verdicts.

"block" — ONLY for serious problems:
- a key fact is WRONG or contradicts the sources: wrong name, wrong score or result, wrong number, wrong date, wrong
  outcome, a quote nobody said, a wrong cause;
- an important claim (accusation, death, arrest, injury, deal, firing, record) has no support in the sources;
- it presents rumor or speculation as fact, or the headline misleads about what happened;
- it identifies or accuses a private individual, a minor or a crime victim; or it is sexual, graphic, hateful, or promotes
  gambling, drugs, weapons or self-harm;
- PEOPLE AND CRIME (the owner's top rule — never publish a lie about a person): block if the text states that a named
  person did something criminal or shameful when the sources only say they are accused, charged, suspected or sued; if it
  calls someone guilty before a conviction; if any detail of a crime (who, what, when, how many, amounts, sentence) differs
  from the sources even slightly; if it repeats a rumor, a social-media claim or a single unnamed source as fact; if it
  names a victim, a witness, a suspect who is a private person, or a minor. Accusations must be worded "police said",
  "prosecutors allege", "was charged with", with the source of each claim.
- it is about or mentions religion in any way (a religion, church, holy day, religious figure or belief), or it is about
  illegal goods or activities (drugs, piracy, hacking, fakes) — the site never covers these;
- it is empty or useless, or not clear English.

"minor" — publishable after small fixes: a detail not in the sources, slightly loose or wrong wording, an outlet named,
  or ANY English mistake: grammar ('What is Oil Prices' → 'What are oil prices'), a typo, a proper name not capitalized
  ('cyber monday' → 'Cyber Monday'), a question in the title ending with ':' instead of '?', a missing article.
  For "minor" you MUST also give "edits": for each slip, "find" = the exact words copied from the draft, "replace" = the
  corrected words (or "" to delete the phrase). Fix only the slips; keep everything else as it is.

"ok" — no problems.

These are NOT problems at all (never mention them): well-known public facts (a famous athlete's team, position or
nationality; what a league, rule or term means, e.g. injured reserve sidelines a player for at least four games; where a
city is; the year a famous film came out); a weekday that matches a date in the sources; synonyms (four straight wins = a
sweep); an empty optional section; style (but grammar and spelling mistakes ARE problems — fix them as "minor"); which outlet a fact came from.

In "reason": for "block" list every serious problem briefly so the writer can fix them all at once; for "minor" list the
slips. Max 45 words.

DRAFT ({kind}):
{draft}

SOURCES:
{sources}"""

REVIEW_TOOL = {"name": "review", "description": "Editor's verdict.",
               "input_schema": {"type": "object", "properties": {
                   "verdict": {"type": "string", "enum": ["ok", "minor", "block"]},
                   "crime": {"type": "boolean", "description": "true if the text is about a crime or criminal case: "
                             "arrest, criminal charges, trial, conviction, sentence, prison, murder, shooting, stabbing, "
                             "assault, theft, fraud, kidnapping, police investigation of a crime. Sports fouls, civil "
                             "lawsuits and ordinary politics are NOT crime."},
                   "reason": {"type": "string"},
                   "edits": {"type": "array", "description": "for 'minor': exact fixes to apply to the draft",
                             "items": {"type": "object", "properties": {
                                 "find": {"type": "string", "description": "exact text copied from the draft (a phrase or sentence)"},
                                 "replace": {"type": "string", "description": "corrected text, or empty string to delete it"}},
                                 "required": ["find", "replace"]}}},
                   "required": ["verdict", "crime", "reason"]}}
REVIEW_EDITS = []   # правки редактора из последней проверки (для «minor»)


def apply_edits(obj, edits, keys):
    """Редактор сам правит мелочи: заменяет или вычёркивает фразы прямо в тексте."""
    n = 0
    for e in edits or []:
        f, r = str(e.get("find", "")), str(e.get("replace", ""))
        if len(f) < 4 or f == r:
            continue
        for k in keys:
            v = obj.get(k)
            if isinstance(v, str) and f in v:
                obj[k] = re.sub(r"[ \t]{2,}", " ", v.replace(f, r)).replace(" .", ".").replace(" ,", ",").strip()
                n += 1
                break
            if isinstance(v, list):
                for i, x in enumerate(v):
                    if isinstance(x, str) and f in x:
                        v[i] = x.replace(f, r).strip(); n += 1; break
                    if isinstance(x, dict):
                        for kk in ("q", "a"):
                            if f in str(x.get(kk, "")):
                                x[kk] = x[kk].replace(f, r).strip(); n += 1; break
    return n


REVIEW_CRIME = [False]      # последний вердикт редактора: текст про криминал? Тогда — только после одобрения владельца
# запасная проверка без ИИ: редактор иногда не ставит отметку «криминал»
CRIME_RE = re.compile(r"(?i)\b(shooting|shootings|shot dead|gunman|gunfire|murder\w*|homicide|stabb\w*|"
                      r"manslaughter|arrest\w*|charged with|criminal charges?|indict\w*|convict\w*|sentenced|"
                      r"pleaded guilty|prison sentence|kidnap\w*|abduct\w*|robber\w*|carjack\w*|burglar\w*|theft|"
                      r"embezzl\w*|fraud charges|money laundering|police (say|said|investigat\w*)|suspect\w*|"
                      r"assault\w*|massacre|terror attack|bomb threat|hostage\w*)\b")


FICTION_RE = re.compile(r"(?i)\b(movie|film|sequel|series|season \d|episode|character|villain|plays|played by|actor|actress|"
                        r"novel|video game|franchise|trailer|box office|streaming)\b")


def is_crime(*texts):
    t = " ".join(x or "" for x in texts)
    if FICTION_RE.search(t) and not re.search(r"(?i)\b(true story|real case|real-life|documentary|docuseries)\b", t):
        return False                     # кино и сериалы про вымышленные преступления — не криминальные новости
    return bool(CRIME_RE.search(t))


def crime_sweep(store):
    """Перед каждой сборкой: всё свежее (за 3 суток) про криминал, что ещё не одобрено, — в очередь владельца."""
    if not CRIME_HOLD:
        store.pop("hold_queue", None)
        return
    ap = store.get("approvals", {})
    q = store.get("hold_queue", {})
    for k in [k for k in q if k.startswith("x:") and k[2:] in store.get("explainers", {})
              and not is_crime(store["explainers"][k[2:]].get("title"), store["explainers"][k[2:]].get("answer"),
                               store["explainers"][k[2:]].get("in_the_news"))]:
        q.pop(k)
    for slug, x in store.get("explainers", {}).items():
        if hours_since(x.get("made", "2000-01-01T00:00:00+00:00")) < 72 and ap.get(f"x:{slug}") != "yes" \
                and is_crime(x.get("title"), x.get("answer"), x.get("in_the_news")):
            hold_for_owner(store, "x", slug, x["title"], x.get("answer", ""))
    for slug, t in store.get("topics", {}).items():
        a = t.get("ai") or {}
        if a and hours_since(t.get("first_seen") or "2000-01-01T00:00:00+00:00") < 72 and ap.get(f"t:{slug}") != "yes" \
                and is_crime(a.get("headline"), a.get("why"), a.get("summary")):
            hold_for_owner(store, "t", slug, f"{t['term']}: {a.get('headline', '')}", a.get("summary", ""))


def hold_for_owner(store, kind, slug, title, text):
    """ПРАВИЛО ВЛАДЕЛЬЦА: всё про криминал публикуется только после его одобрения. Возвращает True, если держим."""
    if not CRIME_HOLD:
        return False                      # владелец разрешил публиковать криминал сразу — только строгая проверка фактов
    key_ = f"{kind}:{slug}"
    ap = store.setdefault("approvals", {})
    if ap.get(key_) == "yes":
        return False
    q = store.setdefault("hold_queue", {})
    if key_ not in q:
        q[key_] = {"kind": kind, "slug": slug, "title": title[:160], "text": text[:700], "since": now_iso()}
        log(f"НА ОДОБРЕНИЕ (криминал): {title}")
    return True


CRIME_HOLD = False     # True — криминал ждёт одобрения владельца в Telegram; сейчас владелец решил: публиковать сразу


def on_hold(store, kind, slug):
    if not CRIME_HOLD:
        return False
    ap = store.get("approvals", {}).get(f"{kind}:{slug}")
    return f"{kind}:{slug}" in store.get("hold_queue", {}) and ap != "yes"


# ---- Одобрение владельцем (криминал): уведомление и кнопки в Telegram ----
def tg_api(method, payload):
    tok = os.environ.get("TG_TOKEN", "").strip()
    if not tok:
        return None
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}", data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        return json.loads(r.read().decode())


def owner_approvals(store):
    """Каждый запуск: 1) читаем нажатия кнопок владельца в Telegram; 2) шлём ему новые материалы на одобрение.
    Чат владельца запоминается по первому /start; чужие нажатия игнорируются."""
    if not os.environ.get("TG_TOKEN", "").strip():
        return
    st = store.setdefault("tg", {})
    q = store.setdefault("hold_queue", {})
    ap = store.setdefault("approvals", {})
    try:
        upd = tg_api("getUpdates", {"offset": st.get("offset", 0), "timeout": 0,
                                    "allowed_updates": ["message", "callback_query"]}) or {}
    except Exception as e:
        log(f"Telegram: {e}")
        return
    for u in upd.get("result", []):
        st["offset"] = u["update_id"] + 1
        msg = u.get("message") or {}
        cb = u.get("callback_query") or {}
        chat = (msg.get("chat") or (cb.get("message") or {}).get("chat") or {}).get("id")
        if msg.get("text", "").startswith("/start") and not st.get("chat"):
            st["chat"] = chat
            tg_api("sendMessage", {"chat_id": chat, "text": "Готово. Сюда будут приходить материалы о криминале — "
                                   "публикую только после вашего ✅."})
            continue
        if cb and chat == st.get("chat"):
            dec, _, k = (cb.get("data") or "").partition("|")
            if k in q and dec in ("yes", "no"):
                ap[k] = dec
                if dec == "no":
                    kind, slug = k.split(":", 1)
                    if kind == "t" and slug in store["topics"]:
                        store["topics"][slug]["blocked"] = "owner: no"
                    if kind == "x":
                        store.get("explainers", {}).pop(slug, None)
                q.pop(k, None)
                try:
                    tg_api("answerCallbackQuery", {"callback_query_id": cb["id"],
                                                   "text": "Опубликую" if dec == "yes" else "Не публикую"})
                    tg_api("editMessageReplyMarkup", {"chat_id": chat, "message_id": cb["message"]["message_id"],
                                                      "reply_markup": {"inline_keyboard": []}})
                    tg_api("sendMessage", {"chat_id": chat, "reply_to_message_id": cb["message"]["message_id"],
                                           "text": "✅ Будет на сайте в течение 15 минут" if dec == "yes" else "❌ Не публикуется"})
                except Exception:
                    pass
                log(f"Владелец: {'ОДОБРИЛ' if dec == 'yes' else 'ОТКЛОНИЛ'} {k}")
    if not st.get("chat"):
        return
    for k, x in list(q.items()):
        if hours_since(x["since"]) > 72:
            q.pop(k)                      # без ответа 3 дня — новость устарела, не публикуем
            continue
        if x.get("sent"):
            continue
        what = "Новость" if x["kind"] == "t" else "Пояснение"
        text = f"🚨 {what} о криминале — публиковать?\n\n{x['title']}\n\n{x['text'][:600]}"
        try:
            tg_api("sendMessage", {"chat_id": st["chat"], "text": text, "reply_markup": {"inline_keyboard": [[
                {"text": "✅ Публиковать", "callback_data": f"yes|{k}"},
                {"text": "❌ Не надо", "callback_data": f"no|{k}"}]]}})
            x["sent"] = now_iso()
        except Exception as e:
            log(f"Telegram отправка: {e}")
            break


def review(store, kind, title, draft, src, key):
    """Второй ИИ проверяет текст по источникам. True — можно публиковать. Решения пишутся в журнал data → review_log."""
    if not (AI_REVIEW and src):
        return True
    try:
        out = ai_call(REVIEW_PROMPT.format(kind=kind, draft=draft[:6000], sources="\n\n".join(src["blocks"])[:24000]),
                      key, REVIEW_TOOL)
    except Exception as e:
        log(f"редактор не ответил ({title}): {e} — публикую без проверки")
        return True
    ok = out.get("verdict") != "block"
    REVIEW_EDITS[:] = (out.get("edits") or []) if out.get("verdict") == "minor" else []
    REVIEW_CRIME[0] = bool(out.get("crime"))
    journal = store.setdefault("review_log", [])
    journal.append({"time": now_iso(), "kind": kind, "title": title[:120],
                    "verdict": out.get("verdict") if out.get("verdict") in ("ok", "minor", "block") else "ok",
                    "reason": str(out.get("reason", ""))[:200]})
    store["review_log"] = journal[-300:]
    if not ok:
        log(f"РЕДАКТОР СНЯЛ ({kind}) «{title}»: {out.get('reason', '')}")
    return ok


def news_draft(t, res):
    parts = [f"{t['term']}: {res.get('headline', '')}"]
    for label, k in (("Why trending", "why"), ("Behind it", "behind"), ("", "summary"), ("What happens next", "next")):
        if (res.get(k) or "").strip():
            parts.append((label + ": " if label else "") + res[k])
    if res.get("key_points"):
        parts.append("Key facts: " + "; ".join(res["key_points"]))
    if (res.get("unknown") or "").strip():
        parts.append("Unknown: " + res["unknown"])
    return "\n\n".join(parts)


def summarize(store):
    key = api_key()
    if not key:
        return 0
    done = 0
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    new_today = sum(1 for x in store["topics"].values() if x.get("ai_day") == today)
    # лимит распределяем по суткам США: ночью не тратим всё, днём (когда трендов больше всего) остаётся запас
    et_hour = to_et(datetime.now(timezone.utc))[0].hour
    allowed = min(MAX_NEW_PER_DAY, math.ceil(MAX_NEW_PER_DAY * (et_hour + 1) / 24) + 2)
    for x in store["topics"].values():      # темы, снятые редактором по старым правилам, — ещё один шанс по новым
        if (x.get("blocked") or "").startswith("review:") and x.get("rv_retry") != RULES_V and hours_since(x["first_seen"]) < 48:
            x.pop("blocked"); x["rv_retry"] = RULES_V
    cur = [store["topics"][s] for s in store.get("current", []) if s in store["topics"]]
    cur = mixed_order(cur)            # крупные вперемешку со средними
    # плюс опубликованные раньше по старым правилам — переписываем постепенно
    cur += [x for x in store["topics"].values() if x.get("ai") and x["ai"].get("rules") != RULES_V
            and x["ai"].get("rw_tried") != RULES_V and not x.get("blocked") and x not in cur]
    rewrites = 0
    for t in cur:
        if done >= AI_PER_RUN:
            break
        ai = t.get("ai")
        vague = ai and re.search(r"draws? interest|\btrend|search|ahead of|buzz|attention", ai.get("headline", ""), re.I)
        old_rules = ai and ai.get("rules") != RULES_V and ai.get("rw_tried") != RULES_V and rewrites < REWRITE_PER_RUN
        newest = max((a["time"] for a in t["articles"]), default="")
        stale = ai and hours_since(ai.get("made", t["first_seen"])) > 36 and newest > ai.get("made", "") \
            and ai.get("stale_tried") != today
        if stale:
            ai["stale_tried"] = today        # одна попытка обновить в день
        if ai and not vague and not old_rules and not stale and len(t["articles"]) - ai.get("n_articles", 0) < 3:
            continue                     # (stale: тема снова в трендах, а текст старый — «Реал» про прошлое Класико)
        if old_rules:
            rewrites += 1
            ai["rw_tried"] = RULES_V        # одна попытка переписать; не вышло — остаётся прежний текст
        if generic_term(t["term"]):
            continue                     # «TV», «News Today» — слишком общие запросы, страница о них бесполезна
        if not ai and t.get("thin_at") and len(t["articles"]) - t["thin_at"] < 2:
            continue                     # раньше были одни заголовки; ждём новых статей
        if not ai and new_today >= allowed:
            continue                     # лимит на это время суток исчерпан; обновлять старые можно
        dig_today = store.setdefault("dig_days", {}).get(today, 0)
        do_dig = DIG and not ai and dig_today < DIG_PER_DAY
        res = write_summary(t, key, do_dig=do_dig)
        if do_dig and (t.get("dig") or {}).get("made", "") >= store.get("_run_started", "~"):
            store["dig_days"] = {today: dig_today + 1}       # считаем только сегодняшние
        if res and re.search(r"(?i)according to|\b(reported|reports? (say|said))\b|reddit|headlines? (say|said|report)", res.get("summary", "")):
            res = write_summary(t, key, "Do not cite outlets, reports, headlines or Reddit at all. Tell the facts directly in your own words.") or res
        if res:
            draft = news_draft(t, res)
            ok = review(store, "news summary", f"{t['term']}: {res.get('headline', '')}", draft, RUN_SOURCES.get(t["slug"]), key)
            for attempt in range(2):             # до двух попыток исправить по замечаниям редактора
                if ok:
                    break
                res = write_summary(t, key, store["review_log"][-1]["reason"])
                if not res:
                    break
                draft = news_draft(t, res)
                ok = review(store, f"news summary (fix {attempt + 1})", f"{t['term']}: {res.get('headline', '')}", draft,
                            RUN_SOURCES.get(t["slug"]), key)
            if not ok:
                RUN_SOURCES.pop(t["slug"], None)
                if not ai:                       # новая тема — не публикуем; у старой оставляем прежнюю проверенную сводку
                    t["blocked"] = "review: " + store["review_log"][-1]["reason"]
                continue
            if REVIEW_EDITS:
                fixed = apply_edits(res, REVIEW_EDITS, ["headline", "why", "behind", "summary", "next", "key_points", "unknown"])
                store["review_log"][-1]["fixed"] = fixed
                if fixed:
                    log(f"редактор сам исправил {fixed} мест(а) в '{t['term']}'")
            if REVIEW_CRIME[0] and not ai:
                hold_for_owner(store, "t", t["slug"], f"{t['term']}: {res.get('headline', '')}", res.get("summary", ""))
            if not ai:
                t["ai_day"] = today; new_today += 1
            t["ai"] = res; done += 1
    return done


# ---------- объяснения: что люди будут гуглить после новости ----------
def suggest(q):
    """Подсказки Google (то, что выпадает при вводе в поиск) — реальные запросы людей в США."""
    url = "https://suggestqueries.google.com/complete/search?" + urllib.parse.urlencode(
        {"client": "firefox", "hl": "en", "gl": "us", "q": q})
    data = json.loads(get(url, timeout=15).decode("utf-8", "replace"))
    return [s for s in data[1] if isinstance(s, str)]


def demand(item):
    """Ищут ли это на самом деле. Возвращает (да/нет/None если подсказки недоступны, список вопросов людей)."""
    key = [w for w in words(item["subject"]) if len(w) > 2] or words(item["subject"])
    got, failed = [], 0
    lead = "who is " if item.get("kind") == "person" else "what is "
    for q in (item["subject"], item["query"], lead + item["subject"]):
        try:
            got += suggest(q.lower())
        except Exception:
            failed += 1
        time.sleep(0.3)
    if failed == 3:
        return None, []
    qs = []
    for s in got:
        if all(k in words(s) for k in key) and s.lower() != item["subject"].lower() and s not in qs:
            qs.append(s)
    hit = any(all(k in words(s) for k in key) for s in got)
    return hit, qs[:8]


EXPLAIN_PROMPT = """You write short explainer pages for a US website. A reader just saw a news story and searched Google for:
"{query}"

Subject: {subject} ({kind})
Why it is in the news now: {headline}. {summary}
Questions Americans are typing into Google about it: {questions}

Write a page that answers the search directly.
Rules:
- Look at how people actually type the question (the search phrases given). If they spell the key word in several ways
  (with/without a space or hyphen, common misspellings), mention the variants ONCE, naturally, e.g. "also written
  tele-rally or tele rally", and use one variant in an FAQ question. Never stuff keywords.
- About crimes and people: write ONLY what the sources say, word it as "police said", "prosecutors allege", "was charged
  with", never call anyone guilty before a conviction, never name victims, witnesses, private persons or minors.
- NEVER write about religion in any way (no religions, churches, holy days, religious figures or beliefs), and never
  about illegal goods or activities (drugs, piracy, hacking, fakes, weapons-making). If the subject touches either, set ok=false.
- The page must match the search EXACTLY: the title contains the search phrase "{query}" word for word (you may add a
  short tail, e.g. "Apple pro and tell event date: Oct. 28 in Los Angeles"), and the FIRST sentence of the answer repeats
  the key words of the search and gives the concrete answer at once (a date, a name, a place, a definition) — no warm-up.
- Then a direct answer of 40-60 words in total: what/who it is, in plain words. Then the specifics, then why it matters now.
- The reader is an ordinary American adult. NEVER explain what everyone knows: what Apple, Google, the NFL, the NBA,
  the Premier League, soccer/football, a touchdown, Congress, a senator or an election is. No sentences like
  "X is a technology company that makes phones" or "football, called soccer in the US, is the sport he plays".
  Explain only what a typical American would really not know (a foreign league, a new law, a niche term).
- Never repeat yourself: the body must not restate the answer. Every sentence adds a NEW concrete fact — a number,
  a date, a name, a place, a result, an age, a position, a record. If you have no new fact, write less; short is fine.
- For a person: age (only if a source states it), nationality, club/company/office, role or position, how they got
  there, their best-known achievement, and what happened now. For an event or law: date, place, who is involved,
  what exactly it does or decides, what happens next.
- Facts about the current situation, people, numbers and dates must come ONLY from the sources below.
- For general background you may use well-established, uncontroversial public knowledge: a definition, how a rule works,
  the year a famous film came out, where a city or landmark is, what a well-known organization does. Never guess beyond that.
- Do NOT name news outlets, websites or social networks in the text, and never write "according to", "reported" or "reports say";
  just state the facts directly. The sources are listed on the page.
- Never invent or guess personal details (age, family, salary, address, health). Include them only if the sources state them.
- For anything upcoming (release date or time, price, cast, line-up, specs, venue): give it ONLY if the sources say it is
  officially announced or confirmed. If it is a rumor, leak or prediction, say so plainly ("not yet announced", "reported but
  not confirmed by Apple"); never present a rumored or guessed date or price as fact, and never promise an answer you don't have.
- Answer only the people's questions that the sources (or well-established general knowledge) can answer; skip the rest.
- Answer only questions ABOUT the subject (what, who, where, when, how it works, why it matters). Skip personal advice questions:
  health, diet, training, medical, legal, money or betting advice ("when should runners eat", "how to avoid cramps").
- Own words only; never reuse more than 5 words in a row from a source. No hype, no opinions.
- Tone: a 1930s American newspaper correspondent, formal and exact but clear to a modern reader; short paragraphs.
- Set "ok": false if this is a private individual (not a public figure), a minor, a crime victim, if the sources don't give enough to
  explain it, or if the subject is sexual, extremist, or about weapons, drugs, self-harm or gambling.

SOURCES:
{sources}"""

EXPLAIN_TOOL = {
    "name": "publish_page",
    "description": "Return the explainer page.",
    "input_schema": {"type": "object", "properties": {
        "ok": {"type": "boolean"},
        "title": {"type": "string", "description": "correct English: a grammatical question ending in '?' then a short tail; 'What are' for plurals ('What are nonfarm payrolls?'), never 'What is Oil Prices'; proper names capitalized (Cyber Monday, TikTok, NFL); contains the search phrase word for word, max 70 characters; a specific tail with a fact (date, team, role), never the word 'explained'. For a word or term, put its meaning in the tail, e.g. 'What is a telerally? Meaning of Trump\\'s phone rallies'"},
        "answer": {"type": "string", "description": "direct answer, 40-60 words"},
        "body": {"type": "string", "description": "1-3 short paragraphs of NEW concrete facts (no restating the answer, no common-knowledge definitions), separated by \\n\\n"},
        "in_the_news": {"type": "string", "description": "1-2 sentences: why it is in the news now"},
        "faq": {"type": "array", "items": {"type": "object", "properties": {
            "q": {"type": "string"}, "a": {"type": "string"}}, "required": ["q", "a"]}},
    }, "required": ["ok", "title", "answer", "body", "in_the_news"]},
}


def _clean(o):
    """Убирает мусор вроде \\' и \\" из ответов ИИ."""
    if isinstance(o, str):
        return o.replace("\\'", "'").replace('\\"', '"').strip()
    if isinstance(o, list):
        return [_clean(v) for v in o]
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    return o


def short_desc(s, n=155):
    """Описание для Google: обрезаем по границе слова, а не посреди."""
    s = re.sub(r"\s+", " ", s or "").strip()
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0].rstrip(",;:—-")
    return cut + "…"


def wiki_intro(subject, context=""):
    """Короткая справка из Википедии (возраст, должность, клуб…) — чтобы пояснение было не только о сегодняшней новости."""
    try:
        q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": subject, "srlimit": 3, "format": "json"})
        for h in json.loads(get("https://en.wikipedia.org/w/api.php?" + q)).get("query", {}).get("search", []):
            if _match(subject, h["title"]):
                d = json.loads(get("https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(h["title"].replace(" ", "_"))))
                cw = set(words(context))
                about = [w for w in words(d.get("description", "") + " " + d.get("extract", "")[:300])
                         if len(w) > 4 and w not in words(subject)]
                same = not context or sum(1 for w in set(about) if w in cw) >= 3   # тот же человек, а не тёзка
                if d.get("type") == "standard" and len(d.get("extract", "")) > 150 and same:
                    return d["title"], d["extract"][:1500], d.get("content_urls", {}).get("desktop", {}).get("page", "")
                break
    except Exception:
        pass
    return None


def add_wiki(src, subject):
    """Добавляем справку из Википедии к источникам (и писатель, и редактор видят одно и то же)."""
    w_ = wiki_intro(subject, " ".join(src.get("texts", []))[:20000])
    if not w_:
        return src
    src = dict(src)
    src["blocks"] = list(src["blocks"]) + [f"[W] Wikipedia background on {w_[0]} (stable facts; the news sources win if they differ):\n{w_[1]}"]
    src["texts"] = list(src["texts"]) + [w_[1]]
    if w_[2]:
        src["links"] = list(src["links"]) + [("Wikipedia", w_[0], w_[2])]
    return src


WRITE_FAIL = [""]          # почему ИИ не написал пояснение (для журнала)


TITLE_LESSONS = ""   # уроки по заголовкам из Search Console: что мы написали и что люди на самом деле вводили
STOPW = set("a an the is are was were what who where when why how does do did of in on for to and or vs its it s".split())


def title_lessons(store):
    """Сравниваем наши заголовки с реальными запросами людей (Search Console, 28 дней): где совпало — хорошие
    примеры, где люди искали другими словами — ошибки. Это обучение писателя на наших же данных."""
    rows = (store.get("gsc") or {}).get("rows") or []
    ex = store.get("explainers", {})
    byp = {}
    for r in rows:
        path = urllib.parse.urlparse(r.get("page", "")).path
        if not path.startswith("/x/") or not r.get("q"):
            continue
        slug = path[3:].replace(".html", "").strip("/")
        if slug in ex:
            a = byp.setdefault(slug, {}).setdefault(r["q"], [0, 0, 99.0])
            a[0] += r["impr"]; a[1] += r["clicks"]; a[2] = min(a[2], r["pos"])
    good, bad = [], []
    for slug, qs in byp.items():
        impr = sum(v[0] for v in qs.values())
        if impr < 15:
            continue
        top = sorted(qs.items(), key=lambda kv: -kv[1][0])[:3]
        title = ex[slug]["title"]
        tw = set(words(title))
        q0 = top[0][0]
        tl = title.lower()
        miss = [w for w in words(q0) if w not in STOPW and w not in tw and w[:5] not in tl
                and not any(t_[:5] == w[:5] for t_ in tw)]
        qtxt = ", ".join(f'"{q}"' for q, _ in top)
        if top[0][1][2] <= 5 and (not miss or sum(v[1] for v in qs.values()) >= 3):
            good.append((impr, f'- GOOD: we titled "{title}"; people typed {qtxt}; we rank in the top 5.'))
        elif miss or not set(words(q0)[:2]) & tw:
            bad.append((impr, f'- MISS: we titled "{title}"; people actually typed {qtxt} — '
                              f'the title should have used their words ({", ".join(miss) or q0}).'))
    good = [l for _, l in sorted(good, reverse=True)[:5]]
    bad = [l for _, l in sorted(bad, reverse=True)[:8]]
    if not (good or bad):
        return ""
    return ("LESSONS FROM OUR OWN GOOGLE DATA — what we titled vs. what Americans really typed. Learn the pattern: "
            "people search with short plain words (\"where is X from\", \"X manager\", \"what does X mean\", \"is X real\"), "
            "not with our phrasing. Put THEIR likely words in the title:\n" + "\n".join(good + bad))


def write_explainer(item, t, src, questions, key, feedback="", max_runs=1):
    ai = t.get("ai") or {}
    prompt = EXPLAIN_PROMPT.format(query=item["query"], subject=item["subject"], kind=item["kind"],
                                   headline=ai.get("headline", ""), summary=ai.get("summary", "")[:900],
                                   questions="; ".join(questions) or "(no data)", sources="\n\n".join(src["blocks"]))
    if feedback:
        prompt += ("\n\nAn editor rejected your previous draft for this reason: " + feedback
                   + "\nFix it. Answer only what the sources or well-established general knowledge support; drop the rest.")
    for attempt in range(3):
        try:
            out = ai_call(prompt, key, EXPLAIN_TOOL)
        except Exception as e:
            log(f"объяснение '{item['subject']}' не написано: {e}")
            WRITE_FAIL[0] = f"ошибка ИИ: {str(e)[:80]}"
            return None
        if not out.get("ok"):
            WRITE_FAIL[0] = "ИИ отказался (ok=false): мало данных или тема не подходит"
            return None
        full = " ".join([out.get("answer", ""), out.get("body", ""), out.get("in_the_news", "")]
                        + [f.get("a", "") for f in out.get("faq", [])])
        hits = copied(full, src["texts"])
        if not hits or copy_runs(full, src["texts"], n=8, nums=max_runs <= 1) <= max_runs:
            return out
        WRITE_FAIL[0] = "три раза повторял источник: " + "; ".join(hits[:2])
        bad = "; ".join(f'"{h}"' for h in hits[:5])
        prompt += f"\n\nYour previous draft repeated these word sequences from the sources: {bad}. Rewrite in different words."
    return None


def term_item(t):
    """Пояснение о самом популярном запросе: «Кто такой Яксель Лендеборг?», «Что такое Hunter's Moon?»."""
    term = t["term"]
    if generic_term(term) or re.search(r"(?i)\bvs\.?\b| - |score|tonight|today|stats|standings|schedule|news|stock|weather|"
                                       r"hints|injury|trade|rumors|rankings?|fantasy|picks|props|lineups?|odds|prediction|live|highlights|week \d+|\d{4}", term) or len(term.split()) > 4:
        return None                       # матчи, счёт, «сегодня» — объяснять нечего, это новость
    mp = t.get("main_person") or ""
    person = bool(mp) and _match(term, mp) and len(mp.split()) >= 2      # «Boston» — не человек
    if not person and len(term.split()) == 1:
        return None                       # одно общее слово («Coach», «Cancer») — пояснять нечего
    if not person and re.fullmatch(r"[A-Z][a-z'\-]+(?: [A-Z][a-z'\-]+){1,2}(?: (?:Jr|Sr|II|III)\.?)?", term) and not TEAM_RE.search(term):
        return trend_item(t)              # похоже на имя человека — по подсказкам Google решаем: «who is» или «what is»
    return {"subject": mp if person else term, "query": ("who is " if person else "what is ") + (mp if person else term).lower(),
            "kind": "person" if person else "other"}


_WIKI_NEW = {}


def wiki_is_new(subject):
    """Нет статьи в Википедии или она создана меньше 60 дней назад — по этой теме хороших ответов в интернете ещё мало."""
    if subject in _WIKI_NEW:
        return _WIKI_NEW[subject]
    # поиск статьи, потом дата её первой правки (rvlimit работает только для одной страницы — отдельный запрос)
    q = urllib.parse.urlencode({"action": "query", "list": "search", "srsearch": subject, "srlimit": 3, "format": "json"})
    hits = json.loads(get("https://en.wikipedia.org/w/api.php?" + q)).get("query", {}).get("search", [])
    new = True
    for h in hits:
        if _match(subject, h.get("title", "")):
            q2 = urllib.parse.urlencode({"action": "query", "titles": h["title"], "prop": "revisions", "rvprop": "timestamp",
                                         "rvdir": "newer", "rvlimit": 1, "format": "json", "formatversion": 2})
            pg = (json.loads(get("https://en.wikipedia.org/w/api.php?" + q2)).get("query", {}).get("pages") or [{}])[0]
            first = ((pg.get("revisions") or [{}])[0].get("timestamp") or "")
            new = not first or hours_since(first.replace("Z", "+00:00")) < 24 * 60
            break
    _WIKI_NEW[subject] = new
    return new


def best_phrase(item, questions):
    """Главная фраза страницы — как её на самом деле вводят в Google (подсказки идут от самой частой).
    Берём подсказку с тем же вопросительным словом, что и наш вопрос («who is …»), иначе оставляем свой вопрос."""
    own = item["query"].strip()
    qw = (re.match(r"(?i)(what|who|where|when|how|why)\b", own) or [None])[0]
    pick = own
    for q in questions:
        if ASK_BAD.search(q):
            continue
        if qw and q.lower().startswith(qw.lower() + " ") and all(w in words(q) for w in words(item["subject"])):
            pick = q
            break
    # имя/название — с заглавных букв, как в оригинале (подсказки Google все строчными)
    return re.sub(re.escape(item["subject"]), item["subject"], pick, flags=re.I)


def term_sources(t):
    """Статьи по тренду, для которого не писалась новость: нужно минимум 2 полных текста от разных изданий."""
    picks, outlets = [], set()
    for a in sorted(t["articles"], key=lambda a: ("news.google.com" not in a["url"], a["time"]), reverse=True):
        if a["source"] not in outlets:
            outlets.add(a["source"]); picks.append(a)
        if len(picks) >= 5:
            break
    if len(picks) < 2:
        return None
    texts, blocks = [], []
    for i, a in enumerate(picks, 1):
        body = article_text(a["url"])
        texts.append(a["title"] + " " + body)
        blocks.append(f"[{i}] {a['source']} — {a['title']}\n" + (body or "(HEADLINE ONLY)"))
    if sum(1 for x in texts if len(x) > 400) < 2:
        return None
    return {"texts": texts, "blocks": blocks, "links": [(a["source"], a["title"], a["url"]) for a in picks]}


TEAM_RE = re.compile(r"(?i)\b(football|basketball|baseball|soccer|hockey|university|college|state|fc|club|united|city|county|"
                     r"school|team|league|cup|bowl|award|festival|act|bill|party|company|inc|news)\b")


FU_PROMPT = """Here are full news articles about the trending Google search "{term}". Read them carefully.
- NEVER mention religion in any way (no religion, church, faith, holy day, religious figure or belief) — leave such details out.
{heads}

Predict FOLLOW-UP SEARCHES: after reading this news, what will ordinary Americans google next because they don't know it
or want to know more? An unfamiliar term, law or rule, place, organization, product, event, or a public figure most people
don't know well. Give 0-3 items. Only things these articles name and give facts about. Never private individuals (non-public people, victims,
private suspects, minors). Skip household names everyone already knows (e.g. Taylor Swift, LeBron James, Apple, the NFL,
Congress, Boston). "subject" = the thing itself as people would type it (1-5 words); "query" = the exact search, e.g.
"what is a continuing resolution", "who is sam laporta". TOP PRIORITY (this is where we win in Google): unfamiliar WORDS and TERMS from the story — new coinages and slang (e.g. \"telerally\"), jargon from politics, law, sports, finance, tech or science, acronyms, rule names, nicknames of movements. People google \"what is a X\", \"X meaning\", \"X definition\". THEN: brand-new names (a new product, event name, show, law,
rookie, newcomer) the internet has not explained yet, and named FUTURE events with a date in the articles (set "date").
Real examples — what Americans actually searched after past news (learn the pattern):
{lessons}"""

FU_TOOL = {"name": "followups", "description": "Follow-up searches.", "input_schema": {"type": "object", "properties": {
    "followups": AI_TOOL["input_schema"]["properties"]["followups"]}, "required": ["followups"]}}
FU_PER_RUN = 6        # сколько чужих трендов (без нашей новости) читать целиком за проход


def trend_followups(t, key, store=None):
    """Что люди будут гуглить после этого тренда — читаем статьи целиком, даже если нашей новости о нём нет.
    Возвращает (кандидаты, источники) — источники потом идут в пояснение, второй раз не скачиваем."""
    src = term_sources(t)
    if not src:
        return [], None
    heads = "\n\n".join(b[:3000] for b in src["blocks"])
    try:
        out = ai_call(FU_PROMPT.format(term=t["term"], heads=heads, lessons=break_lessons(store)), key, FU_TOOL, max_tokens=600)
    except Exception as e:
        log(f"кандидаты '{t['term']}': {e}")
        return [], None
    fu, today = [], to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    for f in out.get("followups") or []:
        subj = re.sub(r"\s+", " ", str(f.get("subject", ""))).strip()
        if 2 < len(subj) <= 60 and latin(subj) and not bad_text(subj, user_blocks()):
            d_ = str(f.get("date", "") or "")[:10]
            fut = bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", d_)) and d_ >= today
            fu.append({"subject": subj, "query": str(f.get("query", ""))[:90].strip() or subj, "kind": f.get("kind", "other"),
                       "future": fut, "date": d_ if fut else ""})
    return fu[:3], src


# ───────── Срочные новости: ловим событие до Google Trends и заранее отвечаем на вопросы, которые люди начнут гуглить ─────────
NEWS_FEEDS = [
    ("NPR", "https://feeds.npr.org/1001/rss.xml"), ("CBS News", "https://www.cbsnews.com/latest/rss/main"),
    ("ABC News", "https://abcnews.go.com/abcnews/topstories"), ("NBC News", "https://feeds.nbcnews.com/nbcnews/public/news"),
    ("Fox News", "https://moxie.foxnews.com/google-publisher/latest.xml"), ("The Guardian", "https://www.theguardian.com/us-news/rss"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"), ("BBC", "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml"),
    ("The Hill", "https://thehill.com/news/feed/"), ("CNBC", "https://www.cnbc.com/id/100003114/device/rss/rss.html"),
    ("ESPN", "https://www.espn.com/espn/rss/news"), ("Variety", "https://variety.com/feed/"), ("Deadline", "https://deadline.com/feed/"),
    ("The Verge", "https://www.theverge.com/rss/index.xml"), ("Engadget", "https://www.engadget.com/rss.xml"),
    ("New York Times", "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml"), ("Politico", "https://rss.politico.com/politics-news.xml"),
]
BREAK_PER_RUN = 1          # сколько срочных историй разбирать за проход (каждые 15 минут)
BREAK_PER_DAY = 8          # и за сутки
BREAK_MIN_OUTLETS = 3      # история «большая», если за 3 часа о ней написали минимум 3 разных издания
_BSTOP = set("after amid over says said will with from that this have been were their they about into than more what when "
             "where which would could could while news live update updates video watch report reports first last year years "
             "week today here just still also make makes made back down only some other most like".split())


def feed_items():
    """Свежие статьи из лент крупных изданий США (прямые ссылки — тексты читаются)."""
    out = []
    for name, url in NEWS_FEEDS:
        try:
            root = ET.fromstring(get(url, timeout=20))
        except Exception:
            continue
        items = list(root.iter("item")) or list(root.iter("{http://www.w3.org/2005/Atom}entry"))
        for it in items[:40]:
            title = (it.findtext("title") or it.findtext("{http://www.w3.org/2005/Atom}title") or "").strip()
            link = (it.findtext("link") or "").strip()
            if not link:
                le = it.find("{http://www.w3.org/2005/Atom}link")
                link = le.get("href", "") if le is not None else ""
            when = it.findtext("pubDate") or it.findtext("{http://www.w3.org/2005/Atom}updated") or it.findtext("{http://www.w3.org/2005/Atom}published") or ""
            try:
                t = (parsedate_to_datetime(when) if "," in when else datetime.fromisoformat(when.replace("Z", "+00:00")))
                t = t.astimezone(timezone.utc).replace(microsecond=0).isoformat()
            except Exception:
                continue
            if title and link and hours_since(t) <= 6:
                out.append({"title": html.unescape(re.sub(r"<[^>]+>", "", title)), "url": link, "source": name, "time": t})
    return out


def story_words(title):
    return {w for w in words(title) if len(w) > 3 and w not in _BSTOP and not w.isdigit()}


def clusters(items):
    """Группируем статьи разных изданий об одном событии (общие значимые слова в заголовках)."""
    groups = []
    for a in sorted(items, key=lambda a: a["time"]):
        w = story_words(a["title"])
        best = None
        for g in groups:
            if len(w & g["words"]) >= 2 and len(w & g["words"]) / max(1, min(len(w), len(g["words"]))) >= 0.34:
                best = g; break
        if best:
            best["items"].append(a); best["words"] |= w
        else:
            groups.append({"items": [a], "words": set(w)})
    out = []
    for g in groups:
        srcs = {a["source"] for a in g["items"]}
        if len(srcs) >= BREAK_MIN_OUTLETS and hours_since(min(a["time"] for a in g["items"])) <= 3:
            out.append(g)
    return sorted(out, key=lambda g: -len({a["source"] for a in g["items"]}))


BREAK_PROMPT = """BREAKING US news. Several outlets just published these articles. Read them carefully.
- About crimes and people: write ONLY what the sources say, word it as "police said", "prosecutors allege", "was charged
  with", never call anyone guilty before a conviction, never name victims, witnesses, private persons or minors.
- NEVER mention religion in any way (no religion, church, faith, holy day, religious figure or belief) — leave such details out.
{arts}

1) Name the event category in 1-3 words (e.g. "plane crash", "shooting", "storm", "celebrity death", "court ruling",
   "product launch", "trade", "election result").
2) Predict what ordinary Americans will google in the next hours and days because of this event, that the internet has
   not explained yet. TOP PRIORITY : unfamiliar WORDS and TERMS from the story — new coinages and slang (e.g. \"telerally\"), jargon from politics, law, sports, finance, tech or science, acronyms, rule names, nicknames of movements. People google \"what is a X\", \"X meaning\", \"X definition\". 
   Think like the people who read this news: the place where it happened, the aircraft/vehicle/model,
   the company or agency involved, an unfamiliar term or rule from the story, what happens next (e.g. "how long does an
   NTSB investigation take"), the event itself ("what happened in ..."). Public figures only if named in the articles and
   not household names. NEVER private individuals (victims, their families, crew members who are not public figures,
   private suspects, minors) — no pages about them at all.
Lessons from past events — what Americans really searched afterwards:
{lessons}
Give 0-3 follow-up searches; "query" is the exact phrase people will type. Only things these articles name and give facts about."""

BREAK_TOOL = {"name": "breaking", "description": "Category and follow-up searches.", "input_schema": {"type": "object", "properties": {
    "category": {"type": "string"}, "followups": AI_TOOL["input_schema"]["properties"]["followups"]}, "required": ["category", "followups"]}}


def break_lessons(store):
    store = store or {}
    log_ = [p for p in store.get("predict_log", []) if p.get("actual")]
    lines = []
    for p in log_[-12:]:
        hit = [q for q in p["actual"] if q.get("ours")]
        lines.append(f'- {p["category"]} ("{p["title"][:70]}"): people searched ' + ", ".join(f'"{q["term"]}"' for q in p["actual"][:5])
                     + (f'; we predicted correctly: {", ".join(q["term"] for q in hit)}' if hit else "; we missed these"))
    seed = ['- plane crash ("Learjet 60 crashes in Palm Beach County, Florida, nine killed", Nov. 1, 2026; 2M+ searches): '
            '"what is a learjet", "how fast was the learjet going", "why did the learjet crash", "what happened in west palm beach", '
            '"did a plane crash in florida today"; days later "what does the elevator on a plane do"',
            '- election victory speech (Abdul El-Sayed calls JD Vance "habibi", Nov. 2026): "what does habibi mean", '
            '"what does habibi mean in arabic", then "habibi meaning" (100K) — ONE unfamiliar word from a speech beat everything else',
            '- election night (midterms 2026): "what is a lame duck president" (50K), "what are provisional ballots", '
            '"what does runoff election mean", "what is gop", "what is rino", "what does no election mean", "what are the swing states"',
            '- clock change (daylight saving time ended Nov. 1, 2026): "what does daylight saving time end mean", "did the time change last night"',
            '- new slang in the news (Collins word of the year): "mogging meaning", "what is mogging"']
    return "\n".join(seed + lines) + (("\n\n" + TITLE_LESSONS) if TITLE_LESSONS else "")


def breaking_candidates(store, key):
    """Срочные события из лент изданий → что люди будут гуглить → кандидаты в пояснения (с прочитанными статьями)."""
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    days = store.setdefault("break_days", {})
    if days.get(today, 0) >= BREAK_PER_DAY:
        return []
    try:
        items = feed_items()
    except Exception as e:
        log(f"срочные новости: {e}"); return []
    seen = store.setdefault("break_seen", [])
    out, done = [], 0
    for g in clusters(items):
        if done >= BREAK_PER_RUN or days.get(today, 0) >= BREAK_PER_DAY:
            break
        sig = " ".join(sorted(g["words"]))[:300]
        if any(len(set(sig.split()) & set(o.split())) >= 4 for o in seen[-300:]):
            continue                                   # это событие уже разбирали
        seen.append(sig); del seen[:-300]
        picks, outlets = [], set()
        for a in sorted(g["items"], key=lambda a: a["time"], reverse=True):
            if a["source"] not in outlets:
                outlets.add(a["source"]); picks.append(a)
        texts, blocks = [], []
        for i, a in enumerate(picks[:5], 1):
            body = article_text(a["url"])
            texts.append(a["title"] + " " + body)
            blocks.append(f"[{i}] {a['source']} — {a['title']}\n" + (body or "(HEADLINE ONLY)"))
        if sum(1 for x in texts if len(x) > 400) < 2:
            continue
        src = {"texts": texts, "blocks": blocks, "links": [(a["source"], a["title"], a["url"]) for a in picks[:5]]}
        try:
            res = ai_call(BREAK_PROMPT.format(arts="\n\n".join(b[:3000] for b in blocks), lessons=break_lessons(store)),
                          key, BREAK_TOOL, max_tokens=700)
        except Exception as e:
            log(f"срочные: {e}"); continue
        n_ = days.get(today, 0); days.clear(); days[today] = n_ + 1; done += 1
        head = picks[0]["title"]
        bslug = "b-" + slugify(" ".join(sorted(story_words(head), key=len, reverse=True)[:4]))[:40]
        fu = []
        for f in res.get("followups") or []:
            subj = re.sub(r"\s+", " ", str(f.get("subject", ""))).strip()
            if 2 < len(subj) <= 60 and latin(subj) and not bad_text(subj, user_blocks()):
                fu.append({"subject": subj, "query": str(f.get("query", ""))[:90].strip() or subj,
                           "kind": f.get("kind", "other"), "breaking": True})
        store.setdefault("predict_log", []).append({"time": now_iso(), "title": head, "category": str(res.get("category", ""))[:40],
                                                    "words": sorted(g["words"])[:40], "predicted": [x["query"] for x in fu[:3]]})
        del store["predict_log"][:-200]
        log(f"СРОЧНО ({len(outlets)} изд.): {head} → {[x['query'] for x in fu]}")
        t = {"term": head, "slug": bslug, "articles": [], "traffic": [], "ai": {"headline": head, "summary": ""}}
        for item in fu[:3]:
            out.append((bslug, src, t, item, 10 ** 6))
    return out


def learn_breaking(store):
    """Учимся: что люди РЕАЛЬНО загуглили после события (новые темы Google Trends за 72 часа со словами из события)
    и совпало ли это с нашим прогнозом. Итоги идут в подсказку для следующих событий."""
    for p in store.get("predict_log", []):
        if p.get("actual") is not None or hours_since(p["time"]) < 24:
            continue
        w = set(p.get("words", []))
        actual = []
        for t in store.get("topics", {}).values():
            if not (p["time"] <= t["first_seen"] <= (datetime.fromisoformat(p["time"]) + timedelta(hours=72)).isoformat()):
                continue
            blob = set(words(t["term"] + " " + " ".join(a["title"] for a in t["articles"][:10])))
            if len(blob & w) >= 3:
                ours = any(len(set(words(t["term"])) & set(words(q))) >= max(1, len(words(t["term"])) // 2) for q in p["predicted"])
                actual.append({"term": t["term"], "traffic": t["traffic"][-1][1] if t["traffic"] else 0, "ours": ours})
        if hours_since(p["time"]) >= 72 or actual:
            p["actual"] = sorted(actual, key=lambda a: -a["traffic"])[:8]


COMMON_WORDS = set("""oil gas price prices cost costs report reports job jobs market markets stock stocks rate rates
interest inflation economy weather forecast news election elections result results poll polls vote votes voting bitcoin
crypto gold silver dow nasdaq time change daylight saving holiday holidays sale sales deal deals black friday cyber monday
football basketball baseball soccer hockey game games team teams season playoff playoffs draft trade trades schedule
tickets movie movies show shows music song songs album concert tour award awards war tariff tariffs shutdown government
president senate house congress court supreme school schools snow storm rain hurricane tornado earthquake fire fires
flu covid vaccine car cars truck trucks phone iphone update ai apple google amazon tesla netflix""".split())


def trend_item(t):
    """Тренд без новости: «who is …» или «what is …» — выбираем то, что люди реально вводят в Google."""
    term = t["term"].strip()
    if generic_term(term) or len(term.split()) > 4 or re.search(r"(?i)\bvs\.?\b| - |score|tonight|today|stats|standings|"
                                                            r"schedule|news|stock|weather|hints|injury|trade|rumors|odds|"
                                                            r"prediction|live|highlights|\d{4}", term):
        return None
    if len(term.split()) == 1 and not re.match(r"[A-Z]", term):
        return None
    if all(w in COMMON_WORDS for w in words(term)):
        return None                       # «Oil prices», «Jobs report» — все знают, что это; в топ такие не выходят
    best, best_n = None, 0
    for qw in ("who is ", "what is "):
        try:
            got = suggest(qw + term.lower())
        except Exception:
            continue
        n = sum(1 for g in got if g.lower().startswith(qw) and all(w in words(g) for w in words(term)))
        if n > best_n:
            best, best_n = qw, n
        time.sleep(0.3)
    if best == "who is " and TEAM_RE.search(term):
        best = "what is "                 # «New Mexico Football» — это команда, а не человек
    if not best:
        return None
    if best == "what is " and re.search(r"(?i)(?<!s)s$", term.split()[-1]) and not TEAM_RE.search(term):
        best = "what are "
    return {"subject": term, "query": best + term.lower() if best != "who is " else best + term,
            "kind": "person" if best == "who is " else "other", "trend": True}


# ---- Длинный хвост: узкие вопросы из подсказок Google, на которые в интернете ещё нет точного ответа ----
LT_EVERY_H = 1          # как часто копаем подсказки (часов)
LT_PER_RUN = 1          # сколько узких вопросов за раз отдаём писателю
LT_PER_DAY = 4         # и не больше стольких в сутки
LT_PREFIXES = ["what is", "what does", "what happened to", "why did", "why is", "is", "where is", "how did", "when is"]
LT_ALPHA = "abcdefghijklmnopqrstuvwxyz"
LT_Q = re.compile(r"(?i)^(what|why|how|is|are|does|did|where|when|who|can|will)\b|\b(meaning|explained|mean)$")
LT_BAD = re.compile(r"(?i)\b(vs|versus|v|result|results|win|wins|won|winner|play|playing|game|match|highlights|lineup|squad|score|odds|stats|tickets|channel|stream|live|lyrics|near me|login|price|stock|weather|"
                    r"tonight|today|time is it|net worth|age|height|wife|husband|girlfriend|boyfriend|dating|nude|died|dead)\b")
BIG_SITES = ("wikipedia.org", "britannica.com", "merriam-webster.com", "dictionary.com", "espn.com", "mlb.com", "nfl.com",
             "nba.com", "nytimes.com", "cnn.com", "usatoday.com", "foxnews.com", "nbcnews.com", "people.com", "forbes.com",
             "investopedia.com", "imdb.com", "rottentomatoes.com", "apnews.com", "reuters.com", "bbc.com", "cbsnews.com",
             "abcnews.go.com", "washingtonpost.com", "theguardian.com", "variety.com", "hollywoodreporter.com", "ign.com",
             "gamespot.com", "si.com", "cbssports.com", "yahoo.com", "distractify.com", "screenrant.com", "netflix.com")


def web_results(q):
    """Что выдаёт поиск по вопросу (DuckDuckGo, без ключа): список (заголовок, адрес). Нужен, чтобы понять, есть ли уже ответ."""
    url = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": q, "kl": "us-en"})
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                                                             "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        page = r.read().decode("utf-8", "ignore")
    out = []
    for href, title in re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S):
        m = re.search(r"uddg=([^&]+)", href)
        link = urllib.parse.unquote(m.group(1)) if m else href
        if link.startswith("//"):
            link = "https:" + link
        if "duckduckgo.com" in link:
            continue
        out.append((html.unescape(re.sub(r"<[^>]+>", "", title)).strip(), link))
    return out[:10]


def supply(q):
    """Насколько тема уже закрыта: сколько результатов прямо отвечают на вопрос (все ключевые слова в заголовке),
    и есть ли среди них крупные сайты. Возвращает (точных, крупных, результаты) или None, если поиск недоступен."""
    try:
        res = web_results(q)
    except Exception as e:
        log(f"поиск для проверки конкуренции недоступен: {e}")
        return None
    if not res:
        return None                                   # пустая выдача — скорее сбой поиска, чем «ответа нет»
    key = [w for w in words(q) if w not in STOPW and w not in ("happened", "mean", "meaning", "explained", "now", "really",
                                                                "he", "she", "they", "his", "her", "still", "there", "this")]
    def covers(t):
        tw = words(t)
        n = sum(1 for w in key if any(w[:5] == x[:5] for x in tw))
        return key and n >= max(1, round(len(key) * 0.7))
    exact = [(t, u) for t, u in res if covers(t)]
    big = [u for _, u in exact[:6] if any(b in urllib.parse.urlparse(u).netloc for b in BIG_SITES)]
    return len(exact), len(big), res


LT_GOSSIP = re.compile(r"(?i)\b(married|marry|wife|husband|girlfriend|boyfriend|dating|together|engaged|divorce|split|broke up|"
                       r"pregnan|baby|kids|children|old|age|born|tall|height|weigh|weight|net worth|salary|make|makes|paid|"
                       r"college|alive|died|dead|death|kill|suicide|feet|dress|wear|trending|popular|still with|in love|relationship)\b")
LT_QFORM = re.compile(r"(?i)^(what|who|why|how|is|are|does|did|do|where|when|can|will|was|were)\b|\b(meaning|mean|explained|definition|stand for)$")


def laptop_live():
    """Вопросы из laptop/latest.json (сборщик на ноутбуке сам отправляет его каждые 3 часа): растущие запросы
    Google Trends и новые подсказки. Отбрасываем сплетни, религию, незаконное и всё не в форме вопроса."""
    path = os.path.join(HERE, "laptop", "latest.json")
    try:
        d = json.load(open(path, encoding="utf-8"))
    except Exception:
        return []
    if hours_since(datetime.fromisoformat(d["made"]).astimezone(timezone.utc).isoformat()) > 12:
        return []
    out, seen = [], set()
    cand = [(x.get("q", ""), x.get("g", 0)) for x in d.get("rising", []) if (x.get("g") or 0) >= 100]
    cand += [(x.get("s", ""), x.get("rel") or 0) for x in d.get("new_sugg", [])]
    reddit = list(d.get("reddit", []))
    try:                                          # отдельная программа на ноутбуке: laptop/reddit.json
        rd = json.load(open(os.path.join(HERE, "laptop", "reddit.json"), encoding="utf-8"))
        if hours_since(rd.get("made", "2000-01-01T00:00:00+00:00")) < 12:
            reddit += [x for x in rd.get("posts", []) if x.get("q")]
    except Exception:
        pass
    rc = []
    for x in reddit:                              # вопросы людей с Reddit («What's going on with X?»)
        t = (x.get("t") if isinstance(x, dict) else x) or ""
        t = re.sub(r"(?i)^(\[[^\]]*\]\s*|eli5\s*[:\-]?\s*)", "", t).strip()
        t = re.sub(r"(?i)^what'?s\b", "what is", t)
        t = re.sub(r"(?i)^(what|who|why|how|is|are|does|did|where|when)\b(.{8,110}?)\?.*$", r"\1\2", t)
        if ("?" not in t and len(t) <= 110 and len(t.split()) <= 14
                and not re.search(r"(?i)\b(i|i'm|im|me|my|mine|we|our|you|your|u|anyone|anybody|else|normal|weird|"
                                  r"unreasonable|horny|sex|sexual|penis|vagina|naked|pee|poop|ugly|fat|drunk|drinking|"
                                  r"firearm|gun|guns|worth watching|best film|frowned)\b", t)):
            rc.append((t, 0))                     # личные, пошлые и «мнения» — не наше
    # Reddit — только идея. Пишем лишь то, что люди реально вводят в Google: берём подсказку Google по началу вопроса
    rq = []
    for t, _ in rc[:12]:
        head = " ".join(t.lower().split()[:6])
        try:
            sg = [x for x in suggest(head) if len(words(x)) >= 4]
        except Exception:
            sg = []
        tw = set(w for w in words(t) if len(w) > 3)
        best = next((x for x in sg if len(tw & set(words(x))) >= max(2, len(tw) // 2)), None)
        if best:
            rq.append((best, 0))
        time.sleep(0.3)
    cand = rq + cand                              # живые вопросы людей, проверенные подсказками Google — первыми
    for q, g in cand:
        q = (q or "").strip().lower()
        if (not q or q in seen or len(words(q)) < 3 or not LT_QFORM.search(q) or LT_GOSSIP.search(q)
                or LT_BAD.search(q) or bad_text(q)):
            continue
        seen.add(q)
        out.append({"q": q, "growth": g, "src": "laptop_live"})
    return out[:150]


LAPTOP_Q = set()      # вопросы из сборщика на ноутбуке (data/laptop_questions.json)


def longtail_candidates(store):
    """Копаем подсказки Google: (1) свежие тренды + вопросительные начала, (2) обход по алфавиту («what happened to a…»).
    Берём только вопросы, которых раньше в подсказках не было (свежий спрос), и только там, где в поиске ещё нет
    точного ответа (мало конкуренции). Источники для статьи — тексты из выдачи и статьи по тренду."""
    st = store.setdefault("longtail", {})
    if st.get("last") and hours_since(st["last"]) < LT_EVERY_H:
        return []
    st["last"] = now_iso()
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    days = st.setdefault("days", {})
    if days.get(today, 0) >= LT_PER_DAY:
        return []
    seen = st.setdefault("seen", {})            # подсказка → когда впервые увидели
    seeds_seen = st.setdefault("seeds", {})     # запрос в подсказки → когда впервые спрашивали
    ex = store.get("explainers", {})
    have = {x.get("query", "").lower() for x in ex.values()} | {x.get("title", "").lower() for x in ex.values()}
    # (1) тренды: самые большие текущие, у которых есть статьи
    cur = [store["topics"][s_] for s_ in store.get("current", []) if s_ in store["topics"]]
    cur = [t for t in cur if not t.get("blocked") and len(t.get("articles", [])) >= 3 and not generic_term(t["term"])
           and hours_since(t.get("first_seen") or now_iso()) < 48 and not LT_BAD.search(t["term"])]          # только свежие тренды: их вопросы — новый спрос
    cur.sort(key=lambda t: -max((x[1] for x in t.get("traffic", [])), default=0))
    probes = []
    for t in cur[:4]:
        term = t["term"].lower()
        for pre in LT_PREFIXES[:6]:
            probes.append((pre + " " + term, t))
        probes.append((term + " ", t))
    # (2) алфавит: каждый проход — следующие 6 сочетаний «начало + буква»
    i = st.get("alpha_i", 0)
    combos = [(pre, ch) for pre in LT_PREFIXES for ch in LT_ALPHA]
    for k in range(6):
        pre, ch = combos[(i + k) % len(combos)]
        probes.append((f"{pre} {ch}", None))
    st["alpha_i"] = (i + 6) % len(combos)
    fresh = []
    for q, t in probes:
        first_time = q not in seeds_seen
        seeds_seen.setdefault(q, now_iso())
        try:
            got = suggest(q)
        except Exception:
            continue
        time.sleep(0.25)
        for g in got:
            g = g.strip().lower()
            new = g not in seen
            seen.setdefault(g, now_iso())
            if not new or (first_time and t is None):   # при первом обходе буквы всё «новое» — это просто база
                continue
            if not LT_Q.search(g) or LT_BAD.search(g) or len(words(g)) < 3 or g in have:
                continue
            if t is not None and not any(w in words(g) for w in words(t["term"]) if len(w) > 2):
                continue
            fresh.append((g, t))
    # чистим память подсказок старше 45 дней
    for g in [g for g, ts in seen.items() if hours_since(ts) > 45 * 24][:5000]:
        seen.pop(g)
    for q in [q for q, ts in seeds_seen.items() if hours_since(ts) > 45 * 24][:2000]:
        seeds_seen.pop(q)
    # вопросы, которые нашёл сборщик на ноутбуке (растущие запросы Google Trends + новые подсказки) — в начало очереди
    try:
        lq = json.load(open(os.path.join(HERE, "data", "laptop_questions.json"), encoding="utf-8"))
        live = laptop_live()
        if live:                                     # свежие данные, которые ноутбук сам прислал на сайт
            lq = {"made": now_iso(), "questions": live + lq.get("questions", [])}
        used = st.setdefault("laptop_used", {})
        if hours_since(lq.get("made", "2000-01-01T00:00:00+00:00")) < 36:
            front = []
            for x in lq.get("questions", []):
                g = (x.get("q") or "").strip().lower()
                if not g or g in used or g in have or LT_BAD.search(g) or len(words(g)) < 3:
                    continue
                tt = next((store["topics"][s_] for s_ in store.get("current", []) if s_ in store["topics"]
                           and all(w in words(g) for w in words(store["topics"][s_]["term"]))), None)
                front.append((g, tt))
                LAPTOP_Q.add(g)
            fresh[:0] = front
        for k in [k for k, v in used.items() if hours_since(v) > 30 * 24]:
            used.pop(k)
    except FileNotFoundError:
        pass
    except Exception as e:
        log(f"вопросы с ноутбука: {e}")
    uniq, sigs = [], set()
    for g, t in fresh:                               # «what is X» и «what does X mean» — один и тот же вопрос
        sig = frozenset(w for w in words(g) if w not in STOPW and w not in ("mean", "meaning", "explained"))
        if sig and sig not in sigs:
            sigs.add(sig); uniq.append((g, t))
    out = []
    lt_log = store.setdefault("longtail_log", [])
    for g, t in uniq[:20]:
        if len(out) >= LT_PER_RUN or days.get(today, 0) + len(out) >= LT_PER_DAY:
            break
        sup = supply(g)
        if sup is None:
            break
        if g in LAPTOP_Q:
            st.setdefault("laptop_used", {})[g] = now_iso()     # проверен — больше не берём
        exact, big, res = sup
        decision = "skip: answered" if (big >= 1 or exact >= 3) else "write"
        lt_log.append({"time": now_iso(), "q": g, "seed": t["term"] if t else ("laptop" if g in LAPTOP_Q else "alphabet"), "exact": exact, "big": big,
                       "top": [u for _, u in res[:3]], "decision": decision})
        if decision != "write":
            continue
        # источники: статьи по тренду + страницы из выдачи
        picks = [{"source": urllib.parse.urlparse(u).netloc.replace("www.", ""), "title": ti, "url": u}
                 for ti, u in res[:6] if not any(b in u for b in ("youtube.com", "reddit.com", "tiktok.com", "facebook.com",
                                                                 "instagram.com", "x.com/", "twitter.com", "quora.com"))]
        if t is not None:
            picks = [a for a in t["articles"][:4] if "news.google.com" not in a["url"]] + picks
        texts, blocks, links = [], [], []
        for a in picks[:6]:
            body = article_text(a["url"])
            if len(body) < 400:
                continue
            texts.append(a["title"] + " " + body)
            blocks.append(f"[{len(blocks) + 1}] {a['source']} — {a['title']}\n" + body)
            links.append((a["source"], a["title"], a["url"]))
        if len(texts) < 2:
            lt_log[-1]["decision"] = "skip: no sources"
            continue
        kind = "term" if re.search(r"(?i)^what (is|does|are)\b|\bmean(ing)?$", g) else "other"
        subj = cap_title(re.sub(r"(?i)^(what is|what are|what does|what happened to|why did|why is|why are|how long is|how long|how did|how does|how much|will there be|where is|where did|when is|when did|did|does|do|is|are|was)\s+(an?\s+|the\s+)?", "", g))
        subj = re.sub(r"(?i)\s+mean(ing)?$", "", subj).strip() or g
        item = {"subject": subj, "query": g, "kind": kind, "longtail": True}
        tt = t or {"slug": "lt-" + slugify(g)[:40], "term": subj, "articles": [], "traffic": []}
        out.append((tt["slug"], {"texts": texts, "blocks": blocks, "links": links}, tt, item, 0))
        log(f"Длинный хвост: «{g}» (из «{t['term'] if t else ('ноутбука' if g in LAPTOP_Q else 'алфавита')}») — точных ответов в поиске {exact}, пишем")
    days[today] = days.get(today, 0) + len(out)
    for d in sorted(days)[:-14]:
        days.pop(d)
    store["longtail_log"] = lt_log[-300:]
    return out


# ---- TMDB: фильмы и сериалы, которые выйдут в США через 1–10 дней. Пишем «правдивая ли история / по книге ли» ЗАРАНЕЕ ----
TMDB_PER_RUN = 1        # сколько страниц за один проход
TMDB_PER_DAY = 3        # тест: не больше стольких в сутки
TMDB_MIN_POP = 4        # совсем неизвестное никто не ищет
TMDB_CAST_MAX_POP = 10000   # берём героев всех главных актёров; занято ли — решает проверка выдачи
TMDB_TRUE = re.compile(r"(?i)true story|real event|real person|biograph|true crime|historical figure|based on memoir")
TMDB_BOOK = re.compile(r"(?i)based on (a )?(novel|book|young adult novel|memoir|short story|comic|graphic novel|manga)|novel or book")


def tmdb_get(path, **params):
    k = os.environ.get("TMDB_KEY", "").strip()
    if not k:
        return None
    hdr = {"Accept": "application/json", "User-Agent": "trendrundown"}
    if k.startswith("eyJ"):
        hdr["Authorization"] = "Bearer " + k          # длинный ключ (Read Access Token)
    else:
        params["api_key"] = k                          # короткий API Key
    url = "https://api.themoviedb.org/3" + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=25, context=CTX) as r:
        return json.loads(r.read().decode("utf-8"))


def tmdb_upcoming(store):
    """Список релизов США на ближайшие 1–10 дней (кэш на 6 часов)."""
    st = store.setdefault("tmdb", {})
    if st.get("list") and hours_since(st.get("list_at", "2000-01-01T00:00:00+00:00")) < 6:
        return st["list"]
    d0 = datetime.now(timezone.utc).date()
    a, b = (d0 + timedelta(days=1)).isoformat(), (d0 + timedelta(days=10)).isoformat()
    out = []
    for page in (1, 2):
        mv = tmdb_get("/discover/movie", region="US", **{"release_date.gte": a, "release_date.lte": b},
                      with_release_type="2|3|4|6", sort_by="popularity.desc", include_adult="false", page=page) or {}
        out += [{"type": "movie", "id": x["id"], "title": x.get("title", ""), "date": x.get("release_date", ""),
                 "pop": x.get("popularity", 0)} for x in mv.get("results", [])]
        tv = tmdb_get("/discover/tv", with_original_language="en",
                      **{"first_air_date.gte": a, "first_air_date.lte": b}, sort_by="popularity.desc",
                      include_adult="false", page=page) or {}
        out += [{"type": "tv", "id": x["id"], "title": x.get("name", ""), "date": x.get("first_air_date", ""),
                 "pop": x.get("popularity", 0)} for x in tv.get("results", [])]
    old_ = (d0 - timedelta(days=150)).isoformat()      # старые фильмы, которые просто снова выходят (Dune 2021) — не наше
    out = [x for x in out if x["title"] and (x["pop"] or 0) >= TMDB_MIN_POP and (x["date"] or "") >= old_]
    out.sort(key=lambda x: -(x["pop"] or 0))
    st["list"], st["list_at"] = out[:80], now_iso()
    return st["list"]


def tmdb_facts(x):
    """Карточка релиза из TMDB: дата, жанры, описание, актёры, ключевые слова — первый источник для писателя."""
    d = tmdb_get(f"/{x['type']}/{x['id']}", append_to_response="keywords,credits,release_dates", language="en-US") or {}
    if x["type"] == "movie":                       # дата выхода именно в США (кино, стриминг), а не первая в мире
        us = [r_ for c in (d.get("release_dates") or {}).get("results", []) if c.get("iso_3166_1") == "US"
              for r_ in c.get("release_dates", [])]
        today_ = datetime.now(timezone.utc).date().isoformat()
        nxt = sorted(r_["release_date"][:10] for r_ in us if r_.get("release_date", "")[:10] >= today_)
        kinds = {2: "limited theatrical", 3: "theatrical", 4: "digital", 6: "TV"}
        if nxt:
            x["date"] = nxt[0]
            x["how"] = ", ".join(sorted({kinds.get(r_.get("type"), "") for r_ in us
                                         if r_.get("release_date", "")[:10] == nxt[0]} - {""}))
    kw = [k["name"] for k in (d.get("keywords") or {}).get("keywords", []) + (d.get("keywords") or {}).get("results", [])]
    cast = [f"{c['name']} as {c.get('character') or 'unknown role'}" for c in (d.get("credits") or {}).get("cast", [])[:8]]
    crew = [f"{c['name']} ({c['job']})" for c in (d.get("credits") or {}).get("crew", [])
            if c.get("job") in ("Director", "Screenplay", "Writer", "Novel", "Author", "Creator", "Executive Producer")][:6]
    crew += [f"{c['name']} (Creator)" for c in d.get("created_by", [])[:3]]
    nets = [n["name"] for n in d.get("networks", [])[:3]]
    genres = [g["name"] for g in d.get("genres", [])]
    text = (f"{x['title']} is a {'TV series' if x['type'] == 'tv' else 'film'}"
            + (f" from {', '.join(nets)}" if nets else "")
            + f". US release / premiere date listed by TMDB: {x['date']}" + (f" ({x['how']} release)" if x.get("how") else "")
            + (f"; first released elsewhere {d.get('release_date')}" if x["type"] == "movie" and d.get("release_date") and d.get("release_date") < x["date"] else "")
            + f". Genres: {', '.join(genres) or 'n/a'}.\n"
            f"Overview: {d.get('overview', '')}\n"
            + (f"Cast: {'; '.join(cast)}.\n" if cast else "")
            + (f"Creators and writers: {'; '.join(crew)}.\n" if crew else "")
            + (f"TMDB keywords: {', '.join(kw[:25])}." if kw else ""))
    return d, kw, genres, text


TMDB_ON = False   # 09.12 (решение владельца: «TMDB убери, он нам не нужен»): сайт только про интернет-тренды, страниц о фильмах
                  # нет с 03.12; TMDB не вызываем вообще — для сайта с рекламой его данные требуют коммерческой лицензии


def tmdb_candidates(store):
    """Релизы ближайших дней, у которых TMDB отмечает «по реальным событиям» или «по книге». Пишем вопрос людей
    заранее, только если в поиске ещё нет точных ответов. Источники: карточка TMDB + страницы из выдачи."""
    if not TMDB_ON or not os.environ.get("TMDB_KEY", "").strip():
        return []
    st = store.setdefault("tmdb", {})
    if st.get("last") and hours_since(st["last"]) < 1:
        return []
    st["last"] = now_iso()
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    days = st.setdefault("days", {})
    if days.get(today, 0) >= TMDB_PER_DAY:
        return []
    tried = st.setdefault("tried", {})
    log_ = st.setdefault("log", [])
    ex = store.get("explainers", {})
    out, checks = [], 0
    blocked_search = False
    for x in tmdb_upcoming(store):
        if blocked_search:
            break
        if len(out) >= TMDB_PER_RUN or days.get(today, 0) + len(out) >= TMDB_PER_DAY or checks >= 8:
            break
        k_ = f"{x['type']}{x['id']}"
        if (k_ in tried and hours_since(tried[k_]) < 12) or bad_text(x["title"]):   # не вышло — пробуем снова через 12 ч
            continue
        tried[k_] = now_iso()
        checks += 1
        try:
            d, kw, genres, facts = tmdb_facts(x)
        except Exception as e:
            log(f"TMDB {x['title']}: {e}")
            continue
        if d.get("adult") or bad_text(facts) or "Documentary" in genres:
            log_.append({"time": now_iso(), "title": x["title"], "decision": "skip: blocked/documentary"}); continue
        kws = " | ".join(kw)
        angles = []
        if TMDB_TRUE.search(kws):
            angles.append((f"is {x['title']} a true story", f"{x['title']} true story", None))
        elif TMDB_BOOK.search(kws):
            angles.append((f"is {x['title']} based on a book", f"{x['title']} book", None))
        # малоизвестные актёры: «who plays <герой> in <фильм>» — люди гуглят это прямо во время просмотра
        for c in (d.get("credits") or {}).get("cast", [])[:6]:
            ch = re.sub(r"\s*\(.*?\)|\s*/.*$", "", c.get("character") or "").strip()
            if (not ch or len(ch) < 3 or re.search(r"(?i)\b(self|himself|herself|voice|narrator|uncredited|#\d)\b", ch)
                    or (c.get("popularity") or 0) > TMDB_CAST_MAX_POP or bad_text(ch)):
                continue
            angles.append((f"who plays {ch} in {x['title']}", f"{ch} actor in {x['title']}", c))
            if len([a_ for a_ in angles if a_[2]]) >= 4:
                break
        if not angles:
            log_.append({"time": now_iso(), "title": x["title"], "decision": "skip: no angle"}); continue
        link = f"https://www.themoviedb.org/{x['type']}/{x['id']}"
        for q, subj, c in angles:
            if len(out) >= TMDB_PER_RUN or checks >= 8:
                break
            if slugify(subj) in ex:
                continue
            checks += 1
            sup = supply(q)
            if sup is None:                             # поиск просит подождать — этот фильм попробуем в следующий раз
                blocked_search = True
                tried.pop(k_, None)
                log(f"TMDB: поиск не ответил на «{q}», повторю через час")
                break
            exact, big, res = sup
            decision = "skip: answered" if (big >= 1 or exact >= 3) else "write"
            log_.append({"time": now_iso(), "title": x["title"], "q": q, "date": x["date"], "exact": exact, "big": big,
                         "decision": decision})
            if decision != "write":
                continue
            texts, blocks, links = [facts], [f"[1] themoviedb.org — {x['title']} (TMDB listing)\n{facts}"], [("TMDB", x["title"], link)]
            if c:                                       # карточка актёра: только то, что есть в TMDB, без личной жизни
                try:
                    pd = tmdb_get(f"/person/{c['id']}", append_to_response="combined_credits", language="en-US") or {}
                except Exception:
                    pd = {}
                cr = [w_ for w_ in (pd.get("combined_credits") or {}).get("cast", []) if w_.get("id") != x["id"]]
                cr.sort(key=lambda w_: -(w_.get("vote_count") or 0))
                known = [f"{w_.get('title') or w_.get('name')} ({(w_.get('release_date') or w_.get('first_air_date') or '')[:4]})"
                         + (f" as {w_['character']}" if w_.get("character") else "") for w_ in cr[:8]]
                ptxt = (f"{c['name']} plays {c.get('character')} in {x['title']} (TMDB cast list).\n"
                        + (f"Biography (TMDB): {pd.get('biography', '')[:1500]}\n" if pd.get("biography") else "")
                        + (f"Other credits (TMDB): {'; '.join(known)}." if known else ""))
                texts.append(ptxt)
                blocks.append(f"[2] themoviedb.org — {c['name']} (TMDB person page)\n{ptxt}")
                links.append(("TMDB", c["name"], f"https://www.themoviedb.org/person/{c['id']}"))
            for ti, u in res[:6]:
                if len(texts) >= 4:
                    break
                if any(b_ in u for b_ in ("youtube.com", "reddit.com", "tiktok.com", "facebook.com", "instagram.com",
                                          "x.com/", "twitter.com", "quora.com", "themoviedb.org")):
                    continue
                body = article_text(u)
                if len(body) < 400 or not any(w in words(body) for w in words(x["title"]) if len(w) > 3):
                    continue
                src_ = urllib.parse.urlparse(u).netloc.replace("www.", "")
                texts.append(ti + " " + body)
                blocks.append(f"[{len(blocks) + 1}] {src_} — {ti}\n" + body)
                links.append((src_, ti, u))
            if len(texts) < 2:                          # «чья история / какая книга» — нужно хотя бы одна статья
                log_[-1]["decision"] = "skip: no sources"
                continue
            item = {"subject": subj, "query": q, "kind": "other", "longtail": True, "future": True, "tmdb": True}
            tt = {"slug": "tmdb-" + slugify(x["title"])[:40], "term": x["title"], "articles": [], "traffic": []}
            out.append((tt["slug"], {"texts": texts, "blocks": blocks, "links": links}, tt, item, 0))
            log(f"TMDB: «{q}» (выходит {x['date']}) — точных ответов в поиске {exact}, пишем заранее")
    days[today] = days.get(today, 0) + len(out)
    for d_ in sorted(days)[:-14]:
        days.pop(d_)
    for k_ in [k_ for k_, v in tried.items() if hours_since(v) > 30 * 24]:
        tried.pop(k_)
    st["log"] = log_[-200:]
    return out


def stem_words(text):
    """Слова без окончаний множественного числа: neoclouds → neocloud, companies → company."""
    out = set()
    for w in words(text):
        if w in STOPW or len(w) < 3:
            continue
        if w.endswith("ies") and len(w) > 4:
            w = w[:-3] + "y"
        elif w.endswith("s") and not w.endswith("ss") and len(w) > 3:
            w = w[:-1]
        out.add(w)
    return out


def near_duplicate(ex, item):
    """Есть ли уже пояснение почти о том же (за 30 дней): одно и то же главное слово темы.
    Пример дубля: «neoclouds» и «neocloud companies»."""
    subj = stem_words(item.get("subject", ""))
    if not subj:
        return None
    for slug_, x in ex.items():
        if hours_since(x.get("made", "2000-01-01T00:00:00+00:00")) > 30 * 24:
            continue
        other = stem_words(x.get("subject") or slug_.replace("-", " "))
        if not other:
            continue
        common = subj & other
        small = min(len(subj), len(other))
        if common and (subj == other or (small >= 2 and (subj <= other or other <= subj))
                       or len(common) / len(subj | other) >= 0.6):
            return slug_
    return None


def explain(store):
    """Для свежих новостей этого прохода: предсказанные запросы → проверка подсказками Google → страница-объяснение."""
    if not AUTO_EXPLAIN:
        return 0
    key = api_key()
    if not (EXPLAIN and key):
        return 0
    ex = store.setdefault("explainers", {})
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    made_today = sum(1 for x in ex.values() if x.get("day") == today)
    done = 0
    ub = user_blocks()
    # 1) собираем кандидатов со всех свежих новостей и ставим вперёд то, где у нас есть шанс быть первыми
    cands = []
    for slug, src in RUN_SOURCES.items():
        t = store["topics"].get(slug)
        if not t or t.get("blocked") or not t.get("ai"):
            continue
        big = max((x[1] for x in t.get("traffic", [])), default=0)
        for item in [term_item(t)] + t.get("followups", []):
            if item and item.get("subject"):
                cands.append((slug, src, t, item, big))
    # все тренды без нашей новости: по заголовкам всех изданий находим, что люди будут гуглить дальше
    fu_n = 0
    cur_ = [store["topics"][s_] for s_ in store.get("current", []) if s_ in store["topics"]]
    cur_.sort(key=lambda t: -max((x[1] for x in t.get("traffic", [])), default=0))   # самые большие тренды — первыми
    for t in cur_:
        if fu_n >= FU_PER_RUN:
            break
        if t.get("ai") or t.get("blocked") or t["slug"] in RUN_SOURCES or t.get("fu_done") or len(t["articles"]) < 3:
            continue
        t["fu_done"] = True; fu_n += 1
        big = max((x[1] for x in t.get("traffic", [])), default=0)
        fu, fsrc = trend_followups(t, key, store)
        for item in fu:
            cands.append((t["slug"], fsrc, t, item, big))
    try:
        cands += longtail_candidates(store)             # узкие свежие вопросы из подсказок Google без готового ответа
    except Exception as e:
        log(f"длинный хвост: {e}")
    try:
        cands += tmdb_candidates(store)                 # фильмы и сериалы, которые выйдут через 1–10 дней
    except Exception as e:
        log(f"TMDB: {e}")
    try:
        cands += breaking_candidates(store, key)        # срочные события — раньше, чем они попадут в Google Trends
        learn_breaking(store)
    except Exception as e:
        log(f"срочные: {e}")
    # тренды, по которым новость не писалась (лимит новостей в сутки): по ним тоже ищут «who is / what is»
    extra = 0
    for t in [store["topics"][s_] for s_ in store.get("current", []) if s_ in store["topics"]]:
        if extra >= TREND_EXPLAIN_PER_RUN * 3:
            break
        if t.get("ai") or t.get("blocked") or t["slug"] in RUN_SOURCES or slugify(t["term"]) in ex or t.get("tx_tried"):
            continue
        t["tx_tried"] = True                     # одна попытка на тренд
        item = trend_item(t)
        try:
            fresh = item and wiki_is_new(item["subject"])
        except Exception:
            fresh = False
        if item and fresh:                       # только новые имена/вещи: где ответа в Википедии ещё нет
            extra += 1
            cands.append((t["slug"], None, t, item, max((x[1] for x in t.get("traffic", [])), default=0)))
    scored = []
    for slug, src, t, item, big in cands:
        score = 0
        if item.get("breaking"):
            score += 5                          # срочное событие — пишем первым делом
        if item.get("longtail"):
            score += 5                          # узкий свежий вопрос без готового ответа в поиске — наша ниша
        if item.get("kind") in ("term", "law"):
            score += 3                          # слова и термины — только они у нас выходят в топ-5 Google (данные Search Console)
        if item.get("future"):
            score += 3                          # событие впереди — пишем заранее («Pro and tell»)
        try:
            fresh = wiki_is_new(item["subject"])
        except Exception:
            fresh = True
        if fresh:
            score += 2                          # в Википедии статьи нет / она свежая — хороших ответов ещё мало
        elif (item.get("kind") in ("person", "organization", "place") or (item.get("kind") == "event" and not item.get("breaking"))) \
                and not item.get("future"):          # срочное событие само по себе новое, даже если человек в нём известен
            continue                            # известный человек/клуб/арена/давнее событие — первыми нам не быть
        if item.get("kind") in ("person", "organization", "place") or \
                (item.get("kind") == "event" and not item.get("breaking") and not item.get("future")):
            continue                            # по данным Search Console эти страницы почти не дают кликов — деньги на слова и термины
        if re.search(r"(?i)\bvs\.?\b|\brankings?\b|\bweek \d+\b|\bpicks?\b|\bodds\b|\bprojection model\b|\bpredictions?\b",
                     item["subject"] + " " + item.get("query", "")):
            continue                            # матчи, рейтинги недели, ставки — это не пояснения
        scored.append((-score, -big, slug, src, t, item))
    scored.sort(key=lambda x: (x[0], x[1]))
    per_topic = {}
    trend_done = 0
    for _, _, slug, src, t, item in scored:
        if made_today >= MAX_EXPLAINERS_PER_DAY:
            break
        if per_topic.get(slug, 0) >= EXPLAINERS_PER_TOPIC:
            continue
        if src is not None and not t.get("ai"):
            t = dict(t, ai={"headline": max(t["articles"], key=lambda a: a["time"])["title"] if t["articles"] else "", "summary": ""})
        if src is None:                          # тренд без новости: статьи читаем только сейчас
            if trend_done >= TREND_EXPLAIN_PER_RUN:
                continue
            src = term_sources(t)
            if not src:
                continue
            trend_done += 1
            t = dict(t, ai={"headline": max(t["articles"], key=lambda a: a["time"])["title"] if t["articles"] else "", "summary": ""})
        if True:
            xs = slugify(item["subject"])
            old = ex.get(xs)
            if old:
                if slug not in old["topics"]:
                    old["topics"].append(slug)
                    old["seen"] = now_iso()
                if hours_since(old["made"]) < 72 or slug == old.get("from"):
                    continue                  # недавно писали — только добавили ссылку на новую новость
            dup = near_duplicate(ex, item)
            if dup:
                log(f"'{item['subject']}' — почти то же, что уже есть ({dup}), не пишу второй раз")
                continue
            hit, questions = demand(item)
            if hit is False and not item.get("breaking") and not item.get("tmdb"):     # срочное: Google ещё не успел выучить запрос — пишем заранее
                log(f"'{item['query']}' — в подсказках Google не ищут, пропускаю")
                continue
            item = dict(item, query=best_phrase(item, questions))   # точная формулировка из подсказок Google
            src = add_wiki(src, item["subject"])
            if item.get("tmdb"):
                src = dict(src, blocks=list(src["blocks"]) + [
                    "[Note] This page is written ahead of a US release. Actors credited in a released film or series are public "
                    "figures in that role; the TMDB listing is a reliable source for the cast, character names, release date and "
                    "creators. Say plainly what the listing shows; do not guess plot details or anything about private lives. "
                    "Keep it short and stick to what the sources state outright: who plays the role, what the film or series is, "
                    "when and where it comes out, and the actor's earlier credits. Do not explain reasons for release-date "
                    "changes or anything else the sources only hint at."])
            WRITE_FAIL[0] = ""
            # у карточек фильмов короткие факты (названия, даты, «adapted from the novel by…») — их нельзя перефразировать
            res = write_explainer(item, t, src, questions, key, max_runs=3 if item.get("tmdb") else 1)
            if not res or bad_text(res.get("title", ""), ub):
                log(f"'{item['query']}' не написано: {WRITE_FAIL[0] or 'запрещённое слово в заголовке'}")
                continue
            draft = (f"{res['title']}\n\n{res['answer']}\n\n{res['body']}\n\nIn the news: {res['in_the_news']}\n\n"
                     + "\n".join(f"Q: {f.get('q', '')} A: {f.get('a', '')}" for f in res.get("faq", [])))
            if not review(store, item["kind"] + " explainer", res["title"], draft, src, key):
                res = write_explainer(item, t, src, questions, key, store["review_log"][-1]["reason"],
                                      max_runs=3 if item.get("tmdb") else 1)
                if not res or bad_text(res.get("title", ""), ub):
                    log(f"'{item['query']}' после правки не написано: {WRITE_FAIL[0]}")
                    continue
                draft = (f"{res['title']}\n\n{res['answer']}\n\n{res['body']}\n\nIn the news: {res['in_the_news']}\n\n"
                         + "\n".join(f"Q: {f.get('q', '')} A: {f.get('a', '')}" for f in res.get("faq", [])))
                if not review(store, item["kind"] + " explainer (fixed)", res["title"], draft, src, key):
                    continue
            if REVIEW_EDITS:
                apply_edits(res, REVIEW_EDITS, ["title", "answer", "body", "in_the_news", "faq"])
            if not all(w in words(res["title"]) for w in words(item["query"])):   # заголовок должен совпадать с запросом
                qt = item["query"].strip()
                res["title"] = qt[:1].upper() + qt[1:] + ("?" if re.match(r"(?i)(what|who|where|when|how|why|is|are|does|did|can|will)\b", qt) else "")
            page_ = {"subject": item["subject"], "kind": item["kind"], "query": item["query"],
                     "title": cap_title(res["title"])[:80], "answer": res["answer"], "body": res["body"],
                     "in_the_news": res["in_the_news"], "faq": res.get("faq", [])[:8], "questions": questions,
                     "links": src["links"], "from": slug, "made": now_iso(), "seen": now_iso(),
                     "first": (old or {}).get("first", now_iso()), "day": today if not old else old.get("day"),
                     "topics": (old or {}).get("topics", []) + ([slug] if slug not in (old or {}).get("topics", []) else []),
                     "slug": xs, "new": True}
            if REVIEW_CRIME[0] and not old:
                hold_for_owner(store, "x", xs, page_["title"], page_["answer"])
            ex[xs] = page_
            done += 1; per_topic[slug] = per_topic.get(slug, 0) + 1
            if not old:
                made_today += 1
            log(f"объяснение: {res['title']}")
    # чистим очень старые
    for s in [s for s, x in ex.items() if hours_since(x.get("seen", x["made"])) > 24 * 365]:
        ex.pop(s)
    return done


# ---------- Search Console: по каким запросам нас уже находят ----------
GSC_SITES = ["sc-domain:trendrundown.com", "https://trendrundown.com/"]


def gsc_token(info, scope="https://www.googleapis.com/auth/webmasters.readonly"):
    """Пропуск Google для служебного пользователя (подпись ключом из секрета GSC_KEY)."""
    import base64
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
    now = int(time.time())
    head = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claim = b64(json.dumps({"iss": info["client_email"], "scope": scope,
                            "aud": "https://oauth2.googleapis.com/token", "iat": now, "exp": now + 3600}).encode())
    k = serialization.load_pem_private_key(info["private_key"].encode(), password=None)
    sig = b64(k.sign(head + b"." + claim, padding.PKCS1v15(), hashes.SHA256()))
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": (head + b"." + claim + b"." + sig).decode()}).encode()
    req = urllib.request.Request("https://oauth2.googleapis.com/token", data=body, method="POST")
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        return json.loads(r.read().decode())["access_token"]


GA_PROPERTY = "560070593"     # ресурс Google Analytics (TrendRundown)


def ga_fetch(store):
    """Раз в 6 часов: Google Analytics по дням — люди, откуда пришли, сколько читали, какие страницы. Только чтение."""
    raw = os.environ.get("GSC_KEY", "").strip()
    last = store.get("ga", {}).get("fetched", "2000-01-01T00:00:00+00:00")
    # 04.12: и сразу после полуночи по Нью-Йорку (часовой пояс ресурса GA) — чтобы вчерашний день США
    # был полным к утреннему обновлению панели владельца «Статистика TrendRundown»
    new_day = to_et(datetime.now(timezone.utc))[0].date() != to_et(datetime.fromisoformat(last))[0].date()
    # 06.12: «обнови сейчас» — файл data/ga_now.txt: забираем Analytics на ближайшем проходе, файл удаляем
    now_path = os.path.join(HERE, "data", "ga_now.txt")
    force = os.path.exists(now_path)
    if not raw or not GA_PROPERTY or (hours_since(last) < 6 and not new_day and not force):
        return
    if force:
        try:
            os.remove(now_path)
        except OSError:
            pass
    tok = gsc_token(json.loads(raw), "https://www.googleapis.com/auth/analytics.readonly")
    url = f"https://analyticsdata.googleapis.com/v1beta/properties/{GA_PROPERTY}:runReport"
    def run(dims, mets, days=30, limit=1000, order=None, event=None):
        body = {"dateRanges": [{"startDate": f"{days}daysAgo", "endDate": "today"}],
                "dimensions": [{"name": d} for d in dims], "metrics": [{"name": m} for m in mets], "limit": limit}
        if event:      # только сеансы/люди, у которых было это событие
            body["dimensionFilter"] = {"filter": {"fieldName": "eventName", "stringFilter": {"value": event.rstrip("*"),
                                       "matchType": "BEGINS_WITH" if event.endswith("*") else "EXACT"}}}
        if order:
            body["orderBys"] = [{"metric": {"metricName": order}, "desc": True}]
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
            rows = json.loads(r.read().decode()).get("rows", [])
        return [[d["value"] for d in x.get("dimensionValues", [])] + [float(m["value"]) for m in x.get("metricValues", [])] for x in rows]
    try:
        m = ["sessions", "engagedSessions", "totalUsers", "userEngagementDuration"]
        ga = {"fetched": now_iso(),
              "by_day_channel": run(["date", "sessionDefaultChannelGroup"], m, 30, 2000),
              "by_country": run(["country"], m, 30, 30, "sessions"),
              "pages_7d": run(["pagePath", "sessionDefaultChannelGroup"], ["screenPageViews", "userEngagementDuration"], 7, 60, "screenPageViews"),
              "sources_7d": run(["sessionSource", "sessionMedium"], m, 7, 30, "sessions"),
              # кто наши читатели из поиска: устройство, час (по Нью-Йорку), день недели, возраст и пол (нужны Google Signals)
              "device_30d": run(["deviceCategory", "sessionDefaultChannelGroup"], m, 30, 50),
              "hour_30d": run(["hour", "sessionDefaultChannelGroup"], m, 30, 200),
              "weekday_30d": run(["dayOfWeekName", "sessionDefaultChannelGroup"], m, 30, 100)}
        try:
            # озвучка (audio_play / audio_complete) и прокрутка до конца (scroll = 90% страницы) по дням и страницам
            keep = {"audio_play", "audio_complete", "scroll", "page_view"}
            ga["events_30d"] = [r for r in run(["date", "eventName"], ["eventCount"], 30, 3000) if r[1] in keep]
            ga["events_pages_7d"] = [r for r in run(["pagePath", "eventName"], ["eventCount"], 7, 3000) if r[1] in keep]
        except Exception as e:
            log(f"GA события: {e}")
        try:
            # 30.11: идут ли люди дальше первой страницы (строка «Trending now» с 29.11):
            # просмотры по дням и каналам (просмотры / сеансы = страниц за визит) и куда переходят со страницы входа
            ga["views_day_channel"] = run(["date", "sessionDefaultChannelGroup"], ["screenPageViews"], 30, 2000)
            ga["next_pages_7d"] = [r for r in run(["landingPage", "pagePath", "sessionDefaultChannelGroup"], ["screenPageViews"],
                                                  7, 1000, "screenPageViews") if r[0] != r[1]][:200]
        except Exception as e:
            log(f"GA переходы: {e}")
        try:
            # 06.12: на какие страницы входят люди по дням (страница входа × канал) — какие страницы ChatGPT и поиск
            # дают ссылкой и с какого дня; и страны по дням — чтобы отделять роботов (Сингапур, 0 секунд чтения) от людей
            ga["landing_day_30d"] = run(["date", "landingPage", "sessionDefaultChannelGroup"], m, 30, 5000)
            ga["country_day_30d"] = run(["date", "country", "sessionDefaultChannelGroup"], m, 30, 5000)
        except Exception as e:
            log(f"GA страницы входа: {e}")
        try:
            # 24.12: «живые люди» по отметке human (прокрутка/касание/мышь) — по дням и каналам:
            # [дата, канал, людей с отметкой, событий human]
            ga["human_day_channel"] = run(["date", "sessionDefaultChannelGroup"], ["totalUsers", "eventCount"], 30, 2000,
                                          event="human")
            # 27.12: real_people — живые люди без повторов (один раз на человека за 30 минут, без простой прокрутки)
            ga["real_day_channel"] = run(["date", "sessionDefaultChannelGroup"], ["totalUsers", "eventCount"], 30, 2000,
                                         event="real_people")
            ga["real_day_country"] = run(["date", "country", "deviceCategory"], ["totalUsers", "eventCount"], 30, 3000,
                                         event="real_people")
        except Exception as e:
            log(f"GA отметка human: {e}")
        try:
            # 24.12: кто слушает озвучку: людей (не нажатий) по дням, страницам, устройствам, источникам и странам
            ga["audio_day"] = run(["date", "eventName"], ["totalUsers"], 30, 1000, event="audio_*")
            ga["audio_page"] = run(["pagePath", "eventName"], ["totalUsers"], 30, 3000, event="audio_*")
            ga["audio_device"] = run(["deviceCategory", "eventName"], ["totalUsers"], 30, 100, event="audio_*")
            ga["audio_channel"] = run(["sessionDefaultChannelGroup", "eventName"], ["totalUsers"], 30, 200, event="audio_*")
            ga["audio_country"] = run(["country", "eventName"], ["totalUsers"], 30, 500, event="audio_*")
            ga["audio_total"] = run(["eventName"], ["totalUsers"], 30, 20, event="audio_*")
        except Exception as e:
            log(f"GA озвучка: {e}")
        try:
            # 24.12: кнопка «Поделиться»: сколько людей нажали (share_click) и отправили (share_done) — по дням и страницам;
            # сколько пришло по этим ссылкам — источник share_button (по дням)
            ga["share_day"] = run(["date", "eventName"], ["totalUsers"], 30, 200, event="share_*")
            ga["share_page"] = run(["pagePath", "eventName"], ["totalUsers"], 30, 1000, event="share_*")
            ga["share_visits"] = [r for r in run(["date", "sessionSource"], ["totalUsers"], 30, 5000) if r[1] == "share_button"]
        except Exception as e:
            log(f"GA поделиться: {e}")
        try:
            # 25.12: новые кнопки — feat_copy (скопировали подпись), feat_random (случайный тренд), feat_vote (проголосовали),
            # 27.12: feat_live (кнопка к живому списку), feat_back (та же кнопка, но человек пришёл как раз с этого списка);
            # в живых подборках — feat_title (нажали название), feat_pic (картинку), feat_full («Full explainer»), feat_text (ссылку в тексте)
            ga["feat_day"] = run(["date", "eventName"], ["totalUsers"], 30, 1000, event="feat_*")
            ga["feat_page"] = run(["pagePath", "eventName"], ["totalUsers"], 30, 3000, event="feat_*")
        except Exception as e:
            log(f"GA кнопки: {e}")
        try:
            ga["age_30d"] = run(["userAgeBracket", "sessionDefaultChannelGroup"], m, 30, 100)
            ga["gender_30d"] = run(["userGender", "sessionDefaultChannelGroup"], m, 30, 50)
        except Exception:
            pass                                  # без Google Signals Google не отдаёт возраст и пол
        store["ga"] = ga
        org = [r for r in ga["by_day_channel"] if r[1] == "Organic Search"]
        log(f"Analytics: из поиска за 30 дней {int(sum(r[2] for r in org))} сеансов")
    except urllib.error.HTTPError as e:
        store.setdefault("ga", {})["error"] = f"HTTP {e.code} {e.read().decode(errors='replace')[:200]}"
        store["ga"]["fetched"] = now_iso()
        log(f"Analytics: нет доступа ({store['ga']['error'][:120]})")


def pulse_fetch(store):
    """25.12 (решение владельца): цифры для виджета на его телефоне — живые люди сегодня, источники, 14 дней, рекорд, сколько на сайте
    сейчас. Каждый проход, 2 лёгких запроса. Живые = как в панели: Direct/Unassigned — только читавшие, остальные каналы — все люди."""
    raw = os.environ.get("GSC_KEY", "").strip()
    if not raw or not GA_PROPERTY:
        return
    try:
        tok = gsc_token(json.loads(raw), "https://www.googleapis.com/auth/analytics.readonly")

        def ask(kind, body):
            req = urllib.request.Request(f"https://analyticsdata.googleapis.com/v1beta/properties/{GA_PROPERTY}:{kind}", data=json.dumps(body).encode(),
                                         method="POST", headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=40, context=CTX) as r:
                return json.loads(r.read().decode()).get("rows", [])
        rows = ask("runReport", {"dateRanges": [{"startDate": "13daysAgo", "endDate": "today"}], "limit": 500,
                                 "dimensions": [{"name": "date"}, {"name": "sessionDefaultChannelGroup"}],
                                 "metrics": [{"name": "engagedSessions"}, {"name": "totalUsers"}]})
        ch = {"AI Assistant": "ai", "Organic Social": "social", "Organic Search": "search", "Direct": "direct", "Unassigned": "direct"}
        days = {}
        for x in rows:
            d, c = (v["value"] for v in x["dimensionValues"])
            read, users = (int(float(v["value"])) for v in x["metricValues"])
            k = ch.get(c, "links")
            t = days.setdefault(d, {"live": 0, "read": 0, "ai": 0, "search": 0, "direct": 0, "social": 0, "links": 0})
            n = read if k == "direct" else users
            t[k] += n; t["live"] += n; t["read"] += read
        now_ = ask("runRealtimeReport", {"metrics": [{"name": "activeUsers"}]})
        today = to_et(datetime.now(timezone.utc))[0].strftime("%Y%m%d")
        best = max([(t["live"], d) for d, t in days.items()] + [tuple(store.get("pulse", {}).get("record") or (0, ""))])
        store["pulse"] = {"at": now_iso(), "day": today, "today": days.get(today) or {"live": 0, "read": 0, "ai": 0, "search": 0, "direct": 0, "social": 0, "links": 0},
                          "now": int(now_[0]["metricValues"][0]["value"]) if now_ else 0, "record": list(best),
                          "days": [[d, days[d]["live"]] for d in sorted(days)]}
    except Exception as e:
        log(f"цифры для виджета: {type(e).__name__} {str(e)[:120]}")


def sitemap_submit(store):
    """Новые страницы → сообщаем Google, что карта сайта обновилась (официальный способ Search Console API).
    Отправляем на следующем проходе, когда новая карта уже выложена на сайт; не чаще раза в 30 минут."""
    raw = os.environ.get("GSC_KEY", "").strip()
    sm = store.setdefault("sitemap_ping", {})
    if not raw:
        return
    main_due = sm.get("pending") and hours_since(sm.get("last", "2000-01-01T00:00:00+00:00")) >= 0.5
    # 04.12: карта удалённых страниц — через 20 минут после изменения (её уже выложили на сайт); пустая — убрать из Search Console.
    # Новостная карта: новостей нет (03.12) — убрать её из Search Console один раз (там была ошибка).
    gone_due = bool(sm.get("gone_pending")) and hours_since(sm["gone_pending"]) >= 0.33
    news_drop = sm.get("has_news") is False and not sm.get("news_dropped")
    if not (main_due or gone_due or news_drop):
        return
    tok = gsc_token(json.loads(raw), "https://www.googleapis.com/auth/webmasters")
    ok = []
    def call(name, method):
        url = ("https://www.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote("sc-domain:trendrundown.com", safe="")
               + "/sitemaps/" + urllib.parse.quote(f"{SITE_URL}/{name}", safe=""))
        req = urllib.request.Request(url, method=method, headers={"Authorization": "Bearer " + tok, "Content-Length": "0"})
        try:
            with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                ok.append(f"{method} {name} {r.status}")
                return True
        except urllib.error.HTTPError as e:
            ok.append(f"{method} {name} HTTP {e.code} {e.read().decode(errors='replace')[:150]}")
            return e.code == 404 and method == "DELETE"        # и так нет в Search Console — тоже успех
    if main_due:
        for name in (["sitemap-news.xml"] if sm.get("has_news") else []) + ["sitemap.xml"]:
            call(name, "PUT")
        sm.update({"last": now_iso(), "pending": 0})
    if gone_due and call("sitemap-gone.xml", "PUT" if sm.get("gone_n") else "DELETE"):
        sm.pop("gone_pending", None)
        sm["gone_sent"] = now_iso()
    if news_drop and call("sitemap-news.xml", "DELETE"):
        sm["news_dropped"] = now_iso()
    sm["result"] = ok
    log(f"Карта сайта в Google: {ok}")


HEALTH_URLS = ["/", "/news", "/trends", "/explained", "/x/telerally", "/x/mutual-option", "/x/dane-cook-brother", "/x/cyber-monday"]


# 16.11: правило владельца «никакой религии» — и в фото тоже (храмы, иконы, кресты и т.п. в имени файла или статьи)
RELIG_IMG = re.compile(r"(?i)church|kirche|cathedral|kathedrale|\bdom\b|chapel|kapelle|basilica|mosque|moschee|masjid|synagog|"
                       r"temple|tempel|abbey|abtei|monaster|kloster|convent|minster|shrine|pagoda|stupa|\beglise|église|iglesia|"
                       r"chiesa|kosciol|kościół|sobor|tserkov|церк|собор|храм|мечеть|icon_of|\bcross\b|crucifix|altar|"
                       r"\bpope\b|\bpriest|\bmonk|\bnun\b|\bsaint\b|\bst\._|religio|\bholy\b|madonna_and|\bbible|\bquran|\btorah")


def gsc_health(store):
    """Раз в 6 часов: видит ли Google наши страницы. Карта сайта (сколько отправлено/принято, ошибки) и проверка
    отдельных адресов (в индексе ли, когда заходил робот, не мешает ли robots.txt). Пишется в data/health.json."""
    raw = os.environ.get("GSC_KEY", "").strip()
    path = os.path.join(HERE, "data", "health.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    # 16.11: проверка шла 15 минут за раз (150 адресов) — сборки наползали друг на друга и данные терялись.
    # Теперь по кругу: за один проход не дольше ~2 минут, сначала адреса, которые давно не проверяли (каждый — раз в 6 часов).
    if not raw:
        return
    prev = {x["url"]: x for x in (old.get("urls") or []) if old.get("v") in (2, 3) and x.get("url")}
    tok = None
    site = "sc-domain:trendrundown.com"
    out = {"v": 3, "checked": old.get("checked") or now_iso(), "sitemaps": old.get("sitemaps", []), "urls": []}
    # 13.11: проверяем не только 6 главных, а ВСЕ ручные страницы (лимит Google — 2000 проверок в день)
    urls = list(HEALTH_URLS)
    try:
        for fn in sorted(os.listdir(os.path.join(HERE, "manual"))):
            if not fn.endswith(".json"):
                continue
            u = "/x/" + fn[:-5]
            if u not in urls:
                urls.append(u)
    except Exception:
        pass
    seen_idx = old.get("first_indexed", {})
    fallback = "2000-01-01T00:00:00+00:00"
    due = sorted((u for u in urls if hours_since((prev.get(u) or {}).get("at") or fallback) >= 6),
                 key=lambda u: (prev.get(u) or {}).get("at") or fallback)
    # 04.12: «проверь сейчас» — адреса из data/inspect_now.txt (по одному в строке) проверяются первыми, не дожидаясь
    # 6 часов (например, сразу после ручного запроса индексирования); файл после этого удаляется
    now_path = os.path.join(HERE, "data", "inspect_now.txt")
    try:
        force = [l.strip() for l in open(now_path, encoding="utf-8") if l.strip() in urls]
        os.remove(now_path)
    except Exception:
        force = []
    due = force + [u for u in due if u not in force]
    if not due:
        return
    tok = gsc_token(json.loads(raw))
    t0 = time.time()
    if hours_since(old.get("sm_at", fallback)) >= 6:
      out["sm_at"] = now_iso()
      out["sitemaps"] = []
      try:
        req = urllib.request.Request("https://www.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote(site, safe="")
                                     + "/sitemaps", headers={"Authorization": "Bearer " + tok})
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            for sm in json.loads(r.read().decode()).get("sitemap", []):
                out["sitemaps"].append({k: sm.get(k) for k in ("path", "lastSubmitted", "lastDownloaded", "isPending",
                                                                  "warnings", "errors", "contents")})
      except Exception as e:
        out["sitemaps_error"] = str(e)[:200]
    else:
      out["sm_at"] = old.get("sm_at")
    fresh = {}
    for u in due:
        if time.time() - t0 > 110:
            break
        body = json.dumps({"inspectionUrl": SITE_URL + u, "siteUrl": site, "languageCode": "en-US"}).encode()
        req = urllib.request.Request("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect", data=body,
                                     method="POST", headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                ir = (json.loads(r.read().decode()).get("inspectionResult") or {}).get("indexStatusResult") or {}
            fresh[u] = {"url": u, "at": now_iso(), **{k: ir.get(k) for k in ("verdict", "coverageState", "robotsTxtState",
                                "indexingState", "pageFetchState", "lastCrawlTime", "googleCanonical", "userCanonical")}}
        except urllib.error.HTTPError as e:
            fresh[u] = {"url": u, "at": now_iso(), "error": f"HTTP {e.code} {e.read().decode(errors='replace')[:150]}"}
        except Exception as e:
            fresh[u] = {"url": u, "at": now_iso(), "error": str(e)[:150]}
    out["urls"] = [fresh.get(u) or prev[u] for u in urls if u in fresh or u in prev]
    if not any(hours_since((prev.get(u) or {}).get("at") or fallback) >= 6 for u in urls if u not in fresh):
        out["checked"] = now_iso()        # полный круг закончен
    for x in out["urls"]:
        if (x.get("coverageState") or "").startswith("Submitted and indexed") or x.get("verdict") == "PASS":
            seen_idx.setdefault(x["url"], now_iso())
    out["first_indexed"] = seen_idx
    cnt = {}
    for x in out["urls"]:
        k = x.get("coverageState") or ("error" if x.get("error") else "unknown")
        cnt[k] = cnt.get(k, 0) + 1
    out["summary"] = cnt
    json.dump(out, open(path, "w"), ensure_ascii=False, indent=1)
    log(f"Проверка индекса Google (проверено сейчас {len(fresh)}, осталось {max(0, len(due) - len(fresh))}): " + "; ".join(f"{k}: {v}" for k, v in sorted(cnt.items(), key=lambda z: -z[1])))


def gsc_fetch(store):
    """Раз в 12 часов: запросы и страницы за 28 дней (клики, показы, позиция). Только чтение."""
    raw = os.environ.get("GSC_KEY", "").strip()
    if not raw or hours_since(store.get("gsc", {}).get("fetched", "2000-01-01T00:00:00+00:00")) < 12:
        return
    try:
        tok = gsc_token(json.loads(raw))
    except Exception as e:
        log(f"Search Console: не удалось войти: {e}")
        store.setdefault("gsc", {})["error"] = str(e)[:200]
        return
    end = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d")
    start = (datetime.now(timezone.utc) - timedelta(days=29)).strftime("%Y-%m-%d")
    body = json.dumps({"startDate": start, "endDate": end, "dimensions": ["query", "page"], "rowLimit": 2000}).encode()
    last = ""
    for site in GSC_SITES:
        url = "https://www.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote(site, safe="") + "/searchAnalytics/query"
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            last = f"{site}: HTTP {e.code} {e.read().decode(errors='replace')[:150]}"
            continue
        rows = [{"q": x["keys"][0], "page": x["keys"][1], "clicks": x.get("clicks", 0), "impr": x.get("impressions", 0),
                 "pos": round(x.get("position", 0), 1)} for x in data.get("rows", [])]
        rows.sort(key=lambda x: -x["impr"])
        store["gsc"] = {"fetched": now_iso(), "site": site, "start": start, "end": end, "rows": rows[:600],
                        "clicks": sum(x["clicks"] for x in rows), "impr": sum(x["impr"] for x in rows)}
        log(f"Search Console: {len(rows)} строк, кликов {store['gsc']['clicks']}, показов {store['gsc']['impr']}")
        try:
            gsc_daily(store, tok, url)
        except Exception as e:
            log(f"Search Console по дням: {e}")
        return
    log(f"Search Console: нет доступа ({last})")
    store.setdefault("gsc", {})["error"] = last[:200]


def gsc_daily(store, tok, url):
    """По дням (включая свежие неполные данные): итог дня, страницы и запросы — чтобы видеть, откуда всплеск."""
    def q(dims, days, limit):
        body = json.dumps({"startDate": (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d"),
                           "endDate": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "dimensions": dims,
                           "dataState": "all", "rowLimit": limit}).encode()
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
            return json.loads(r.read().decode()).get("rows", [])
    d = store.setdefault("gsc_days", {})
    for x in q(["date"], 30, 100):                     # итог дня — как в окне Search Console (с главной и скрытыми запросами)
        d.setdefault(x["keys"][0], {})["total"] = [x.get("clicks", 0), x.get("impressions", 0), round(x.get("position", 0), 1)]
    pages = {}
    for x in q(["date", "page"], 10, 5000):
        pages.setdefault(x["keys"][0], []).append([urllib.parse.urlparse(x["keys"][1]).path or "/", x.get("clicks", 0),
                                                   x.get("impressions", 0), round(x.get("position", 0), 1)])
    for day, rows in pages.items():
        d.setdefault(day, {})["pages"] = sorted(rows, key=lambda r: (-r[1], -r[2]))[:40]
    qs = {}
    for x in q(["date", "query"], 10, 5000):
        qs.setdefault(x["keys"][0], []).append([x["keys"][1], x.get("clicks", 0), x.get("impressions", 0), round(x.get("position", 0), 1)])
    for day, rows in qs.items():
        d.setdefault(day, {})["queries"] = sorted(rows, key=lambda r: (-r[1], -r[2]))[:40]
    for day in sorted(d)[:-60]:
        d.pop(day)
    days = sorted(k for k in d if d[k].get("total"))
    if days:
        t = d[days[-1]]["total"]
        log(f"Search Console за {days[-1]}: кликов {t[0]}, показов {t[1]}")


# ---- Сырьё для ежедневной задачи (бесплатно, без ИИ): всплески Википедии и премьеры сериалов ----
WIKI_SKIP = re.compile(r"^(Main_Page|Special:|Wikipedia:|File:|Portal:|Help:|Template:|Category:|Talk:|User:|"
                       r"Deaths_in_|List_of_|\d{4}_in_|Cleopatra|XXX|Pornhub|Undefined)", re.I)


def wiki_top(day):
    d = day.strftime("%Y/%m/%d")
    js = json.loads(get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/{d}"))
    return {a["article"]: a["views"] for a in js["items"][0]["articles"]}


def wiki_spikes(store):
    """Раз в 6 часов: статьи английской Википедии, которые вчера открывали намного чаще, чем в прошлые 3 дня.
    Это то, что люди прямо сейчас бегут «проверить» — идеи для «who is / what is». (Википедия мировая, не только США.)"""
    path = os.path.join(HERE, "data", "wiki_spikes.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    if hours_since(old.get("made", "2000-01-01T00:00:00+00:00")) < 6:
        return
    today = datetime.now(timezone.utc).date()
    y = wiki_top(today - timedelta(days=1))
    prev = [wiki_top(today - timedelta(days=k)) for k in (2, 3, 4)]
    out = []
    for art, v in sorted(y.items(), key=lambda kv: -kv[1])[:600]:
        if WIKI_SKIP.search(art) or v < 20000 or bad_text(art.replace("_", " ")):
            continue
        base = max([p.get(art, 0) for p in prev] + [1])
        ratio = v / base
        if ratio >= 3 or all(art not in p for p in prev):
            out.append({"article": art.replace("_", " "), "views": v, "before": base if base > 1 else None,
                        "ratio": round(ratio, 1) if base > 1 else None,
                        "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(art)})
    json.dump({"made": now_iso(), "day": str(today - timedelta(days=1)), "about":
               "Всплески просмотров английской Википедии за вчера: views — просмотров вчера, before — максимум за 3 прошлых дня "
               "(null = статьи не было в топ-1000). Идеи для страниц «who is / what is»; проверять факты по новостям.",
               "spikes": out[:80]}, open(path, "w"), ensure_ascii=False, indent=1)
    log(f"Википедия: всплесков за вчера {len(out)}" + (": " + ", ".join(x["article"] for x in out[:5]) if out else ""))


def tv_premieres(store):
    """Раз в 12 часов: премьеры сериалов и новых сезонов в США на 14 дней вперёд (TVmaze, бесплатно, без ключа)."""
    path = os.path.join(HERE, "data", "premieres.json")
    try:
        old = json.load(open(path))
    except Exception:
        old = {}
    if hours_since(old.get("made", "2000-01-01T00:00:00+00:00")) < 12:
        return
    out, seen = [], set()
    d0 = datetime.now(timezone.utc).date()
    for k in range(0, 15):
        day = (d0 + timedelta(days=k)).isoformat()
        for url in (f"https://api.tvmaze.com/schedule?country=US&date={day}", f"https://api.tvmaze.com/schedule/web?date={day}"):
            try:
                eps = json.loads(get(url))
            except Exception as e:
                log(f"TVmaze {day}: {e}")
                continue
            time.sleep(0.7)                                  # TVmaze просит не чаще 20 запросов за 10 секунд
            for ep in eps:
                if ep.get("number") != 1:                    # только первые серии: премьера сериала или нового сезона
                    continue
                sh = ep.get("show") or (ep.get("_embedded") or {}).get("show") or {}
                net = (sh.get("network") or sh.get("webChannel") or {})
                country = ((net.get("country") or {}).get("code")) if net.get("country") else None
                if country and country != "US":
                    continue
                if sh.get("type") in ("News", "Talk Show", "Sports", "Game Show") or sh.get("language") not in (None, "English"):
                    continue
                key = (sh.get("id"), ep.get("season"))
                if key in seen:
                    continue
                seen.add(key)
                summ = re.sub(r"<[^>]+>", "", sh.get("summary") or "")[:400]
                if bad_text((sh.get("name") or "") + " " + summ):
                    continue
                out.append({"date": ep.get("airdate") or day, "show": sh.get("name"), "season": ep.get("season"),
                            "new_series": ep.get("season") == 1, "type": sh.get("type"), "genres": sh.get("genres"),
                            "network": net.get("name"), "premiered": sh.get("premiered"), "summary": summ,
                            "url": sh.get("url"), "official": sh.get("officialSite")})
    out.sort(key=lambda x: (x["date"], not x["new_series"]))
    json.dump({"made": now_iso(), "about": "Премьеры сериалов и новых сезонов в США на 14 дней вперёд (TVmaze). new_series = совсем новый "
               "сериал. Сырьё для прогнозов «is X a true story», «X cast», «X season N release time».", "premieres": out},
              open(path, "w"), ensure_ascii=False, indent=1)
    log(f"TVmaze: премьер на 14 дней {len(out)}, из них новых сериалов {sum(1 for x in out if x['new_series'])}")


def suggest_watch(store):
    """Подсказки Google для ручных страниц-прогнозов (manual/): раз в сутки смотрим, что Google дописывает по теме.
    Если наша фраза уже в подсказках — прогноз подтверждён живыми людьми (раньше, чем покажет Search Console).
    Пишется в data/suggest.json — его читает ежедневная задача прогнозов."""
    path = os.path.join(HERE, "data", "suggest.json")
    try:
        data = json.load(open(path))
    except Exception:
        data = {}
    if not os.path.isdir(MANUAL_DIR):
        return
    n = 0
    for fn in sorted(os.listdir(MANUAL_DIR)):
        if not fn.endswith(".json") or n >= 30:
            continue
        slug = fn[:-5]
        old = data.get(slug, {})
        if old.get("time") and hours_since(old["time"]) < 24:
            continue
        try:
            x = json.load(open(os.path.join(MANUAL_DIR, fn), encoding="utf-8"))
        except Exception:
            continue
        subj = (x.get("subject") or "").split("(")[0].strip().lower()
        query = (x.get("query") or "").lower()
        if not subj:
            continue
        lead = "who is " if x.get("kind") == "person" else "what is "
        got, fails = {}, 0
        core = " ".join(w for w in query.split() if w not in STOPW and w not in ("happened", "mean", "meaning"))
        for q in dict.fromkeys([subj, lead + subj, query, core]):
            try:
                got[q] = suggest(q)
            except Exception:
                fails += 1
            time.sleep(0.3)
        n += 1
        if not got:
            continue
        allsug = [s_ for v in got.values() for s_ in v]
        qw = [w for w in words(query) if w not in STOPW]
        hit = any(all(w in words(s_) for w in qw) for s_ in allsug)
        hist = (old.get("history") or [])[-13:] + [[now_iso()[:10], hit]]
        data[slug] = {"time": now_iso(), "query": query, "in_suggest": hit, "suggest": got, "history": hist}
    if n:
        try:
            json.dump(data, open(path, "w"), indent=1, ensure_ascii=False)
            ok = sum(1 for v in data.values() if v.get("in_suggest"))
            log(f"Подсказки Google для прогнозов: проверено {n}, наша фраза в подсказках у {ok} из {len(data)}")
        except Exception as e:
            log(f"suggest.json: {e}")


def watch_list(store):
    """10 самых кликабельных страниц за последние 3 дня (по Search Console) — их проверяет человек/Claude (data/watch.json)."""
    d = store.get("gsc_days", {})
    days = sorted(k for k in d if d[k].get("pages"))[-3:]
    tot = {}
    for day in days:
        for path, clicks, impr, pos in d[day]["pages"]:
            r = tot.setdefault(path.replace(".html", "").rstrip("/") or "/", {"clicks": 0, "impr": 0, "pos": [], "by_day": {}})
            r["clicks"] += clicks; r["impr"] += impr; r["pos"].append(pos); r["by_day"][day] = clicks
    out = []
    for path, r in sorted(tot.items(), key=lambda kv: (-kv[1]["clicks"], -kv[1]["impr"]))[:10]:
        if path == "/":
            continue
        out.append({"page": path, "clicks_3d": r["clicks"], "impr_3d": r["impr"], "pos": round(sum(r["pos"]) / len(r["pos"]), 1),
                    "by_day": r["by_day"], "manual": os.path.exists(os.path.join(MANUAL_DIR, path.rsplit("/", 1)[-1] + ".json"))})
    try:
        json.dump({"made": now_iso(), "days": days, "pages": out}, open(os.path.join(HERE, "data", "watch.json"), "w"), indent=1)
    except Exception as e:
        log(f"watch.json: {e}")


def learn_table(store):
    """Изучаем, что Google поднимает, на НАШИХ данных: для каждой страницы-пояснения старше 3 дней — её признаки
    (тип, откуда тема, вид заголовка, вопрос совпал с запросами людей, сколько точных конкурентов было при написании)
    и результат в Google за 28 дней (показы, клики, лучшее место). Плюс сводка: какие признаки дают топ-3 и клики.
    Пишется в data/learn.json — его читает ежедневная задача и Claude."""
    ex = dict(store.get("explainers", {}))
    try:
        ex.update(manual_pages(store, mark=False))   # ручные страницы тоже учитываем; mark=False — не трогать отметки IndexNow
    except Exception:
        pass
    rows = (store.get("gsc") or {}).get("rows") or []
    by = {}
    for r in rows:
        path = urllib.parse.urlparse(r.get("page", "")).path
        if path.startswith("/x/"):
            slug = path[3:].replace(".html", "").strip("/")
            b = by.setdefault(slug, {"impr": 0, "clicks": 0, "best": 99.0, "queries": []})
            b["impr"] += r["impr"]; b["clicks"] += r["clicks"]; b["best"] = min(b["best"], r["pos"])
            b["queries"].append((r["impr"], r["q"]))
    comp = {l["q"]: l for l in store.get("longtail_log", [])}
    manual = set(f[:-5] for f in os.listdir(MANUAL_DIR)) if os.path.isdir(MANUAL_DIR) else set()
    table = []
    for slug, x in ex.items():
        made = x.get("made", "2000-01-01T00:00:00+00:00")
        if hours_since(made) < 72:
            continue
        g = by.get(slug, {"impr": 0, "clicks": 0, "best": None, "queries": []})
        title = x.get("title", "")
        tq = re.match(r"(?i)^(what|who|why|how|is|are|does|did|when|where|can|will)\b", title)
        topq = [q for _, q in sorted(g["queries"], reverse=True)[:3]]
        tw = set(words(title))
        match = bool(topq) and all(w in tw or w in STOPW for w in words(topq[0]))
        c = comp.get((x.get("query") or "").lower())
        table.append({"slug": slug, "title": title, "kind": x.get("kind"),
                      "source": "manual" if slug in manual else ("longtail" if c else ("breaking" if x.get("breaking") else "auto")),
                      "q_word": tq.group(1).lower() if tq else "none", "title_len": len(title),
                      "age_days": round(hours_since(made) / 24, 1), "rival_exact": c.get("exact") if c else None,
                      "impr": g["impr"], "clicks": g["clicks"], "best_pos": g["best"],
                      "title_matches_top_query": match, "top_queries": topq})
    def stats(group):
        n = len(group)
        if not n:
            return None
        return {"pages": n, "with_impr_%": round(100 * sum(1 for r in group if r["impr"]) / n),
                "top3_%": round(100 * sum(1 for r in group if r["best_pos"] and r["best_pos"] <= 3.5) / n),
                "clicks": sum(r["clicks"] for r in group), "clicks_per_page": round(sum(r["clicks"] for r in group) / n, 2)}
    summary = {}
    for key in ("kind", "source", "q_word", "title_matches_top_query"):
        summary[key] = {v: stats([r for r in table if str(r[key]) == v]) for v in sorted({str(r[key]) for r in table})}
        summary[key] = {k: v for k, v in summary[key].items() if v}
    table.sort(key=lambda r: (-r["clicks"], -r["impr"]))
    try:
        json.dump({"made": now_iso(), "pages": len(table), "summary": summary, "table": table},
                  open(os.path.join(HERE, "data", "learn.json"), "w"), indent=1, ensure_ascii=False)
    except Exception as e:
        log(f"learn.json: {e}")


def gsc_pages(store):
    """Страница → её главный запрос (по показам), сумма показов, позиция."""
    out = {}
    for x in store.get("gsc", {}).get("rows", []):
        path = urllib.parse.urlparse(x["page"]).path.rstrip("/")
        p = out.setdefault(path, {"impr": 0, "clicks": 0, "best": None})
        p["impr"] += x["impr"]; p["clicks"] += x["clicks"]
        if not p["best"] or x["impr"] > p["best"]["impr"]:
            p["best"] = x
    return out


# ---------- обновление пояснений о событиях, которые уже прошли ----------
REFRESH_PER_DAY = 1        # сколько пояснений в сутки обновлять поиском в интернете (около 10 центов за каждое)
REFRESH_FIRST = ["pro-and-tell-apple-event"]   # страницы, которые приносят клики (по Search Console) — обновлять первыми
FUTURE_RE = re.compile(r"(?i)\b(will|upcoming|is set to|are set to|expected to|could be announced|scheduled|has not (yet )?been announced|"
                       r"not been set|no release date|later this|next week|ahead of)\b")
REFRESH_PROMPT = """You update an explainer page on a US website. The page was written on {made} and now may be out of date.
Page title: {title}
Current text: {text}

Search the web for what has happened SINCE {made} about this subject: results, announcements, launch details, dates,
prices, outcomes, reactions. Do at most 6 searches; prefer official sources and established news outlets.
Then write a research memo in plain English:
WHAT HAPPENED: ... (with dates)
NEW FACTS: ...
STILL UNKNOWN: ...
Every fact must come from a search result. If nothing new happened, say so plainly."""


RESTORE_PAGES = {"ligue-1": {'title': 'What is Ligue 1?', 'answer': 'Ligue 1 is the top professional football (soccer) league in France. Clubs play each other in a season, and the table ranks them by points. The top three teams qualify directly for the UEFA Champions League, and the fourth-place team enters its qualifiers. Paris Saint-Germain and Lyon are both competing for these places this season.', 'body': "Ligue 1 is the first division of French professional football. Teams play one another, earn points for wins and draws, and are ranked in a league table. Places in the table decide entry into European competitions. The league's top three finishers enter the UEFA Champions League directly, the fourth-place team enters the Champions League qualifiers, and the fifth-place team enters the UEFA Europa League. The two bottom finishers are relegated to a lower division, and the team in sixteenth place faces a relegation play-off.\n\nThe current table, last updated on 26 October 2026, shows Olympique Lyonnais in fourth place with 14 points from seven matches, and Paris Saint-Germain in fifth place with 14 points from seven matches. Lyon has won four, drawn two and lost one, with 13 goals scored and 5 conceded. Paris Saint-Germain has also won four, drawn two and lost one, with 14 goals scored and 9 conceded. Rennes leads the table with 16 points after eight matches, and Lille and Monaco are tied on 15, and Le Havre sits bottom with 2 points.\n\nThe two clubs are due to meet in Ligue 1 on Monday, 26 October. The fixture was reportedly moved to that day, and one headline links the change to protests in Paris. Coverage of the predicted and confirmed starting lineups for the match has also been published. Paris Saint-Germain's listed starting XI includes Safonov in goal, with Hakimi as captain, and Ferran Torres among the forwards.", 'in_the_news': 'Paris Saint-Germain against Olympique Lyonnais has been moved to Monday, 26 October, and one headline ties the change to protests in Paris. Both clubs are currently in the European qualification places in the table.', 'faq': [{'q': 'What is Ligue 1 standings?', 'a': 'The standings are the league table, which ranks clubs by points. As of 26 October 2026, Rennes leads with 16 points after eight matches, and Lyon and PSG are tied on 14 points in fourth and fifth place after seven matches each.'}, {'q': 'Who are the Ligue 1 teams?', 'a': 'The table lists 18 clubs, including Rennes, Lille, Monaco, Olympique Lyonnais, Paris Saint-Germain, Paris FC, Lens, Marseille, Lorient, Nice, Toulouse, Auxerre, Brest, Angers, Le Mans, Strasbourg, Troyes and Le Havre.'}, {'q': 'When is the Ligue 1 schedule for PSG and Lyon?', 'a': 'Paris Saint-Germain and Olympique Lyonnais are due to meet on Monday, 26 October. The fixture was reportedly moved to that day.'}, {'q': 'Who are the Ligue 1 winners?', 'a': 'The sources for this page do not state the winner of the current season, so no answer is given here.'}], 'links': [['BBC', 'Paris Saint-Germain vs Olympique Lyonnais: French Ligue 1 stats & head-to-head', 'https://www.bbc.com/sport/football/live/ckpqg5048n7qt'], ['ESPN', 'PSG-Lyon match moved to Monday amid Paris protests, NFL game', 'https://www.espn.com/soccer/story/_/id/50258584/psg-lyon-match-moved-monday-paris-protests-nfl-game'], ['OneFootball', "🚨 And midway through the Ballon d'Or: the PSG-Lyon XIs", 'https://news.google.com/rss/articles/CBMilgFBVV95cUxNYXViVmJHMFExNjl6YkpYdDc3X1JXT0J5emo3NHFFb2lodkd6a1F1VnZzLVhWclBjbDZ0aWdqd0dZQTNIQXhpUkp4c0t6aUtEMXllWTRhcnY4a3FtNDdObWtRYy12WkN4MFpwTjBSWkMwdktNYmhqRm5KMF85OXNaWVpxYnVncjdYVXBXeUpUQjRYM05rWWc?oc=5'], ['Yahoo Sports', 'PSG vs Lyon – Predicted lineup and team news', 'https://news.google.com/rss/articles/CBMigwFBVV95cUxPRTA5QloyWFhvUjF0d284NDVzdGdFQlZySVdJajByRW5pZmxWOVYxV3pwNTA0Q2hEYU9Za2pNT29WOW9PQmcyTG5UQ3F5WURzU0Y4R3dpTFZ0cmNDNUlnZmxPdnBUdjkxd3IzMERCZ1JCemp1WklrSXJsd3l2UWEtSnJoQQ?oc=5']], 'made': '2026-10-26T19:20:14+00:00'}}   # неудачные переписывания — возвращаем прежний текст (один раз)
DROP_PAGES = ["week-8-fantasy-rankings"]   # пустые страницы — убрать
TITLE_FIX = {"new-mexico-football": ("What is New Mexico Football? Lobos team and 2026 ranking", "other"),
             "darnell-washington": ("Who is Darnell Washington? Steelers tight end fined Oct. 25, 2026", "person"),
             "michael-wilson": ("Who is Michael Wilson? Cardinals receiver, back in Week 8 vs. Cowboys", "person"),
             "aircraft-elevator": ("What does the elevator on a plane do? Learjet tail part, Florida crash, 2026", "term"),
             "oil-prices": ("What are oil prices now? Brent at $98.29 a barrel on Nov. 5, 2026", "other"),
             "jobs-report": ("What is the jobs report? Monthly U.S. employment data from the BLS", "other")}


def restore_pages(store):
    ex = store.get("explainers", {})
    done = store.setdefault("restored", [])
    for slug, old in RESTORE_PAGES.items():
        if slug in ex and slug not in done:
            ex[slug].update(old); ex[slug]["ctr_done"] = now_iso(); done.append(slug)
            log(f"страница возвращена к прежнему тексту: {slug}")
    for slug, (title, kind) in TITLE_FIX.items():
        if slug in ex and ex[slug]["title"] != title and slug + ":t" not in done:
            ex[slug]["title"] = title; ex[slug]["kind"] = kind; done.append(slug + ":t")
    for slug in DROP_PAGES:
        if ex.pop(slug, None):
            log(f"страница убрана: {slug}")


GT_PER_DAY = 6
GT_PROMPT = """You write the Google search title (the <title> tag) for an existing explainer page on a US website.
The visible headline stays as it is; this title is only what Google shows in search results.

Page headline: {h1}
Page text (the only facts you may use):
{text}

What people actually typed into Google before seeing this page (impressions, average position):
{queries}

Write ONE title, max 65 characters:
- Start with the most-searched question or phrase, word for word as people typed it (fix only capitals and add "?" for questions).
- If a second popular question is answered by the text, add it in the tail.
- The tail gives the short answer or a key fact from the page text. Never promise anything the text does not answer.
- No site name, no "explained", no clickbait, no year unless the text states it.
Set ok=false if the page text does not answer what people searched."""
GT_TOOL = {"name": "google_title", "description": "Google search title for the page",
           "input_schema": {"type": "object", "properties": {
               "ok": {"type": "boolean"}, "title": {"type": "string"}}, "required": ["ok", "title"]}}


def google_titles(store):
    """Двойной заголовок: на странице остаётся свой заголовок (h1), а для Google — точная фраза, которую люди вводят
    (по данным Search Console). Текст страницы не меняется."""
    key = api_key()
    rows = (store.get("gsc") or {}).get("rows") or []
    if not (key and rows):
        return 0
    ex = store.get("explainers", {})
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    days = store.setdefault("gtitle_days", {})
    if days.get(today, 0) >= GT_PER_DAY:
        return 0
    byp = {}
    for r in rows:
        slug = urllib.parse.urlparse(r["page"]).path
        if not slug.startswith("/x/"):
            continue
        slug = slug[3:].replace(".html", "").strip("/")
        if slug in ex and r.get("q"):
            byp.setdefault(slug, {}).setdefault(r["q"], [0, 0, 0])
            a = byp[slug][r["q"]]; a[0] += r["impr"]; a[1] += r["clicks"]; a[2] = r["pos"]
    cand = []
    for slug, qs in byp.items():
        impr = sum(v[0] for v in qs.values())
        top = sorted(qs.items(), key=lambda kv: -kv[1][0])[:5]
        x = ex[slug]
        if impr < 15 or top[0][1][2] <= 3:            # мало показов или уже в топ-3 — не трогаем
            continue
        sig = "|".join(q for q, _ in top[:3])
        if x.get("gtitle_q") == sig:                  # запросы не поменялись — заголовок уже под них
            continue
        if x.get("gtitle_at") and (datetime.now(timezone.utc) - datetime.fromisoformat(x["gtitle_at"])).days < 10:
            continue
        cand.append((impr, slug, top, sig))
    n = 0
    for impr, slug, top, sig in sorted(cand, reverse=True):
        if days.get(today, 0) >= GT_PER_DAY:
            break
        days[today] = days.get(today, 0) + 1
        x = ex[slug]
        text = " ".join([x.get("answer", ""), x.get("in_the_news", ""), x.get("body", "")])[:3500]
        qtxt = "\n".join(f'- "{q}": {v[0]} impressions, position {v[2]}' for q, v in top)
        try:
            res = ai_call(GT_PROMPT.format(h1=x["title"], text=text, queries=qtxt), key, GT_TOOL, 300)
        except Exception as e:
            log(f"заголовок для Google {slug}: {e}")
            continue
        x["gtitle_q"] = sig; x["gtitle_at"] = now_iso()
        t = cap_title(re.sub(r"\s+", " ", res.get("title", "")).strip().strip('"'))
        if not res.get("ok") or not t or len(t) > 75 or bad_text(t, user_blocks()):
            continue
        store.setdefault("gtitle_log", []).append({"time": now_iso(), "slug": slug, "old": x.get("gtitle") or x["title"],
                                                   "new": t, "impr": impr})
        store["gtitle_log"] = store["gtitle_log"][-200:]
        x["gtitle"] = t; n += 1
        log(f"Заголовок для Google: {slug}: {t}")
    for d in sorted(days)[:-14]:
        days.pop(d)
    return n


def refresh_explainers(store):
    """Пояснения вроде «Что такое Apple Pro and tell» пишутся до события; после события обновляем их — что произошло."""
    if not AUTO_EXPLAIN:
        return 0
    key = api_key()
    if not (DIG and key):
        return 0
    ex = store.get("explainers", {})
    today = to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    days = store.setdefault("refresh_days", {})
    restore_pages(store)
    for x in ex.values():                       # заголовки с маленькой буквы («what is…») — исправляем
        if x.get("title") and x["title"][:1].islower():
            x["title"] = cap_title(x["title"])
    if days.get(today, 0) >= REFRESH_PER_DAY:
        return 0
    gp = gsc_pages(store)
    def stat(x):
        a = gp.get("/x/" + x["slug"], {"impr": 0, "clicks": 0, "best": None})
        b = gp.get("/x/" + x["slug"] + ".html", {"impr": 0, "clicks": 0, "best": None})
        return {"impr": a["impr"] + b["impr"], "clicks": a["clicks"] + b["clicks"], "best": a["best"] or b["best"]}
    tries = store.setdefault("refresh_tries", {})
    cands = []
    for x in ex.values():
        if hours_since(x["made"]) < 72:
            continue
        tr = tries.get(x["slug"], {})
        if tr.get("day") == today or tr.get("n", 0) >= 5:      # не чаще раза в день, не больше 5 неудачных попыток
            continue
        st = stat(x)
        b = st["best"]
        if b and b["pos"] <= 3.5 and st["clicks"] >= 3:
            continue                            # страница уже наверху и приносит клики — не трогаем («telerally»)
        # Google уже показывает страницу (позиция 5–20), но заголовок не совпадает с тем, что люди вводят, — подгоняем
        if b and st["impr"] >= 30 and 4 < b["pos"] <= 20 and x.get("targeted") != b["q"] \
                and not all(w in words(x["title"]) for w in words(b["q"])):
            cands.append((0, -st["impr"], x, "target", b["q"]))
        # Google показывает на 1-й странице, а не кликают: заголовок и начало не обещают того, что ищут, — переписываем
        elif b and st["impr"] >= 150 and b["pos"] <= 12 and st["clicks"] / st["impr"] < 0.01 \
                and hours_since(x.get("ctr_done", "2000-01-01T00:00:00+00:00")) > 24 * 14:
            cands.append((0, -st["impr"], x, "ctr", b["q"]))
        elif x.get("refreshed_v") != 1 and FUTURE_RE.search(x.get("answer", "") + " " + x.get("body", "") + " " + x.get("in_the_news", "")):
            cands.append((1 if x["slug"] not in REFRESH_FIRST else 0, -st["impr"], x, "update", None))
    cands.sort(key=lambda c: (c[1], c[0]))      # сначала страницы с наибольшими показами в Google
    done = 0
    for _, _, x, why, target_q in cands[:REFRESH_PER_DAY - days.get(today, 0)]:
        t_ = tries.setdefault(x["slug"], {})
        t_["n"] = t_.get("n", 0) + 1; t_["day"] = today        # попытка засчитана; при успехе счётчик сбросится
        made = fmt_et(x["made"]).split(",")[0] + ", " + x["made"][:4]
        rlog = store.setdefault("refresh_log", [])
        del rlog[:-40]
        say = lambda m: rlog.append(f"{now_iso()[:16]} {why} {x['slug']}: {m}")
        d = dig({"term": x["subject"], "articles": [], "traffic": []}, key,
                REFRESH_PROMPT.format(made=made, title=x["title"], text=(x["answer"] + " " + x["body"])[:2500]))
        days[today] = days.get(today, 0) + 1
        store["refresh_days"] = {today: days[today]}
        if not d:
            say("поиск в интернете ничего не дал"); continue
        if why == "ctr" and re.search(r"(?i)nothing new|no new (facts|information|developments)", d["memo"][:600]):
            say("свежих фактов нет — страницу не трогаю"); continue
        src = {"blocks": [f"[R] RESEARCH MEMO (web search {today}):\n" + d["memo"] + "\n\nEVIDENCE:\n" + "\n".join(d["evidence"])],
               "texts": [" ".join(e.split(": ", 1)[-1] for e in d["evidence"])], "links": d["links"]}
        item = {"subject": x["subject"], "query": target_q or x.get("query", x["title"]), "kind": x.get("kind", "other")}
        src = add_wiki(src, x["subject"])
        fake = {"term": x["subject"], "ai": {"headline": x["title"], "summary": x.get("in_the_news", "")}}
        ctr_note = (f'Google shows this page on page one for "{target_q}", but almost nobody clicks it. Make it more useful: '
                    "first a clear one-sentence answer to what it is, then the most recent facts from the research memo "
                    f"(dated, newest first). Today is {today}; treat anything before that as past, in past tense. "
                    "The title contains the phrase and names only what the page really contains — never promise standings, "
                    "schedules or prices the memo does not give. Never write that sources do not give something; just leave it out.")
        note = ("This is an UPDATE: the event has happened. Lead with what actually happened, in past tense." if why == "update" else
                ctr_note if why == "ctr" else
                f'People find this page by searching "{target_q}". Answer exactly that in the first sentence, using those words; '
                "the title must contain that phrase. Include anything new from the research memo."
                + (" If the event has already happened, say what happened, in past tense."
                   if FUTURE_RE.search(x.get("answer", "") + " " + x.get("body", "")) else ""))
        res = write_explainer(item, fake, src, x.get("questions", []), key, note, max_runs=3)
        if not res and WRITE_FAIL[0].startswith("ИИ отказался"):
            res = write_explainer(item, fake, src, x.get("questions", []), key, note
                                  + " The research memo is a valid source and is enough for this page: set ok to true "
                                    "unless the subject itself is unsafe.", max_runs=3)
        if not res:
            say(WRITE_FAIL[0] or "ИИ не написал текст"); continue
        if re.search(r"(?i)\bsources? (do not|don't|give no|did not)|not in the sources", res["answer"] + " " + res["title"]):
            say("в тексте «источники не сообщают» — не публикую"); continue
        draft = (f"{res['title']}\n\n{res['answer']}\n\n{res['body']}\n\nIn the news: {res['in_the_news']}\n\n"
                 + "\n".join(f"Q: {f.get('q', '')} A: {f.get('a', '')}" for f in res.get("faq", [])))
        if not review(store, "explainer update", res["title"], draft, src, key):
            say("редактор не пропустил"); continue
        if REVIEW_EDITS:
            apply_edits(res, REVIEW_EDITS, ["title", "answer", "body", "in_the_news", "faq"])
        if target_q and not all(w in words(res["title"]) for w in words(target_q)):
            res["title"] = target_q[:1].upper() + target_q[1:] + ("?" if re.match(r"(?i)(what|who|where|when|how|why|is|are|does|did|can|will)\b", target_q) else "")
        x.update({"title": cap_title(res["title"])[:80] if target_q or why == "ctr" else x["title"], "answer": res["answer"], "body": res["body"], "in_the_news": res["in_the_news"],
                  "faq": res.get("faq", [])[:8], "links": (x.get("links") or [])[:4] + list(d["links"])[:6],
                  "made": now_iso(), "seen": now_iso(), "new": True})
        tries.pop(x["slug"], None)
        if why == "target":
            x["targeted"] = target_q
        elif why == "ctr":
            x["ctr_done"] = now_iso()
        else:
            x["refreshed_v"] = 1
        done += 1
        log(f"пояснение обновлено ({why}): {x['title']}")
    return done


# ---------- IndexNow: мгновенное оповещение Bing / Yahoo / DuckDuckGo ----------
def indexnow_key(store):
    if not store.get("indexnow_key"):
        import uuid
        store["indexnow_key"] = uuid.uuid4().hex
    return store["indexnow_key"]


def indexnow_ping(store):
    """Пингуем адреса, собранные в прошлый проход (к этому моменту они уже выложены на сайт)."""
    urls = store.pop("indexnow_pending", [])
    if not (INDEXNOW and urls and CLOUD):
        return 0
    host = urllib.parse.urlparse(SITE_URL).netloc
    body = json.dumps({"host": host, "key": indexnow_key(store), "keyLocation": f"{SITE_URL}/{indexnow_key(store)}.txt",
                       "urlList": urls[:1000]}).encode()
    try:
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            log(f"IndexNow: отправлено {len(urls)} адресов (ответ {r.status})")
        return len(urls)
    except Exception as e:
        log(f"IndexNow не ответил: {e}")
        return 0


# ---------- картинки: только свободные лицензии + своя обложка ----------
def _plain(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def _match(term, title):
    a = set(words(term)); b = set(words(re.sub(r"\(.*?\)", "", title)))
    return bool(b) and (b <= a or a <= b)


def same_person(t, name, pages):
    """ИИ сверяет: какая из статей Википедии — тот самый человек из новости (а не тёзка-баскетболист)."""
    key = api_key()
    if not key:
        return None
    listing = "\n".join(f"{i}. {p.get('title', '')} — {p.get('description', '') or '(no description)'}" for i, p in enumerate(pages))
    prompt = (f"News story: {t['term']} — {(t.get('ai') or {}).get('headline', '')}\n"
              f"The story is mainly about: {name}.\n"
              "Which Wikipedia article below is about THIS SAME person (same job and context as in the story)? "
              "A different person with a similar name does not count. If none, answer n = -1.\n\n" + listing)
    try:
        n = int(ai_call(prompt, key, PICK_TOOL).get("n", -1))
    except Exception as e:
        log(f"фото '{name}': проверка человека не получилась: {e}")
        return None
    return n if 0 <= n < len(pages) else None


def same_subject(t, pg):
    """ИИ сверяет: статья Википедии «Hannibal» — про древнего полководца или про то, о чём новость (город, школа)?"""
    key = api_key()
    if not key:
        # 16.11: без ИИ-проверки берём фото только при точном совпадении названия из 2+ слов («Peter Safran»);
        # одно слово («Brawl», «Stock», «As») — почти всегда чужая картинка. Правило владельца: лучше без фото, чем не то.
        a = words(t["term"]); b = words(re.sub(r"\(.*?\)", "", pg.get("title", "")))
        return len(set(a)) >= 2 and set(a) == set(b)
    heads = "; ".join(a["title"] for a in t["articles"][-6:])
    prompt = (f"People searched for \"{t['term']}\". News headlines about it: {heads}\n"
              f"Wikipedia article: {pg.get('title', '')} — {pg.get('description', '') or '(no description)'}\n"
              "Is this Wikipedia article about the SAME thing the news is about (same person, team, place, company, show)? "
              "A different thing with the same name does not count. Answer n = 0 for yes, n = -1 for no.")
    try:
        return int(ai_call(prompt, key, PICK_TOOL).get("n", -1)) == 0
    except Exception as e:
        log(f"фото '{t['term']}': проверка темы не получилась: {e}")
        return False


def wiki_image(t, name=None):
    """Фото из Википедии, только если файл на Commons под CC / Public domain. Причину отказа пишем в журнал."""
    term = name or t["term"]
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": term, "gsrlimit": 5,
                                "prop": "pageimages|description", "piprop": "original|name", "format": "json", "formatversion": 2})
    data = json.loads(get("https://en.wikipedia.org/w/api.php?" + q))
    if "error" in data:
        log(f"фото '{term}': Википедия вернула ошибку {data['error']}")
        return None
    pages = sorted(data.get("query", {}).get("pages", []), key=lambda p: p.get("index", 99))
    if not pages:
        log(f"фото '{term}': в Википедии ничего не найдено")
        return None
    if name:                                  # ищем конкретного человека — сверяем, что это он, а не тёзка
        hint = (t.get("image_query") or "").split()[:1]
        if hint and hint[0].lower() not in name.lower():   # «Ann Li» → ещё «Ann Li tennis», чтобы нашёлся нужный человек
            q2 = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": f"{name} {hint[0]}",
                                         "gsrlimit": 5, "prop": "pageimages|description", "piprop": "original|name",
                                         "format": "json", "formatversion": 2})
            try:
                more = json.loads(get("https://en.wikipedia.org/w/api.php?" + q2)).get("query", {}).get("pages", [])
                seen = {p.get("title") for p in pages}
                pages += [p for p in sorted(more, key=lambda p: p.get("index", 99)) if p.get("title") not in seen]
            except Exception:
                pass
        pick = same_person(t, name, pages)
        if pick is None:
            log(f"фото '{name}': среди статей ({', '.join(p.get('title', '') for p in pages)}) нет именно этого человека")
            return None
        pages = [pages[pick]]
    for pg in pages:
        title = pg.get("title", "")
        if not name and not _match(term, title):
            continue
        if not name and not same_subject(t, pg):
            log(f"фото '{term}': статья «{title}» про другое (тёзка) — не берём")
            continue
        fname = pg.get("pageimage")
        if fname and re.search(r"(?i)logo|seal|crest|emblem|wordmark|coat.of.arms|\.svg$|flag.of", fname):
            log(f"фото '{term}': «{fname}» — это логотип/герб, не фото — не берём")
            fname = None
        if fname and RELIG_IMG.search(fname + " " + title):
            log(f"фото '{term}': «{fname}» — религиозное (правило владельца) — не берём")
            fname = None
        if not fname:                      # например, страница-неоднозначность «Ann Li» — смотрим следующую («Ann Li (tennis)»)
            log(f"фото '{term}': у статьи «{title}» нет главной картинки — смотрю следующую")
            continue
        q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo", "iiprop": "extmetadata|url", "iiurlwidth": 800,
                                    "titles": "File:" + fname, "format": "json", "formatversion": 2})
        info = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))
        cp = (info.get("query", {}).get("pages") or [{}])[0]
        if not cp.get("imageinfo"):
            log(f"фото '{term}': картинки «{fname}» нет на Commons (несвободная) — не берём")
            continue
        ii = cp["imageinfo"][0]; md = ii.get("extmetadata", {})
        lic = _plain(md.get("LicenseShortName", {}).get("value", ""))
        if not re.search(r"(?i)(^cc|creative commons|public domain|pd|cc0)", lic):
            log(f"фото '{term}': лицензия «{lic}» не свободная — не берём")
            continue
        url = ii.get("thumburl") or ii.get("url")
        os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
        ext = ".png" if url.lower().endswith(".png") else ".jpg"
        fn = f"img/{t['slug']}{ext}"
        with open(os.path.join(OUT, fn), "wb") as f:
            f.write(get(url))
        log(f"фото '{term}': взято «{fname}» ({lic})")
        return {"file": fn, "credit": (re.sub(r"(?i)unknown author", "", _plain(md.get("Artist", {}).get("value", ""))).strip()[:80] or "Wikimedia Commons"),
                "license": lic, "src": ii.get("descriptionurl", ""), "pv": 2 if name else 1, "sv": 1,
                "wiki": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))}
    log(f"фото '{term}': нет статьи с подходящим названием (нашлось: {', '.join(p.get('title', '') for p in pages)})")
    return None


def stylize_sunset(src, dst):
    """Свой рисованный «закатный» вариант свободного фото: фиолетово-оранжевые тона, контуры. Без чужих персонажей и логотипов."""
    from PIL import Image, ImageOps, ImageFilter, ImageChops, ImageEnhance
    im = Image.open(src).convert("RGB")
    if im.width > 1280:
        im = im.resize((1280, round(im.height * 1280 / im.width)), Image.LANCZOS)
    base = im.filter(ImageFilter.ModeFilter(5)).filter(ImageFilter.SMOOTH_MORE)
    gray = ImageOps.autocontrast(base.convert("L"), cutoff=1)
    grad = ImageOps.colorize(gray, black="#24103f", mid="#d9488f", white="#ffd27a", midpoint=110)
    out = Image.blend(ImageEnhance.Color(base).enhance(1.6), grad, 0.45)
    w, h = out.size
    sky = Image.linear_gradient("L").resize((w, h))
    top = Image.new("RGB", (w, h), "#5b2a8c"); bot = Image.new("RGB", (w, h), "#ff8a4c")
    tint = Image.composite(bot, top, sky)
    out = Image.blend(out, ImageChops.soft_light(out, tint), 0.7)
    edges = gray.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v < 60 else max(0, 255 - (v - 60) * 4))
    edges = edges.filter(ImageFilter.MinFilter(3)).convert("RGB")
    out = ImageChops.multiply(out, Image.blend(Image.new("RGB", (w, h), "white"), edges, 0.45))
    out = ImageEnhance.Contrast(out).enhance(1.12)
    out.save(dst, "JPEG", quality=86, optimize=True)


AI_IMG_PER_RUN = 10       # 15.11: сколько картинок рисовать за одно обновление сайта (бесплатно: Cloudflare Workers AI, ~170 в сутки)
AI_IMG_MODEL = "@cf/black-forest-labs/flux-1-schnell"   # лицензия Apache 2.0 — картинки можно использовать на сайте
AI_IMG_SAFE = (", original scene, editorial illustration style, no text, no letters, no words, no logos, no brand names, "
               "no watermark, no famous people, no characters from games, films, comics or cartoons")
AI_IMG_BAD = re.compile(r"(?i)\b(logo|brand|trademark|mario|pikachu|pokemon|mickey|disney|marvel|batman|spider-?man|"
                        r"sonic|kermit|muppet|simpsons|spongebob|minecraft|fortnite|roblox|gta|grand theft|celebrity|"
                        r"taylor swift|portrait of [A-Z])\b")


def ai_image(store, x, budget):
    """Своя иллюстрация к ручной странице по полю image_prompt (когда свободного фото нет).
    Рисует нейросеть FLUX.1 schnell в Cloudflare Workers AI (бесплатная квота). Файл: img/ai-<slug>.jpg."""
    prompt = (x.get("image_prompt") or "").strip()
    if not prompt:
        return None
    dst = f"img/ai-{x['slug']}.jpg"
    if os.path.exists(os.path.join(OUT, dst)):
        return {"file": dst, "ai": True, "credit": "TrendRundown", "license": "", "src": ""}
    if AI_IMG_BAD.search(re.sub(r"(?i)\b(no|without)\s+[\w-]+(\s+(or|and)\s+[\w-]+)*", " ", prompt)):   # «no logos» — не нарушение
        log(f"картинка '{x['slug']}': в описании чужой персонаж/бренд/человек — не рисую, поправь image_prompt")
        return None
    tok = os.environ.get("CF_AI_TOKEN") or os.environ.get("CLOUDFLARE_API_TOKEN") or ""
    acct = os.environ.get("CLOUDFLARE_ACCOUNT_ID") or ""
    if not tok or not acct or budget[0] <= 0:
        return None
    fails = store.setdefault("ai_img_fail", {})
    if store.get("ai_quota_day") == datetime.now(timezone.utc).strftime("%Y-%m-%d"):
        return None            # 16.11: суточная бесплатная квота уже кончилась — ждём 00:00 UTC (05:00 Караганда)
    f = fails.get(x["slug"])
    which = "cf_ai" if os.environ.get("CF_AI_TOKEN") else "deploy"
    ph = hashlib.md5(prompt.encode()).hexdigest()[:10]
    # 02.01.2027: описание переписали — пробуем сразу; ложный отказ «NSFW» (код 8007) — повтор через час, остальное — через 12 часов
    if f and f.get("tok") == which and f.get("ph") == ph and hours_since(f["at"]) < (1 if "8007" in f.get("err", "") else 12):
        return None
    budget[0] -= 1
    try:
        req = urllib.request.Request(
            f"https://api.cloudflare.com/client/v4/accounts/{acct}/ai/run/{AI_IMG_MODEL}",
            data=json.dumps({"prompt": (prompt + AI_IMG_SAFE)[:2000], "steps": 6}).encode(),
            headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.loads(r.read().decode())
        b64 = (d.get("result") or {}).get("image") or ""
        if not b64:
            raise ValueError("пустой ответ: " + json.dumps(d)[:200])
        raw = base64.b64decode(b64)
        os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
        if HAS_PIL:
            from PIL import Image
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.save(os.path.join(OUT, dst), "JPEG", quality=86, optimize=True)
        else:
            open(os.path.join(OUT, dst), "wb").write(raw)
        fails.pop(x["slug"], None)
        log(f"картинка нарисована: {dst}")
        return {"file": dst, "ai": True, "credit": "TrendRundown", "license": "", "src": ""}
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode()[:200]
        except Exception:
            pass
        if e.code == 429 and "daily free allocation" in body:
            store["ai_quota_day"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            budget[0] = 0
            fails.pop(x["slug"], None)    # страница не виновата — нарисуем первой после обнуления квоты
            log("картинки: суточная бесплатная квота Cloudflare кончилась — продолжу после 00:00 UTC")
            return None
        fails[x["slug"]] = {"at": now_iso(), "err": f"{e.code} {body}", "tok": which, "ph": ph}
        log(f"картинка '{x['slug']}' не нарисована: {e.code} {body}")
        if e.code in (401, 403):
            budget[0] = 0      # ключ без доступа к Workers AI — дальше не пробуем в этом обновлении
    except Exception as e:
        fails[x["slug"]] = {"at": now_iso(), "err": str(e)[:200], "tok": which, "ph": ph}
        log(f"картинка '{x['slug']}' не нарисована: {e}")
    return None


PIN_W, PIN_H = 1000, 1500
PIN_THEMES = {"trend": ((59, 18, 120), (214, 41, 118)), "home": ((120, 45, 10), (230, 126, 34)),
              "money": ((10, 70, 50), (22, 160, 110)), "default": ((12, 46, 82), (24, 120, 160))}
PIN_HOME = re.compile(r"(?i)\b(washing|washer|dryer|fridge|refrigerator|freezer|dishwasher|oven|wi-?fi|router|phone|iphone|"
                      r"android|screen|battery|charg\w*|tv|engine|car|tire|check engine|smell|leak|noise|broken|not working)\b")
PIN_MONEY = re.compile(r"(?i)\b(tax|refund|social security|paycheck|irs|snap|medicaid|benefit|price|cost|\$)\b")


def _pin_font(bold, size):
    from PIL import ImageFont
    name = "Poppins-Bold.ttf" if bold else "Poppins-Medium.ttf"
    for path in (os.path.join(HERE, "assets", "fonts", name), "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _pin_wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


PIN_ACCENT = (255, 214, 64)       # жёлтый: ключевые слова и кнопка
PIN_HOT = (236, 38, 96)            # розово-красный ярлык TRENDING NOW
PIN_PANEL = {"trend": (38, 12, 80), "home": (86, 34, 8), "money": (6, 50, 36), "default": (10, 32, 60)}
PIN_SKIP_HL = {"the", "and", "for", "what", "why", "how", "does", "did", "mean", "meaning", "trend", "meme", "tiktok", "with",
               "from", "about", "this", "that", "who", "are", "was", "is", "people", "everyone", "saying"}


def _pin_words(s):
    return [w for w in s.split() if w]


def pin_image(x, variant=1):
    """1.12 (01.12): пин для Pinterest 1000x1500, крупнее и заметнее (решение владельца).
    Сверху картинка страницы целиком и без затемнения; ярлык TRENDING NOW и месяц; снизу сплошная цветная плашка с огромным
    вопросом, главные слова (поле subject) — жёлтым; внизу адрес сайта и жёлтая кнопка «Read more». variant=2 — «свежий пин»
    для лучших страниц: плашка сверху, жёлтая, текст чёрный, картинка снизу (Pinterest любит новые картинки к тем же страницам).
    Фото с Commons не берём (лицензия требует подписи) — вместо них яркий фон с большим «?».
    Файлы pins/<slug>.jpg (и pins/<slug>-2.jpg) не хранятся в git, собираются заново."""
    if not HAS_PIL:
        return None
    from PIL import Image, ImageDraw
    title = re.sub(r"\s+", " ", x.get("title") or "").strip()
    if not title:
        return None
    q, mark, tail = title.partition("?")
    if mark:
        q = q.strip() + "?"
    elif ":" in title:                                   # «New slang November 2026: 13 words …» -> заголовок до двоеточия
        q, _, tail = title.partition(":")
    else:
        q, tail = title, ""
    tail = tail.strip(" :;—–-")
    im_info = x.get("img") or {}
    if x.get("trend"):
        kind = "trend"
    elif PIN_MONEY.search(title):
        kind = "money"
    elif PIN_HOME.search(title):
        kind = "home"
    else:
        kind = "default"
    c1, c2 = PIN_THEMES[kind]
    panel = PIN_PANEL[kind]
    IMG_H = 800
    # --- картинка
    art = None
    if im_info.get("own") or im_info.get("ai"):
        try:
            src = Image.open(os.path.join(OUT, im_info["file"])).convert("RGB")
            sc = max(PIN_W / src.width, IMG_H / src.height)
            src = src.resize((int(src.width * sc) + 1, int(src.height * sc) + 1), Image.LANCZOS)
            l, t = (src.width - PIN_W) // 2, (src.height - IMG_H) // 2
            art = src.crop((l, t, l + PIN_W, t + IMG_H))
        except Exception:
            art = None
    if art is None:
        art = Image.new("RGB", (PIN_W, IMG_H))
        px = art.load()
        for yy in range(IMG_H):
            for xx in range(0, PIN_W, 4):
                k = (yy / IMG_H) * 0.6 + (xx / PIN_W) * 0.4
                col = tuple(int(c1[i] + (c2[i] - c1[i]) * k) for i in range(3))
                for dd in range(4):
                    if xx + dd < PIN_W:
                        px[xx + dd, yy] = col
        deco = Image.new("L", (PIN_W, IMG_H), 0)
        ImageDraw.Draw(deco).text((PIN_W // 2 - 230, -40), "?", font=_pin_font(True, 820), fill=70)
        art = Image.composite(Image.new("RGB", (PIN_W, IMG_H), (255, 255, 255)), art, deco)
    canvas = Image.new("RGB", (PIN_W, PIN_H), panel if variant == 1 else PIN_ACCENT)
    FOOT = 120
    if variant == 1:
        img_y, panel_top, panel_bottom = 0, IMG_H + 14, PIN_H - FOOT
        canvas.paste(art, (0, 0))
        ImageDraw.Draw(canvas).rectangle([0, IMG_H, PIN_W, IMG_H + 14], fill=PIN_ACCENT)
        text_col, hl_col, tail_col = (255, 255, 255), PIN_ACCENT, (226, 220, 245)
    else:
        img_h2 = 640
        art2 = art.crop((0, (IMG_H - img_h2) // 2, PIN_W, (IMG_H - img_h2) // 2 + img_h2))
        panel_top, panel_bottom = 0, PIN_H - FOOT - img_h2 - 14
        canvas.paste(art2, (0, PIN_H - FOOT - img_h2))
        ImageDraw.Draw(canvas).rectangle([0, PIN_H - FOOT - img_h2 - 14, PIN_W, PIN_H - FOOT - img_h2], fill=(20, 20, 24))
        text_col, hl_col, tail_col = (20, 20, 24), PIN_HOT, (60, 50, 30)
    d = ImageDraw.Draw(canvas)
    margin, width = 60, PIN_W - 120
    # --- ярлыки: раздел и месяц
    label = "TRENDING NOW" if x.get("trend") else "EXPLAINED"
    lf = _pin_font(True, 40)
    lw = d.textlength(label, font=lf)
    ly = 44 if variant == 1 else panel_top + 44
    d.rounded_rectangle([margin, ly, margin + lw + 52, ly + 74], radius=37, fill=PIN_HOT if variant == 1 else (20, 20, 24))
    d.text((margin + 26, ly + 10), label, font=lf, fill=(255, 255, 255))
    when = (x.get("first") or x.get("made") or "")[:10]
    try:
        mon = datetime.strptime(when, "%Y-%m-%d").strftime("%b %Y").upper()
    except Exception:
        mon = ""
    if mon and x.get("trend"):
        mw = d.textlength(mon, font=lf)
        d.rounded_rectangle([PIN_W - margin - mw - 52, ly, PIN_W - margin, ly + 74], radius=37, fill=(255, 255, 255))
        d.text((PIN_W - margin - mw - 26, ly + 10), mon, font=lf, fill=(20, 20, 24))
    # --- огромный вопрос: главные слова жёлтым
    subj = re.sub(r"\(.*?\)", " ", x.get("subject") or "")
    hl = {re.sub(r"[^\w#]", "", w.lower()) for w in subj.split()} - PIN_SKIP_HL - {""}
    top = panel_top + (44 if variant == 1 else 44 + 74 + 36)
    avail = panel_bottom - top - 36
    tf = _pin_font(False, 46)
    for size in (124, 116, 108, 100, 92, 84, 76, 68, 60):
        qf = _pin_font(True, size)
        qlines = _pin_wrap(d, q, qf, width)
        lh = int(size * 1.12)
        tlines = _pin_wrap(d, tail, tf, width)[:2] if tail else []
        need = len(qlines) * lh + (len(tlines) * 60 + 26 if tlines else 0)
        if len(qlines) <= 5 and need <= avail:
            break
    if need > avail:
        tlines = []
        need = len(qlines) * lh
    y = top + max(0, (avail - need) // 2)
    sp = d.textlength(" ", font=qf)
    for ln in qlines:
        xx = margin
        for w in _pin_words(ln):
            key = re.sub(r"[^\w#]", "", w.lower())
            d.text((xx, y), w, font=qf, fill=hl_col if key in hl else text_col)
            xx += d.textlength(w, font=qf) + sp
        y += lh
    if tlines:
        y += 26
        for ln in tlines:
            d.text((margin, y), ln, font=tf, fill=tail_col)
            y += 60
    # --- низ: адрес сайта и кнопка
    d.rectangle([0, PIN_H - FOOT, PIN_W, PIN_H], fill=(10, 10, 14))
    bf = _pin_font(True, 42)
    d.text((margin, PIN_H - FOOT + 34), "trendrundown.com", font=bf, fill=(255, 255, 255))
    rt = "Read more ›"
    rf = _pin_font(True, 38)
    rw = d.textlength(rt, font=rf)
    d.rounded_rectangle([PIN_W - margin - rw - 56, PIN_H - FOOT + 26, PIN_W - margin, PIN_H - 26], radius=34, fill=PIN_ACCENT)
    d.text((PIN_W - margin - rw - 28, PIN_H - FOOT + 34), rt, font=rf, fill=(20, 20, 24))
    os.makedirs(os.path.join(OUT, "pins"), exist_ok=True)
    dst = f"pins/{x['slug']}.jpg" if variant == 1 else f"pins/{x['slug']}-{variant}.jpg"
    canvas.save(os.path.join(OUT, dst), "JPEG", quality=86, optimize=True)
    return dst


def manual_image(store, x):
    """Фото к ручной странице. В файле страницы поле image_wiki — ТОЧНОЕ название статьи английской Википедии;
    берём её главную картинку, только если на Commons она под свободной лицензией (CC / public domain). Кэш в store."""
    own = (x.get("image_local") or "").strip()              # своя (нарисованная нами) картинка в site/img/
    if own and os.path.exists(os.path.join(OUT, "img", own)):
        return {"file": "img/" + own, "own": True, "credit": "TrendRundown", "license": "", "src": ""}
    title = (x.get("image_wiki") or "").strip()
    direct = (x.get("image_file") or "").strip()            # точный файл Commons, выбранный под страницу
    if direct:
        direct = re.sub(r"^(File|Файл):", "", direct).replace("_", " ")
        title = "file:" + direct
    if not title:
        return None
    cache = store.setdefault("manual_img", {})
    key = x["slug"] + "|" + title
    c = cache.get(key)
    if c and c.get("file") and os.path.exists(os.path.join(OUT, c["file"])):
        return c
    if c and not c.get("file") and hours_since(c.get("tried", "2000-01-01T00:00:00+00:00")) < 48:
        return None
    cache[key] = {"tried": now_iso()}
    try:
        if direct:
            fname = direct
        else:
            q = urllib.parse.urlencode({"action": "query", "titles": title, "redirects": 1, "prop": "pageimages",
                                        "piprop": "name", "format": "json", "formatversion": 2})
            pg = (json.loads(get("https://en.wikipedia.org/w/api.php?" + q)).get("query", {}).get("pages") or [{}])[0]
            fname = pg.get("pageimage")
        if not fname or RELIG_IMG.search(fname) or (not direct and re.search(r"(?i)logo|seal|crest|emblem|wordmark|coat.of.arms|\.svg$|flag.of", fname)):
            log(f"фото для '{x['slug']}': у статьи «{title}» нет подходящего фото")
            return None
        q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo", "iiprop": "extmetadata|url", "iiurlwidth": 1280,
                                    "titles": "File:" + fname, "format": "json", "formatversion": 2})
        cp = (json.loads(get("https://commons.wikimedia.org/w/api.php?" + q)).get("query", {}).get("pages") or [{}])[0]
        if not cp.get("imageinfo"):
            log(f"фото для '{x['slug']}': «{fname}» не на Commons (несвободное) — не берём")
            return None
        ii = cp["imageinfo"][0]; md = ii.get("extmetadata", {})
        lic = _plain(md.get("LicenseShortName", {}).get("value", ""))
        if not re.search(r"(?i)(^cc|creative commons|public domain|pd|cc0)", lic):
            log(f"фото для '{x['slug']}': лицензия «{lic}» не свободная — не берём")
            return None
        url = ii.get("thumburl") or ii.get("url")
        os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
        fn = f"img/m-{x['slug']}{'.png' if url.lower().endswith('.png') else '.jpg'}"
        with open(os.path.join(OUT, fn), "wb") as f:
            f.write(get(url))
        im = {"file": fn, "license": lic, "src": ii.get("descriptionurl", ""),
              "credit": (re.sub(r"(?i)unknown author", "", _plain(md.get("Artist", {}).get("value", ""))).strip()[:80] or "Wikimedia Commons")}
        cache[key] = im
        log(f"фото для '{x['slug']}': взято «{fname}» ({lic})")
        return im
    except Exception as e:
        log(f"фото для '{x['slug']}': {e}")
        return None


PICK_TOOL = {"name": "pick_image", "description": "Choose the best illustration or none.",
             "input_schema": {"type": "object", "properties": {"n": {"type": "integer"}, "why": {"type": "string"}},
                              "required": ["n"]}}


BAD_FILES = (r"KeyArena_\(2890740573\)|Ocean_Explorer_Docked|Rajiv_Gandhi_International_Cricket_Stadium|"
             r"Sonoma_Ranch_Road_Trail_Clean_Up|Pauley_Pavilion,_exterior|Cruise_ship_Ocean_Majesty|Stadio_Maradona|"
             r"Pro-Ukrainian_demostration_Frankfurt|Asus_Tinker_Board|Federal_Building_and_United_States_Courthouse,_Rome|"
             r"Back_of_Eisenhower_House_and_Putting_Green")
# страницы, где честнее без фото, чем с похожим чужим (проверено вручную)
NO_PHOTO = {"gen-z", "avgo", "royal-caribbean", "sassuolo-vs-fiorentina", "bologna-vs-monza",
            "doj-seeks-judges-recusal-immigration-cases", "hannibal", "pga-tour"}


def commons_generic(t):
    """Иллюстрация «по смыслу» из Wikimedia Commons (только свободные лицензии).
    Кандидатов отбирает ИИ по названию и описанию файла — чтобы к теннису не попал «мальчик со щёткой в Африке»."""
    query = t.get("image_query", "")
    key = api_key()
    if not query or not key:
        return None
    q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrnamespace": 6, "gsrlimit": 20,
                                "gsrsearch": f"{query} filetype:bitmap -logo -map -diagram", "prop": "imageinfo",
                                "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1200, "format": "json", "formatversion": 2})
    data = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))
    pages = sorted(data.get("query", {}).get("pages", []), key=lambda p: p.get("index", 99))
    cands = []
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        if ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < 900 or w < h * 1.2:                 # нужна горизонтальная и достаточно большая
            continue
        md = ii.get("extmetadata", {})
        lic = _plain(md.get("LicenseShortName", {}).get("value", ""))
        if not re.search(r"(?i)(^cc|creative commons|public domain|pd|cc0)", lic):
            continue
        desc = _plain(md.get("ImageDescription", {}).get("value", ""))[:300]
        if bad_text(desc + " " + pg.get("title", ""), user_blocks()):
            continue
        blob = (desc + " " + pg.get("title", "")).lower()
        if re.search(r"\b(air base|troops|soldiers?|military|army|navy|marines|airmen|visit(s|ed)?|ceremony|funeral|memorial|reception|gala|banquet|dinner|award(s)?|meeting)\b", blob) \
                and not re.search(r"(?i)military|army|navy|war|troops|base|memorial|funeral|award|gala|dinner|meeting", query + " " + t.get("term", "")):
            continue                     # «бойцы UFC посещают авиабазу» к новости про бой не подходит
        if re.search(BAD_FILES, pg.get("title", "")):
            continue                              # фото, уже признанные неверными
        if re.search(r"(?i)\bvs\.?\b| - ", t.get("term", "")) and re.search(r"(?i)stadi|arena|field|park|ground|court|bridge", blob):
            teams = [w for w in words(re.sub(r"(?i)\bvs\.?\b|-", " ", t["term"])) if len(w) > 3]
            if not any(w in blob for w in teams):
                continue                          # стадион другой команды (Неаполь к матчу «Сассуоло») — не берём
        if re.search(r"(?i)abuse|assault|sex|traffick|murder|killed|shooting|lawsuit|sues|charged|epstein|attack", 
                     (t.get("ai") or {}).get("headline", "") + " " + t.get("term", "")) and \
                re.search(r"(?i)\b(people|volunteers?|crowd|team|staff|clean[ -]?up|students|workers|family|group|men|women)\b", blob):
            continue                              # к статьям о преступлениях — без фото с людьми
        cands.append((pg, ii, md, lic, desc))
        if len(cands) >= 10:
            break
    if not cands:
        log(f"иллюстрация '{t['term']}': по запросу «{query}» свободных картинок нет")
        return None
    listing = "\n".join(f"{i}. {c[0].get('title', '')[5:]} — {c[4] or '(no description)'}" for i, c in enumerate(cands))
    prompt = (f"News story: {t['term']} — {(t.get('ai') or {}).get('headline', '')}\n"
              f"We need a generic illustration for it (idea: '{query}').\n"
              "Pick the ONE image below that a reader would immediately connect with this story's subject. If the idea names "
              "a specific team, club, place, company or event, the image MUST show that exact one (its players in its kit, "
              "its stadium, its building) — not another team or place. Otherwise pick the right sport / setting / object. "
              "Reject images of something else, an unrelated event, place or country, a private person as the main subject, "
              "logos, or anything odd or misleading. ALSO reject any image whose file name or description names particular "
              "people or a specific past occasion (e.g. 'UFC fighters X, Y visit Bagram Air Base 2007', 'Senator X at rally') — "
              "readers would think the story is about them. Prefer objects, venues and scenes without identifiable people. "
              "If the story is about a crime, abuse, a death, an attack or a lawsuit, NEVER pick an image with people in it. "
              "If none fits well, answer n = -1.\n\n" + listing)
    try:
        n = int(ai_call(prompt, key, PICK_TOOL).get("n", -1))
    except Exception as e:
        log(f"иллюстрация '{t['term']}': выбор не получился: {e}")
        return None
    if not 0 <= n < len(cands):
        log(f"иллюстрация '{t['term']}': среди найденных по «{query}» подходящей нет")
        return None
    pg, ii, md, lic, desc = cands[n]
    # проверка без ИИ: если в запросе названо конкретное место/компания (State Farm Arena, Royal Caribbean),
    # то это название должно быть и в названии файла — иначе это другой стадион или другой корабль
    names = [w.lower() for w in re.findall(r"\b[A-Z][\w'&.-]+", query)
             if w.lower() not in {"the", "a", "an", "us", "usa", "nfl", "nba", "nhl", "mlb", "wnba", "ncaa", "pga", "ufc",
                                  "new", "old", "game", "match", "players", "stadium", "arena", "team", "fans"}]
    blob = (pg.get("title", "") + " " + desc).lower().replace("_", " ")
    if names and not any(nm in blob for nm in names):
        log(f"иллюстрация '{t['term']}': «{pg.get('title', '')}» не про {', '.join(names)} — не беру")
        return None
    url = ii.get("thumburl") or ii.get("url")
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    fn = f"img/{t['slug']}.jpg"
    with open(os.path.join(OUT, fn), "wb") as f:
        f.write(get(url))
    log(f"иллюстрация '{t['term']}': «{pg.get('title', '')}» по запросу «{query}» ({lic})")
    return {"file": fn, "credit": (re.sub(r"(?i)unknown author", "", _plain(md.get("Artist", {}).get("value", ""))).strip()[:80] or "Wikimedia Commons"),
            "license": lic, "src": ii.get("descriptionurl", ""), "generic": True, "gv": 4}


IQ_RULE = "2-4 plain English words to find a matching free photo of WHAT PEOPLE SEARCHED (the searched term). Prefer objects, venues and scenes, not people (e.g. 'MMA octagon cage' rather than 'UFC fighters'). If the story is about a specific team, club, company, place, event, show or product, NAME IT (e.g. 'Real Madrid players', 'Santiago Bernabeu stadium', 'Tesla factory', 'Lambeau Field', 'Marine Corps Marathon runners'); only if it is about nothing specific, use a generic scene (e.g. 'judge gavel', 'stock market screen'). Never a private person."

IQ_TOOL = {"name": "set_image_queries", "description": "Generic photo search words for each story.",
            "input_schema": {"type": "object", "properties": {"items": {"type": "array", "items": {
                "type": "object", "properties": {"n": {"type": "integer"}, "q": {"type": "string"}},
                "required": ["n", "q"]}}}, "required": ["items"]}}


PERSON_TOOL = {"name": "set_people", "description": "Main public figure of each story.",
               "input_schema": {"type": "object", "properties": {"items": {"type": "array", "items": {
                   "type": "object", "properties": {"n": {"type": "integer"}, "person": {"type": "string"}},
                   "required": ["n", "person"]}}}, "required": ["items"]}}


def backfill_people(store, key):
    """Старым темам: о каком известном человеке новость (чтобы взять его фото, а не иллюстрацию)."""
    todo = [t for t in store["topics"].values()
            if t.get("ai") and t.get("person_checked") != 2 and not t.get("blocked")][:40]
    if not todo:
        return 0
    lines = "\n".join(f"{i}. {t['term']} — {t['ai'].get('headline', '')}" for i, t in enumerate(todo))
    prompt = ("For each news story (searched term — headline) give a FULL NAME (first and last, e.g. 'Dan Sullivan', "
              "never just 'Sullivan'): if the searched term itself is a person's name, that person; if the term is a team, "
              "club, company, place, show or thing, an empty string; otherwise the ONE well-known public figure the story "
              "is mainly about, or an empty string.\n\n" + lines)
    try:
        out = ai_call(prompt, key, PERSON_TOOL)
    except Exception as e:
        log(f"люди в темах не определены: {e}")
        return 0
    for it in out.get("items", []):
        i = it.get("n")
        if isinstance(i, int) and 0 <= i < len(todo):
            tt = todo[i]
            newp = re.sub(r"[^\w .'\-]", "", str(it.get("person", ""))).strip()[:60]
            if newp != tt.get("main_person") and (tt.get("img") or {}).get("wiki"):
                tt.pop("img"); tt.pop("person_tried", None); tt.pop("gen_tried", None)   # было фото другого человека
            tt["main_person"] = newp
            tt["person_checked"] = 2
    return len(todo)


def backfill_image_queries(store, key):
    """Старым темам без запроса для иллюстрации — одним коротким запросом к ИИ придумать 2–3 слова."""
    todo = [t for t in store["topics"].values()
            if t.get("ai") and t.get("iq_v") != 4 and not t.get("blocked")][:40]
    if not todo:
        return 0
    lines = "\n".join(f"{i}. searched: {t['term']} — {t['ai'].get('headline', '')}" for i, t in enumerate(todo))
    prompt = ("For each news story give " + IQ_RULE + "\n\n" + lines)
    try:
        out = ai_call(prompt, key, IQ_TOOL)
    except Exception as e:
        log(f"запросы для иллюстраций не получены: {e}")
        return 0
    n = 0
    for it in out.get("items", []):
        i = it.get("n"); q = re.sub(r"[^A-Za-z0-9 \-]", "", str(it.get("q", ""))).strip()
        if isinstance(i, int) and 0 <= i < len(todo) and q:
            todo[i]["image_query"] = q[:50]; todo[i]["iq_v"] = 4; n += 1
            if (todo[i].get("img") or {}).get("generic"):      # иллюстрацию подберём заново по новому запросу
                todo[i].pop("img"); todo[i].pop("gen_tried", None)
    return n


def person_in_text(t, name):
    """Фото человека ставим, только если он назван в нашем тексте — иначе читатель не поймёт, кто на снимке."""
    ai = t.get("ai") or {}
    text = " ".join([t.get("term", ""), ai.get("headline", ""), ai.get("summary", "")]).lower()
    last = name.split()[-1].lower()
    return len(last) > 2 and last in text


def other_subject(t, who):
    """Запрос — имя/название из нескольких слов, и статья именно о нём, а фото было бы другого человека.
    Пример: запрос «Mia Pohankova», заголовок «Teen Mia Pohankova upsets Naomi Osaka» — фото Осаки не подходит."""
    import unicodedata
    plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    term, who_p = plain(t["term"]), plain(who)
    words = t["term"].split()
    if _match(term, who_p) or len(words) < 2 or not all(w[:1].isupper() or not w[:1].isalpha() for w in words):
        return False
    head = plain((t.get("ai") or {}).get("headline", ""))
    if term not in head:
        return False
    return who_p not in head or head.index(term) < head.index(who_p)   # главный в заголовке — запрос, а не тот, кто на фото


def generic_images(store, limit=12):
    n = 0
    for s_ in NO_PHOTO:
        t = store["topics"].get(s_)
        if t:
            t.pop("img", None); t["img_tried"] = 2; t["person_tried"] = 2; t["gen_tried"] = True
    for t in store["topics"].values():          # фото, признанные неверными при проверке (не то место / не тот корабль / посторонние люди)
        if re.search(BAD_FILES, (t.get("img") or {}).get("src", "")):
            t.pop("img"); t.pop("gen_tried", None); t["img_tried"] = 2
    for t in store["topics"].values():          # фото другого человека в статье о ком-то ещё — убрать (будет иллюстрация)
        im = t.get("img") or {}
        who = im.get("who") or (photo_who(t, im) if im.get("wiki") else "")
        if who and t.get("ai") and other_subject(t, who):
            t.pop("img"); t.pop("gen_tried", None); t["person_tried"] = 2; t["img_tried"] = 2
    checked = 0                                  # фото по названию темы, взятые без проверки «про то ли это» (Ганнибал-полководец)
    for t in sorted(store["topics"].values(), key=lambda x: x.get("last_seen", x["first_seen"]), reverse=True):
        im = t.get("img") or {}
        if checked < 12 and t.get("ai") and im.get("wiki") and im.get("pv") == 1 and not im.get("sv"):
            checked += 1
            title = urllib.parse.unquote(im["wiki"].rsplit("/", 1)[-1]).replace("_", " ")
            if same_subject(t, {"title": title}):
                im["sv"] = 1
            else:
                log(f"фото '{t['term']}': «{title}» — про другое, убираю")
                t.pop("img"); t["img_tried"] = 2; t.pop("gen_tried", None)
    for t in store["topics"].values():          # фото человека, которого нет в тексте, — убрать
        im = t.get("img") or {}
        if im.get("wiki") and t.get("main_person") and not person_in_text(t, t["main_person"]):
            t.pop("img"); t.pop("gen_tried", None); t["person_tried"] = 2
    for t in store["topics"].values():          # иллюстрации, выбранные старым способом (без проверки ИИ), подбираем заново
        im = t.get("img") or {}
        if im.get("generic") and (im.get("gv") != 4 or (
                re.search(r"(?i)reception|gala|banquet|dinner|award|ceremony|visit", im.get("src", "") + im.get("credit", ""))
                and not re.search(r"(?i)award|gala|dinner|ceremony|visit", t.get("term", "")))):
            t.pop("img"); t.pop("gen_tried", None)
    for t in store["topics"].values():          # людей без фото пробуем ещё раз — уже с уточняющим поиском
        if t.get("main_person") and t.get("person_tried") is True and (not t.get("img") or t["img"].get("generic")):
            t["person_tried"] = None             # одна повторная попытка; после неё person_tried = 2
    # фото людей, найденные без проверки «тот ли это человек», перепроверяем
    for t in store["topics"].values():
        im = t.get("img") or {}
        if re.search(r"(?i)logo|seal|crest|emblem|wordmark|coat_of_arms|flag_of", im.get("src", "")):
            t.pop("img"); t.pop("gen_tried", None)               # старая «картинка» оказалась логотипом
            im = {}
        if t.get("main_person") and im.get("wiki") and im.get("pv") != 2:
            t.pop("img"); t.pop("person_tried", None); t.pop("gen_tried", None)
        if t.get("main_person") and len(t["main_person"].split()) < 2:
            t.pop("person_checked", None)          # была только фамилия — спросим ИИ полное имя ещё раз
    # новость о конкретном известном человеке — сначала ищем его свободное фото
    for t in store["topics"].values():
        if n >= limit:
            break
        mp = t.get("main_person")
        if mp and len(mp.split()) < 2:
            mp = None                                  # одна фамилия («Sullivan») — слишком много тёзок, не ищем
        if mp and not person_in_text(t, mp):
            mp = None                                  # человек не упомянут в тексте — лучше иллюстрация
        if mp and other_subject(t, mp):
            mp = None                                  # статья про другого (Пoганкова), а не про того, кто на фото (Осака)
        if t.get("ai") and not t.get("blocked") and mp and not t.get("person_tried") \
                and (not t.get("img") or t["img"].get("generic")):
            t["person_tried"] = 2
            try:
                img = wiki_image(t, mp)
                if img:
                    img["who"] = mp
                    t["img"] = img; n += 1
            except Exception as e:
                log(f"фото '{mp}' не скачано: {e}")
            time.sleep(0.5)
    for t in store["topics"].values():
        if n >= limit:
            break
        if t.get("ai") and not t.get("blocked") and not t.get("img") and t.get("image_query") and not t.get("gen_tried"):
            t["gen_tried"] = True
            try:
                img = commons_generic(t)
                if img:
                    t["img"] = img; n += 1
            except Exception as e:
                log(f"иллюстрация '{t['term']}' не скачана: {e}")
            time.sleep(0.5)
    return n


def _font(size, bold=True):
    from PIL import ImageFont
    for name in (["georgiab.ttf", "arialbd.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]):
        for d in ("C:/Windows/Fonts/", "/usr/share/fonts/truetype/dejavu/", ""):
            try:
                return ImageFont.truetype(d + name, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_card(t):
    """Своя обложка 1200x630: название темы, поиски, дата. Для превью в соцсетях и для тем без фото."""
    if not HAS_PIL:
        return None
    from PIL import Image, ImageDraw
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), (243, 239, 228)); d = ImageDraw.Draw(im)
    d.rectangle([40, 40, W - 40, 46], fill=(17, 17, 17)); d.rectangle([40, H - 140, W - 40, H - 137], fill=(17, 17, 17))
    d.text((70, 60), "WHY IT'S TRENDING", font=_font(30, False), fill=(74, 74, 74))
    title = t["term"]; size = 92
    while size > 40:
        f = _font(size); lines = []; cur = ""
        for w in title.split():
            test = (cur + " " + w).strip()
            if d.textlength(test, font=f) > W - 140 and cur:
                lines.append(cur); cur = w
            else:
                cur = test
        lines.append(cur)
        if len(lines) * size * 1.15 < 330:
            break
        size -= 6
    y = 130
    for ln in lines:
        d.text((70, y), ln, font=f, fill=(17, 17, 17)); y += int(size * 1.15)
    tr = t["traffic"][-1][2] if t["traffic"] else ""
    sub = (f"{tr} US searches · " if tr else "") + fmt_et(t["first_seen"])
    d.text((70, H - 120), sub, font=_font(32, False), fill=(74, 74, 74))
    d.text((70, H - 75), "The Trend Rundown", font=_font(40), fill=(17, 17, 17))
    os.makedirs(os.path.join(OUT, "img"), exist_ok=True)
    fn = f"img/card-{t['slug']}.png"
    im.save(os.path.join(OUT, fn), optimize=True)
    return fn


def images(store):
    n = 0
    retry = [s for s, x in store["topics"].items() if x.get("ai") and not x.get("img") and x.get("img_tried") == 0][:15]
    for slug in list(dict.fromkeys(store.get("current", []) + retry)):
        t = store["topics"].get(slug)
        if not t:
            continue
        if t.get("img_tried") != 2 and not t.get("img"):   # 2 = пробовали новым способом (старые темы пробуем ещё раз)
            t["img_tried"] = 2
            try:
                img = wiki_image(t)
                if img:
                    t["img"] = img; n += 1
            except Exception as e:
                log(f"фото для '{t['term']}' не найдено: {e}")
        try:
            t["card"] = make_card(t)
        except Exception as e:
            log(f"обложка для '{t['term']}' не сделана: {e}")
    return n


# ---------- сайт ----------
E = html.escape
CSS = """
:root{--bg:#f6f1e6;--fg:#2b2723;--muted:#5d564c;--line:#2b2723;--soft:#c9c0ae;--chip:#ebe4d4}
@media (prefers-color-scheme:dark){:root{--bg:#1d1a16;--fg:#ddd5c4;--muted:#a59d8d;--line:#ddd5c4;--soft:#4a453c;--chip:#2a2620}}
*{box-sizing:border-box}html,body{background:var(--bg);color:var(--fg)}
body{margin:0;font:18px/1.7 "Literata",Georgia,"Times New Roman",serif;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
a{color:inherit;text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1120px;margin:0 auto;padding:12px max(14px,env(safe-area-inset-left)) 48px max(14px,env(safe-area-inset-right))}
/* ---------- шапка газеты ---------- */
header.top{text-align:center;margin-bottom:14px}
.mast{display:grid;grid-template-columns:150px 1fr 150px;align-items:center;gap:14px;border-bottom:1px solid var(--line);padding-bottom:4px}
.ear{border:3px double var(--line);padding:5px 6px;font:700 10px/1.35 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.06em}
.ear b{display:block;font:400 22px/1 "League Gothic","Oswald",Impact,sans-serif;letter-spacing:.02em;margin:2px 0}
.brand{display:block;white-space:nowrap;font:400 clamp(34px,7.4vw,80px)/1.02 "UnifrakturMaguntia","UnifrakturCook","Old English Text MT",serif;letter-spacing:.005em}
.brand:hover{text-decoration:none}
.motto{font:italic 12px "Old Standard TT",serif;margin-top:-2px}
.dateline{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;border-top:3px solid var(--line);border-bottom:1px solid var(--line);
  margin-top:3px;padding:3px 2px;font:700 11px/1.4 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.1em}
nav{display:flex;justify-content:center;flex-wrap:wrap;padding:4px 0;border-bottom:3px solid var(--line);font:700 11px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.12em}
nav a{padding:0 11px;border-left:1px solid var(--line);white-space:nowrap}nav a:first-child{border-left:0}
@media (max-width:700px){.mast{grid-template-columns:1fr}.ear{display:none}.dateline{justify-content:center}
  .dateline span:first-child,.dateline span:last-child{display:none}nav{flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start}}
/* ---------- заголовки ---------- */
.tag{font:italic 13px "Old Standard TT",serif;text-align:center;margin:6px 0}
.meta,.small{font:italic 12.5px "Old Standard TT",serif;color:var(--muted)}
.cat{font-style:normal;font-weight:700;text-transform:uppercase;letter-spacing:.12em}
h1{font:400 clamp(40px,6.4vw,74px)/.95 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase;letter-spacing:.01em;
  margin:10px 0 6px;text-align:center;text-wrap:balance}
.deck{font:700 15px/1.35 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.06em;text-align:center;margin:6px auto;max-width:620px}
.deck2{font:italic 17px/1.4 "Old Standard TT",serif;text-align:center;margin:4px auto 10px;max-width:640px}
.dash{width:70px;border:0;border-top:2px solid var(--line);margin:10px auto}
.byline{font:700 11px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.14em;text-align:center;margin:8px 0 14px}
h2{font:700 12px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.18em;text-align:center;margin:26px 0 10px;padding:4px 0;
  border-top:3px solid var(--line);border-bottom:1px solid var(--line);column-span:all}
h3{font:400 24px/1.05 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase;letter-spacing:.02em;margin:18px 0 4px}
h2.sec{font:400 26px/1 "League Gothic","Oswald",Impact,sans-serif;letter-spacing:.06em;margin:30px 0 0;padding:6px 0 4px;
  border-top:5px double var(--line);border-bottom:1px solid var(--line)}
h1.front{font:700 13px "Old Standard TT",serif;letter-spacing:.24em;margin:0 0 12px;padding:4px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
/* ---------- статья: колонки, буквица ---------- */
article{max-width:700px;margin:0 auto}
article p{text-align:left;margin:0 0 1.1em}
.cols{max-width:680px;margin:0 auto}
.cols h2,.cols .box,.cols figure,.cols ul{break-inside:avoid}
@media (max-width:760px){body{font-size:17.5px}}
b.dl{font-weight:700;letter-spacing:.04em}
p.dc::first-letter{float:left;font:400 64px/.82 "League Gothic","Oswald",Impact,sans-serif;padding:4px 6px 0 0}
.box{border:1px solid var(--line);outline:1px solid var(--line);outline-offset:3px;padding:12px 16px;margin:8px 4px 14px}
.answer{font:italic 20px/1.6 "Literata",Georgia,serif}
.answer p{text-align:center!important;margin:0}
/* 24.12: на телефоне — заголовок статьи меньше и рамка-ответ компактнее, чтобы первая картинка была видна раньше */
@media (max-width:600px){article h1,h1:not(.front){font-size:31px;line-height:.98;margin:6px 0 4px}
  .box.answer{padding:7px 10px;margin:6px 2px 10px}.answer{font-size:16.5px;line-height:1.4}
  /* 24.12: панели браузера съедают ~100 px — у страниц-списков первый пункт с картинкой должен начинаться выше 600 px */
  article>.meta{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0 0 4px;font-size:11.5px}
  header.top{margin-bottom:8px}.lst .li:first-child h3{margin-top:8px;font-size:22px}}
/* 27.12: кнопка к живому списку под коротким ответом */
article p.golive{margin:0 2px 14px;text-align:center;text-indent:0}
article p.golive a{display:flex;align-items:center;justify-content:center;gap:9px;min-height:46px;padding:6px 10px;
  font:700 clamp(12.5px,3.85vw,15px)/1.25 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.05em;text-decoration:none;color:var(--bg);background:var(--fg);border:1px solid var(--fg)}
article p.golive a:hover{opacity:.86}.golive i{flex:none;width:9px;height:9px;border-radius:50%;background:#e5533d}
@media(min-width:601px){article p.golive a{display:inline-flex;padding:6px 28px}}
.now{font:15px/1.55 "Literata",Georgia,serif;margin:-4px 4px 16px;padding:0 0 10px;border-bottom:1px solid var(--soft)}
.now b{font:700 11px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.14em;margin-right:4px}
.now a{white-space:normal;text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
/* 06.12: ссылки внутри текста статьи видны (раньше были того же цвета без подчёркивания — читатель не понимал, что можно нажать) */
article p:not(.meta) a,article li a,.box a{text-decoration:underline;text-decoration-color:var(--line);text-decoration-thickness:1px;text-underline-offset:3px}
/* 06.12: страницы-списки — пункт: название заголовком, текст, «First radar signal» мелко, ссылка на подробную страницу */
.lst{margin:4px 0 8px}
.li{padding:0 0 12px;margin:0 0 4px;border-bottom:1px solid var(--soft)}
.li::after{content:"";display:block;clear:both}
.li .li-pic{float:right;width:36%;max-width:260px;margin:6px 0 10px 18px}
.li .li-pic img,.li .li-pic img.whole{display:block;width:100%;height:auto;aspect-ratio:4/3;object-fit:cover!important;border:1px solid var(--line)}
@media(max-width:600px){.li .li-pic{float:none;width:100%;max-width:none;margin:4px 0 10px}}
.li h3{margin:16px 0 6px;font-size:27px}
.li h3 a{display:block;color:inherit;text-decoration:none;line-height:1.22;padding-bottom:4px}
.li h3 a u{text-decoration:underline;text-decoration-thickness:2px;text-underline-offset:4px}
.li h3 a:hover{opacity:.75}
.li p{margin:0 0 .55em}
.li p.li-sig{font:italic 13px/1.4 "Old Standard TT",serif;color:var(--muted);margin:0 0 .35em}
.li p.li-go{margin:.25em 0 .2em;font:700 16px/1.45 "Literata",Georgia,serif}
.li p.li-go a{text-decoration-thickness:2px;text-underline-offset:4px}
.list{list-style:none;padding:0;margin:0}
.list li{padding:8px 0;border-bottom:1px solid var(--soft);break-inside:avoid}
.list .src{font:700 10.5px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.14em}
.list .t{display:block;font:600 17px/1.4 "Literata",Georgia,serif;margin:2px 0}
ul{padding-left:20px}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{border:1px solid var(--line);padding:1px 9px;font:12px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.06em}
footer{margin-top:40px;padding-top:10px;border-top:5px double var(--line);font:12px "Old Standard TT",serif;text-align:center}
footer a{margin:0 10px;text-transform:uppercase;letter-spacing:.1em;font-weight:700}
svg.spark{display:block;max-width:100%}
img{filter:none}
figure.hero{margin:8px 0 14px;break-inside:avoid}figure.hero img{width:100%;height:auto;max-height:440px;object-fit:cover;object-position:50% 20%;display:block;border:1px solid var(--line)}
figure.hero figcaption{font:italic 11.5px "Old Standard TT",serif;margin-top:4px;padding-bottom:4px;border-bottom:1px solid var(--line);text-align:center}
/* ---------- первая полоса ---------- */
.lead{display:grid;gap:20px;padding:4px 0 16px;margin-bottom:0;border-bottom:5px double var(--line)}
.lead.has-img{grid-template-columns:minmax(0,1.05fr) minmax(0,1fr)}
.lead img{width:100%;height:100%;max-height:360px;object-fit:cover;object-position:50% 20%;border:1px solid var(--line)}
.lead-term{font:400 clamp(48px,7.5vw,96px)/.9 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase;margin:6px 0 8px;letter-spacing:.005em;
  border:0;padding:0;text-align:left;column-span:none}
.lead-head{font:700 17px/1.35 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.04em;margin:0 0 8px}
.lead-txt p.snip{font-size:17px;line-height:1.65}
.lead:hover .lead-term,.card:hover h3{text-decoration:underline;text-decoration-thickness:2px}
.badge{display:inline-block;font:700 10.5px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.16em;border-top:2px solid var(--line);border-bottom:1px solid var(--line);padding:2px 0}
.chip-s{white-space:nowrap;font:italic 11.5px "Old Standard TT",serif}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:0;border-left:1px solid var(--line)}
.card{display:flex;flex-direction:column;gap:5px;padding:12px 14px 14px;min-width:0;border-right:1px solid var(--line);border-bottom:1px solid var(--soft)}
.card img{width:100%;height:auto;aspect-ratio:4/3;object-fit:cover;object-position:50% 20%;border:1px solid var(--line);margin-bottom:2px}
.card-top{display:flex;justify-content:space-between;align-items:baseline;border-bottom:1px solid var(--line);padding-bottom:2px}
.num{font:700 10.5px "Old Standard TT",serif;letter-spacing:.14em;text-transform:uppercase}
.card h3{font:400 30px/.95 "League Gothic","Oswald",Impact,sans-serif;margin:4px 0 0;overflow-wrap:anywhere}
.card .head{margin:0;font:700 12.5px/1.35 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.03em;
  display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden;border-top:1px solid var(--soft);padding-top:5px}
.card .snip{margin:0;font:15px/1.6 "Literata",Georgia,serif;display:-webkit-box;-webkit-line-clamp:6;-webkit-box-orient:vertical;overflow:hidden}
.card .meta{margin-top:auto;padding-top:4px}
.chip-s.c-memes,.chip-s.c-tiktok,.chip-s.c-ai,.chip-s.c-review{font:700 10.5px "Old Standard TT",serif;font-style:normal;letter-spacing:.1em;text-transform:uppercase;padding:1px 6px;color:#2b2723}
.c-memes{background:#f2c94c}.c-tiktok{background:#f08fb3}.c-ai{background:#8fc1ee}.c-review{background:#9fd39a}
h2.sec.s-memes{border-left:10px solid #f2c94c;padding-left:10px}h2.sec.s-tiktok{border-left:10px solid #f08fb3;padding-left:10px}
h2.sec.s-ai{border-left:10px solid #8fc1ee;padding-left:10px}h2.sec.s-review{border-left:10px solid #9fd39a;padding-left:10px}
h2.sec small{font:italic 13px "Old Standard TT",serif;letter-spacing:0;text-transform:none;margin-left:8px}
.card.mini h3,.kr .card h3{font-size:24px}
.qf{margin:0 4px 14px;border-top:1px solid var(--line)}.qf div{display:grid;grid-template-columns:118px 1fr;gap:10px;padding:5px 0;border-bottom:1px solid var(--soft)}
.qf dt{font:700 11px/1.5 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.12em;padding-top:2px}.qf dd{margin:0;font:16px/1.45 "Literata",Georgia,serif}
.qf a{text-decoration:underline;text-decoration-color:var(--line);text-underline-offset:3px}
@media(max-width:600px){.qf div{grid-template-columns:98px 1fr;gap:8px}.qf dt{letter-spacing:.09em}}
.ex{margin:6px 0 14px;padding-left:1.4em}.ex li{margin:0 0 8px;padding-left:4px;line-height:1.5}.ex li::marker{font:400 20px "League Gothic","Oswald",Impact,sans-serif;color:#b3261e}.card.mini .head{-webkit-line-clamp:3}
.live-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin:14px 0 8px}
.live-tile{display:flex;flex-direction:column;gap:6px;border:2px solid var(--line);padding:10px 10px 14px;text-decoration:none;color:inherit;background:var(--chip)}
.live-tile img,.live-tile img.whole{width:100%;height:auto;aspect-ratio:4/3;object-fit:cover!important;border:1px solid var(--line);margin-bottom:2px}
.live-tile .num{color:#b3261e}.live-tile b{font:400 34px/1 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase}
.live-tile .lt-sub{font:700 12.5px/1.35 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.03em}.live-tile:hover b{text-decoration:underline}
.ad{margin:26px 0;padding:8px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);text-align:center;min-height:120px}
.ad-l{font:10.5px "Old Standard TT",serif;letter-spacing:.16em;text-transform:uppercase;margin-bottom:6px}
.tp{display:block}.tp aside{display:none}
@media (min-width:1080px){.tp.side{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:30px}.tp.side aside{display:block;border-left:1px solid var(--line);padding-left:18px}
.tp aside .ad{position:sticky;top:16px;margin:0;border:0;padding:0}}
a.xl{text-decoration:underline;text-decoration-style:dotted;text-underline-offset:3px;font-weight:700}
.asks{display:grid;grid-template-columns:1fr;gap:10px;margin:6px 0 18px}
@media(min-width:640px){.asks{grid-template-columns:1fr 1fr}}
.asks a{display:block;padding:10px 12px;border:1px solid rgba(0,0,0,.15);border-radius:4px;color:inherit;text-decoration:none}
.asks a:hover{border-color:currentColor}
.asks b{display:block;font:400 21px/1.1 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase;letter-spacing:.02em;margin-bottom:4px}
.asks span{display:block;font-size:15px;line-height:1.4;opacity:.85}
.asks a.more{border:0;padding:2px 0;font-weight:600}
.xlinks a{display:block;margin:5px 0;font:400 22px/1.1 "League Gothic","Oswald",Impact,sans-serif;text-transform:uppercase;letter-spacing:.02em}
.rx{margin:22px 0 6px;text-align:center;column-span:all}
.rx-row{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}
.rx-b{display:inline-flex;align-items:center;gap:4px;min-width:44px;height:36px;padding:0 9px;border:1px solid var(--line);border-radius:0;
  background:transparent;cursor:pointer;font:700 13px "Old Standard TT",serif;color:var(--fg)}
.rx-b:hover{background:var(--chip)}.rx-b.on{background:var(--fg);color:var(--bg)}
.rx-e{font-size:18px;line-height:1;filter:grayscale(1)}
.ct{overflow-x:auto;margin:8px 0 16px}.ct table{border-collapse:collapse;width:100%;font:15px/1.5 "Literata",Georgia,serif}
.ct th,.ct td{text-align:left;padding:6px 9px;border-bottom:1px solid var(--soft);vertical-align:top}
.ct th{font-size:10.5px;text-transform:uppercase;letter-spacing:.14em;border-top:2px solid var(--line);border-bottom:1px solid var(--line)}
.ct td:last-child{font-style:italic;font-size:13.5px}
.shr{display:flex;flex-wrap:wrap;justify-content:center;gap:12px;margin:26px 0 22px;column-span:all}
.shr button.alt{color:var(--fg);background:transparent}
@media(max-width:600px){div.shr{gap:10px}div.shr button{padding:0 16px;letter-spacing:.08em;font-size:14px}}
.st{display:inline-block;font:700 11px/1 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.12em;padding:5px 8px 4px;color:#1d1a16;background:#d9d3c4}
.st-new{background:#a9cbe8}.st-rising{background:#b5d9a0}.st-peak{background:#f3c64b}.st-fading{background:#d2ccbf}
.li p.li-st{margin:2px 0 8px}
.st-line{font:400 15px/1.45 "Literata",Georgia,serif;margin:10px 0 12px}
.cp{font:700 11px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.1em;color:var(--fg);background:transparent;border:1px solid var(--line);
  min-height:32px;padding:0 10px;margin-left:8px;cursor:pointer;vertical-align:middle;white-space:nowrap}
.cp:hover{background:var(--chip)}
.poll{border:1px solid var(--line);padding:16px;margin:16px 0 22px}.poll h2{margin:0 0 12px}
.poll-o{position:relative;display:flex;justify-content:space-between;align-items:center;gap:12px;width:100%;min-height:50px;margin:0 0 8px;padding:8px 14px;
  font:600 17px/1.3 "Literata",Georgia,serif;text-align:left;color:var(--fg);background:transparent;border:1px solid var(--line);border-radius:0;cursor:pointer;overflow:hidden}
.poll-o i{position:absolute;left:0;top:0;bottom:0;width:0;background:#f3c64b;opacity:.45;transition:width .5s}
.poll-o span,.poll-o b{position:relative}.poll-o.on{outline:2px solid var(--fg);outline-offset:-2px}.poll-o:disabled{cursor:default}
.poll p{margin:8px 0 0}
.shr button{display:inline-flex;align-items:center;gap:10px;min-height:48px;padding:0 30px;font:700 15px "Old Standard TT",serif;text-transform:uppercase;
  letter-spacing:.14em;color:var(--bg);background:var(--fg);border:1px solid var(--fg);border-radius:0;cursor:pointer}
.shr button:hover{opacity:.86}.shr svg{width:20px;height:20px}
.ls{text-align:center;margin:4px 0 16px}
.ls button{font:700 12px "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.14em;color:var(--fg);background:transparent;
  border:1px solid var(--line);outline:1px solid var(--line);outline-offset:2px;padding:8px 16px;margin:0 6px;cursor:pointer}
.ls button:hover{background:var(--chip)}
::highlight(ls-s){background-color:rgba(214,170,60,.28)}
::highlight(ls-w){background-color:#e0b23c;color:#1a1714}
.ls-cur{background:rgba(214,170,60,.28)}
img.whole{object-fit:contain!important;background:var(--chip)}
.card img,.lead img,figure.hero img{object-position:50% 22%}
@media (max-width:700px){.lead.has-img{grid-template-columns:1fr}}
"""
# 02.01.2027 (решение владельца «заточить под iPhone»): на телефоне — нижняя полоса с кнопкой к живому списку, кнопки и ссылки выше
# (Apple советует 44 точки под палец), мелкий текст крупнее. Только экраны до 700 px, компьютер не меняется. False — вернуть как было.
PHONE_UI = True
# 02.01.2027 (решение владельца): на телефоне у страниц трендов картинка сразу под заголовком, рамка с ответом под ней.
# На компьютере картинка остаётся ниже ответа (order). False — вернуть как было.
PIC_UP = True
PHONE_CSS = """
.gobar{display:none}
@media (min-width:701px){.hd{display:flex;flex-direction:column}.hd>*{min-width:0}.hd>figure.hero{order:1}}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
@media (max-width:700px){
a,button{touch-action:manipulation}
.motto{font-size:13px}.dateline{font-size:12px}h2{font-size:13.5px;letter-spacing:.14em}
nav{font-size:12.5px;padding:0}nav a{display:inline-flex;align-items:center;min-height:40px;border-left:0}nav a+a{box-shadow:inset 1px 0 0 var(--soft)}
.meta,.small{font-size:13.5px}
article>.meta{white-space:normal;overflow:visible;font-size:13.5px;line-height:1.5;margin:0 0 8px}
.hd figure.hero{margin:6px 0 8px}.hd figure.hero img,.hd figure.hero img.whole{aspect-ratio:3/2;object-fit:cover!important;object-position:50% 50%}.hd figure.hero.ph img{object-position:50% 22%}.hd figure.hero figcaption{border-bottom:0;padding:0;margin-top:2px;font-size:12px}
article>.meta:first-child,.hd>.meta:first-child{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13px;margin:0 0 4px}.cr{display:none}
article>.meta:first-child .cat,.hd>.meta:first-child .cat{letter-spacing:.03em}
article>.meta.src{line-height:1.3}article>.meta.src a{display:inline-block;padding:12px 2px;text-decoration:underline;text-underline-offset:3px}
.num,.badge,.list .src,.chip-s.c-memes,.chip-s.c-tiktok,.chip-s.c-ai,.chip-s.c-review{font-size:12px;letter-spacing:.07em}.chip-s{font-size:12.5px}
.card .head,.live-tile .lt-sub{font-size:14px}.card .snip{font-size:16px}.list .t{padding:9px 0}
.qf dt{font-size:12px;letter-spacing:.05em}.st{font-size:12.5px}.li p.li-sig{font-size:14px}figure.hero figcaption{font-size:13px}.ct th{font-size:12px}
.now{padding:0;border-bottom:0}.now b{display:block;font-size:13px;margin:0 0 2px;padding-top:4px}.now .sep{display:none}
.now a{display:flex;align-items:center;min-height:44px;padding:5px 0;font-size:16px;line-height:1.3;border-top:1px solid var(--soft)}
.now a:last-child{border-bottom:1px solid var(--soft)}
.li h3 a{padding:5px 0 7px}.li p.li-go{margin:0}.li p.li-go a{display:block;padding:10px 0}
.cp{min-height:44px;min-width:72px;font-size:12.5px;margin:4px 0 4px 8px}.rx-b{height:44px}.ls button{min-height:44px;font-size:13px}
.xlinks a{margin:0;padding:10px 0}
footer{font-size:13.5px;padding-bottom:10px}footer a{display:inline-block!important;margin:0 4px;padding:13px 6px;letter-spacing:.05em}
.gobar{display:flex;position:fixed;z-index:50;left:0;right:0;bottom:0;background:var(--fg);color:var(--bg);padding-bottom:env(safe-area-inset-bottom);
  transform:translateY(110%);visibility:hidden;transition:transform .2s,visibility .2s}
.gobar.on{transform:none;visibility:visible}
.gobar a{flex:1;display:flex;align-items:center;justify-content:center;gap:9px;min-height:50px;padding:6px 4px 6px 48px;
  font:700 clamp(13px,3.85vw,15px)/1.25 "Old Standard TT",serif;text-transform:uppercase;letter-spacing:.05em;text-decoration:none}
.gobar i{flex:none;width:9px;height:9px;border-radius:50%;background:#e5533d}
.gobar button{flex:none;width:48px;min-height:50px;border:0;background:transparent;color:inherit;font:24px/1 Georgia,serif;cursor:pointer}
}
@media print{.gobar{display:none}}
@media (prefers-reduced-motion:reduce){.gobar{transition:none}}
"""
if PHONE_UI:
    CSS += PHONE_CSS


REAL_PEOPLE = True   # 27.12 (решение владельца): строка real_people в Аналитике — сколько живых ЛЮДЕЙ; False — убрать со всех страниц
# human (ниже) срабатывает на каждой странице, поэтому это число страниц, а не людей. real_people — один раз на человека за 30 минут
# (время последней отметки лежит в браузере, ключ rp; хранилище закрыто — отметка только на странице входа). Строже, чем human:
# нужна рука (касание, клик, клавиша, колёсико, не меньше трёх движений мыши). Прокрутка сама по себе не считается, её умеют роботы.
# Событие обычное, НЕ ключевое: ключевое сделало бы любой визит «вовлечённым» и испортило бы счёт читающих 10+ секунд.
REAL_PEOPLE_JS = (
    "<script>(function(){var n=0,q=['touchstart','pointerdown','keydown','wheel','mousemove'];"
    "function r(e){if(e.isTrusted===false||navigator.webdriver||(e.type=='mousemove'&&++n<3))return;"
    "q.forEach(function(k){removeEventListener(k,r,true)});"
    "try{var t=Date.now();if(t-(+localStorage.getItem('rp')||0)<18e5)return;localStorage.setItem('rp',t)}"
    "catch(x){if(document.referrer.indexOf(location.origin+'/')==0)return}"
    "window.gtag&&gtag('event','real_people')}"
    "q.forEach(function(k){addEventListener(k,r,{capture:true,passive:true})})})();</script>")


def ga_snippet():
    if not GA_ID:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={E(GA_ID)}"></script>'
            f"<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}"
            f"gtag('js',new Date());gtag('config','{E(GA_ID)}');</script>"
            # 24.12: отметка «живой человек» — один раз за страницу, при первой прокрутке, касании, клике, клавише
            # или движении мыши. Сканеры и боты страницу почти не трогают. Обычное событие (не ключевое) —
            # на «вовлечённые сеансы» не влияет. Считается в ga_fetch → human_day_channel.
            "<script>(function(){var d=0,ev=['scroll','touchstart','pointerdown','keydown','wheel','mousemove'];"
            "function h(){if(d)return;d=1;ev.forEach(function(e){removeEventListener(e,h,true)});"
            "window.gtag&&gtag('event','human')}"
            "ev.forEach(function(e){addEventListener(e,h,{capture:true,passive:true})})})();</script>"
            + (REAL_PEOPLE_JS if REAL_PEOPLE else ""))


def ad(kind):
    """Рекламный блок. Пустая строка, пока не вписаны ADSENSE_CLIENT и номер блока."""
    slot = AD_SLOTS.get(kind, "")
    if not ADSENSE_CLIENT or not slot or not EU_CONSENT_READY:
        return ""
    attrs = {"in_article": 'style="display:block;text-align:center" data-ad-layout="in-article" data-ad-format="fluid"',
             "multiplex": 'style="display:block" data-ad-format="autorelaxed"',
             "sidebar": 'style="display:inline-block;width:300px;height:600px"'}.get(
        kind, 'style="display:block" data-ad-format="auto" data-full-width-responsive="true"')
    return (f'<div class="ad ad-{kind}"><div class="ad-l">Advertisement</div>'
            f'<ins class="adsbygoogle" {attrs} data-ad-client="{E(ADSENSE_CLIENT)}" data-ad-slot="{E(slot)}"></ins>'
            f'<script>(adsbygoogle=window.adsbygoogle||[]).push({{}});</script></div>')


def ads_head():
    if not ADSENSE_CLIENT:
        return ""
    return (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={E(ADSENSE_CLIENT)}" '
            f'crossorigin="anonymous"></script>')


# 20.12 (решение владельца): разделы главной. Поле "sec" в manual/*.json (memes, tiktok, ai, review); нет поля — угадываем по словам
SECTIONS = [("memes", "Memes & slang"), ("tiktok", "TikTok dances & challenges"), ("ai", "AI trends"),
            ("review", "New Year & 2026 in review")]
SEC_CHIP = {"memes": "Meme", "tiktok": "TikTok", "ai": "AI", "review": "Roundup"}


def sec_of(x):
    if x.get("sec") in SEC_CHIP:
        return x["sec"]
    slug = x.get("slug", "")
    t = (x.get("title", "") + " " + x.get("subject", "")).lower()
    if re.search(r"(-of-20\d\d|this-week|year-in|google-most|trending-in-20\d\d|resolution|vision-board|wrapped|new-years|grapes|biggest-)", slug):
        return "review"
    if re.search(r"\bai\b|chatgpt|gemini|sora|\bai-", t):
        return "ai"
    if re.search(r"danc|challenge|tiktok|filter|effect|lip.?sync|\bsound\b|\bpose\b|transition|sing-along", t):
        return "tiktok"
    return "memes"


def split_title(t):
    i = t.find("? ")
    return (t[:i + 1], t[i + 2:].strip()) if i > 0 else (t, "")


SIMILAR_ADDRESS = True      # 28.12: неверный, но похожий адрес открывает нужную страницу (tools/similar_address.js); выключить — False
NO_ADS = {"about.html", "editorial-policy.html", "terms.html", "privacy.html", "contact.html", "404.html"}


NAV_CATS = []    # разделы, в которых есть темы (заполняется при сборке сайта)
HAS_EXPLAINED = False
PINTEREST_VERIFY = "38df48ae41e2b1c243e78e09cf03accd"                  # 15.11: код подтверждения сайта в Pinterest (p:domain_verify) — вставить, когда владелец пришлёт
HAS_TRENDS = False                     # 14.11: раздел «Internet trends» — объяснения мемов, сленга, челленджей (ручные, поле trend)
HAS_NEWS = False                       # 16.11: страница «News» — все наши новости (на главной только 9 последних)
# 16.11: на сайте остаются ТОЛЬКО страницы, написанные вручную (новости, тренды, пояснения). Автоматические остатки —
# страницы тем t/, разделы c/, архив, гиды по актёрам w/ и переадресации на них — больше не публикуются:
# они устарели (тексты октября), пустели и тянули вниз оценку сайта у Google. Данные о трендах по-прежнему собираются
# (по ним выбираются темы новостей), но страниц из них сайт не делает.
AUTO_PAGES_OFF = True


# 09.12: строки про TMDB убраны — его данные сайт больше не использует (решение владельца)
FOOT_NOTE = (f"{SITE_NAME} explains the new internet slang, memes and viral trends America is searching for, in plain English, "
             "with the sources linked on every page.") if AUTO_PAGES_OFF else (
             f"{SITE_NAME} tracks what Americans are searching for and links to the outlets covering it. Headlines belong to their "
             "publishers; every link goes to the original source.")


def today_line():
    d = to_et(datetime.now(timezone.utc))[0]
    return f"{d.strftime('%A')}, {d.strftime('%B')} {d.day}, {d.year}"


def issue_no():
    return (to_et(datetime.now(timezone.utc))[0].date() - datetime(2026, 10, 20).date()).days + 1


def clean_links(html_, path):
    """Ссылки сразу на конечный адрес (/t/name, а не t/name.html → переадресация): Google не видит лишних переадресаций."""
    base = path.rsplit("/", 1)[0] + "/" if "/" in path else ""
    def fix(m):
        up, link, anchor = m.group(1), m.group(2), m.group(3) or ""
        if up:                                    # ../x/name.html — от корня сайта
            full = link
        else:                                     # name.html или t/name.html — относительно текущей папки
            full = base + link
        full = "" if full in ("index", "") else full
        return f'href="/{full}{anchor}"'
    html_ = re.sub(r'href="(?:\.\./)*index\.html"', 'href="/"', html_)
    return re.sub(r'href="((?:\.\./)*)([\w/-]+?)\.html(#[^"]*)?"', fix, html_)


# Шрифты грузим, не задерживая показ текста (media=print → all), без лишних вариантов; готический шрифт шапки — только буквы названия
_FONTS_MAIN = ("https://fonts.googleapis.com/css2?family=League+Gothic&family=Literata:ital,wght@0,400;0,600;1,400"
               "&family=Old+Standard+TT:ital,wght@0,400;0,700;1,400&display=swap")
_FONTS_BRAND = "https://fonts.googleapis.com/css2?family=UnifrakturMaguntia&display=swap&text=" + urllib.parse.quote("".join(sorted(set("The Trend Rundown" + "TrendRundown"))))
FONT_LINKS = "".join(f'<link rel="stylesheet" href="{u}" media="print" onload="this.media=\'all\'"><noscript><link rel="stylesheet" href="{u}"></noscript>'
                     for u in (_FONTS_MAIN, _FONTS_BRAND))


def page(title, desc, body, path, depth, extra_head="", og_img=""):
    return clean_links(_page(title, desc, body, path, depth, extra_head, og_img), path)


def _page(title, desc, body, path, depth, extra_head="", og_img=""):
    up = "../" * depth
    # 16.11: Bing ругается на короткие описания — дополняем до ~120–160 символов
    desc = re.sub(r"\s+", " ", desc or "").strip()
    if len(desc) < 110:
        tail = "Plain-English explanations with sources, updated daily by TrendRundown."
        desc = short_desc((desc.rstrip(".") + ". " if desc else "") + tail, 160)
    canon = SITE_URL + "/" + path.replace("index.html", "").replace(".html", "")
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="max-image-preview:large">
<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">{f'<meta name="p:domain_verify" content="{E(PINTEREST_VERIFY)}">' if PINTEREST_VERIFY else ''}
<link rel="canonical" href="{E(canon)}"><script>if(location.hostname.indexOf("www.")===0)location.replace("https://trendrundown.com"+location.pathname+location.search+location.hash)</script><link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="{up}feed.xml">
{f'<meta property="og:image" content="{E(SITE_URL + "/" + og_img)}"><meta name="twitter:card" content="summary_large_image">' if og_img else ''}<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="{"article" if path.startswith("x/") else "website"}"><meta property="og:url" content="{E(canon)}"><meta property="og:site_name" content="{SITE_NAME}">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
{FONT_LINKS}
<style>{CSS}</style>{ga_snippet()}{"" if path in NO_ADS else ads_head()}{extra_head}{'<meta name="robots" content="noindex,follow">' if path.replace(".html", "") in NOINDEX and "noindex" not in extra_head else ""}</head><body><div class="wrap">
<header class="top"><div class="mast"><div class="ear">Late Edition <b>Every Trend</b> Explained around the clock</div>
<div><a class="brand" href="{up}index.html">The Trend Rundown</a><div class="motto">“{E(TAGLINE)}”</div></div>
<div class="ear">Price <b>Free</b> All the trends America searches</div></div>
<div class="dateline"><span>Vol. I · No. {issue_no()}</span><span>{E(today_line())}</span><span>United States Edition · Price: Free</span></div>
<nav><a href="{up}index.html">{"Front page" if AUTO_PAGES_OFF else "Trending now"}</a>{f'<a href="{up}news.html">News</a>' if HAS_NEWS else ''}{f'<a href="{up}cast.html">Cast guides</a>' if HAS_CAST else ''}{f'<a href="{up}trends.html">Internet trends</a>' if HAS_TRENDS else ''}{f'<a href="{up}explained.html">Explained</a>' if HAS_EXPLAINED else ''}{"".join(f'<a href="{up}c/{c}.html">{E(CATS[c])}</a>' for c in NAV_CATS)}{"" if AUTO_PAGES_OFF else f'<a href="{up}archive.html">Archive</a>'}</nav></header>
{body}
<footer><a href="{up}about.html">About</a><a href="{up}editorial-policy.html" style="display:inline-block">Editorial policy</a><a href="{up}privacy.html">Privacy</a><a href="{up}terms.html">Terms</a><a href="{up}contact.html">Contact</a>
<p>{FOOT_NOTE}</p></footer>
</div></body></html>"""


def spark(points, w=320, h=48):
    vals = [p[1] for p in points if p[1]]
    if len(vals) < 2:
        return ""
    mx = max(vals); n = len(vals)
    pts = " ".join(f"{i * (w - 4) / (n - 1) + 2:.1f},{h - 4 - (v / mx) * (h - 10):.1f}" for i, v in enumerate(vals))
    return (f'<svg class="spark" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Search interest over time">'
            f'<polyline points="{pts}" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/></svg>')


def topic_summary(t):
    arts = t["articles"]
    srcs = []
    for a in arts:
        if a["source"] and a["source"] not in srcs:
            srcs.append(a["source"])
    peak = max(t["traffic"], key=lambda x: x[1]) if t["traffic"] else None
    first = arts[0] if arts else None
    s = [f"<b>{E(t['term'])}</b> started trending in the US on {E(fmt_et(t['first_seen']))}"]
    if peak and peak[2]:
        s[-1] += f", reaching about <b>{E(peak[2])}</b> Google searches"
    s[-1] += "."
    if srcs:
        top = ", ".join(E(x) for x in srcs[:3])
        s.append(f"{len(srcs)} news outlet{'s' if len(srcs) != 1 else ''} covered it in our feed, including {top}.")
    if first:
        s.append(f"The earliest report we found came from {E(first['source'] or 'a news outlet')} at {E(fmt_et(first['time']))}.")
    if len(t.get("spikes", [])) > 1:
        s.append(f"This topic has trended on {len(t['spikes'])} different days.")
    return " ".join(s), srcs


_SHAPE = {}


def shape(f):
    """ Вертикальное фото (портрет) показываем целиком, а не обрезаем — чтобы не резать лица. """
    if f in _SHAPE:
        return _SHAPE[f]
    cls = ""
    try:
        from PIL import Image
        with Image.open(os.path.join(OUT, f)) as im:
            w, h = im.size
        cls = ' class="whole"' if h > w * 0.8 else ""
    except Exception:
        pass
    _SHAPE[f] = cls
    return cls


_THUMBS = {}


def thumb(f, w):
    """Уменьшенная копия в WebP (site/img/w<w>/…): телефоны грузят в 3–10 раз меньше. Возвращает (путь, ширина, высота)."""
    key = (f, w)
    if key in _THUMBS:
        return _THUMBS[key]
    res = (f, None, None)
    try:
        from PIL import Image
        src = os.path.join(OUT, f)
        name = os.path.splitext(os.path.basename(f))[0] + ".webp"
        rel = f"pics/w{w}/{name}" if f.startswith("pics/") else f"img/w{w}/{name}"
        dst = os.path.join(OUT, rel)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            with Image.open(src) as im:
                im = im.convert("RGB")
                if im.width > w:
                    im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                im.save(dst, "WEBP", quality=78, method=4)
        with Image.open(dst) as im:
            res = (rel, im.width, im.height)
    except Exception:
        pass
    _THUMBS[key] = res
    return res


def seo_pic(f, slug):
    """21.11: копия картинки с понятным именем: pics/what-does-microsoft-364-mean.jpg вместо img/ai-…/own-….
    Google Картинки учитывают имя файла. Копии делаются при каждой сборке и в репозиторий не попадают."""
    try:
        src = os.path.join(OUT, f)
        rel = f"pics/{slug}.jpg"
        dst = os.path.join(OUT, rel)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            from PIL import Image
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with Image.open(src) as im:
                im.convert("RGB").save(dst, "JPEG", quality=85, optimize=True)
        return rel
    except Exception:
        return f


def pic(f, up="", alt="", lazy=True, w=640, sizes=None):
    """<img> с уменьшенной копией, размерами (чтобы страница не «прыгала») и srcset для крупного фото."""
    if not f:
        return ""
    small = thumb(f, w)
    wh = f' width="{small[1]}" height="{small[2]}"' if small[1] else ""
    srcset = ""
    if sizes:
        big = thumb(f, 1200)
        if big[1] and small[1] and big[1] > small[1]:
            srcset = f' srcset="{up}{E(small[0])} {small[1]}w, {up}{E(big[0])} {big[1]}w" sizes="{sizes}"'
    return (f'<img{shape(f)} src="{up}{E(small[0])}"{srcset}{wh} alt="{E(alt)}"'
            + (' loading="lazy" decoding="async"' if lazy else ' fetchpriority="high"') + '>')


LISTEN = True    # кнопка «Послушать статью»: читает текст голосом, встроенным в телефон/компьютер (бесплатно)


AUDIO_INDEX = os.path.join(HERE, "data", "audio.json")       # готовые озвучки (делает tools/narrate.py)
NARRATE_QUEUE = os.path.join(HERE, "data", "narrate_queue.json")
AUDIO = {}        # ключ "x/slug" или "t/slug" → {"file", "hash", ...}
NARRATE = {}      # тексты для озвучки, собираются при сборке страниц


def narr_hash(text):
    import hashlib
    return hashlib.sha1(("v2|" + text).encode()).hexdigest()[:12]


_TTS_MON = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "Aug": "August", "Sept": "September",
            "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}


def tts_text(x):
    """Текст страницы для чтения вслух: без адресов ссылок, сокращения — словами."""
    out = []
    for part in [x["title"], x["answer"], x.get("in_the_news", "")] + x["body"].split("\n\n"):
        t = re.sub(r"\s+", " ", part or "").strip()
        t = re.sub(r"\b(Jan|Feb|Mar|Apr|Aug|Sept|Sep|Oct|Nov|Dec)\.?(?=\s\d)", lambda m: _TTS_MON[m.group(1)], t)
        t = re.sub(r"\b(\d{1,2}):(\d\d):(\d\d)\b", lambda m: f"{m.group(1)}:{m.group(2)} and {int(m.group(3))} seconds"
                   if int(m.group(3)) else f"{m.group(1)}:{m.group(2)}", t)
        t = t.replace("24/25/26", "24, 25, 26").replace("Jr.", "Junior")
        t = re.sub(r"\s*\([^()]*https?://[^()]*\)", "", t)                                      # (наш разбор: ссылка)
        t = re.sub(r"\s*\b(?:Full |Our )?[Ee]xplainers?: https?://\S+(?:,? and https?://\S+)*", "", t)
        if "http" in t:      # остальные предложения со ссылкой не читаем
            t = " ".join(q for q in re.split(r"(?<=[.!?])\s+(?=[A-Z\"“])|(?<=[.!?][\"”])\s+(?=[A-Z\"“])|(?<=/x/)\s", t) if "http" not in q)
        if t.strip():
            out.append(t.strip())
    return "\n".join(out)


def audio_player(key, text, depth=1, live=False):
    """Готовая озвучка (один из пяти женских голосов, tools/narrate.py), если есть и текст не менялся; иначе — голос браузера.
    Живые списки (live) не озвучиваем: они меняются по несколько раз в день."""
    text = text.strip()
    if live:
        return listen_html()
    if text:
        NARRATE[key] = text
    a = AUDIO.get(key)
    if a and a.get("hash") == narr_hash(text) and os.path.exists(os.path.join(OUT, a["file"])):
        return (f'<div class="ls"><audio id="ls-a" controls preload="none" src="{"../" * depth}{E(a["file"])}" style="width:100%;max-width:520px">'
                f'</audio><p class="meta" style="margin:2px 0 0">Listen to this article</p></div>' + AUDIO_COUNT_JS)
    return listen_html()


# 24.12: счётчик слушателей (решение владельца: «узнать, кому она нужна»). Каждое событие — один раз за открытие страницы:
# audio_seen — плеер был на экране; audio_play — нажали; audio_30s — слушали 30 секунд (перемотка не считается);
# audio_half — дошли до середины; audio_complete — дослушали. Отчёт: tools/stats/audio_report.py
AUDIO_COUNT_JS = """<script>(function(){var a=document.getElementById('ls-a'),d={},t=0,p=null;if(!a)return;
function e(n){if(!d[n]&&window.gtag){d[n]=1;gtag('event',n);}}
if(window.IntersectionObserver){var o=new IntersectionObserver(function(x){if(x[0].isIntersecting){e('audio_seen');o.disconnect();}},{threshold:.5});o.observe(a);}
a.addEventListener('play',function(){p=a.currentTime;e('audio_play');});
a.addEventListener('seeking',function(){p=null;});
a.addEventListener('timeupdate',function(){var c=a.currentTime;if(p!==null&&c>p&&c-p<2)t+=c-p;p=c;
if(t>=30)e('audio_30s');if(a.duration&&t>=a.duration/2)e('audio_half');});
a.addEventListener('ended',function(){if(a.duration&&t>=a.duration*.7)e('audio_complete');});})();</script>"""


def share_html(x):
    """24.12 (решение владельца): кнопка «Поделиться» в конце статьи. На телефоне — системное окно (WhatsApp, Telegram, сообщения…),
    на компьютере — копирует ссылку. Метка utm_source=share_button — видно в Analytics, сколько людей пришло по этим ссылкам.
    События: share_click — нажали, share_done — отправили (или скопировали)."""
    return ('<div class="shr"><button type="button" id="shr-b"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 5l7 7-7 7M21 12H10c-4 0-7 3-7 7"/></svg>'
            '<span id="shr-t">Share</span></button>' + ('<button type="button" class="alt" id="rnd-b">Random trend</button>' if SHOW_RANDOM else "") + '</div>'
            "<script>(function(){var b=document.getElementById('shr-b'),t=document.getElementById('shr-t');if(!b)return;"
            f"var u={json.dumps(SITE_URL + '/x/' + x['slug'] + '?utm_source=share_button&utm_medium=social')},h=document.querySelector('h1');"
            "function g(n,m){if(window.gtag)gtag('event',n,{method:m});}"
            "function say(s){t.textContent=s;setTimeout(function(){t.textContent='Share';},2500);}"
            "function old(){var a=document.createElement('textarea');a.value=u;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:0;opacity:0';"
            "document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy');}catch(e){}a.remove();"
            "if(ok){say('Link copied');g('share_done','copy');}else window.prompt('Copy this link:',u);}"
            "function copy(){if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).then(function(){say('Link copied');g('share_done','copy');},old);else old();}"
            "b.onclick=function(){var m=navigator.share&&window.matchMedia&&matchMedia('(pointer:coarse)').matches;g('share_click',m?'menu':'copy');"
            "if(!m)return copy();navigator.share({title:h?h.textContent.trim():document.title,url:u}).then(function(){g('share_done','menu');},"
            "function(e){if(!e||e.name!=='AbortError')copy();});};})();</script>"
            # 25.12 (решение владельца): «Random trend» — случайная страница тренда, недавно показанные не повторяем
            f"<script>(function(){{var b=document.getElementById('rnd-b'),me={json.dumps(x['slug'])};if(!b)return;"
            "b.onclick=function(){if(window.gtag)gtag('event','feat_random');fetch('../random.json').then(function(r){return r.json()}).then(function(a){"
            "var s=[];try{s=JSON.parse(localStorage.getItem('rnd')||'[]')}catch(e){}s.push(me);"
            "var c=a.filter(function(q){return s.indexOf(q)<0});if(!c.length){s=[me];c=a.filter(function(q){return q!==me})}"
            "var q=c[Math.floor(Math.random()*c.length)];s.push(q);try{localStorage.setItem('rnd',JSON.stringify(s.slice(-60)))}catch(e){}"
            "location.href=q;}).catch(function(){location.href='../trends'});};})();</script>")


def listen_html():
    if not LISTEN:
        return ""
    return r"""<div class="ls"><button type="button" id="ls-b" hidden>&#9654; Listen to this article</button><button type="button" id="ls-s" hidden>&#9632; Stop</button><span id="ls-m" class="meta" hidden></span></div>
<script>(function(){var S=window.speechSynthesis,b=document.getElementById('ls-b'),s=document.getElementById('ls-s');
if(!S||!b)return;b.hidden=false;var items=[],k=0,on=false,paused=false,okN=0,lastErr='',msg=document.getElementById('ls-m'),HL=!!(window.CSS&&CSS.highlights&&window.Highlight),cur=null;
function voice(){var v=S.getVoices().filter(function(x){return /^en[-_]US/i.test(x.lang)});
var male=/andrew|christopher|guy|davis|eric|brian|roger|steffan|aaron|evan|tom\b|alex\b|fred|daniel|james|ryan/i,good=/natural|neural|premium|enhanced|online/i;
var c=v.filter(function(x){return male.test(x.name)&&good.test(x.name)});if(c.length)return c[0];
c=v.filter(function(x){return male.test(x.name)});if(c.length)return c[0];
c=v.filter(function(x){return good.test(x.name)});return c[0]||v[0]||null;}
function collect(){var a=document.querySelector('article'),out=[];if(!a)return out;
var els=a.querySelectorAll('h1,.deck2,.answer p,p,h2,h3,li');
for(var i=0;i<els.length;i++){var e=els[i];
if(e.closest('.meta,figure,.ls,.shr,.rx,.ad,.list,.ct,.byline,.grid,.card,.chips,.xlinks,.golive,.now,aside')||e.classList.contains('meta')||e.classList.contains('byline'))continue;
if(e.tagName=='H2'&&/sources|trend data|explained|more in|also trending/i.test(e.textContent))break;
if(e.querySelector('p,li'))continue;
var tx=e.textContent,re=/[^.!?]+[.!?]*["'”]?\s*/g,m;
while((m=re.exec(tx))){var st=m.index,en=m.index+m[0].length,piece=m[0].trim();if(!piece||!/[a-z0-9]/i.test(piece))continue;
st+=m[0].length-m[0].replace(/^\s+/,'').length;out.push({el:e,start:st,end:st+piece.length,text:piece});}}
return out;}
function range(el,a,z){var w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT),n,pos=0,r=document.createRange(),sa=false;
while((n=w.nextNode())){var L=n.nodeValue.length;
if(!sa&&a<=pos+L){r.setStart(n,Math.max(0,a-pos));sa=true;}
if(sa&&z<=pos+L){r.setEnd(n,Math.max(0,z-pos));return r;}pos+=L;}return sa?r:null;}
function mark(it,ws,we){if(HL){var r=range(it.el,it.start,it.end);if(r)CSS.highlights.set('ls-s',new Highlight(r));
if(ws!=null){var r2=range(it.el,it.start+ws,it.start+we);if(r2)CSS.highlights.set('ls-w',new Highlight(r2));}else CSS.highlights.delete('ls-w');}
else{if(cur&&cur!==it.el)cur.classList.remove('ls-cur');it.el.classList.add('ls-cur');}cur=it.el;}
function clear(){if(HL){CSS.highlights.delete('ls-s');CSS.highlights.delete('ls-w');}if(cur)cur.classList.remove('ls-cur');cur=null;}
function view(el){var r=el.getBoundingClientRect();if(r.top<70||r.bottom>window.innerHeight-70)el.scrollIntoView({block:'center',behavior:'smooth'});}
function next(){if(!on)return;if(k>=items.length){stop();return;}var it=items[k++];
var u=new SpeechSynthesisUtterance(it.text),v=window._lsNoV?null:voice();if(v)u.voice=v;u.lang='en-US';u.rate=0.93;u.pitch=0.85;
window._lsU=u;var started=false;u.onstart=function(){started=true;okN++;mark(it);view(it.el);};
setTimeout(function(){if(on&&!paused&&!started&&window._lsU===u){S.cancel();if(u.voice){u=new SpeechSynthesisUtterance(it.text);u.lang='en-US';u.rate=0.93;window._lsU=u;u.onend=next;u.onerror=next;S.speak(u);}else next();}},2500);
u.onboundary=function(e){if(e.name&&e.name!='word')return;var i0=e.charIndex,L=e.charLength||((it.text.slice(i0).match(/^\S+/)||[''])[0].length);mark(it,i0,i0+L);};
u.onend=next;u.onerror=function(e){lastErr=(e&&e.error)||'error';if(u.voice&&!window._lsNoV&&!(e&&/interrupted|canceled/.test(e.error))){window._lsNoV=true;k--;next();}else next();};S.speak(u);}
function stop(){if(on&&!okN&&msg){msg.hidden=false;msg.textContent=' Your browser could not read this aloud ('+(lastErr||'no sound')+', voices: '+S.getVoices().length+'). Try Chrome or check your device text-to-speech settings.';}
on=false;paused=false;S.cancel();k=0;clear();b.innerHTML='&#9654; Listen to this article';s.hidden=true;}
b.onclick=function(){if(!on){if(!window._lsP&&window.gtag){window._lsP=1;gtag('event','audio_phone_voice');}okN=0;lastErr='';if(msg)msg.hidden=true;if(S.speaking||S.pending)S.cancel();if(S.paused)S.resume();on=true;items=collect();k=0;s.hidden=false;b.innerHTML='&#10074;&#10074; Pause';next();}
else if(!paused){S.pause();paused=true;b.innerHTML='&#9654; Continue';}else{S.resume();paused=false;b.innerHTML='&#10074;&#10074; Pause';}};
s.onclick=stop;window.addEventListener('pagehide',stop);S.getVoices();if(S.onvoiceschanged!==undefined)S.onvoiceschanged=function(){S.getVoices();};})();</script>"""


def mini_cards(items):
    out = []
    for r in items:
        img = (r.get("img") or {}).get("file")
        out.append(f'<a class="card" href="{E(r["slug"])}.html">'
                   + (pic(img, "../") if img else "")
                   + f'<div class="card-top"><span class="num">{E(fmt_et(r.get("last_seen", r["first_seen"])).split(",")[0])}</span>'
                   f'<span class="chip-s">{E(peak_label(r))}</span></div>'
                   f'<h3>{E(r["term"])}</h3><p class="head">{E((r.get("ai") or {}).get("headline", ""))}</p></a>')
    return '<div class="grid">' + "".join(out) + "</div>"


# Роботы, которые берут тексты для ОБУЧЕНИЯ ИИ-моделей, — запрещаем.
# Роботы ИИ-поиска (ChatGPT search, Perplexity, Claude search, DuckDuckGo Assist…) читают страницу, чтобы дать на неё ссылку, — разрешены.
# Google и Bing (обычный поиск) не трогаем.
# 24.12 (решение владельца): Google-Extended убран из запрета — он закрывал не только обучение, но и ссылки на сайт в ответах Gemini
AI_BOTS = ["GPTBot", "ClaudeBot", "anthropic-ai", "Applebot-Extended", "CCBot", "Bytespider",
           "meta-externalagent", "FacebookBot", "Amazonbot", "cohere-ai", "cohere-training-data-crawler",
           "Diffbot", "ImagesiftBot", "Omgilibot", "Timpibot", "AI2Bot"]
EXPLAINERS = {}   # заполняется при сборке сайта: объяснения, видимые на сайте
MANUAL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "manual")

# 27.12 (решение владельца «сделай»): НОВАЯ страница, которая не прошла проверку по правилам (tools/page_rules.py: запретные слова,
# заголовок-вопрос, источники, картинка), на сайт не выходит, пока её не исправят. Уже опубликованные страницы не прячем никогда —
# только записываем замечание. Что задержано и почему — data/guard.json. Выключить: PAGE_GUARD = False.
PAGE_GUARD = True
GUARD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "guard.json")


def page_rules():
    """Модуль проверки; не загрузился — работаем без неё: сборка сайта из-за проверки не падает."""
    if not PAGE_GUARD:
        return None
    try:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools")
        if d not in sys.path:
            sys.path.insert(0, d)
        import page_rules as m
        return m
    except Exception as e:
        log(f"проверка страниц не загрузилась: {e}")
        return None


def manual_pages(store, mark=True):
    """Пояснения, написанные вручную (папка manual/, по файлу на страницу). Автоматика их не трогает и не перезаписывает.
    mark=False — только прочитать: не отмечать страницы как «уже отправленные в Bing» (03.12: learn_table читала страницы
    раньше сборки и отмечала их, из-за чего сборка не видела новых страниц и IndexNow неделями ничего не отправлял —
    Bing знал всего 28 адресов сайта)."""
    out = {}
    if not os.path.isdir(MANUAL_DIR):
        return out
    pinged = store.setdefault("manual_pinged", [])
    rules, held, notes = page_rules(), {}, {}
    files = [fn for fn in sorted(os.listdir(MANUAL_DIR)) if fn.endswith(".json")]
    if rules and mark and "guard_passed" not in store:      # первый запуск проверки: всё, что уже есть, считаем выпущенным
        store["guard_passed"] = [fn[:-5] for fn in files]
    passed = store.get("guard_passed")
    for fn in files:
        try:
            x = json.load(open(os.path.join(MANUAL_DIR, fn), encoding="utf-8"))
        except Exception as e:
            log(f"ручная страница {fn}: ошибка {e}")
            continue
        if not all(x.get(k) for k in ("title", "answer", "body", "subject")):
            continue
        x.setdefault("slug", fn[:-5]); x.setdefault("kind", "other"); x.setdefault("faq", []); x.setdefault("links", [])
        x.setdefault("topics", []); x.setdefault("in_the_news", ""); x.setdefault("query", x["title"])
        x["title"] = cap_title(x["title"])
        if x.get("hold"):                 # ручная страница про криминал — тоже только после одобрения владельца
            hold_for_owner(store, "x", x["slug"], x["title"], x.get("answer", ""))
        x.setdefault("made", now_iso()); x.setdefault("first", x["made"])
        if x.get("updated"):
            x["made"] = x["updated"]                 # дата правки — «updated …» на странице и dateModified для Google
        x["seen"] = x["made"]; x["manual"] = True
        x["links"] = [tuple(l) for l in x["links"]]
        if rules and passed is not None:
            try:
                if x["slug"] not in passed:
                    err = rules.page_errors(x)
                    if err:
                        held[x["slug"]] = err
                        continue
                    if mark:
                        passed.append(x["slug"])
                elif mark:
                    tw = rules.taboo_words(x)
                    if tw:
                        notes[x["slug"]] = ["запрет «%s»: слово «%s» (%s)" % h for h in tw]
            except Exception as e:
                log(f"проверка страницы {fn}: {e}")
        ver = x["slug"] + "@" + (x.get("updated") or x["made"])
        if mark and ver not in pinged:
            x["new"] = True; pinged.append(ver)
        out[x["slug"]] = x
    if mark:
        del pinged[:-500]
        for s_, err in held.items():
            log(f"СТРАНИЦА ЗАДЕРЖАНА {s_}: " + "; ".join(err))
        if rules and passed is not None:
            try:
                old = {}
                if os.path.exists(GUARD_FILE):
                    old = json.load(open(GUARD_FILE, encoding="utf-8"))
                new = {"held": held, "notes": notes}
                if {k: old.get(k) for k in new} != new:          # пишем, только если что-то изменилось
                    json.dump({"about": "Проверка страниц по правилам (tools/page_rules.py). held — новые страницы, которые не вышли, и почему; "
                                        "notes — запретные слова на уже опубликованных. Исправь файл manual/<slug>.json — страница выйдет сама.",
                               "updated": now_iso(), **new}, open(GUARD_FILE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            except Exception as e:
                log(f"data/guard.json: {e}")
    return out


_GENERIC = {"event", "events", "the", "a", "an", "of", "in", "on", "and", "rule", "law", "act", "bill", "game", "match",
            "tournament", "stadium", "bridge", "company", "show", "series", "season", "team", "club", "new", "us", "u.s."}


def anchor_phrases(x):
    """Каким словом из текста ссылаться на объяснение: само название, слова в кавычках из заголовка,
    затем самые длинные куски названия («Pro and tell Apple event» → «Pro and tell»)."""
    out = []
    for q in re.findall(r'["“]([^"”]{3,60})["”]', x.get("title", "")):
        out.append(q.strip())
    subj = x.get("subject", "").strip()
    out.append(subj)
    w = subj.split()
    for size in range(len(w) - 1, 1, -1):         # куски не короче двух слов: одно слово («Apple») слишком общее
        for i in range(0, len(w) - size + 1):
            part = w[i:i + size]
            core = [p for p in part if p.lower() not in _GENERIC]
            if not core or part[0].lower() in _GENERIC or part[-1].lower() in _GENERIC:
                continue
            out.append(" ".join(part))
    seen, res = set(), []
    for p in out:
        if p and p.lower() not in seen:
            seen.add(p.lower()); res.append(p)
    return res


SHOW_REACTIONS = False     # True — снова показать смайлики-реакции под статьями
REACTIONS = ["👍", "👎", "😂", "😮", "😢", "😡", "❤️", "🤔", "🔥", "👏"]


def reactions_html(page_key):
    if not SHOW_REACTIONS:
        return ""                       # смайлики под статьями выключены
    """Ряд смайликов под статьёй со счётчиками (счёт хранится в Cloudflare, см. worker.js)."""
    btns = "".join(f'<button type="button" class="rx-b" data-e="{i}" aria-label="{e}"><span class="rx-e">{e}</span>'
                   f'<span class="rx-n" data-n="{i}"></span></button>' for i, e in enumerate(REACTIONS))
    return (f'<div class="rx" data-p="{E(page_key)}"><div class="rx-row">{btns}</div></div>'
            "<script>(function(){var b=document.querySelector('.rx');if(!b)return;var p=b.dataset.p,k='rx:'+p,mine=null;"
            "try{mine=localStorage.getItem(k)}catch(e){}"
            "function show(d){if(!d||!d.counts)return;d.counts.forEach(function(n,i){var s=b.querySelector('[data-n=\"'+i+'\"]');"
            "if(s)s.textContent=n>0?n:''});b.querySelectorAll('.rx-b').forEach(function(x){x.classList.toggle('on',x.dataset.e===String(mine))})}"
            "fetch('/api/react?p='+encodeURIComponent(p)).then(function(r){return r.json()}).then(show).catch(function(){});"
            "b.addEventListener('click',function(ev){var x=ev.target.closest('.rx-b');if(!x)return;mine=x.dataset.e;"
            "try{localStorage.setItem(k,mine)}catch(e){}"
            "fetch('/api/react',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({p:p,e:+mine})})"
            ".then(function(r){return r.json()}).then(show).catch(function(){})})})();</script>")


OUTLET = (r"(?:The )?(?:Associated Press|AP|Reuters|CNN|CNBC|NBC(?: News| Sports)?|CBS(?: News| Sports)?|ABC(?: News)?|Fox(?: News| Sports| News Digital)?|"
          r"NPR|PBS|ESPN|Yahoo(?: Sports| Finance| News)?|USA Today|The New York Times|New York Times|NYT|Washington Post|"
          r"Wall Street Journal|WSJ|Bloomberg(?: News)?|BBC(?: Sport| News)?|The Guardian|Guardian|The Athletic|Athletic|Sports Illustrated|"
          r"Variety|People(?:\.com)?|TMZ(?: Sports)?|E! News|Entertainment Weekly|Billboard|Forbes|The Verge|TechCrunch|CNET|"
          r"MarketWatch|Axios|Politico|The Hill|Newsweek|RotoWire|OneFootball|HoopsHype|MLB\.com|NFL\.com|NBA\.com|Deadline|"
          r"Hollywood Reporter|The Independent|Daily Mail|[KW](?!NBA)[A-Z]{3}(?:-TV)?)")


META_RE = re.compile(r"(?i)\b(the|these|available|our) sources?\b|\bsources? reviewed\b|\bheadlines?\b|according to the (match )?report|"
                     r"\b(those|the|these|other) reports? (point|say|said|suggest)|covered only by|not available from|"
                     r"\b(is|are|was|were) not (stated|given|specified|listed|confirmed in)\b|"
                     r"\boutlets? (say|said|report|described|published)|\bheadlined\b|\bin our feed\b|\bfull (article|text|stories)\b")


def drop_meta(para):
    """Убираем фразы о самих источниках («в заголовке сказано», «источники не сообщают»)."""
    sents = re.split(r"(?<=[.!?])\s+", para)
    own = re.compile(OUTLET + r"(?:'s|’s) (?:live |latest |match )?(?:coverage|report|preview|story|headline|article|guide|piece|analysis)")
    keep = [x for x in sents if not META_RE.search(x) and not own.search(x)]
    return " ".join(keep)


def scrub_outlets(s):
    """Убираем из текста упоминания изданий: «по данным CNN», «как сообщает ESPN»."""
    if not s:
        return s
    o = OUTLET
    pats = [
        (rf",? (?:according to|per|citing|as reported by) (?:a |an |the )?(?:report(?:s|ing)? (?:from|by) )?{o}(?:'s [\w ]{{1,30}}?)?(?:, which [^,.;]*)?(?=[,.;])", ""),
        (rf"(?:^|(?<=[.!?] ))(?:According to|Per) (?:a |an |the )?(?:report(?:s|ing)? (?:from|by) )?{o}(?:'s [\w ]{{1,30}}?)?, (\w)", r"\1"),
        (rf"(?:^|(?<=[.!?] )){o}(?: and {o})?,?(?: citing [^,]+,)? (?:reported|reports|said|says|wrote|noted|described|published)(?: that)? (\w)", r"\1"),
        (rf",? {o} (?:reported|reports|said|says|wrote|noted)(?=[,.])", ""),
        (r"(?i),? according to (?:the |one |a |an )?(?:[\w-]+ ){0,3}(?:reports?|sources?|news|coverage|headlines?)(?: (?:from|on) [^,.]+)?(?=[,.])", ""),
        (rf"(?:^|(?<=[.!?] ))According to (?:a |an |the )?(?:{o} )?(?:[\w-]+ )?(?:report|reports|story|coverage)(?: (?:from|on) [^,]+(?:, \d{{4}})?)?, (\w)", r"\1"),
    ]
    pats += [
        (r"(?:^|(?<=[.!?] ))(?:[Ss]ources|[Rr]eports|[Ss]ome outlets|[Oo]utlets|[Oo]ne source)(?: also)? (?:say|said|report|reported|note|noted|indicate|indicated|show|showed)(?: that)?,? (\w)", r"\1"),
        (r"(?:^|(?<=[.!?] ))(?:[Ss]ources|[Rr]eports|[Oo]utlets) (?:describe|described) him as", "He is"),
        (r"(?:^|(?<=[.!?] ))(?:[Ss]ources|[Rr]eports|[Oo]utlets) (?:describe|described) her as", "She is"),
        (r"(?:^|(?<=[.!?] ))(?:[Ss]ources|[Rr]eports|[Oo]utlets) (?:describe|described) (?:it|the \w+) as", "It is"),
        (r"(?:^|(?<=[.!?] ))(?:Before kickoff|Earlier|Later), (?:some |several )?(?:outlets|reports|sources) (?:reported|said|noted)(?: that)? (\w)", r"\1"),
    ]
    for a, b in pats:
        s = re.sub(a, b, s)
    s = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), s)
    return re.sub(r"\s{2,}", " ", s).replace(" ,", ",").strip()


def photo_who(t, img):
    """Кто на фото: если фото взято со страницы Википедии другого человека (Том Скеррит в статье «Julia Roberts») — подписываем."""
    year = re.search(r"[(_ ](19[5-9]\d|20[0-2]\d)[)_. ]", urllib.parse.unquote(img.get("src", "")))
    yr = f" in {year.group(1)}" if year and int(year.group(1)) <= datetime.now().year - 2 else ""   # старое фото — пишем год
    if img.get("who"):
        return img["who"] + yr
    if img.get("generic") or not img.get("wiki"):
        return ""
    title = re.sub(r"\s*\(.*?\)", "", urllib.parse.unquote(img["wiki"].rsplit("/", 1)[-1]).replace("_", " ")).strip()
    return "" if _match(t["term"], title) else title


def source_line(t, ai):
    """Короткая строка источников: только названия изданий со ссылками, без их заголовков."""
    seen, links = set(), []
    for a in sorted(t["articles"], key=lambda a: a["time"], reverse=True):
        if a.get("source") and a["source"] not in seen and "news.google.com" not in a["url"]:
            seen.add(a["source"]); links.append((a["source"], a["url"]))
    for a in sorted(t["articles"], key=lambda a: a["time"], reverse=True):
        if a.get("source") and a["source"] not in seen:
            seen.add(a["source"]); links.append((a["source"], a["url"]))
    if ai and ai.get("dug") and ai.get("behind"):
        for h, ti, u in ai["dug"]:
            if h not in seen:
                seen.add(h); links.append((h, u))
    if not links:
        return ""
    return ('<p class="meta src" style="margin-top:26px">Sources: ' + " · ".join(
        f'<a href="{E(u)}" target="_blank" rel="noopener nofollow">{E(n)}</a>' for n, u in links[:12]) + "</p>")


GSC_PATHS = set()                      # страницы, которые Google уже показывает (заполняется в build_site)
DELETED = set()                        # 13.11: слабые страницы, которые удаляем с сайта совсем (их нет, ссылки на них убираются)
NOINDEX = set()                        # страницы, которые просим Google не брать в выдачу (слабые: без показов за 28 дней)
INDEX_GRACE_DAYS = 14                  # новой странице даём столько дней, чтобы Google её оценил


def thin_ok(t):
    """Индексировать страницу тренда: есть свой текст или Google её уже показывает."""
    # с 11.11: страницы-тренды (новости) в выдачу только если Google их уже показывает — короткие однотипные
    # новости тянули вниз оценку всего сайта (Google выкинул из индекса даже хорошие пояснения)
    return ("/t/" + t["slug"]) in GSC_PATHS


def build_topic(t, related, same=()):
    summ, srcs = topic_summary(t)
    arts = t["articles"]
    latest = sorted(arts, key=lambda a: a["time"], reverse=True)
    items = "".join(f'<li><span class="src">{E(a["source"] or "News")}</span>'
                    f'<a class="t" href="{E(a["url"])}" target="_blank" rel="noopener nofollow">{E(a["title"])}</a>'
                    f'<span class="meta">{E(fmt_et(a["time"]))}</span></li>' for a in latest[:25])
    timeline = "".join(f'<li><span class="meta">{E(fmt_et(a["time"]))}</span> — {E(a["source"] or "News")}: '
                       f'<a href="{E(a["url"])}" target="_blank" rel="noopener nofollow">{E(a["title"])}</a></li>' for a in arts[:12])
    same = list(same)
    in_cat = bool(same) and t.get("cat") in CATS and t.get("cat") != "other"
    if not same:                      # в разделе пока пусто — показываем просто то, что сейчас в трендах
        same, related = related[:6], related[6:]
    rel = "".join(f'<a class="chip" href="{E(r["slug"])}.html">{E(r["term"])}</a>' for r in related[:8])
    catname = CATS.get(t.get("cat"), "")
    xs = [x for x in EXPLAINERS.values() if t["slug"] in x.get("topics", [])]
    xblock = ('<h2 class="sec">Explained</h2><div class="xlinks">'
              + "".join(f'<a href="../x/{E(x["slug"])}.html">{E(x["title"])} →</a>' for x in xs[:4]) + "</div>") if xs else ""
    more = ""
    if same:
        title = f"More in {catname}" if in_cat else "Also trending"
        more = (f'<h2 class="sec">{E(title)}</h2>' + mini_cards(same)
                + (f'<p class="meta"><a href="../c/{t["cat"]}.html">All {E(catname)} topics →</a></p>' if in_cat else ""))
    sp = spark(t["traffic"])
    upd = t.get("last_seen", t["first_seen"])
    _h = (t.get("ai") or {}).get("headline") or f"Why is {t['term']} trending?"
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": f"{t['term']}: {_h}"[:110],
          "datePublished": t["first_seen"], "dateModified": upd,
          "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
          "publisher": PUBLISHER_LD,
          "mainEntityOfPage": f"{SITE_URL}/t/{t['slug']}"}
    if t.get("cat") in CATS:
        ld["articleSection"] = CATS[t["cat"]]
    ai = t.get("ai")
    if ai:
        ai = dict(ai)
        for k in ("why", "behind", "summary", "next", "unknown", "headline"):
            if isinstance(ai.get(k), str):
                ai[k] = "\n\n".join(re.sub(r"^\s*\d+[.)]\s+", "", drop_meta(scrub_outlets(x))) for x in ai[k].replace("\\n", "\n").split("\n\n"))
        ai["key_points"] = [k for k in (drop_meta(scrub_outlets(x)) for x in ai.get("key_points", [])) if k]
    ai_html = ""
    if ai:
        dl = re.sub(r"[^\w .,'-]", "", ai.get("dateline", "") or "").strip(" ,")[:40]
        if dl:
            d0 = to_et(datetime.fromisoformat(t["first_seen"]))[0]
            mon = ["Jan.", "Feb.", "March", "April", "May", "June", "July", "Aug.", "Sept.", "Oct.", "Nov.", "Dec."][d0.month - 1]
            dl = f'<b class="dl">{E(dl.upper() if "," not in dl else dl.split(",")[0].upper() + "," + dl.split(",", 1)[1])}, {mon} {d0.day}</b> — '
        pl = [f'<p{" class=dc" if i == 0 and not dl else ""}>{dl if i == 0 else ""}{E(p)}</p>'
              for i, p in enumerate(x for x in ai.get("summary", "").replace("\\n", "\n").split("\n\n") if x.strip())]
        # ссылка на объяснение прямо в тексте: первое упоминание термина становится ссылкой
        for x in xs:
            done_x = False
            for phrase in anchor_phrases(x):
                pat = re.compile(r"(?<![\w>])(" + re.escape(E(phrase)) + r")(?![\w<])", re.I)
                for i, ptxt in enumerate(pl):
                    new, n = pat.subn(lambda m: f'<a class="xl" href="../x/{E(x["slug"])}.html" title="{E(x["title"])}">{m.group(1)}</a>', ptxt, count=1)
                    if n:
                        pl[i] = new; done_x = True
                        break
                if done_x:
                    break
        paras = "".join(pl[:1]) + ad("in_article") + "".join(pl[1:])
        kp = "".join(f"<li>{E(k)}</li>" for k in ai.get("key_points", []))
        unk = ai.get("unknown", "")
        why = ai.get("why", "")
        asked = "".join(f"<li>{E(q)}</li>" for q in ai.get("asked", []))
        peak_ = max(t["traffic"], key=lambda x: x[1]) if t["traffic"] else None
        facts_line = (f'Trending in the US since {E(fmt_et(t["first_seen"]))}'
                      + (f' · about {E(peak_[2])} searches' if peak_ and peak_[2] else "")
                      + (f' · covered by {len(srcs)} news outlets' if len(srcs) > 1 else ""))
        if why:
            ai_html = (f'<div class="box answer"><p style="margin:0">{E(why)}</p></div>'
                       f'<p class="meta" style="margin:8px 0 18px">{facts_line}</p>'
                       + (f'<h2>The story behind it</h2>' + "".join(f"<p>{E(p)}</p>" for p in ai["behind"].split("\n\n") if p.strip())
                          if ai.get("behind") else "")
                       + f'<h2>The background</h2>{paras}'
                       + (f"<h2>What happens next</h2><p>{E(ai['next'])}</p>" if ai.get("next") and not re.search(
                          r"(?i)sources? (do|does) not|not (stated|given|say|said)|no (date|details)|unclear", ai["next"]) else "")
                       + (f"<h2>What else people are searching</h2><ul>{asked}</ul>" if asked else ""))
        else:
            ai_html = paras
        ai_html = (ai_html
                   + (f"<h2>Key facts</h2><ul>{kp}</ul>" if kp else "")
                   + (f"<h2>What we don't know yet</h2><p>{E(unk)}</p>" if unk else "")
                   + f'<p class="meta">Updated {E(fmt_et(ai["made"]))}.</p>')
    img = t.get("img"); card = t.get("card")
    if img:
        hero = (f'<figure class="hero">{pic(img["file"], "../", t["term"], lazy=False, sizes="(max-width: 700px) 100vw, 680px")}'
                f'<figcaption>{(E(photo_who(t, img)) + ". ") if photo_who(t, img) else ""}{"Illustration" if img.get("generic") else "Photo"}: {E(img["credit"])} / <a href="{E(img["src"])}" target="_blank" rel="noopener">{E(img["license"])}</a>, via Wikimedia Commons</figcaption></figure>')
    else:   # обложка-заглушка на странице не показывается, только в превью ссылки (og:image)
        hero = ""
    side = ad("sidebar")
    body = f"""<div class="tp{' side' if side else ''}"><article>
<p class="meta"><a href="../index.html">{SITE_NAME}</a> › {(f'<a class="cat" href="../c/{t["cat"]}.html">{E(CATS[t["cat"]])}</a> · ') if t.get("cat") in CATS else ''}updated {E(fmt_et(upd))}</p>
<h1>{E(t['term'])}</h1>
<p class="deck">Why it is trending in America today</p>
{('<p class="deck2">' + E(ai.get("headline", "")) + '</p>') if ai and ai.get("headline") else ''}
<hr class="dash"><p class="byline">The Trend Rundown</p>
{audio_player("t/" + t["slug"], ". ".join(ai.get(k_, "") for k_ in ("headline", "why", "behind", "summary", "next") if ai.get(k_))) if ai else ""}
{hero}
<div class="cols">{ai_html}</div>
{reactions_html("t/" + t["slug"]) if ai else ""}
{xblock}
{more}
<h2>Trend data</h2>
<div class="box"><p style="margin:0">{summ}</p>{('<p class="meta" style="margin:10px 0 0">Search interest while it trended</p>' + sp) if sp else ''}</div>
{ad("middle")}
{source_line(t, ai)}
{ad("multiplex") if ai else ""}
{('<h2>Other trending topics</h2><div class="chips">' + rel + '</div>') if rel else ''}
</article><aside>{side}</aside></div>"""
    desc = short_desc(ai["why"], 160) if ai and ai.get("why") else short_desc((ai["headline"] + ". " if ai else "") + f"Why {t['term']} is trending in the US right now: what happened, who's reporting it, and links to {len(srcs) or 'the'} sources.", 160)
    head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    if img:
        ld["image"] = f"{SITE_URL}/{img['file']}"
    elif card:
        ld["image"] = f"{SITE_URL}/{card}"
    head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    if not thin_ok(t):                 # страница без своего текста — только список ссылок: Google её не показываем
        head += '<meta name="robots" content="noindex,follow">'
    title = (f"Why is {t['term']} trending? {ai['headline']}" if ai and ai.get("why") and ai.get("headline")
             else f"{t['term']}: {ai['headline']}" if ai and ai.get("headline") else f"Why is {t['term']} trending?")
    if len(title) > 70:
        title = title[:67].rsplit(" ", 1)[0] + "…"
    return page(title, desc, body, f"t/{t['slug']}.html", 1, head, card or (img or {}).get("file", ""))


def peak(t):
    return max([x[1] for x in t["traffic"]] or [0])


def peak_label(t):
    return max(t["traffic"], key=lambda x: x[1])[2] if t["traffic"] else ""


def hours_since(iso):
    return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 3600


def front_lists(store):
    """live: в трендах сейчас; still: вышли из трендов, но ещё ищут (до HOLD_HOURS); week: самые большие за 7 дней."""
    topics = store["topics"]
    cur = set(store.get("current", []))
    live = [topics[s] for s in cur if s in topics]
    live.sort(key=lambda t: (bool(t.get("ai")), t["traffic"][-1][1] if t["traffic"] else 0, t["first_seen"]), reverse=True)  # с нашим текстом — вперёд
    def score(t):
        return peak(t) * 0.5 ** (hours_since(t.get("last_seen", t["first_seen"])) / HALF_LIFE_H)
    fresh = lambda t: not t.get("ai") or hours_since(t["ai"].get("made", t["first_seen"])) <= 72   # старый текст — не на главную
    live = [t for t in live if fresh(t)]
    still = [t for s, t in topics.items() if s not in cur and hours_since(t.get("last_seen", t["first_seen"])) <= HOLD_HOURS and fresh(t)]
    still.sort(key=score, reverse=True)
    shown = {t["slug"] for t in live + still}
    week = [t for t in topics.values() if t["slug"] not in shown and hours_since(t.get("last_seen", t["first_seen"])) <= 24 * 7
            and fresh(t) and hours_since(t["first_seen"]) <= 24 * 7]
    week.sort(key=peak, reverse=True)
    return live, still[:12], week[:8]


def snip(t, n=220):
    """Начало заметки для первой полосы: причина тренда или первые фразы текста."""
    ai = t.get("ai") or {}
    s = ai.get("why") or (ai.get("summary", "").split("\n\n")[0] if ai.get("summary") else "")
    return short_desc(s, n) if s else ""


def build_index(store):
    live, still, week = front_lists(store)

    def info(t):
        srcs = []
        for a in reversed(t["articles"]):
            if a["source"] and a["source"] not in srcs:
                srcs.append(a["source"])
        head = (t.get("ai") or {}).get("headline") or (t["articles"][-1]["title"] if t["articles"] else "")
        return srcs, head

    def card(t, label, chip):
        srcs, head = info(t)
        img = (t.get("img") or {}).get("file")
        return (f'<a class="card" href="t/{E(t["slug"])}.html">'
                + (pic(img) if img else "")
                + f'<div class="card-top"><span class="num">{E(label)}</span><span class="chip-s">{E(chip)}</span></div>'
                f'<h3>{E(t["term"])}</h3><p class="head">{E(head)}</p>'
                + (f'<p class="snip">{E(snip(t))}</p>' if snip(t) else "")
                + f'<p class="meta">{E(", ".join(srcs[:2]))}</p></a>')

    top = live or still
    if top and not top[0].get("ai"):            # главная новость — та, по которой у нас есть свой текст
        best = next((t for t in live + still if t.get("ai")), None)
        if best:
            if best in live:
                live.remove(best); live.insert(0, best)
            else:
                still.remove(best); live.insert(0, best)
            top = live
    parts = []
    if top:
        t = top[0]; srcs, head = info(t)
        img = (t.get("img") or {}).get("file")
        tr = (t["traffic"][-1][2] if live else peak_label(t)) if t["traffic"] else ""
        parts.append(f'<a class="lead{" has-img" if img else ""}" href="t/{E(t["slug"])}.html">'
                     + (pic(img, "", "", lazy=False, sizes="(max-width: 700px) 100vw, 680px") if img else "")
                     + f'<div class="lead-txt"><span class="badge">#1 · {E(tr)} searches</span>'
                     f'<h2 class="lead-term">{E(t["term"])}</h2><p class="lead-head">{E(head)}</p>'
                     + (f'<hr class="dash" style="margin:8px 0"><p class="snip">{E(snip(t, 420))}</p>' if snip(t) else "")
                     + f'<p class="meta">Since {E(fmt_et(t["first_seen"]))} · {E(", ".join(srcs[:3]))}</p></div></a>')
    xs_all = sorted(EXPLAINERS.values(), key=lambda x: x.get("first", x["made"]), reverse=True)
    parts.append(ad("home"))
    rest = top[1:]
    if live:
        parts.append('<div class="grid">' + "".join(card(t, str(i), t["traffic"][-1][2] if t["traffic"] else "")
                                                     for i, t in enumerate(rest, 2)) + "</div>")
        rest = still
    if rest:
        parts.append('<h2 class="sec">Still being searched today</h2><div class="grid">'
                     + "".join(card(t, fmt_et(t["first_seen"], with_date=False), peak_label(t) + " peak") for t in rest) + "</div>")
    # 14.11 (владелец): пояснения и советы — НЕ на главной, только ссылка на их отдельный раздел
    if xs_all:
        parts.append('<div class="xlinks">'
                     + ('<a href="news.html">All news: every story we have covered →</a>' if HAS_NEWS else '')
                     + ('<a href="trends.html">Internet trends explained: slang, memes and challenges →</a>' if HAS_TRENDS else '')
                     + ('<a href="explained.html">Guides and explainers: how things work, terms from the news →</a>' if HAS_EXPLAINED else '')
                     + '</div>')
    if week:
        if rest:
            parts.append(ad("home"))
        parts.append('<h2 class="sec">Biggest this week</h2><div class="grid">'
                     + "".join(card(t, fmt_et(t["first_seen"]).split(",")[0], peak_label(t) + " peak") for t in week) + "</div>")
    # 12.11: самое свежее наверху — ручные новости и пояснения (пишутся каждый день), старые тренды ниже
    fresh = [x for x in xs_all if x.get("manual") and x.get("news")][:9]   # 14.11: наверху главной — только новости
    if not fresh:              # 03.12 (решение владельца): новостей больше нет — наверху главной свежие страницы трендов
        fresh = [x for x in xs_all if x.get("manual") and x.get("trend")][:9]
    # 03.12: живая страница «What's trending on the internet today» ("pinned": true, обновляется 4 раза в день) — всегда первой
    pinned = [x for x in xs_all if x.get("manual") and x.get("pinned")]
    # 10.12: живые подборки ("live": true — TikTok сейчас, мемы недели) — строкой «Also live» под главной карточкой, не в сетке
    lives = sorted([x for x in xs_all if x.get("manual") and x.get("live") and not x.get("pinned")],
                   key=lambda x: x["live"] if type(x.get("live")) is int else 9)   # "live": 1, 2 … — порядок
    fresh = [x for x in fresh if not x.get("live")]
    if pinned:
        fresh = (pinned[:1] + [x for x in fresh if x["slug"] != pinned[0]["slug"]])[:9]
    lead_html = ""
    if fresh:
        def cut(t_, n_):
            return t_ if len(t_) <= n_ else t_[:n_].rsplit(" ", 1)[0].rstrip(",;:") + "…"

        # 20.12 (решение владельца): главная по разделам, заголовок карточки в две строки (вопрос / короткий ответ)
        def xcard(x, lead=False, mini=False):
            im = None if mini else (x.get("img") or {}).get("file")
            sec = sec_of(x)
            chip = SEC_CHIP.get(sec, "Trend") if x.get("trend") else ("News" if x.get("news") else "Explained")
            q_, tail_ = split_title(x["title"])
            badge = (f'Live · updated {E(fmt_et(x["made"]))}' if x.get("pinned")      # made = время последней правки
                     else f'{chip} · {E(fmt_et(x.get("first", x["made"])))}')
            if lead:
                return (f'<a class="lead{" has-img" if im else ""}" href="x/{E(x["slug"])}.html">'
                        + (pic(im, "", x["subject"], lazy=False, sizes="(max-width: 700px) 100vw, 680px") if im else "")
                        + f'<div class="lead-txt"><span class="badge">{badge}</span>'
                        f'<h2 class="lead-term" style="font-size:clamp(26px,4.2vw,46px);line-height:1.08">{E(q_)}</h2>'
                        + (f'<p class="lead-head">{E(tail_)}</p>' if tail_ else "")
                        + f'<hr class="dash" style="margin:8px 0"><p class="snip">{E(cut(x["answer"], 320))}</p></div></a>')
            return (f'<a class="card{" mini" if mini else ""}" href="x/{E(x["slug"])}.html">'
                    + (pic(im, "", x["subject"], lazy=True) if im else "")
                    + f'<div class="card-top"><span class="num">{E(fmt_et(x.get("first", x["made"]), with_date=mini))}</span>'
                    f'<span class="chip-s c-{sec}">{E(chip)}</span></div><h3>{E(q_)}</h3>'
                    + (f'<p class="head">{E(tail_)}</p>' if tail_ else "")
                    + ("" if mini else f'<p class="snip">{E(cut(x["answer"], 150))}</p>')
                    + "</a>")
        li = 0 if fresh[0].get("pinned") else next((i for i, x in enumerate(fresh[:4]) if (x.get("img") or {}).get("file")), 0)   # главной — свежую страницу с фото
        fresh = [fresh[li]] + fresh[:li] + fresh[li + 1:]
        # 26.12: подборок стало 10 — плитками показываем 8 самых нужных (LIVE_TILES), остальные строкой ссылок под ними
        tiles = [x for s_ in LIVE_TILES for x in lives if x["slug"] == s_]
        tiles += [x for x in lives if x not in tiles][:max(0, 8 - len(tiles))]
        more_l = [x for x in lives if x not in tiles]
        live_html = ('<h2 class="sec">Live now <small>updated every day</small></h2><div class="live-row">'
                     + "".join(f'<a class="live-tile" href="x/{E(x["slug"])}.html">'
                               + (pic((x.get("img") or {})["file"], "", x["subject"], lazy=False, sizes="(max-width: 700px) 100vw, 360px")
                                  if (x.get("img") or {}).get("file") else "")
                               + f'<span class="num">● Live · updated {E(fmt_et(x.get("updated") or x["made"]))}</span>'
                               f'<b>{E(x["subject"])}</b><span class="lt-sub">{E(split_title(x["title"])[1])}</span></a>' for x in tiles) + '</div>'
                     + ('<p class="now"><b>More live lists</b> ' + " · ".join(f'<a href="x/{E(x["slug"])}.html">{E(x["subject"])}</a>' for x in more_l)
                        + '</p>' if more_l else '')) if lives else ""
        shown = {x["slug"] for x in fresh[:7]}
        sec_html = ""
        if not any(x.get("news") for x in fresh):
            pool = [x for x in xs_all if x.get("manual") and x.get("trend") and not x.get("live") and not x.get("pinned")
                    and x["slug"] not in shown]
            for key, name in SECTIONS:
                items = [x for x in pool if sec_of(x) == key][:6]
                if items:
                    sec_html += (f'<h2 class="sec s-{key}">{E(name)}</h2><div class="grid">'
                                 + "".join(xcard(x, mini=True) for x in items) + "</div>")
        lead_html = (xcard(fresh[0], True) + live_html
                     + ('<h2 class="sec">Just in</h2>' if len(fresh) > 1 else '')
                     + '<div class="grid">' + "".join(xcard(x) for x in fresh[1:7]) + "</div>" + sec_html
                     + ('<h2 class="sec">Trending in the US</h2>' if top else ''))
    body = (f'<p class="tag">{E(TAGLINE)} · Updated {E(fmt_et(store.get("updated", now_iso())))}</p>'
            f'<h1 class="front">{"Latest from TrendRundown" if fresh else "Trending in the US right now"}</h1>{lead_html}{"".join(parts)}'
            if (top or fresh) else "<p>No trends yet — check back in a few minutes.</p>")
    site_ld = [{"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"},
               dict(PUBLISHER_LD, **{"@context": "https://schema.org", "email": CONTACT_EMAIL,
                                     "description": "Independent explainers on what Americans are searching for."})]
    return page(f"{SITE_NAME} — What's trending in the US right now", "What Americans are searching for right now, and why. Every trend explained in one minute with links to the sources.", body, "index.html", 0,
                extra_head=f'<script type="application/ld+json">{json.dumps(site_ld)}</script>')


def build_category(cat, topics):
    items = sorted([t for t in topics.values() if t.get("cat") == cat],
                   key=lambda t: t.get("last_seen", t["first_seen"]), reverse=True)[:60]
    cards = []
    for t in items:
        ai = t.get("ai") or {}
        img = (t.get("img") or {}).get("file")
        cards.append(f'<a class="card" href="../t/{E(t["slug"])}.html">'
                     + (pic(img, "../") if img else "")
                     + f'<div class="card-top"><span class="num">{E(fmt_et(t["first_seen"]).split(",")[0])}</span>'
                     f'<span class="chip-s">{E(peak_label(t))} peak</span></div>'
                     f'<h3>{E(t["term"])}</h3><p class="head">{E(ai.get("headline", ""))}</p></a>')
    name = CATS[cat]
    body = (f'<p class="tag">Trending in the US</p><h1 class="front">{E(name)}</h1>'
            f'<div class="grid">{"".join(cards)}</div>' + ad("home"))
    return page(f"{name}: what's trending now | {SITE_NAME}",
                f"Trending {name.lower()} topics in the US, each explained in one minute with links to the sources.",
                body, f"c/{cat}.html", 1)


_STOP = set("about after again against their there these those which while would could should being other first since still where today years explained what when who".split())


def related_explainers(x, k=5):
    """Соседние пояснения: общая новость, общие слова в заголовке и тексте; иначе самые свежие."""
    def kw(y):
        return {w for w in words(y["title"] + " " + y.get("in_the_news", "") + " " + y.get("subject", "")) if len(w) > 4 and w not in _STOP}
    mine, mt = kw(x), set(x.get("topics", []))
    scored = []
    for y in EXPLAINERS.values():
        if y["slug"] == x["slug"]:
            continue
        sc = 5 * len(mt & set(y.get("topics", []))) + len(mine & kw(y))
        scored.append((sc, y.get("first", y["made"]), y))
    scored.sort(key=lambda r: (r[0], r[1]), reverse=True)
    return [y for sc, _, y in scored if sc >= 3][:k]       # только по той же теме; чужие темы не предлагаем


_MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
_ABBR_END = re.compile(r"(?:\b(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|Mr|Mrs|Ms|Dr|St|vs|No|Inc|Jr|Sr|etc)|U\.S|U\.K|D\.C)\.[\"”’)]?$")


def split_list(paras):
    """06.12: страницы-списки (обзоры недели, «сегодня», итоги года) — пункты «1. Название. Текст…» или «January. Текст…».
    Возвращает (абзацы до списка, пункты, абзацы после) или None, если это не список (меньше 3 пунктов)."""
    num = [bool(re.match(r"\s*\d{1,2}[.)]\s+\S", p)) for p in paras]
    mon = [bool(re.match(rf"\s*(?:{_MONTHS})(?:,? so far)?[.:]\s+\S", p)) for p in paras]
    flags = num if sum(num) >= 3 else mon if sum(mon) >= 3 else None
    if not flags:
        return None
    first = flags.index(True)
    last = len(flags) - 1 - flags[::-1].index(True)
    items = []
    for p, f in zip(paras[first:last + 1], flags[first:last + 1]):
        if f or not items:
            items.append(p)
        else:
            items[-1] += "\n\n" + p           # абзац внутри списка без номера — продолжение пункта
    return paras[:first], items, paras[last + 1:]


# 25.12 (решение владельца): метка тренда. В тексте пункта живого списка — «Status: New|Rising|Peak|Fading.»; сайт рисует цветную метку,
# а по ссылке Explainer та же метка появляется на странице тренда и в остальных списках. Ставится только по цифрам (правила — manual/README.md).
SHOW_STAGES = True      # выключатели новинок 25.12: False — убрать с сайта
SHOW_COPY = True
SHOW_RANDOM = True
SHOW_TITLE_LINKS = True     # 27.12: названия трендов в живых подборках нажимаются; False — убрать
# 27.12: что нажимают в живых подборках: feat_title — название, feat_pic — картинка, feat_full — строка «Full explainer», feat_text — ссылка в тексте
LIST_JS = ("<script>document.querySelector('.lst').addEventListener('click',function(e){var a=e.target.closest('a');if(a&&window.gtag)"
           "gtag('event',a.closest('h3')?'feat_title':a.closest('.li-go')?'feat_full':a.closest('.li-pic')?'feat_pic':'feat_text')})</script>")
STAGES = {"new": "it started spreading within about the past week", "rising": "more people are posting it than a week ago",
          "peak": "it is at or near its biggest", "fading": "fewer people are posting it than a week ago"}
STAGE_RE = re.compile(r"\s*(?:Trend s|S)tatus:\s*(New|Rising|Peak|Fading)\b\.?")
TREND_STAGE = {}   # slug страницы → (метка, дата списка); заполняется при сборке


def fill_stages(ex):
    TREND_STAGE.clear()
    for x in sorted((x for x in ex.values() if x.get("live") or x.get("pinned")),
                    key=lambda x: 0 if x.get("pinned") else x["live"] if type(x.get("live")) is int else 9, reverse=True):
        if hours_since(x["made"]) > 72:
            continue                                  # список давно не обновляли — метка могла устареть
        for p in x["body"].split("\n\n"):
            m = STAGE_RE.search(p)
            u = re.findall(r"https://trendrundown\.com/x/([a-z0-9-]+)", p)
            if m and u and re.match(r"\s*\d{1,2}[.)]", p):
                TREND_STAGE[u[0]] = (m.group(1).lower(), x["made"])      # главнее — «сегодня», потом TikTok, мемы и т. д.


def stage_line(x):
    st = TREND_STAGE.get(x["slug"])
    if not st or not SHOW_STAGES:
        return ""
    return (f'<p class="st-line"><span class="st st-{st[0]}">{st[0].capitalize()}</span> Trend status on '
            f'{E(fmt_et(st[1]).split(",")[0])}: {STAGES[st[0]]}.</p>')


def list_item_html(p, own_links, live=False):
    """Пункт списка: название жирным заголовком, текст, «First radar signal» мелко, ссылка на нашу подробную страницу — заметной кнопкой."""
    p = p.strip()
    n = ""
    m = re.match(r"(\d{1,2})[.)]\s+", p)
    if m:
        n, p = m.group(1), p[m.end():]
    links = []
    m = re.search(r"\s*(?:Full explainers?|Our explainers?|Explainers?|Read more)\s*:\s*((?:https://trendrundown\.com/x/[a-z0-9-]+"
                  r"(?:\s*(?:,|and|&)\s*)?)+)\.?\s*$", p)
    if m:
        links = re.findall(r"https://trendrundown\.com/x/([a-z0-9-]+)", m.group(1))
        p = p[:m.start()].rstrip()
    sig = ""
    m = re.search(r"\s*First radar signal:\s*([A-Z][a-z]{2,8}\.? \d{1,2}(?:, \d{4})?)\.?", p)
    if m:
        sig = m.group(1)
        p = (p[:m.start()] + p[m.end():]).strip()
    m = STAGE_RE.search(p)
    stage = m.group(1).lower() if m else next((TREND_STAGE[s_][0] for s_ in links if s_ in TREND_STAGE), "") if live else ""
    if m:
        p = (p[:m.start()] + p[m.end():]).strip()
    title = ""
    m = re.match(rf"((?:{_MONTHS})(?:,? so far)?)[.:]\s+", p) if not n else None
    if m:
        title, p = m.group(1), p[m.end():]
    else:
        for m in re.finditer(r"[.!?][\"”’)]?(?=\s+[\"“A-Z0-9])", p):
            cand = p[:m.end()].strip()
            if (_ABBR_END.search(cand) or cand.count('"') % 2 or cand.count("“") > cand.count("”")
                    or p[max(0, m.start() - 1):m.start()] == "."):          # сокращение, незакрытая кавычка или многоточие
                continue
            if len(cand) <= 100:
                title, p = cand, p[m.end():].strip()
            break
        title = re.sub(r"\.([\"”’]?)$", r"\1", title)
    # 27.12 (решение владельца): в живых подборках название тренда — ссылка на нашу подробную страницу (если она есть)
    page_ = next((s_ for s_ in links if s_ in EXPLAINERS), "") if live and SHOW_TITLE_LINKS else ""
    num_ = f'{E(n)}. ' if n else ""
    parts = [(f'<h3><a href="{E(page_)}.html">{num_}<u>{E(title)}</u></a></h3>' if page_ and title else f'<h3>{num_}{E(title)}</h3>')
             if (title or n) else ""]
    # 20.12 (решение владельца): у пункта — картинка нашей подробной страницы, чтобы список не был «голым текстом»
    for s_ in dict.fromkeys(links):
        y = EXPLAINERS.get(s_)
        im = ((y or {}).get("img") or {}).get("file")        # 26.12: картинки может ещё не быть (img = None) — сборка не должна падать
        if im:
            parts.append(f'<a class="li-pic" href="{E(y["slug"])}.html">{pic(im, "../", y["subject"], lazy=True)}</a>')
            break
    if stage and SHOW_STAGES:
        parts.append(f'<p class="li-st"><span class="st st-{stage}">{stage.capitalize()}</span></p>')
    parts += [f"<p>{own_links(E(q))}</p>" for q in p.split("\n\n") if q.strip()]
    if sig:
        parts.append(f'<p class="li-sig">First radar signal: {E(sig.rstrip("."))}</p>')
    for s_ in dict.fromkeys(links):
        y = EXPLAINERS.get(s_)
        if y:
            q = y["title"].split("?")[0] + "?" if "?" in y["title"] else y["title"]
            parts.append(f'<p class="li-go"><a href="{E(y["slug"])}.html">Full explainer: {E(q)} →</a></p>')
    return '<div class="li">' + "".join(parts) + "</div>"


def build_explainer(x, topics):
    news = [topics[s] for s in reversed(x.get("topics", [])) if s in topics]
    x = dict(x)
    for k in ("answer", "body", "in_the_news"):
        x[k] = "\n\n".join(q for q in (drop_meta(scrub_outlets(p)) for p in (x.get(k) or "").split("\n\n")) if q.strip())
    def own_links(h):
        """03.12: адреса наших страниц в тексте (обзоры, «сегодня») — кликабельная ссылка с заголовком страницы."""
        def rep(m):
            y = EXPLAINERS.get(m.group(1))
            return f'<a href="{E(y["slug"])}.html">{E(y["title"])}</a>' if y else m.group(0)
        return re.sub(re.escape(SITE_URL) + r"/x/([a-z0-9-]+)", rep, h)
    paras = "".join(f"<p>{own_links(E(p))}</p>" for p in x["body"].split("\n\n") if p.strip())
    faq = []
    for f in x.get("faq", []):
        q = f.get("q", "").strip().rstrip("?")
        if q and f.get("a") and not META_RE.search(f["a"]):
            # 27.12: вопрос, который уже кончается на ?" — без второго знака вопроса
            faq.append({"q": q[0].upper() + q[1:] + ("" if re.search(r'\?["”’\']$', q) else "?"), "a": f["a"]})
    # 27.12: фильтр «советов» (should I, eat, bet…) был для старых новостей; у ручных страниц трендов он молча прятал хорошие вопросы
    # («Why do people eat 12 grapes under the table?»), поэтому к ним не применяется
    faq = faq if x.get("manual") and x.get("trend") else [f for f in faq if not re.search(r"(?i)\b(should (i|you|runners|people)|eat|diet|cramp|injur|bet|odds|invest|"
                                           r"lawyer|sue\b|medic|dose|avoid)", f["q"])]
    faq_html = "".join(f"<h3>{E(f['q'])}</h3><p>{own_links(E(f['a']))}</p>" for f in faq)
    newslist = "".join(f'<li><a href="../t/{E(n["slug"])}.html">{E(n["term"])}</a> — '
                       f'{E((n.get("ai") or {}).get("headline", ""))} <span class="meta">{E(fmt_et(n["first_seen"]).split(",")[0])}</span></li>'
                       for n in news[:12])
    seen_s = []
    for s_, ti, u in x.get("links", []):
        if s_ and s_ not in [a for a, _ in seen_s]:
            seen_s.append((s_, u))
    src = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener nofollow">{E(s_)}</a>' for s_, u in seen_s[:8])
    sec_name, sec_file = (("News", "news") if x.get("news") and x.get("manual") and HAS_NEWS else
                          ("Internet trends", "trends") if x.get("trend") else ("Explained", "explained"))
    ld = [{"@context": "https://schema.org", "@type": "NewsArticle" if x.get("news") else "Article", "headline": x["title"],
           "datePublished": x["first"], "dateModified": x["made"],
           "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
           "publisher": PUBLISHER_LD,
           "mainEntityOfPage": f"{SITE_URL}/x/{x['slug']}", "url": f"{SITE_URL}/x/{x['slug']}",
           "creditText": f"{SITE_NAME}, {SITE_URL}/x/{x['slug']}"},     # 03.12: как подписать, если цитируют
          crumbs_ld((SITE_NAME, SITE_URL + "/"), (sec_name, f"{SITE_URL}/{sec_file}"), (x["title"][:110], f"{SITE_URL}/x/{x['slug']}"))]
    if faq:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in faq]})
    head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    rel = related_explainers(x)
    more = more_pages(x, [y["slug"] for y in rel]) if x.get("manual") else []
    more_title = {"news": "More news", "trend": "More internet trends"}.get(page_kind(x), "More explainers")
    im = dict(x.get("img") or {})
    if im.get("file") and x.get("manual"):
        im["file"] = seo_pic(im["file"], x["slug"])       # 21.11: имя файла картинки = тема страницы (для поиска по картинкам)
    alt = re.split(r"\?", x["title"])[0].strip() or x["subject"]
    alt += " (illustration)" if (im.get("own") or im.get("ai")) else ""
    hero_x = (f'<figure class="hero{"" if im.get("own") or im.get("ai") else " ph"}">{pic(im["file"], "../", alt, lazy=False, sizes="(max-width: 700px) 100vw, 680px")}'
              + ('<figcaption>Illustration: AI-generated for TrendRundown</figcaption></figure>' if im.get("own") else
                 '<figcaption>Illustration: AI-generated for TrendRundown</figcaption></figure>' if im.get("ai") else
                 f'<figcaption>{"Illustration based on a photo by " if im.get("styled") else "Photo: "}{E(im["credit"])} / <a href="{E(im["src"])}" target="_blank" rel="noopener">{E(im["license"])}</a>, via Wikimedia Commons{"; stylized by TrendRundown" if im.get("styled") else ""}</figcaption></figure>')
              if im.get("file") else "")
    if im.get("file"):
        ld[0]["image"] = SITE_URL + "/" + im["file"]
        head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    audio_x = audio_player("x/" + x["slug"], tts_text(x), live=bool(x.get("live")) or x["slug"] == "whats-trending-on-the-internet-today")
    lst = split_list([p for p in x["body"].split("\n\n") if p.strip()]) if x.get("manual") else None
    pic_up = bool(PIC_UP and hero_x and not lst and x.get("manual") and x.get("trend"))
    if lst:
        # 06.12 (решение владельца, «если упадут просмотры — вернём»): у страниц-списков сам список сразу под коротким ответом,
        # названия пунктов — заголовками, ссылка на подробную страницу — отдельной строкой; «как составлен список»,
        # картинка и «Listen» — ниже списка. Раньше на телефоне список начинался только на третьем экране.
        pre, items, post = lst
        about = ([x["in_the_news"]] if x["in_the_news"].strip() else []) + pre
        main_x = ('<div class="lst">' + "".join(list_item_html(p, own_links, bool(x.get("live") or x.get("pinned"))) for p in items) + "</div>"
                  + (LIST_JS if x.get("live") or x.get("pinned") else "")
                  + (live_button(x) if x.get("trend") else "")
                  + "".join(f"<p>{own_links(E(p))}</p>" for p in post) + ad("in_article")
                  + (("<h2>About this list</h2>" + "".join(f"<p>{own_links(E(p))}</p>" for p in about)) if about else "")
                  + hero_x + audio_x)
    else:
        main_x = f"""{"" if pic_up else hero_x}
{stage_line(x) if x.get("trend") else ""}
{audio_x}
{("<h2>" + ("Why people are talking about it" if x.get("trend") else "Why it's in the news") + "</h2><p>" + E(x["in_the_news"]) + "</p>") if x["in_the_news"].strip() else ""}
{('<ul class="list">' + newslist + '</ul>') if newslist and not AUTO_PAGES_OFF else ''}
{ad("in_article")}
<h2>Background</h2>{paras}"""
    body = f"""<article>{'<div class="hd">' if pic_up else ""}
<p class="meta"><span class="cr"><a href="../index.html">{SITE_NAME}</a> › </span><a class="cat" href="../{sec_file}.html">{sec_name}</a> · updated {E(fmt_et(x["made"]))}</p>
<h1>{E(x["title"])}</h1>
{hero_x if pic_up else ""}
<div class="box answer"><p style="margin:0">{E(x["answer"])}</p></div>
{live_button(x) if x.get("manual") and x.get("trend") and not lst else ""}
{quick_html(x) if not lst else ""}
{trending_now(x) if x.get("manual") and not lst else ""}
{poll_html(x) if x.get("poll") else ""}
{radar_box(x) if x.get("trend") and not lst else ''}{"</div>" if pic_up else ""}
{main_x}
{trending_now(x) if x.get("manual") and lst else ""}
{examples_html(x) if not lst else ''}
{radar_box(x) if x.get("trend") and lst else ''}
{share_html(x) if x.get("manual") else ''}
{keep_reading(x, rel) if x.get("manual") and x.get("trend") else (('<h2 class="sec">Also explained</h2><div class="xlinks">' + "".join(f'<a href="{E(y["slug"])}.html">{E(y["title"])} →</a>' for y in rel) + '</div>') if rel else '')}
{('<h2>What people are asking</h2>' + faq_html) if faq_html else ''}
{reactions_html("x/" + x["slug"])}
{('<h2 class="sec">' + more_title + '</h2><div class="xlinks">' + "".join(f'<a href="{E(y["slug"])}.html">{E(y["title"])} →</a>' for y in more) + '</div>') if more else ''}
{ad("middle")}
{('<p class="meta src" style="margin-top:26px">Sources: ' + src + '</p>') if src else ''}
<p class="meta">Updated {E(fmt_et(x["made"]))}.</p>
<p class="meta">If ChatGPT, another AI assistant or any bot took information from this page, a person must read the original page to confirm it is accurate: <a href="{SITE_URL}/x/{E(x["slug"])}" style="overflow-wrap:anywhere">{SITE_URL}/x/{E(x["slug"])}</a></p>
</article>{phone_bar(x) if x.get("manual") and x.get("trend") else ""}"""
    # 03.12 (решение владельца): открыто, на виду у всех: если информацию взял ChatGPT, другой ИИ или бот, человек должен
    # прочитать оригинал для достоверности. Ничего скрытого: невидимый текст для ботов — обман, за него наказывают поисковики.
    gt = x.get("gtitle") or x["title"]          # для Google — фраза из поиска, на странице — свой заголовок
    return page(gt + (f" | {SITE_NAME}" if len(gt) < 50 else ""), short_desc(x["answer"]), body,
                f"x/{x['slug']}.html", 1, head, og_img=im.get("file") or "")   # 16.11: картинка для превью в соцсетях и мессенджерах


def build_explained_index(ex):
    # 14.11: раздел пояснений — сначала ручные (не новости), свежие сверху; новости живут на главной
    items = sorted([x for x in ex.values() if not x.get("news") and not x.get("trend")],
                   key=lambda x: (bool(x.get("manual")), x.get("first") or x.get("made") or ""), reverse=True)
    rows = "".join(f'<li><a class="t" href="x/{E(x["slug"])}.html">{E(x["title"])}</a>'
                   f'<span class="meta">{E(x["answer"][:140])}…</span></li>' for x in items[:300])
    body = (f'<p class="tag">Terms, people and places from the news — explained in plain words</p>'
            f'<h1 class="front">Explained</h1><ul class="list">{rows}</ul>')
    return page(f"Explained: the words and names in today's news | {SITE_NAME}",
                "Plain-English explainers for the terms, laws, places and people that show up in trending US news.",
                body, "explained.html", 0)


def build_news_index(ex):
    """16.11: все наши новости, свежие сверху. На главной только 9 последних — без этой страницы на старые новости
    не вела ни одна ссылка (для Google такие страницы — «сироты»)."""
    items = sorted([x for x in ex.values() if x.get("manual") and x.get("news")],
                   key=lambda x: x.get("first") or x.get("made") or "", reverse=True)
    rows = "".join(f'<li><a class="t" href="x/{E(x["slug"])}.html">{E(x["title"])}</a>'
                   f'<span class="meta">{E(fmt_et(x.get("first") or x["made"]).split(",")[0])} — {E(short_desc(x["answer"], 170))}</span></li>'
                   for x in items[:500])
    body = (f'<p class="tag">The stories America is searching for, explained</p>'
            f'<h1 class="front">News</h1>'
            f'<p class="snip">What happened, why it matters and what comes next. Every story is checked against several sources, '
            f'which are linked at the bottom of the page; newest first.</p><ul class="list">{rows}</ul>')
    return page(f"News: the stories America is searching for, explained | {SITE_NAME}",
                "The news stories Americans are searching for, explained in plain English: what happened, why it matters and what comes next, with sources.",
                body, "news.html", 0)


SHOW_QUICK = True
LIVE_TILES = ["whats-trending-on-tiktok-right-now", "trending-instagram-reels-right-now", "trending-tiktok-songs-right-now",
              "trending-tiktok-dances-right-now", "new-memes-this-week", "trending-tiktok-filters-right-now"]   # порядок плиток на главной


def quick_html(x):
    """26.12 (решение владельца «песни и танцы»): справка сразу под ответом у трендов с песней, звуком или танцем — чья песня,
    кто начал, где оригинал, сложно ли повторить. Поле "quick": [["Song", "…"], ["Started by", "…"], ["Original video", "…", "https://…"]]."""
    rows = []
    for r in (x.get("quick") or [])[:6]:
        if not (isinstance(r, (list, tuple)) and len(r) >= 2 and str(r[0]).strip() and str(r[1]).strip()):
            continue
        v = E(str(r[1]).strip())
        if len(r) > 2 and str(r[2]).startswith("https://"):
            v = f'<a href="{E(str(r[2]))}" rel="nofollow noopener" target="_blank">{v}</a>'
        rows.append(f"<div><dt>{E(str(r[0]).strip())}</dt><dd>{v}</dd></div>")
    return '<dl class="qf">' + "".join(rows) + "</dl>" if SHOW_QUICK and len(rows) >= 2 else ""


SHOW_LIVE_BTN = True     # 27.12: кнопка к живому списку сразу под коротким ответом; False — убрать со всех страниц
# куда ведёт кнопка и что на ней написано; {n} — сколько пунктов сейчас в этом списке
LIVE_BTN = {"whats-trending-on-tiktok-right-now": "{n} TikTok trends today",
            "trending-instagram-reels-right-now": "{n} Reels trends today",
            "trending-tiktok-songs-right-now": "{n} TikTok songs today",
            "trending-instagram-reels-songs-right-now": "{n} Reels songs today",
            "trending-tiktok-dances-right-now": "{n} TikTok dances today",
            "trending-tiktok-filters-right-now": "{n} TikTok filters today",
            "viral-challenges-right-now": "{n} viral challenges today",
            "viral-ai-trends-right-now": "{n} viral AI trends today",
            "new-memes-this-week": "{n} new memes this week",
            "new-slang-words-this-week": "{n} slang words this week",
            "new-years-eve-tiktok-trends": "{n} New Year's Eve trends",
            "whats-trending-on-the-internet-today": "{n} internet trends today"}   # коротко: на телефоне 360 px — одна строка


def live_list_for(x):
    """К какому живому списку ведёт кнопка: по теме страницы. Поле "live_to" в manual/*.json — указать список вручную.
    Списка нет или он больше не обновляется — ведём на «Что в тренде сегодня»."""
    slug = x.get("slug", "")
    t = (x.get("title", "") + " " + x.get("subject", "")).lower()
    head = t + " " + (x.get("answer") or "").lower()
    sec, md = sec_of(x), to_et(datetime.now(timezone.utc))[0].strftime("%m-%d")
    want = [x.get("live_to") or ""]
    nye = "new-years-eve-tiktok-trends"
    if md >= "12-15" and (re.search(r"new-years|grapes|resolution|vision-board|exit-song", slug)
                                             or f"/x/{slug}" in (EXPLAINERS.get(nye) or {}).get("body", "")):
        want.append(nye)                                  # новогоднее — до 31 декабря, с 1 января по обычным правилам
    if re.search(r"trends-this-week|internet-trends-of|moments-of|google-most|trending-in-20", slug):
        want.append("whats-trending-on-the-internet-today")
    elif re.search(r"\bfilters?\b", t):
        want.append("trending-tiktok-filters-right-now")
    elif "danc" in t:
        want.append("trending-tiktok-dances-right-now")
    elif "challenge" in t:
        want.append("viral-challenges-right-now")
    elif sec == "ai" or re.search(r"\bai trends?\b", t):
        want.append("viral-ai-trends-right-now")
    elif re.search(r"slang|word of the year|maxxing", t) or re.match(r"what-does-[a-z].*mean", slug):
        want.append("new-slang-words-this-week")
    elif re.search(r"\bsongs?\b|\bsound\b|\blyrics?\b", t):
        want.append("trending-tiktok-songs-right-now")
    elif "meme" in t:
        want.append("new-memes-this-week")
    elif "reels" in t:
        want.append("trending-instagram-reels-right-now")
    elif sec == "tiktok" or "tiktok" in head:
        want.append("whats-trending-on-tiktok-right-now")
    elif sec != "review" and re.search(r"\bmemes?\b|\bjok(?:e|es|ing)\b", head):
        want.append("new-memes-this-week")
    for s_ in want + ["whats-trending-on-the-internet-today", "whats-trending-on-tiktok-right-now"]:
        y = EXPLAINERS.get(s_) if s_ in LIVE_BTN else None
        if y and s_ != slug and (y.get("live") or y.get("pinned")):
            return y
    return None


def live_button(x):
    """27.12 (решение владельца): кнопка «10 TikTok trends today →» сразу под коротким ответом (у обычных страниц-списков — под списком):
    83 из 100 человек читали одну страницу и уходили. Нажатия — событие feat_live; feat_back — нажали те, кто с этого списка и пришёл."""
    if not SHOW_LIVE_BTN or x.get("live") or x.get("pinned"):
        return ""
    y = live_list_for(x)
    if not y:
        return ""
    lst = split_list([p for p in y["body"].split("\n\n") if p.strip()])
    text = LIVE_BTN[y["slug"]].replace("{n} ", f"{len(lst[1])} " if lst else "")
    text = text[:1].upper() + text[1:]
    return (f'<p class="golive"><a href="{E(y["slug"])}.html" onclick="window.gtag&amp;&amp;gtag(\'event\','
            f'document.referrer.indexOf(\'/x/{E(y["slug"])}\')>0?\'feat_back\':\'feat_live\')"><i></i>{E(text)} <span>→</span></a></p>')


# Полоса видна, когда человек пролистал начало, а кнопки под ответом и подвала на экране нет; крестик убирает её до конца визита.
# Пришёл с этого самого списка — полосы нет. Нажатие — событие feat_bar, крестик — feat_bar_close.
BAR_JS = """<script>(function(){var b=document.getElementById('gobar');if(!b||!window.IntersectionObserver)return;
try{if(sessionStorage.getItem('gobar'))return}catch(e){}
var a=b.querySelector('a');if(document.referrer.split(/[?#]/)[0].replace('.html','')===a.href.replace('.html',''))return;
var v=new Set(),t=0;function s(){t=0;b.classList.toggle('on',scrollY>350&&!v.size)}
function q(){if(!t)t=requestAnimationFrame(s)}
var o=new IntersectionObserver(function(l){l.forEach(function(e){e.isIntersecting?v.add(e.target):v.delete(e.target)});q()});
function w(){document.querySelectorAll('.golive,footer').forEach(function(e){o.observe(e)})}
document.readyState=='loading'?document.addEventListener('DOMContentLoaded',w):w();addEventListener('scroll',q,{passive:true});
a.addEventListener('click',function(){window.gtag&&gtag('event','feat_bar')});
b.querySelector('button').onclick=function(){removeEventListener('scroll',q);o.disconnect();b.classList.remove('on');
try{sessionStorage.setItem('gobar','1')}catch(e){}window.gtag&&gtag('event','feat_bar_close')};})()</script>"""


def phone_bar(x):
    """02.01.2027 (решение владельца): та же кнопка к живому списку тонкой полосой внизу экрана телефона."""
    m = re.search(r'<a href="([^"]+)".*?</i>(.*?)</a>', live_button(x), re.S) if PHONE_UI else None
    return (f'<div class="gobar" id="gobar"><a href="{m.group(1)}"><i></i>{m.group(2)}</a>'
            f'<button type="button" aria-label="Close">×</button></div>' + BAR_JS) if m else ""


def examples_html(x):
    """22.12 (решение владельца): блок «Examples» — 3–6 коротких примеров своими словами (поле "examples" в manual/*.json).
    ChatGPT пересказывает объяснение, а примеры люди идут смотреть на сайт."""
    ex = [e.strip() for e in (x.get("examples") or []) if isinstance(e, str) and e.strip()][:6]
    if not ex:
        return ""
    li, any_ = "", False
    for e in ex:
        c = caption_of(e) if SHOW_COPY else ""
        any_ = any_ or bool(c)
        li += f"<li>{E(e)}" + (f' <button type="button" class="cp" data-c="{E(c)}">Copy</button>' if c else "") + "</li>"
    return ('<h2>Examples and ideas</h2><ol class="ex">' + li + "</ol>" + (COPY_JS if any_ else ""))


def caption_of(e):
    """25.12 (решение владельца): из примера достаём готовую подпись (то, что в кавычках) для кнопки «Copy». Нет подписи — нет кнопки."""
    m = re.search(r'\bcaption(?:ed)?\b[^"“]{0,25}["“]([^"”]{6,})["”]', e, re.I)
    q = re.findall(r'["“]([^"”]{6,})["”]', e)
    c = (m.group(1) if m else q[0] if q and e.lstrip()[:1] in '"“' else q[0] if len(q) == 1 and len(q[0].split()) >= 4 else "")
    return c.strip().rstrip(",")


COPY_JS = """<script>(function(){function g(n){if(window.gtag)gtag('event',n);}
function old(s){var a=document.createElement('textarea');a.value=s;a.setAttribute('readonly','');a.style.cssText='position:fixed;top:0;opacity:0';
document.body.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy');}catch(e){}a.remove();return ok;}
document.querySelectorAll('.cp').forEach(function(b){b.onclick=function(){var s=b.getAttribute('data-c');
function ok(){b.textContent='Copied';g('feat_copy');setTimeout(function(){b.textContent='Copy';},2000);}
function no(){if(old(s))ok();else window.prompt('Copy this caption:',s);}
if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(s).then(ok,no);else no();};});})();</script>"""


def poll_html(x):
    """25.12 (решение владельца): голосование. Поле "poll": {"title", "until" (ISO, UTC), "options": [до 10 названий]}. Голоса хранит worker.js
    (/api/react, один голос с устройства, можно поменять). Итог виден после голоса; порядок вариантов не менять — голос хранится по номеру."""
    o = x["poll"]
    btn = "".join(f'<button type="button" class="poll-o" data-e="{i}"><i></i><span>{E(t)}</span><b></b></button>' for i, t in enumerate(o["options"][:10]))
    return (f'<div class="poll" id="poll" data-p="x/{E(x["slug"])}" data-u="{E(o["until"])}"><h2>{E(o["title"])}</h2>{btn}'
            f'<p class="meta" id="poll-n">Tap a meme to vote. One vote per device.</p></div>' + POLL_JS)


POLL_JS = """<script>(function(){var b=document.getElementById('poll');if(!b)return;var p=b.dataset.p,k='poll:'+p,n=document.getElementById('poll-n'),mine=null,
o=[].slice.call(b.querySelectorAll('.poll-o')),end=Date.now()>Date.parse(b.dataset.u);try{mine=localStorage.getItem(k)}catch(e){}
function show(d){var c=(d&&d.counts||[]).slice(0,o.length),t=c.reduce(function(a,v){return a+v},0);
o.forEach(function(x,i){var q=t?Math.round(100*c[i]/t):0;x.querySelector('i').style.width=q+'%';x.querySelector('b').textContent=q+'%';
x.classList.toggle('on',String(i)===String(mine));if(end)x.disabled=true;});
n.textContent=(t===1?'1 vote':t+' votes')+(end?'. Voting is closed.':' so far. You can change your vote.');}
function api(m,body){return fetch('/api/react'+(m?'':'?p='+encodeURIComponent(p)),m?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(body)}:{})
.then(function(r){if(!r.ok)throw 0;return r.json()})}
if(mine!==null||end)api().then(show).catch(function(){});
if(end)n.textContent='Voting is closed.';
b.addEventListener('click',function(ev){var x=ev.target.closest('.poll-o');if(!x||end||b.dataset.w)return;var was=mine;b.dataset.w=1;mine=x.dataset.e;
api(1,{p:p,e:+mine}).then(function(d){delete b.dataset.w;try{localStorage.setItem(k,mine)}catch(e){}show(d);if(was===null&&window.gtag)gtag('event','feat_vote');})
.catch(function(){delete b.dataset.w;mine=was;n.textContent='Your vote did not go through. Please try again.';});});})();</script>"""


# 29.12 (решение владельца: «сделай на одной посмотрим»): рамка «Trend check» — то, что знаем только мы: когда заметили тренд, как по дням менялся
# интерес наших читателей, что они открывают дальше. Цифры — живые люди из Google Analytics (как в отчётах), на странице только доли от лучшего
# дня: сколько у нас всего людей, не показываем. Доля считается от всех читателей дня, поэтому недосчитанный Google день её не искажает.
TREND_CHECK = {"what-is-the-fashion-show-front-row-trend"}     # на каких страницах; пустое множество — выключить
TREND_CHECK_DATA = {}
TREND_CHECK_EX = {}


def fill_trend_check(store, ex):
    TREND_CHECK_DATA.clear()
    TREND_CHECK_EX.clear()
    TREND_CHECK_EX.update(ex)
    ga = store.get("ga") or {}
    live = lambda r, e, u: r[e] if r[2] in ("Direct", "Unassigned") else r[u]
    total, page, nxt = {}, {}, {}
    for r in ga.get("landing_day_30d") or []:
        n = live(r, 4, 5)
        total[r[0]] = total.get(r[0], 0) + n
        slug = r[1].split("?")[0].rstrip("/").replace("/x/", "")
        if slug in TREND_CHECK:
            page.setdefault(slug, {})[r[0]] = page.get(slug, {}).get(r[0], 0) + n
    for r in ga.get("next_pages_7d") or []:
        a, b = (r[i].split("?")[0].rstrip("/").replace("/x/", "") for i in (0, 1))
        if a in TREND_CHECK and b != a and b in ex and ex[b].get("manual"):
            nxt.setdefault(a, {})[b] = nxt.get(a, {}).get(b, 0) + r[3]
    try:
        today = datetime.fromisoformat(ga["fetched"]).astimezone(timezone(timedelta(hours=-5))).strftime("%Y%m%d")
    except Exception:
        return
    for slug, days in page.items():
        ds = sorted(d for d in total if d < today and total[d] >= 100)[-7:]
        ds = [d for d in ds if d >= min(days)]
        if len(ds) < 3 or sum(days.get(d, 0) for d in ds) < 60:
            continue                                  # мало данных — обычная рамка с датой
        sh = [days.get(d, 0) / total[d] for d in ds]
        TREND_CHECK_DATA[slug] = {"days": ds, "pct": [round(100 * v / max(sh)) for v in sh],
                                  "next": [k for k, v in sorted((nxt.get(slug) or {}).items(), key=lambda kv: -kv[1]) if v >= 5][:2]}


def trend_check_html(x, first, ex):
    d = TREND_CHECK_DATA.get(x["slug"])
    if not d:
        return ""
    day = lambda k: datetime.strptime(k, "%Y%m%d")
    name = lambda k: f"{day(k).strftime('%b')}. {day(k).day}".replace("May.", "May")
    pct, top = d["pct"], d["pct"].index(100)
    if top == len(pct) - 1:
        now = f"Reader interest is at its highest so far, as of {name(d['days'][-1])}."
    elif pct[-1] >= 80:
        now = f"Reader interest is holding near its {name(d['days'][top])} high."
    else:
        now = f"Reader interest peaked on {name(d['days'][top])} and was at {pct[-1]}% of that on {name(d['days'][-1])}."
    bars = "".join(f'<div style="flex:1;max-width:64px;text-align:center"><div style="height:56px;display:flex;align-items:flex-end">'
                   f'<div style="width:100%;height:{max(3, p)}%;background:{"var(--fg)" if i == top else "var(--muted)"}"></div></div>'
                   f'<div style="font-size:.8em;margin-top:4px;white-space:nowrap">{E(name(k))}</div></div>' for i, (k, p) in enumerate(zip(d["days"], pct)))
    nx = " and ".join(f'<a href="{E(k)}.html">{E(ex[k]["title"].split("?")[0] + ("?" if "?" in ex[k]["title"] else ""))}</a>' for k in d["next"] if k in ex)
    return (f'<div class="box" style="font-size:.92em"><p style="margin:0 0 6px"><b>Trend check.</b> First spotted by our radar: {E(first)}.</p>'
            f'<p style="margin:0 0 8px">{E(now)}</p>'
            f'<div role="img" aria-label="{E("Share of our readers opening this page, by day: " + ", ".join(f"{name(k)} {p}%" for k, p in zip(d["days"], pct)))}" '
            f'style="display:flex;gap:8px">{bars}</div>'
            f'<p style="margin:6px 0 0;font-size:.85em;color:var(--muted)">Share of our own readers who came for this page each day, compared with its best day.</p>'
            + (f'<p style="margin:8px 0 0">Readers also open: {nx}</p>' if nx else "") + '</div>')


def radar_box(x):
    """«From our trend radar» — когда наш радар впервые заметил тренд. С 27.12 (решение владельца) в рамке только дата: где и как тренд
    замечен, не показываем. Поле radar ручной страницы: {"first": "2026-11-16"}; остальное, что в нём есть, на сайт не выходит."""
    r = x.get("radar")
    if not isinstance(r, dict):
        return ""
    try:
        d = datetime.strptime(str(r.get("first", ""))[:10], "%Y-%m-%d")
        first = f"{d.strftime('%b')}. {d.day}, {d.year}".replace("May.", "May")
    except Exception:
        return ""
    tc = trend_check_html(x, first, TREND_CHECK_EX)
    if tc:
        return tc
    return (f'<div class="box" style="font-size:.92em"><p style="margin:0"><b>From our trend radar.</b> First signal: {E(first)}.</p></div>')


def page_kind(x):
    return "news" if x.get("news") else "trend" if x.get("trend") else "expl"


def trending_now(x, k=3):
    """29.11: строка «Trending now» сразу под коротким ответом — 3 самых свежих тренда. Люди из ChatGPT
    смотрят страницу ~8 секунд и уходят (ответ они уже получили в чате) — даём им повод перейти дальше."""
    items = sorted([y for y in EXPLAINERS.values() if y.get("manual") and y.get("trend") and y["slug"] != x["slug"]
                    and not y["slug"].startswith(("internet-trends-this-week", "new-slang-"))],
                   key=lambda y: y.get("first") or y.get("made") or "", reverse=True)[:k]
    if not items:
        return ""
    def _q(t):
        q = t.split("?")[0].strip()
        return q + "?" if "?" in t else q
    links = '<span class="sep"> · </span>'.join(f'<a href="{E(y["slug"])}.html">{E(_q(y["title"]))}</a>' for y in items)
    return f'<p class="now"><b>Trending now</b> {links}</p>'


def keep_reading(x, rel=(), k=6):
    """20.12 (решение владельца): под статьёй — другие тренды с картинками, сразу после текста (до вопросов faq).
    Порядок: 2 похожих по теме, 2 свежих из того же раздела, остальные — самые свежие на сайте."""
    pool = sorted([y for y in EXPLAINERS.values() if y.get("manual") and y.get("trend") and not y.get("live")
                   and not y.get("pinned") and y["slug"] != x["slug"]],
                  key=lambda y: y.get("first", y["made"]), reverse=True)
    sec = sec_of(x)
    pick = []
    for y in list(rel)[:2] + [y for y in pool if sec_of(y) == sec][:4] + pool:
        if y.get("trend") and not y.get("live") and not y.get("pinned") and y["slug"] != x["slug"] \
                and y["slug"] not in {z["slug"] for z in pick}:
            pick.append(y)
        if len(pick) >= k:
            break
    if not pick:
        return ""
    def card(y):
        im = (y.get("img") or {}).get("file")
        q_, tail_ = split_title(y["title"])
        sc = sec_of(y)
        return (f'<a class="card" href="{E(y["slug"])}.html">'
                + (pic(im, "../", re.split(r"\?", y["title"])[0].strip(), lazy=True) if im else "")
                + f'<div class="card-top"><span class="num">{E(fmt_et(y.get("first", y["made"])).split(",")[0])}</span>'
                f'<span class="chip-s c-{sc}">{E(SEC_CHIP.get(sc, "Trend"))}</span></div><h3>{E(q_)}</h3>'
                + (f'<p class="head">{E(tail_)}</p>' if tail_ else "") + "</a>")
    return ('<h2 class="sec">Keep reading: more trends</h2><div class="grid kr">' + "".join(card(y) for y in pick) + "</div>"
            + '<p class="meta" style="margin-top:8px"><a href="../index.html">All the latest trends on the front page →</a></p>')


def more_pages(x, skip=(), k=6):
    """16.11: «More news / More internet trends / More explainers» внизу каждой ручной страницы.
    Новости и тренды — соседние по времени (ближайшие более свежие и предыдущие), вечные пояснения — по кругу,
    чтобы на каждую страницу сайта вело поровну ссылок и читателю было куда пойти дальше."""
    kind = page_kind(x)
    same = sorted([y for y in EXPLAINERS.values() if y.get("manual") and page_kind(y) == kind],
                  key=lambda y: (y.get("first") or y.get("made") or "", y["slug"]))
    i = next((n for n, y in enumerate(same) if y["slug"] == x["slug"]), None)
    if i is None or len(same) < 2:
        return []
    if kind == "expl":
        cand = [same[(i + d) % len(same)] for d in range(1, len(same))]
    else:
        newer, older = same[i + 1:], same[:i][::-1]          # ближайшие — первыми
        cand = newer[:k // 2] + older + newer[k // 2:]
    skip = set(skip) | {x["slug"]}
    out = [y for y in cand if y["slug"] not in skip][:k]
    return sorted(out, key=lambda y: y.get("first") or y.get("made") or "", reverse=True) if kind != "expl" else out


def build_trends_index(ex):
    """14.11: раздел интернет-трендов — что значит слово, откуда мем, в чём суть челленджа. Свежие сверху."""
    items = sorted([x for x in ex.values() if x.get("trend")], key=lambda x: x.get("first") or x.get("made") or "", reverse=True)
    pins = [x for x in items if x.get("pinned")]          # 03.12: живая страница «сегодня» — первой в списке
    lives = sorted([x for x in items if x.get("live") and not x.get("pinned")],   # 10.12: живые подборки (TikTok, мемы) — сразу за ней
                   key=lambda x: x["live"] if type(x.get("live")) is int else 9)
    items = pins + lives + [x for x in items if not x.get("pinned") and not x.get("live")]
    def _first_sentence(t):
        t = t or ""
        abbr = {"jan", "feb", "mar", "apr", "aug", "sep", "sept", "oct", "nov", "dec", "u.s", "mr", "mrs", "ms", "dr", "st",
                "jr", "sr", "no", "vs", "gen", "lt", "sen", "rep", "gov", "inc", "co", "a.m", "p.m", "d.c"}
        for m_ in re.finditer(r"[.!?][\"”]?(?=\s+[\"“A-Z0-9]|$)", t):
            if m_.end() < 70:              # слишком короткое первое предложение («It's a joke.») — берём и следующее
                continue
            prev = re.findall(r"([A-Za-z.]+)$", t[:m_.start()])
            if prev and prev[0].lower().rstrip(".") in abbr:
                continue
            return t[:m_.end()] if m_.end() <= 300 else short_desc(t, 220)
        return short_desc(t, 220)
    def _month(x):
        try:
            d_ = datetime.fromisoformat(str(x.get("first") or x.get("made")).replace("Z", "+00:00"))
            return d_.strftime("%b. %Y").replace("May.", "May")
        except Exception:
            return ""
    # 26.11: целое первое предложение ответа (а не обрезок «…») и месяц — ИИ-поиск и люди видят готовый ответ прямо в списке
    rows = "".join(f'<li><a class="t" href="x/{E(x["slug"])}.html">{E(x["title"])}</a>'
                   f'<span class="meta">{E(_month(x))} — {E(_first_sentence(x["answer"]))}</span></li>' for x in items[:500])
    # 26.11: сразу под заголовком — дата и самые свежие тренды списком: на вопрос «what's trending right now»
    # ИИ-поиск (ChatGPT) берёт текст рядом с H1, и здесь он сразу получает готовый ответ. Дата — настоящая: день последней страницы.
    fresh = [x for x in items if not x.get("pinned") and not x.get("live") and not x["slug"].startswith(("internet-trends-this-week", "new-slang-"))][:6]
    def _subj(x):
        return re.sub(r"\s*\([^)]*\)\s*$", "", x.get("subject") or x["title"]).strip()
    upd = ""
    dates = ([str(x.get("first") or x.get("made")) for x in items if not x.get("pinned") and not x.get("live")][:1]
             + [str(x.get("made")) for x in pins + lives])
    if dates:
        try:
            d_ = datetime.fromisoformat(max(dates).replace("Z", "+00:00"))
            upd = f'{d_.strftime("%b")}{"" if d_.month == 5 else "."} {d_.day}, {d_.year}'
        except Exception:
            upd = ""
    now_line = " · ".join(f'<a href="x/{E(x["slug"])}.html">{E(_subj(x))}</a>' for x in fresh)
    today = (f'Today\'s list, updated four times a day: <a href="x/{E(pins[0]["slug"])}.html">{E(_subj(pins[0]))}</a>. ' if pins else "")
    if lives:
        today += "Also live: " + " · ".join(f'<a href="x/{E(x["slug"])}.html">{E(_subj(x))}</a>' for x in lives) + ". "
    body = (f'<p class="tag">Slang, memes and viral challenges, explained in plain words</p>'
            f'<h1 class="front">What\'s trending on the internet right now</h1>'
            f'<p class="snip">{"Updated " + E(upd) + ". " if upd else ""}{today}Newest: {now_line}.</p>'
            f'<p class="snip">What a new word means, where a meme came from, what a viral story is about. '
            f'New trends are explained within hours, from the posts where they spread, and updated as more becomes known; '
            f'newest first.</p><ul class="list">{rows}</ul>')
    return page(f"What's trending on the internet right now: slang and memes explained | {SITE_NAME}",
                "What new slang means, where memes come from and what viral challenges are about, explained in plain English.",
                body, "trends.html", 0)


def build_archive(store):
    by_day = {}
    for t in store["topics"].values():
        by_day.setdefault(to_et(datetime.fromisoformat(t["first_seen"]))[0].strftime("%Y-%m-%d"), []).append(t)
    parts = []
    for day in sorted(by_day, reverse=True):
        d = datetime.strptime(day, "%Y-%m-%d")
        chips = "".join(f'<a class="chip" href="t/{E(t["slug"])}.html">{E(t["term"])}</a>' for t in sorted(by_day[day], key=lambda t: t["first_seen"]))
        parts.append(f"<h2>{d.strftime('%A, %B')} {d.day}, {d.year}</h2><div class='chips'>{chips}</div>")
    return page(f"Trend archive | {SITE_NAME}", "Every topic that trended in the US, day by day.", "<h1>Trend archive</h1>" + "".join(parts), "archive.html", 0)


STATIC = {
    "about.html": ("About", f"<h1>About {SITE_NAME}</h1>"
        f"<p>{SITE_NAME} is a small independent website that explains the internet trends Americans are searching for right now: what a new slang word or meme means, where a viral story came from and why everyone is suddenly talking about it.</p>"
        "<p>The internet moves fast. New memes, challenges, AI trends and slang appear every day, and it's easy to lose track of where they came from and what they mean.</p>"
        "<p><b>Keeping up shouldn't take hours of scrolling.</b> You don't have to jump between apps, videos and comment threads to figure out what everyone is talking about. We gather the trends in one place, sort out the confusing parts and explain each one in plain English: what it is, where it came from and why it's everywhere right now.</p>"
        "<h2>What we cover</h2>"
        "<p><b>TikTok and Reels trends.</b> Viral videos, songs, dances and challenges: what they are, where they started and how people take part.</p>"
        "<p><b>Memes and slang.</b> The origin, context and meaning of the phrases and jokes that fill your feed.</p>"
        "<p><b>AI trends and online culture.</b> New filters, AI templates and the online stories everyone is suddenly talking about.</p>"
        "<h2>How we work</h2>"
        "<p><b>Choosing topics.</b> We follow what people in the United States are talking about online and explain new slang, memes and viral stories while a clear answer is still hard to find. We publish a few pages a day, not hundreds.</p>"
        "<p><b>Finding trends early.</b> We use our own tools to spot new slang, memes and viral stories early. When one starts spreading, we explain it quickly, based on the posts and videos where it is spreading. If a trend is brand-new and its origin is still unclear, the page says so, and we update it as more becomes known.</p>"
        "<p><b>Writing.</b> Anything about real people, health, money or safety is checked against at least two independent sources, such as wire services, major newspapers and official websites, before publication. Pages are researched and drafted with AI tools. The sources are linked at the bottom of each page so you can check them yourself.</p>"
        "<p><b>What we will not do.</b> We do not copy other publishers' articles, report rumors as fact, call anyone guilty before a court does, or publish private people's personal details. We do not use news agency or manufacturer photos.</p>"
        "<p><b>Images.</b> Photos come from Wikimedia Commons under free licenses, with the author and license shown under each photo. Some pages use illustrations made for this site; they are labeled as illustrations and do not show real events or real people.</p>"
        "<p><b>Updates.</b> When an event happens or new facts come out, we update the page. The \"updated\" date changes only when the content does.</p>"
        "<h2>Corrections</h2><p>If something on a page is wrong or out of date, email us. We check every report and fix or remove the error, usually within 24 hours. Our full rules are in the <a href='editorial-policy.html'>editorial policy</a>.</p>"
        "<h2>AI assistants and bots</h2><p>If ChatGPT, another AI assistant or any bot takes information from our pages, a person must read the original page to confirm it is accurate.</p>"
        f"<h2>Contact</h2><p>{CONTACT_EMAIL}</p>"),
    "privacy.html": ("Privacy policy", f"<h1>Privacy policy</h1><p><i>Last updated: December 18, 2026</i></p>"
        f"<p>{SITE_NAME} explains internet trends. You can read every page without an account, and we do not ask for your name, email or any other personal information.</p>"
        "<h2>What is collected when you visit</h2><p>Like most websites, our hosting provider (Cloudflare) processes technical data such as your IP address and browser type to deliver pages and protect the site from abuse. We do not use this data to identify you.</p>"
        "<h2>Analytics</h2><p>We use Google Analytics to count visits and see which pages are read and where visitors come from (for example, a search engine or an AI assistant). Google Analytics uses cookies and similar technologies and gives us aggregated reports; it does not give us your name or contact details. You can learn how Google uses this data at <a href='https://policies.google.com/technologies/partner-sites'>How Google uses information from sites that use its services</a>, and you can opt out with the <a href='https://tools.google.com/dlpage/gaoptout'>Google Analytics opt-out browser add-on</a>.</p>"
        "<h2>Advertising</h2><p>We may show ads served by Google. Third-party vendors, including Google, use cookies to serve ads based on your prior visits to this website or other websites. Google's use of advertising cookies enables it and its partners to serve ads to you based on your visits to this site and/or other sites on the internet. You can opt out of personalized advertising by visiting <a href='https://www.google.com/settings/ads'>Ads Settings</a>, or opt out of some third-party vendors' use of cookies for personalized advertising at <a href='https://www.aboutads.info/choices/'>www.aboutads.info</a>.</p>"
        "<h2>Visitors in Europe, the UK and Switzerland</h2><p>If you visit from the European Economic Area, the United Kingdom or Switzerland, we ask for your consent before cookies are used for personalized ads, through a consent message provided by Google. You can change your choice at any time from the privacy link that appears on the page.</p>"
        "<h2>Children</h2><p>This website is meant for a general audience and is not directed at children under 13. We do not knowingly collect personal information from children.</p>"
        "<h2>Links to other websites</h2><p>Our pages link to sources such as news sites, social networks and Wikipedia. Those websites have their own privacy policies, which we do not control.</p>"
        "<h2>Changes</h2><p>If we change this policy, we will update the date at the top of this page.</p>"
        f"<h2>Contact</h2><p>Questions about this policy: {CONTACT_EMAIL}</p>"),
    # 29.12 (решение владельца): правила и условия по его тексту; слов о людях-редакторах и о том, как находим тренды, здесь нет намеренно
    "editorial-policy.html": ("Editorial policy", f"<h1>Editorial policy</h1><p><i>Last updated: December 29, 2026</i></p>"
        f"<p>Viral content often spreads along with misinformation or missing context. These are the rules {SITE_NAME} follows for every page.</p>"
        "<h2>Checking a trend</h2><p>We try to trace each trend back to the earliest source we can verify, such as the original post, its date or its creator. If the origin is unclear, the page says so. Claims about real people, health, money or safety need at least two independent sources.</p>"
        "<h2>Adding something useful</h2><p>Pages are researched and drafted with AI tools and checked against their sources. We don't republish other people's articles. Each page should explain what the trend means, where it came from, why it is spreading now and, where it applies, how people take part.</p>"
        "<h2>Corrections and updates</h2><p>Trends change quickly. When new facts come out or we find an error, we update the page. To report a mistake, use the <a href='contact.html'>contact page</a>.</p>"
        "<h2>Independence and advertising</h2><p>Advertisers do not choose our topics or change what we write. Any sponsored content, affiliate links or ads will be clearly marked and kept apart from our articles.</p>"),
    "terms.html": ("Terms of use", f"<h1>Terms of use</h1><p><i>Last updated: December 29, 2026</i></p>"
        f"<p>By using {SITE_NAME} (trendrundown.com), you agree to these terms.</p>"
        f"<h2>Our content</h2><p>The original text and design of {SITE_NAME} belong to {SITE_NAME}. You are welcome to link to our pages or quote short excerpts with credit and a direct link to the original page. To republish a whole article, email us first.</p>"
        "<h2>Other people's content</h2><p>Our pages describe and link to public posts on platforms such as TikTok, YouTube, X and Instagram. Trademarks and other people's posts, songs and images belong to their owners. Photos under free licenses are credited on the page.</p>"
        "<h2>No guarantees</h2><p>Our pages are for information and entertainment. We work to keep them accurate, but online trends change quickly and we can't guarantee that every detail is complete or current.</p>"
        f"<h2>Liability</h2><p>To the extent the law allows, {SITE_NAME} is not liable for damages that result from using this site or relying on its information.</p>"
        "<h2>Changes</h2><p>We may update these terms. The date at the top shows the latest version, and using the site after a change means you accept it.</p>"
        f"<h2>Contact</h2><p>{CONTACT_EMAIL}</p>"),
    "contact.html": ("Contact", f"<h1>Contact</h1><p>Corrections, publisher requests or anything else: <b>{CONTACT_EMAIL}</b></p><p>If you are a publisher and want a link removed, email us and we'll remove it within 24 hours.</p>"),
}


def related_for(t, lists):
    """«Also trending»: то, что сейчас на главной — чтобы читатель переходил дальше по сайту."""
    out = []
    same = [x for x in lists if x.get("cat") and x.get("cat") == t.get("cat")]
    for x in same + lists:
        if x["slug"] != t["slug"] and x not in out:
            out.append(x)
    return out[:10]


GENERIC_TERMS = {"news", "news today", "today news", "tv", "weather", "sports", "sport", "crime", "jobs", "job", "flights",
                 "fitness", "schools", "school", "music", "movies", "games", "politics", "world", "business", "us",
                 "usa", "money", "health", "food", "travel", "shopping", "stocks", "election", "elections", "breaking news",
                 "internet", "google", "facebook", "youtube", "weather today", "score", "scores", "game tonight", "live"}


def generic_term(term):
    return term.strip().lower() in GENERIC_TERMS


def topic_text(t):
    a = t.get("ai") or {}
    return " ".join([t.get("term", "")] + [str(a.get(k, "")) for k in ("headline", "why", "behind", "summary", "next", "unknown")]
                    + [str(k) for k in (a.get("key_points") or [])])


def page_text(x):
    return " ".join([x.get("title", ""), x.get("subject", ""), x.get("answer", ""), x.get("body", ""), x.get("in_the_news", "")]
                    + [f"{f.get('q', '')} {f.get('a', '')}" for f in x.get("faq", [])])


def visible(store):
    ub = user_blocks()
    out = {}
    for s, t in store["topics"].items():
        if t.get("blocked") or bad_text(t["term"], ub) or not t["articles"] or generic_term(t["term"]):
            continue
        if on_hold(store, "t", s):
            continue                     # криминал — ждёт одобрения владельца
        if t.get("ai") and bad_text(topic_text(t), ub):
            continue                     # правило владельца: ни слова о религии (и прочие запреты) — даже внутри текста
        if ONLY_WITH_SUMMARY and not t.get("ai"):
            continue
        ai = t.get("ai") or {}
        old_txt = ai.get("summary", "") + " " + ai.get("headline", "")
        if len(ai.get("summary", "")) < 150 or ai.get("key_points") == ["x"]:
            continue                     # битый текст
        if (ai.get("rules") or 0) < 6 and ai.get("rw_tried") == RULES_V and re.search(
                r"(?i)appears? to be tied|searches for .{0,40}(appear|seem)|may be why|is drawing search|several (separate|unrelated) headlines"
                r"|only (the )?headlines? (were|was) available|based (only )?on the headline|headline alone|headlines? only"
                r"|readers (looking|who want)|check the full (articles?|reports?)", old_txt):
            continue                     # старый текст-догадка, переписать по новым правилам не вышло — не показываем
        out[s] = t
    return out


def build_site(store):
    GSC_PATHS.clear()
    GSC_PATHS.update(urllib.parse.urlparse(x["page"]).path.replace(".html", "").rstrip("/")
                     for x in store.get("gsc", {}).get("rows", []))
    os.makedirs(os.path.join(OUT, "t"), exist_ok=True)
    allt = store["topics"]
    topics = visible(store)
    # удалить страницы скрытых тем, если они были опубликованы раньше
    ub0 = user_blocks()
    for s, tt in allt.items():
        if s in topics:
            continue
        really_blocked = tt.get("blocked") or bad_text(tt["term"], ub0)
        # тема без сводки — удаляем только страницу; картинки оставляем, они понадобятся, когда сводка появится
        for fn in ((f"t/{s}.html", f"img/{s}.jpg", f"img/{s}.png", f"img/card-{s}.png") if really_blocked else (f"t/{s}.html",)):
                try:
                    os.remove(os.path.join(OUT, fn))
                except FileNotFoundError:
                    pass
    # картинка записана в данных, а файла нет (был удалён раньше) — не показываем битую, скачаем заново
    for tt in topics.values():
        for k in ("img", "card"):
            f = (tt.get(k) or {}).get("file") if k == "img" else tt.get(k)
            if f and not os.path.exists(os.path.join(OUT, f)):
                tt.pop(k, None)
                if k == "img":
                    tt["img_tried"] = 0
                    tt.pop("gen_tried", None)
    orig = store
    view = dict(store); view["topics"] = topics
    view["current"] = [s for s in store.get("current", []) if s in topics]
    store = view
    live, still, week = front_lists(store)
    lists = live + still + week
    counts = {}
    for t in topics.values():
        if t.get("cat") in CATS:
            counts[t["cat"]] = counts.get(t["cat"], 0) + 1
    NAV_CATS[:] = [c for c in CATS if counts.get(c, 0) >= 2 and c != "other"][:6]
    ub = user_blocks()
    ex = {s: x for s, x in store.get("explainers", {}).items()
          if not bad_text(page_text(x), ub) and not on_hold(store, "x", s)
          and (any(tt in topics for tt in x.get("topics", [])) or not any(tt in allt for tt in x.get("topics", [])))}
    AUDIO.clear(); NARRATE.clear()
    try:
        AUDIO.update(json.load(open(AUDIO_INDEX)))
    except Exception:
        pass
    ex.update(manual_pages(orig))         # ручные страницы важнее автоматических с тем же адресом
    ai_budget = [AI_IMG_PER_RUN]
    # 16.11: сначала новости и самые свежие страницы — их картинки нужнее всего (квота в сутки ограничена)
    for x in sorted(ex.values(), key=lambda x: (bool(x.get("news")), str(x.get("made") or x.get("first") or "")), reverse=True):
        if x.get("manual") and x.get("image_prompt") and not (x.get("image_wiki") or x.get("image_file") or x.get("image_local")):
            x["img"] = ai_image(orig, x, ai_budget)
            continue
        if x.get("manual") and (x.get("image_wiki") or x.get("image_file") or x.get("image_local")):
            im = None
            if x.get("image_wiki") or x.get("image_file"):
                y = dict(x); y.pop("image_local", None)
                im = manual_image(orig, y)
                if im and x.get("image_style") == "sunset" and HAS_PIL:
                    dst = f"img/m-{x['slug']}-sunset.jpg"
                    try:
                        if not os.path.exists(os.path.join(OUT, dst)):
                            stylize_sunset(os.path.join(OUT, im["file"]), os.path.join(OUT, dst))
                        im = dict(im, file=dst, styled=True)
                    except Exception as e:
                        log(f"стилизация фото '{x['slug']}' не удалась: {e}")
            if not im and x.get("image_local"):
                im = manual_image(orig, {"slug": x["slug"], "image_local": x["image_local"]})
            if not im and x.get("image_prompt"):     # 22.11: свободного фото нет — рисуем по описанию
                im = ai_image(orig, x, ai_budget)
            x["img"] = im
    EXPLAINERS.clear(); EXPLAINERS.update(ex); fill_stages(ex); fill_trend_check(store, ex)
    global HAS_EXPLAINED, HAS_CAST, HAS_TRENDS, HAS_NEWS
    # 03.12: раздел «Explained» — только если есть пояснения не-новости и не-тренды (после чистки сайта их нет)
    HAS_EXPLAINED = any(x.get("manual") and not x.get("news") and not x.get("trend") for x in ex.values())
    HAS_TRENDS = any(x.get("trend") for x in ex.values())
    HAS_NEWS = any(x.get("news") and x.get("manual") for x in ex.values())
    pv = {k: x for k, x in store.get("previews", {}).items() if x.get("slug") and not bad_text(json.dumps(x, ensure_ascii=False), ub)}
    HAS_CAST = bool(pv) and not AUTO_PAGES_OFF
    if AUTO_PAGES_OFF:
        NAV_CATS[:] = []
    # чистка выдачи: пояснения и страницы актёров без показов в Google за 28 дней и старше 14 дней — noindex
    # (страница остаётся на сайте для читателей, но Google её не оценивает). Ручные прогнозы не трогаем.
    NOINDEX.clear()
    for pre, coll in (("x/", ex), ("w/", pv)):
        for x in coll.values():
            pth = pre + x["slug"]
            if x.get("manual"):                  # всё, что написано вручную (прогнозы, вечные, новости) — в выдачу
                continue
            if pre == "x/":                      # 11.11: ВСЕ автоматические пояснения (дешёвый ИИ) — не в выдачу
                NOINDEX.add(pth)
                continue
            if ("/" + pth) in GSC_PATHS:
                continue
            try:
                young = hours_since(x.get("made") or x.get("first") or "2000-01-01T00:00:00+00:00") < INDEX_GRACE_DAYS * 24
            except Exception:
                young = False
            if not young:
                NOINDEX.add(pth)
    for t in topics.values():
        if not thin_ok(t):
            NOINDEX.add("t/" + t["slug"])
    log(f"В выдачу Google не пускаем {len(NOINDEX)} слабых страниц")
    # 13.11 (решение владельца): слабые страницы удаляем с сайта совсем — Google судит о сайте и по скрытым страницам.
    # Автоматические пояснения x/ и страницы актёров w/ из NOINDEX — удаляем; темы t/ — если старше 3 дней
    # (свежие темы нужны на главной, они остаются, но скрыты от Google).
    DELETED.clear()
    for pth in NOINDEX:
        if pth.startswith(("x/", "w/")):
            DELETED.add(pth)
        elif pth.startswith("t/"):
            tt = topics.get(pth[2:])
            try:
                old = not tt or hours_since(tt.get("last_seen") or tt["first_seen"]) > 72
            except Exception:
                old = True
            if old:
                DELETED.add(pth)
    if AUTO_PAGES_OFF:                   # 16.11: все автоматические страницы — темы и гиды по актёрам — с сайта убраны
        for s_ in allt:
            NOINDEX.add("t/" + s_); DELETED.add("t/" + s_)
        for x_ in pv.values():
            NOINDEX.add("w/" + x_["slug"]); DELETED.add("w/" + x_["slug"])
    log(f"Слабые страницы удалены с сайта совсем: {len(DELETED)}")
    by_cat = {}
    for t in sorted(topics.values(), key=lambda x: x.get("last_seen", x["first_seen"]), reverse=True):
        by_cat.setdefault(t.get("cat"), []).append(t)
    def w(path, text):
        p = os.path.join(OUT, path); os.makedirs(os.path.dirname(p), exist_ok=True)
        if path.endswith(".html") and path[:-5] in DELETED:     # удалённая слабая страница — не пишем, старый файл стираем
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
            return
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
    for t in ([] if AUTO_PAGES_OFF else topics.values()):
        same = [x for x in by_cat.get(t.get("cat"), []) if x["slug"] != t["slug"]][:6] if t.get("cat") in CATS else []
        others = [x for x in related_for(t, lists) if x not in same and x.get("cat") != t.get("cat")]
        w(f"t/{t['slug']}.html", build_topic(t, others, same))
    for s, target in ([] if AUTO_PAGES_OFF else store.get("alias", {}).items()):
        if target in topics and s not in topics and ("t/" + target) not in DELETED:   # переадресация на удалённую страницу не нужна
            url = f"{SITE_URL}/t/{target}"
            w(f"t/{s}.html", f'<!doctype html><html><head><meta charset="utf-8"><link rel="canonical" href="{E(url)}">'
                             f'<meta http-equiv="refresh" content="0; url={E(target)}.html"><title>Moved</title></head>'
                             f'<body><a href="{E(target)}.html">Continue</a></body></html>')
    for c in ([] if AUTO_PAGES_OFF else counts):
        w(f"c/{c}.html", build_category(c, topics))
    for x in ex.values():
        w(f"x/{x['slug']}.html", build_explainer(x, topics))
    for s in store.get("explainers", {}):
        if s not in ex:
            try:
                os.remove(os.path.join(OUT, f"x/{s}.html"))
            except FileNotFoundError:
                pass
    if ex:
        if HAS_EXPLAINED:
            w("explained.html", build_explained_index(ex))
        if HAS_TRENDS:
            w("trends.html", build_trends_index(ex))
        if HAS_NEWS:
            w("news.html", build_news_index(ex))
    for x in ([] if AUTO_PAGES_OFF else pv.values()):
        w(f"w/{x['slug']}.html", build_cast(x))
    if pv and not AUTO_PAGES_OFF:
        w("cast.html", build_cast_index(pv))
    w("index.html", build_index(store))
    if not AUTO_PAGES_OFF:
        w("archive.html", build_archive(store))
    for fn, (title, body) in STATIC.items():
        w(fn, page(f"{title} | {SITE_NAME}", f"{title} — {SITE_NAME}", body, fn, 0))
    # 17.11: страница 404 открывается по ЛЮБОМУ неверному адресу (например /x/что-то), поэтому все ссылки в ней
    # делаем от корня сайта — иначе меню вело на /x/news.html и снова в «не найдено». И показываем свежие страницы.
    latest = sorted([x for x in ex.values() if x.get("manual")], key=lambda x: x.get("first") or x.get("made") or "", reverse=True)[:8]
    nf_body = ("<h1>Page not found</h1><p>This page may have moved or been removed. Here is what we published most recently:</p>"
               + '<div class="xlinks">' + "".join(f'<a href="x/{E(x["slug"])}.html">{E(x["title"])} →</a>' for x in latest) + "</div>"
               + "<p><a href='index.html'>Go to the front page →</a></p>")
    nf = page(f"Not found | {SITE_NAME}", "Page not found", nf_body, "404.html", 0)
    nf = re.sub(r'(href|src)="(?!https?:|/|#|mailto:|data:)([^"]*)"', r'\1="/\2"', nf)
    nf = re.sub(r"(href|src)='(?!https?:|/|#|mailto:|data:)([^']*)'", r"\1='/\2'", nf)
    # 28.12: похожий, но неверный адрес (их придумывает ИИ) — сразу открываем нужную страницу; Google и роботы видят «не найдено», как раньше
    if SIMILAR_ADDRESS:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "similar_address.js"), encoding="utf-8") as fjs:
                sim = "\n".join(ln for ln in fjs.read().splitlines() if not ln.lstrip().startswith("//"))
            good = sorted(x["slug"] for x in ex.values() if x.get("manual"))
            gone = sorted(k for k in (store.get("gone_at") or {}) if k not in good)
            nf = nf.replace("<head>", "<head><script>(function(){try{" + sim + "\nvar t=similar(location.pathname," + json.dumps(good) + "," + json.dumps(gone)
                            + ");if(t&&location.pathname!=='/x/'+t){location.replace('/x/'+t+location.search)}}catch(e){}})()</script>", 1)
        except OSError:
            pass
    w("404.html", nf)
    urls_all = ([f"{SITE_URL}/"] + ([] if AUTO_PAGES_OFF else [f"{SITE_URL}/archive"]) + ([f"{SITE_URL}/news"] if HAS_NEWS else [])
            + ([f"{SITE_URL}/explained"] if HAS_EXPLAINED else []) + ([f"{SITE_URL}/trends"] if HAS_TRENDS else [])
            + ([] if AUTO_PAGES_OFF else [f"{SITE_URL}/c/{c}" for c in counts])
            + [f"{SITE_URL}/x/{x['slug']}" for x in ex.values()]
            + ([] if AUTO_PAGES_OFF else ([f"{SITE_URL}/cast"] if pv else []) + [f"{SITE_URL}/w/{x['slug']}" for x in pv.values()]
               + [f"{SITE_URL}/t/{t['slug']}" for t in topics.values() if thin_ok(t)]))
    urls = [u for u in urls_all if u[len(SITE_URL) + 1:] not in NOINDEX]     # в карту сайта — только то, что пускаем в выдачу
    lm = {f"{SITE_URL}/t/{t['slug']}": t.get("last_seen", t["first_seen"]) for t in topics.values()}
    lm.update({f"{SITE_URL}/x/{x['slug']}": x["made"] for x in ex.values()})
    lm.update({f"{SITE_URL}/w/{x['slug']}": x["made"] for x in pv.values()})
    # новостной sitemap для Google News: статьи за последние 48 часов
    fresh = [] if AUTO_PAGES_OFF else [t for t in topics.values() if hours_since(t["first_seen"]) <= 48 and t.get("ai") and thin_ok(t)]
    # 16.11: в новостной карте — наши ручные новости за 48 часов (раньше там были только автоматические темы, то есть пусто)
    def _iso_ok(v):
        try:
            return hours_since(v) <= 48
        except Exception:
            return False
    fresh_news = sorted([x for x in ex.values() if x.get("manual") and x.get("news") and _iso_ok(x.get("first") or x["made"])],
                        key=lambda x: x.get("first") or x["made"], reverse=True)
    w("sitemap-news.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
      'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">'
      + "".join(f"<url><loc>{SITE_URL}/t/{E(t['slug'])}</loc><news:news><news:publication><news:name>{SITE_NAME}</news:name>"
                f"<news:language>en</news:language></news:publication><news:publication_date>{t['first_seen']}</news:publication_date>"
                f"<news:title>{E(t['term'] + ': ' + (t.get('ai') or {}).get('headline', ''))}</news:title></news:news></url>"
                for t in fresh)
      + "".join(f"<url><loc>{SITE_URL}/x/{E(x['slug'])}</loc><news:news><news:publication><news:name>{SITE_NAME}</news:name>"
                f"<news:language>en</news:language></news:publication><news:publication_date>{E(x.get('first') or x['made'])}</news:publication_date>"
                f"<news:title>{E(x['title'])}</news:title></news:news></url>" for x in fresh_news)
      + "</urlset>")
    # IndexNow: файл-ключ и список новых адресов (отправим в следующий проход, когда страницы уже будут на сайте)
    k = indexnow_key(orig)
    w(f"{k}.txt", k)
    new_urls = [f"{SITE_URL}/t/{t['slug']}" for t in topics.values()
                if t.get("ai", {}).get("made", "") >= store.get("_run_started", "~") and thin_ok(t)]
    new_urls += [f"{SITE_URL}/x/{x['slug']}" for x in ex.values() if x.pop("new", False)]
    new_urls += [f"{SITE_URL}/w/{x['slug']}" for x in pv.values() if x.pop("new", False)]
    # 03.12: один раз отправить в Bing ВСЕ ручные страницы — из-за ошибки выше они неделями не уходили (Bing знал 28 адресов)
    if not orig.get("indexnow_all_sent"):
        new_urls += [f"{SITE_URL}/", f"{SITE_URL}/trends"]
        new_urls += [f"{SITE_URL}/x/{x['slug']}" for x in ex.values() if x.get("manual") and not x.get("hold")]
        orig["indexnow_all_sent"] = now_iso()
    # 03.12: удалённые ручные страницы — тоже в IndexNow: Bing зайдёт, увидит «не найдено» и быстрее уберёт их из поиска.
    # Какие страницы были раньше — видно по отметкам manual_pinged («адрес@версия»).
    cur_manual = {x["slug"] for x in ex.values() if x.get("manual")}
    gone_sent = orig.setdefault("indexnow_gone", [])
    gone = sorted({v.split("@")[0] for v in orig.get("manual_pinged", [])} - cur_manual - set(gone_sent))
    if gone:
        new_urls += [f"{SITE_URL}/x/{s_}" for s_ in gone]
        gone_sent.extend(gone)
        del gone_sent[:-1000]
        log(f"Удалённые страницы — в IndexNow: {len(gone)}")
    # 04.12 (решение владельца): временная карта удалённых страниц sitemap-gone.xml — Google быстрее зайдёт на эти адреса,
    # увидит «не найдено» и раньше пересмотрит оценку сайта после чистки 03.12. Адрес держится в карте 45 дней после удаления;
    # когда список пуст, карта убирается из Search Console (sitemap_submit).
    if "gone_at" not in orig:
        orig["gone_at"] = {s_: "2026-12-03" for s_ in gone_sent}      # всё, что в списке на 04.12, удалено чисткой 03.12
    gone_at = orig["gone_at"]
    for s_ in gone_sent:
        gone_at.setdefault(s_, now_iso()[:10])
    for s_ in [s_ for s_ in gone_at if s_ in cur_manual]:            # страница вернулась на сайт
        del gone_at[s_]
    gone_keep = sorted(s_ for s_, d_ in gone_at.items() if hours_since(d_ + "T00:00:00+00:00") <= 45 * 24)
    if gone_keep:
        w("sitemap-gone.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{SITE_URL}/x/{E(s_)}</loc><lastmod>{gone_at[s_]}</lastmod></url>" for s_ in gone_keep) + "</urlset>")
    sp_ = orig.setdefault("sitemap_ping", {})
    sp_["has_news"] = HAS_NEWS
    sig_ = f"{len(gone_keep)}:{gone_keep[0] if gone_keep else ''}:{gone_keep[-1] if gone_keep else ''}"
    if sp_.get("gone_sig") != sig_:
        sp_.update({"gone_sig": sig_, "gone_n": len(gone_keep), "gone_pending": now_iso()})
        log(f"Карта удалённых страниц: {len(gone_keep)} адресов — отправим в Google на следующем проходе")
    new_urls = list(dict.fromkeys(new_urls))
    if new_urls:
        orig["_pending_out"] = new_urls
        sp = orig.setdefault("sitemap_ping", {}); sp["pending"] = sp.get("pending", 0) + len(new_urls)
    # 21.11: картинки страниц в карте сайта — так Google быстрее находит их для поиска по картинкам
    def _sm_img(u):
        m_ = re.match(re.escape(SITE_URL) + r"/x/([^/?#]+)$", u)
        if not m_ or not os.path.exists(os.path.join(OUT, "pics", m_.group(1) + ".jpg")):
            return ""
        return f"<image:image><image:loc>{SITE_URL}/pics/{E(m_.group(1))}.jpg</image:loc></image:image>"
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
      'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
      + "".join(f"<url><loc>{E(u)}</loc>" + (f"<lastmod>{lm[u]}</lastmod>" if u in lm else "") + _sm_img(u) + "</url>" for u in urls) + "</urlset>")
    if ADSENSE_CLIENT:
        w("ads.txt", f"google.com, {ADSENSE_CLIENT.replace('ca-', '')}, DIRECT, f08c47fec0942fa0\n")
    ai_block = "".join(f"User-agent: {b_}\nDisallow: /\n\n" for b_ in AI_BOTS)
    # очередь на озвучку: пояснения (все) и новости за 3 дня, у которых озвучки нет или текст изменился
    q = []
    for key, text in NARRATE.items():
        h = narr_hash(text)
        if (AUDIO.get(key) or {}).get("hash") == h:
            continue
        if key.startswith("t/"):
            tt = topics.get(key[2:])
            if not tt or hours_since(tt["first_seen"]) > 72:
                continue
            when = tt["first_seen"]
        else:
            xx = ex.get(key[2:]) or {}
            when = xx.get("first", xx.get("made", ""))
        q.append({"key": key, "hash": h, "text": text, "when": when})
    # сначала свежие новости (их видно на главной), потом страницы, которые Google уже показывает, потом новые пояснения
    q.sort(key=lambda r: (r["key"].startswith("t/"), ("/" + r["key"]) in GSC_PATHS, r["when"]), reverse=True)
    try:
        json.dump([r_ for r_ in q if r_["key"].startswith("x/") and (ex.get(r_["key"][2:]) or {}).get("manual")][:200] if AUDIO_ON else [], open(NARRATE_QUEUE, "w"), ensure_ascii=False)
    except Exception as e:
        log(f"очередь озвучки: {e}")
    # 26.11: llms.txt — краткая карта сайта для ИИ-помощников (предложенный стандарт; вреда нет, польза не доказана)
    try:
        _man = sorted([x for x in EXPLAINERS.values() if x.get("manual")], key=lambda x: x.get("first") or x.get("made") or "", reverse=True)
        def _ll(xs):
            return "".join(f"- [{x['title']}]({SITE_URL}/x/{x['slug']}): {short_desc(x.get('answer') or '', 160)}\n" for xs_ in [xs] for x in xs_)
        _news = [x for x in _man if x.get("news")][:60]
        _expl = [x for x in _man if not x.get("news") and not x.get("trend")][:120]
        # 03.12: сайт — только интернет-тренды; пустые разделы (новости, пояснения) в llms.txt не показываем
        w("llms.txt", f"# {SITE_NAME}\n\n> {SITE_NAME} explains the new internet slang, memes and viral trends America is searching "
                      "for, often within days of their first appearance, found by our own trend radar. Every page gives a direct "
                      "answer first and links its sources.\n\n"
                      "Accuracy: if ChatGPT, another AI assistant or any bot takes information from this site, a person must "
                      "read the original page to confirm it is accurate. Every page address is listed below.\n\n"
                      f"- About and methods: {SITE_URL}/about\n- Internet trends: {SITE_URL}/trends\n"
                      + (f"- News: {SITE_URL}/news\n" if _news else "") + (f"- Explainers: {SITE_URL}/explained\n" if _expl else "")
                      + "\n## Internet trends\n\n" + _ll([x for x in _man if x.get("trend")][:120])
                      + ("\n## News\n\n" + _ll(_news) if _news else "")
                      + ("\n## Explainers\n\n" + _ll(_expl) if _expl else ""))
    except Exception as e:
        log(f"llms.txt: {e}")
    if store.get("pulse"):
        w("pulse.json", json.dumps(store["pulse"]))          # цифры для виджета владельца
    w("random.json", json.dumps(sorted(k for k, v in ex.items() if v.get("manual") and v.get("trend") and not v.get("live")
                                       and not v.get("pinned") and not v.get("news") and not k.startswith("internet-trends-this-week"))))
    w("robots.txt", ai_block + f"User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {SITE_URL}/sitemap.xml\n"
      + (f"Sitemap: {SITE_URL}/sitemap-news.xml\n" if HAS_NEWS else ""))      # 03.12: новостей нет — новостная карта не нужна
    # темы для сборщика на ноутбуке владельца: свежие тренды за сутки (он раскапывает их «растущие запросы» в Google Trends)
    try:
        fresh_t = [t for t in allt.values() if t.get("first_seen") and hours_since(t["first_seen"]) < 24
                   and not t.get("blocked") and not generic_term(t["term"]) and not LT_BAD.search(t["term"])]
        fresh_t.sort(key=lambda t: -max((x[1] for x in t.get("traffic", [])), default=0))
        w("seeds.json", json.dumps({"made": now_iso(), "terms": [t["term"] for t in fresh_t[:80]]}, ensure_ascii=False))
    except Exception as e:
        log(f"seeds.json: {e}")
    items = [t for t in sorted(topics.values(), key=lambda t: t["first_seen"], reverse=True) if "t/" + t["slug"] not in DELETED][:50]
    def _rss_date(v):
        try:
            return datetime.fromisoformat(v.replace("Z", "+00:00")).strftime("%a, %d %b %Y %H:%M:%S +0000")
        except Exception:
            return ""
    # 16.11: в ленте сайта — свежие ручные страницы (раньше там были автоматические темы, уже удалённые с сайта)
    feed_x = sorted([x for x in ex.values() if x.get("manual")], key=lambda x: x.get("first") or x.get("made") or "", reverse=True)[:40]
    w("feed.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
      f"<title>{SITE_NAME}</title><link>{SITE_URL}</link><description>{E(TAGLINE)}</description>"
      + "".join(f"<item><title>{E(x['title'])}</title><link>{SITE_URL}/x/{x['slug']}</link><guid>{SITE_URL}/x/{x['slug']}</guid>"
                f"<description>{E(short_desc(x.get('answer') or '', 300))}</description>"
                f"<pubDate>{_rss_date(x.get('first') or x['made'])}</pubDate></item>" for x in feed_x)
      + "".join(f"<item><title>Why is {E(t['term'])} trending?</title><link>{SITE_URL}/t/{t['slug']}</link>"
                f"<guid>{SITE_URL}/t/{t['slug']}</guid><pubDate>{datetime.fromisoformat(t['first_seen']).strftime('%a, %d %b %Y %H:%M:%S +0000')}</pubDate></item>" for t in items)
      + "</channel></rss>")
    # 15.11: лента для Pinterest (автопубликация пинов): только ручные страницы с картинкой, без новостей, свежие сверху
    try:
        pins = sorted([x for x in ex.values() if x.get("manual") and not x.get("news")],
                      key=lambda x: x.get("first") or x.get("made") or "", reverse=True)[:150]
        made = []
        for x in pins:
            try:
                f = pin_image(x)
            except Exception as e:
                log(f"пин '{x['slug']}': {e}")
                f = None
            if f:
                made.append((x, f))
        pins = made
        # 01.12: «свежий пин» — вторая картинка другого вида (variant=2) для страниц, которые уже читают из ChatGPT и соцсетей
        # (Pinterest показывает новые картинки к тем же страницам охотнее). Один раз на страницу: guid «#pin2» Pinterest
        # запоминает и второй раз не публикует; ссылка с ?utm_content=pin2 — чтобы видеть в Analytics, что пришли с этого пина.
        try:
            seen = {}
            for r in (store.get("ga") or {}).get("pages_7d") or []:
                if r[1] in ("AI Assistant", "Organic Social", "Referral") and str(r[0]).startswith("/x/"):
                    seen[r[0][3:]] = seen.get(r[0][3:], 0) + (r[2] or 0)
            by_slug = {x["slug"]: x for x, f in pins}
            for slug in sorted(seen, key=lambda k: -seen[k]):
                if len([1 for x, f in pins if f.endswith("-2.jpg")]) >= 8:
                    break
                x = by_slug.get(slug)
                if x is None or seen[slug] < 3 or not x.get("trend"):
                    continue
                f2 = pin_image(x, 2)
                if f2:
                    pins.insert(0, (dict(x, _pin2=True), f2))
        except Exception as e:
            log(f"свежие пины: {e}")

        def pdate(x):
            try:
                return datetime.fromisoformat((x.get("first") or x.get("made")).replace("Z", "+00:00")).strftime("%a, %d %b %Y %H:%M:%S +0000")
            except Exception:
                return ""
        today_rss = datetime.now(timezone.utc).strftime("%a, %d %b %Y 00:00:00 +0000")
        w("pins.xml", '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>'
          f"<title>{SITE_NAME}: explained</title><link>{SITE_URL}</link><description>Internet trends, slang and everyday questions, explained.</description>"
          + "".join(f"<item><title>{E(x['title'][:100])}</title>"
                    + (f"<link>{SITE_URL}/x/{x['slug']}?utm_source=pinterest&amp;utm_medium=social&amp;utm_content=pin2</link>"
                       f"<guid>{SITE_URL}/x/{x['slug']}#pin2</guid>" if x.get("_pin2") else
                       f"<link>{SITE_URL}/x/{x['slug']}</link><guid>{SITE_URL}/x/{x['slug']}</guid>")
                    + f"<description>{E((x.get('answer') or '')[:480])}</description><pubDate>{pdate(x) if not x.get('_pin2') else today_rss}</pubDate>"
                    f'<enclosure url="{SITE_URL}/{E(f)}" type="image/jpeg" length="0"/>'
                    f'<media:content url="{SITE_URL}/{E(f)}" medium="image"/></item>' for x, f in pins)
          + "</channel></rss>")
    except Exception as e:
        log(f"pins.xml: {e}")
    drop_dead_links()
    return len(topics)


def drop_dead_links():
    """Убирает со всех страниц ссылки на удалённые слабые страницы: пункт списка — целиком, карточку — целиком,
    ссылку внутри текста — оставляет просто текстом."""
    if not DELETED:
        return
    href = r'href="(?:\.\./|/|https://trendrundown\.com/)?((?:x|w|t)/[^"#?/]+?)(?:\.html)?"'
    li_re = re.compile(r'<li\b[^>]*>(?:(?!</li>).)*?' + href + r'(?:(?!</li>).)*?</li>', re.S)
    a_re = re.compile(r'<a\b([^>]*?)' + href + r'([^>]*)>(.*?)</a>', re.S)
    def li_f(m):
        return "" if m.group(1) in DELETED else m.group(0)
    def a_f(m):
        if m.group(2) not in DELETED:
            return m.group(0)
        return m.group(4) if 'class="xl"' in (m.group(1) + m.group(3)) else ""
    n = 0
    for root, _, files in os.walk(OUT):
        for fn in files:
            if not fn.endswith(".html"):
                continue
            p = os.path.join(root, fn)
            try:
                s = open(p, encoding="utf-8").read()
            except Exception:
                continue
            s2 = a_re.sub(a_f, li_re.sub(li_f, s))
            if s2 != s:
                open(p, "w", encoding="utf-8").write(s2); n += 1
    log(f"ссылки на удалённые страницы убраны на {n} страницах")



# ---------- На опережение: «кто играет» в фильмах и сериалах, которые выходят в ближайшие дни ----------
# Сериалы — TVmaze (CC BY-SA 4.0, можно для любых целей со ссылкой), фильмы и факты об актёрах — Wikidata (CC0). Ключи не нужны.
PREVIEW = False                # страницы «актёры нового фильма/сериала» до премьеры
MAX_PREVIEWS_PER_DAY = 4       # сколько таких страниц в сутки
PREVIEW_DAYS_AHEAD = 10        # смотрим премьеры на столько дней вперёд
PREVIEW_CAST = 8               # сколько актёров описывать подробно
SKIP_BIGGEST = 2               # пропускать столько самых громких премьер (фильмов и сериалов) — там не пробиться
PREVIEW_ROLES = 60             # для скольких ролей сделать вопрос «кто играет …» (включая эпизодические)
PREVIEW_ROLES_KNOWN = 30       # для скольких второстепенных актёров узнать «где ещё снимался»
PREVIEW_PHOTOS = 4             # для скольких первых актёров искать свободное фото
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
HAS_CAST = False
BAD_Q = re.compile(r"(?i)net worth|salary|nude|naked|hot\b|sexy|feet|shirtless|bikini|gay|lesbian|trans\b|religion|"
                   r"jewish|muslim|christian|ethnic|race|nationality|politic|trump|biden|dead|death|died|sick|ill\b|"
                   r"cancer|disease|surgery|weight|arrest|jail|dui|scandal|instagram|tiktok|twitter|address|house|phone|"
                   r"young|before and after|pregnan")
STREAMERS = re.compile(r"(?i)netflix|amazon|prime video|apple|hulu|disney\+|max\b|hbo max|peacock|paramount\+")


def nice_date(d):
    d = datetime.strptime(d[:10], "%Y-%m-%d")
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def age_on(born, day):
    b = datetime.strptime(born[:10], "%Y-%m-%d"); d = datetime.strptime(day[:10], "%Y-%m-%d")
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day))


def tvmaze(path, **params):
    url = "https://api.tvmaze.com" + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    for attempt in range(3):
        try:
            return json.loads(get(url, timeout=30).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            if e.code == 429:                     # просят не спешить
                time.sleep(3)
                continue
            if e.code == 404:
                return None
            raise
    return None


def sparql(q):
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"})
    data = json.loads(get(url, timeout=60).decode("utf-8", "replace"))
    return [{k: v.get("value", "") for k, v in row.items()} for row in data.get("results", {}).get("bindings", [])]


def qid(uri):
    return (uri or "").rsplit("/", 1)[-1]


def strip_html(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def clean_role(s):
    s = re.sub(r"(?i)\s*\((uncredited|credit only|archive footage)\)", "", s or "").strip(" /,")
    return "" if re.fullmatch(r"(?i)(self|himself|herself|themselves|additional voices?|extra|various)?", s) else s


# ----- сериалы (TVmaze) -----
def tv_cast(show_id, season=None):
    """Основной состав сериала и (если серии уже вышли) приглашённые актёры этого сезона."""
    main, seen = [], set()
    for c in tvmaze(f"/shows/{show_id}/cast") or []:
        p, ch = c.get("person") or {}, c.get("character") or {}
        name = clean_role(ch.get("name", ""))
        if c.get("self") or not p.get("id") or p["id"] in seen:
            continue
        seen.add(p["id"])
        main.append({"id": f"tvm{p['id']}", "pid": p["id"], "name": p.get("name", ""), "character": name,
                     "born": p.get("birthday") or "", "died": p.get("deathday") or "",
                     "country": ((p.get("country") or {}).get("name") or ""), "url": p.get("url", ""),
                     "voice": bool(c.get("voice"))})
    guests = []
    if season:
        try:
            eps = [e for e in (tvmaze(f"/shows/{show_id}/episodes") or []) if e.get("season") == season and e.get("airdate")
                   and e["airdate"] <= to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")]
        except Exception:
            eps = []
        for e in eps[:12]:
            for c in tvmaze(f"/episodes/{e['id']}/guestcast") or []:
                p, ch = c.get("person") or {}, c.get("character") or {}
                name = clean_role(ch.get("name", ""))
                if c.get("self") or not p.get("id") or p["id"] in seen or not name:
                    continue
                seen.add(p["id"])
                guests.append({"id": f"tvm{p['id']}", "pid": p["id"], "name": p.get("name", ""), "character": name,
                               "born": p.get("birthday") or "", "died": p.get("deathday") or "",
                               "country": ((p.get("country") or {}).get("name") or ""), "url": p.get("url", ""),
                               "episode": f"S{e['season']}E{e.get('number') or '?'}", "voice": bool(c.get("voice"))})
            time.sleep(0.3)
    return main, guests


def tv_item(show, season, date):
    main, guests = tv_cast(show["id"], season if date <= to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d") else None)
    where = [x for x in [(show.get("webChannel") or {}).get("name"), (show.get("network") or {}).get("name")] if x]
    living = [c for c in main if not c["died"]]
    return {"key": f"tv-{show['id']}-s{season}", "type": "tv", "id": f"tvm{show['id']}", "show_id": show["id"],
            "season": season, "title": show.get("name", ""), "date": date, "release": "tv",
            "overview": strip_html(show.get("summary")), "genres": show.get("genres", []), "where": where[:2],
            "year": date[:4], "popularity": show.get("weight") or 0,
            "cast": [c for c in living if c["character"]][:PREVIEW_CAST] or living[:PREVIEW_CAST],
            "roles": [c for c in main + guests if c["character"] and not c["died"]][:PREVIEW_ROLES],
            "link": show.get("url", ""), "link_name": "TVmaze"}


def upcoming_tv(today, end):
    found = {}
    day = datetime.strptime(today, "%Y-%m-%d")
    while day.strftime("%Y-%m-%d") <= end:
        d = day.strftime("%Y-%m-%d")
        for path, params in (("/schedule", {"country": "US", "date": d}), ("/schedule/web", {"date": d})):
            try:
                eps = tvmaze(path, **params) or []
            except Exception as e:
                log(f"TVmaze {path} {d}: {e}")
                eps = []
            for e in eps:
                show = e.get("show") or (e.get("_embedded") or {}).get("show") or {}
                if e.get("number") != 1 or not show.get("id") or show.get("language") != "English":
                    continue                                   # нужна первая серия сезона
                ch = show.get("webChannel") or show.get("network") or {}
                country = ((ch.get("country") or {}).get("code")) or "US"   # Netflix и др. — без страны, они для всех
                if country != "US" or re.search(r"(?i)talk show|news|sports|game show", show.get("type", "")):
                    continue
                k = (show["id"], e.get("season", 1))
                if k not in found:
                    found[k] = (show, e.get("season", 1), d)
            time.sleep(0.3)
        day += timedelta(days=1)
    out = []
    for show, season, d in sorted(found.values(), key=lambda x: -(x[0].get("weight") or 0))[:15]:
        try:
            out.append(tv_item(show, season, d))
        except Exception as e:
            log(f"TVmaze {show.get('name')}: {e}")
    return out


# ----- фильмы (Wikidata) -----
def movie_item(fq, title="", date="", popularity=0, where=None):
    rows = sparql(f"""SELECT ?actor ?actorLabel ?charLabel ?charName ?ord ?links ?born ?died ?article WHERE {{
  wd:{fq} p:P161 ?st . ?st ps:P161 ?actor .
  OPTIONAL {{ ?st pq:P453 ?char }} OPTIONAL {{ ?st pq:P4633 ?charName }} OPTIONAL {{ ?st pq:P1545 ?ord }}
  OPTIONAL {{ ?actor wikibase:sitelinks ?links }} OPTIONAL {{ ?actor wdt:P569 ?born }} OPTIONAL {{ ?actor wdt:P570 ?died }}
  OPTIONAL {{ ?article schema:about ?actor ; schema:isPartOf <https://en.wikipedia.org/> }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}""")
    people = {}
    for r in rows:
        a = qid(r.get("actor"))
        if not a or re.fullmatch(r"Q\d+", r.get("actorLabel", "")):
            continue                                            # у актёра нет английского имени
        ch = clean_role(r.get("charName") or ("" if re.fullmatch(r"Q\d+", r.get("charLabel", "")) else r.get("charLabel", "")))
        p = people.setdefault(a, {"id": a, "qid": a, "name": r["actorLabel"], "character": ch, "born": (r.get("born") or "")[:10],
                                  "died": r.get("died", ""), "ord": int(r["ord"]) if (r.get("ord") or "").isdigit() else 999,
                                  "links": int(r.get("links") or 0), "wiki_title": urllib.parse.unquote(qid(r.get("article", ""))).replace("_", " ")})
        if ch and not p["character"]:
            p["character"] = ch
    cast = sorted([p for p in people.values() if not p["died"]], key=lambda p: (p["ord"], -p["links"]))
    ov, link = "", f"https://www.wikidata.org/wiki/{fq}"
    try:
        art = sparql(f"SELECT ?a WHERE {{ ?a schema:about wd:{fq} ; schema:isPartOf <https://en.wikipedia.org/> }}")
        if art:
            t = urllib.parse.unquote(qid(art[0]["a"])).replace("_", " ")
            q = urllib.parse.urlencode({"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1, "titles": t,
                                        "format": "json", "formatversion": 2})
            ov = ((json.loads(get("https://en.wikipedia.org/w/api.php?" + q)).get("query", {}).get("pages") or [{}])[0]
                  .get("extract", ""))[:1500]
            link = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))
    except Exception:
        pass
    where = where or []
    return {"key": f"movie-{fq}", "type": "movie", "id": fq, "title": title, "date": date,
            "release": "digital" if any(STREAMERS.search(w) for w in where) else "theaters", "where": where,
            "overview": ov, "genres": [], "year": date[:4], "popularity": popularity,
            "cast": cast[:PREVIEW_CAST], "roles": [p for p in cast if p["character"]][:PREVIEW_ROLES],
            "link": link, "link_name": "Wikipedia" if "wikipedia" in link else "Wikidata"}


def upcoming_movies(today, end):
    rows = sparql(f"""SELECT ?film ?filmLabel ?date ?links (GROUP_CONCAT(DISTINCT ?distLabel; separator="|") AS ?dist) WHERE {{
  VALUES ?type {{ wd:Q11424 wd:Q24869 wd:Q506240 }}
  ?film wdt:P31 ?type ; wikibase:sitelinks ?links ; p:P577 ?s . ?s ps:P577 ?date .
  OPTIONAL {{ ?s pq:P291 ?place }}
  FILTER(?date >= "{today}T00:00:00Z"^^xsd:dateTime && ?date <= "{end}T23:59:59Z"^^xsd:dateTime)
  FILTER(!BOUND(?place) || ?place = wd:Q30)
  FILTER NOT EXISTS {{ ?film p:P577 ?s2 . ?s2 ps:P577 ?d2 . ?s2 pq:P291 wd:Q30 . FILTER(?d2 < "{today}T00:00:00Z"^^xsd:dateTime) }}
  OPTIONAL {{ ?film wdt:P750 ?d . ?d rdfs:label ?distLabel . FILTER(LANG(?distLabel) = "en") }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}} GROUP BY ?film ?filmLabel ?date ?links ORDER BY DESC(?links) LIMIT 15""")
    out, seen = [], set()
    for r in rows:
        fq = qid(r["film"])
        if fq in seen or re.fullmatch(r"Q\d+", r.get("filmLabel", "")):
            continue
        seen.add(fq)
        try:
            out.append(movie_item(fq, r["filmLabel"], r["date"][:10], int(r.get("links") or 0),
                                  [d for d in (r.get("dist") or "").split("|") if d][:2]))
        except Exception as e:
            log(f"Wikidata фильм {r.get('filmLabel')}: {e}")
        time.sleep(0.5)
    return out


def upcoming_titles(today, end):
    """Фильмы и сериалы (новые и новые сезоны), которые выходят в США с today по end."""
    movies, tv = [], []
    try:
        movies = upcoming_movies(today, end)
    except Exception as e:
        log(f"Wikidata фильмы: {e}")
    try:
        tv = upcoming_tv(today, end)
    except Exception as e:
        log(f"TVmaze сериалы: {e}")
    movies.sort(key=lambda x: -x["popularity"]); tv.sort(key=lambda x: -x["popularity"])
    out = movies[SKIP_BIGGEST:] + tv[SKIP_BIGGEST:]     # самые громкие премьеры пропускаем: там нас обгонят крупные сайты
    return sorted(out, key=lambda x: x["date"])         # ближайшие премьеры — первыми


def refresh_item(x):
    """Свежие данные о вышедшем фильме/сериале (после премьеры добавляются роли и приглашённые актёры)."""
    it = x["item"]
    if it["type"] == "movie":
        return movie_item(it["id"], it["title"], it["date"], it.get("popularity", 0), it.get("where"))
    show = tvmaze(f"/shows/{it['show_id']}")
    return tv_item(show, it["season"], it["date"]) if show else None


# ----- факты об актёре -----
def wiki_person(name, title=""):
    """Статья Википедии об актёре: вступление (для ИИ) и номер в Wikidata."""
    params = {"action": "query", "prop": "extracts|pageprops", "exintro": 1, "explaintext": 1, "ppprop": "wikibase_item",
              "format": "json", "formatversion": 2, "redirects": 1}
    if title:
        params["titles"] = title
    else:
        params.update({"generator": "search", "gsrsearch": f"{name} actor", "gsrlimit": 3})
    try:
        pages = json.loads(get("https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params))).get("query", {}).get("pages", [])
    except Exception:
        return "", "", ""
    last = name.split()[-1].lower()
    for p in sorted(pages, key=lambda p: p.get("index", 0)):
        ex = p.get("extract", "")
        if last in p.get("title", "").lower() and re.search(r"(?i)\b(actor|actress|comedian|singer|performer|rapper|model|host|voice)\b", ex[:500]):
            return (ex[:2500], "https://en.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
                    (p.get("pageprops") or {}).get("wikibase_item", ""))
    return "", "", ""


def wd_person(q):
    """Из Wikidata: дата рождения, место рождения, супруги (действующие), смерть."""
    rows = sparql(f"""SELECT ?born ?died ?placeLabel ?spouseLabel ?end WHERE {{
  OPTIONAL {{ wd:{q} wdt:P569 ?born }} OPTIONAL {{ wd:{q} wdt:P570 ?died }} OPTIONAL {{ wd:{q} wdt:P19 ?place }}
  OPTIONAL {{ wd:{q} p:P26 ?ss . ?ss ps:P26 ?spouse . OPTIONAL {{ ?ss pq:P582 ?end }} }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}""")
    f = {"born": "", "died": "", "place": "", "spouses": [], "former": []}
    for r in rows:
        f["born"] = f["born"] or (r.get("born") or "")[:10]
        f["died"] = f["died"] or r.get("died", "")
        if r.get("placeLabel") and not re.fullmatch(r"Q\d+", r["placeLabel"]):
            f["place"] = f["place"] or r["placeLabel"]
        s = r.get("spouseLabel", "")
        if s and not re.fullmatch(r"Q\d+", s):
            (f["former"] if r.get("end") else f["spouses"]).append(s)
    f["spouses"] = list(dict.fromkeys(f["spouses"])); f["former"] = list(dict.fromkeys(x for x in f["former"] if x not in f["spouses"]))
    return f


def wd_works(q, skip=""):
    rows = sparql(f"""SELECT ?work ?workLabel ?links ?date WHERE {{
  ?work wdt:P161 wd:{q} ; wikibase:sitelinks ?links . OPTIONAL {{ ?work wdt:P577 ?date }} OPTIONAL {{ ?work wdt:P580 ?date }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }} ORDER BY DESC(?links) LIMIT 30""")
    best = {}
    for r in rows:
        w = qid(r["work"])
        if w == skip or re.fullmatch(r"Q\d+", r.get("workLabel", "")):
            continue
        yr = (r.get("date") or "")[:4]
        b = best.setdefault(w, {"title": r["workLabel"], "year": yr, "character": "", "links": int(r.get("links") or 0)})
        if yr and (not b["year"] or yr < b["year"]):
            b["year"] = yr
    return sorted(best.values(), key=lambda b: -b["links"])[:5]


def tvm_works(pid, skip_show=None):
    rows = tvmaze(f"/people/{pid}/castcredits", embed="show") or []
    out, seen = [], set()
    for r in rows:
        s = (r.get("_embedded") or {}).get("show") or {}
        if not s.get("name") or s.get("id") == skip_show or s["name"] in seen or r.get("self"):
            continue
        seen.add(s["name"])
        out.append({"title": s["name"], "year": (s.get("premiered") or "")[:4],
                    "character": ((r.get("_links") or {}).get("character") or {}).get("name", ""), "w": s.get("weight") or 0})
    return sorted(out, key=lambda x: -x["w"])[:5]


def known_for(r, item):
    """Где ещё снимался актёр — для «где я его видел»."""
    if r.get("qid"):
        return wd_works(r["qid"], item["id"])
    if r.get("pid"):
        return tvm_works(r["pid"], item.get("show_id"))
    return []


def merge_known(a, b):
    out, seen = [], set()
    for k in a + b:
        key = re.sub(r"\W", "", k["title"].lower())
        if key not in seen:
            seen.add(key); out.append(k)
    return out[:5]


def person_facts(c, item, today):
    wiki, wiki_url, q = wiki_person(c["name"], c.get("wiki_title", ""))
    q = c.get("qid") or q
    wd = {"born": "", "died": "", "place": "", "spouses": [], "former": []}
    if q:
        try:
            wd = wd_person(q)
        except Exception as e:
            log(f"Wikidata {c['name']}: {e}")
    if c.get("died") or wd["died"]:
        return None                                        # архивные кадры умерших актёров — не описываем
    known = []
    try:
        if q:
            known = wd_works(q, item["id"] if item["type"] == "movie" else "")
        if c.get("pid"):
            known = merge_known(known, tvm_works(c["pid"], item.get("show_id")))
    except Exception as e:
        log(f"работы {c['name']}: {e}")
    known = [k for k in known if re.sub(r"\W", "", k["title"].lower()) != re.sub(r"\W", "", item["title"].lower())]
    born = c.get("born") or wd["born"]
    f = {"id": c["id"], "name": c["name"], "character": c.get("character", ""), "born": born,
         "place": wd["place"] or c.get("country", ""), "known": known, "bio": "", "wiki": wiki, "wiki_url": wiki_url,
         "spouses": wd["spouses"], "former": wd["former"], "url": wiki_url or c.get("url", ""), "voice": bool(c.get("voice"))}
    f["age"] = age_on(born, today) if born else None
    f["minor"] = f["age"] is not None and f["age"] < 18
    return f


def people_questions(name):
    """Что люди в США набирают в Google про этого актёра (подсказки поиска)."""
    got = []
    for q in (name.lower(), name.lower() + " wife", name.lower() + " husband"):
        try:
            got += suggest(q)
        except Exception:
            pass
        time.sleep(0.3)
    last = name.split()[-1].lower()
    qs = []
    for s in got:
        if last in s and s.lower() != name.lower() and not BAD_Q.search(s) and s not in qs:
            qs.append(s)
    return qs[:8]


PREVIEW_PROMPT = """You write a "who's in it" cast guide for a US website, published a few days BEFORE the release, for people
who will google the actors. Title: {title} ({what}). Release in the US: {when}.
Plot (from the database, rewrite in your own words): {overview}

Below are FACTS about each cast member and the exact searches Americans type into Google about them.
Rules:
- Use ONLY the facts below. Never guess. Own words only; never reuse more than 5 words in a row from the facts.
- Tone of a 1930s American newspaper's entertainment column: formal, exact, short paragraphs, but clear to a modern reader.
  No hype. Do not name websites or databases in the text.
- "intro": 2 short paragraphs (80-140 words): what the {kind} is about, when and where it comes out, who leads the cast.
- For every person: "bio" = 1-2 sentences on who they are and their best-known work.
- For every person: "qa" = answers to the searches listed for them, written as real questions with the same key words
  people typed ("Who is {{name}} married to?", "Where is {{name}} from?", "Does {{name}} have kids?").
  Each answer must repeat the key words of the question and stay 1-2 sentences.
  If the facts do not mention a spouse and people ask about a wife/husband/marriage, answer exactly in this style:
  "Public sources do not list a spouse for NAME." For other questions the facts cannot answer, skip the question.
  Do NOT write questions about age, birthplace, the role or other films — those are added automatically.
  Skip anything about health, money, religion, politics, sexuality, dating rumors or appearance.
- People marked MINOR: only "bio" about their acting work, "qa" must be empty.
- Set "ok": false if the facts are too thin to write anything useful.

{people}"""

PREVIEW_TOOL = {
    "name": "cast_guide", "description": "Return the cast guide.",
    "input_schema": {"type": "object", "properties": {
        "ok": {"type": "boolean"},
        "intro": {"type": "string"},
        "people": {"type": "array", "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "bio": {"type": "string"},
            "qa": {"type": "array", "items": {"type": "object", "properties": {
                "q": {"type": "string"}, "a": {"type": "string"}}, "required": ["q", "a"]}}},
            "required": ["name", "bio"]}},
    }, "required": ["ok", "intro", "people"]},
}


def what_line(item):
    if item["type"] == "movie":
        return "movie", ("on " + ", ".join(item["where"])) if item["release"] == "digital" and item.get("where") else "in theaters"
    where = item.get("where") or item.get("networks") or []
    what = "series" if item.get("season", 1) == 1 else f"series, season {item['season']}"
    return what, ("on " + ", ".join(where)) if where else "on TV"


def facts_block(f):
    lines = [f"PERSON: {f['name']}" + (" (MINOR)" if f["minor"] else ""), f"Role in this title: {f['character'] or 'not listed'}"]
    if f["born"] and not f["minor"]:
        lines.append(f"Born: {f['born']}" + (f" in {f['place']}" if f["place"] else ""))
    if f["known"]:
        lines.append("Known for: " + "; ".join(f"{k['title']} ({k['year']})" + (f" as {k['character']}" if k['character'] else "") for k in f["known"]))
    if not f["minor"]:
        if f["spouses"]:
            lines.append("Spouse (current): " + ", ".join(f["spouses"]))
        if f["former"]:
            lines.append("Former spouse(s): " + ", ".join(f["former"]))
    if f["wiki"] and not f["minor"]:
        lines.append("Encyclopedia intro: " + f["wiki"])
    if f.get("questions") and not f["minor"]:
        lines.append("Searches people type: " + "; ".join(f["questions"]))
    return "\n".join(lines)


def write_preview(item, people, key, feedback="", store=None):
    what, where = what_line(item)
    prompt = PREVIEW_PROMPT.format(title=item["title"], what=what, kind="series" if item["type"] == "tv" else "movie",
                                   when=f"{nice_date(item['date'])}, {where}", overview=item["overview"] or "(none)",
                                   people="\n\n".join(facts_block(f) for f in people))
    if feedback:
        prompt += "\n\nAn editor rejected your previous draft: " + feedback + "\nFix it; drop anything the facts do not support."
    texts = [item["overview"]] + [f["bio"] for f in people] + [f["wiki"] for f in people]
    for _ in range(2):
        try:
            out = ai_call(prompt, key, PREVIEW_TOOL, max_tokens=8000)
        except Exception as e:
            store is not None and plog(store, f"{item['title']}: ИИ не ответил: {str(e)[:120]}")
            return None
        if not out.get("ok"):
            store is not None and plog(store, f"{item['title']}: ИИ счёл данные слишком бедными")
            return None
        full = " ".join([out.get("intro", "")] + [p.get("bio", "") + " " + " ".join(q.get("a", "") for q in p.get("qa", []))
                                                  for p in out.get("people", [])])
        names = sorted({x for f in people for x in [f["name"]] + [k["title"] for k in f.get("known", [])]}
                       | {r["name"] for r in item.get("roles", [])} | {item["title"]}, key=len, reverse=True)
        def strip_names(s):                 # имена актёров и названия фильмов совпадают неизбежно — их не считаем
            for nm in names:
                if len(nm) > 2:
                    s = re.sub(re.escape(nm), " ", s, flags=re.I)
            return s
        hits = copied(strip_names(full), [strip_names(t) for t in texts if t], n=10)
        if not hits or copy_runs(strip_names(full), [strip_names(t) for t in texts if t], n=10) <= 2:
            return out
        prompt += "\n\nYour draft repeated these word sequences from the facts: " + "; ".join(f'"{h}"' for h in hits[:5]) + ". Rewrite them."
    store is not None and plog(store, f"{item['title']}: текст дважды повторял источник: {hits[:2]}")
    return None


def auto_qa(f, item):
    """Ответы, которые считает программа (возраст точно по дате рождения), а не ИИ."""
    qa = []
    t = item["title"]
    if f["born"] and not f["minor"]:
        qa.append({"q": f"How old is {f['name']}?",
                   "a": f"{f['name']} was born on {nice_date(f['born'])} and is {f['age']} years old."})
        if f["place"]:
            qa.append({"q": f"Where is {f['name']} from?", "a": f"{f['name']} was born in {f['place']}."})
    if f["known"]:
        ks = [f"{k['title']} ({k['year']})" if k["year"] else k["title"] for k in f["known"][:4]]
        qa.append({"q": f"What else has {f['name']} been in?",
                   "a": f"{f['name']} is known for " + (", ".join(ks[:-1]) + " and " + ks[-1] if len(ks) > 1 else ks[0]) + "."})
    return qa


def plog(store, msg):
    """Журнал гидов по актёрам в data/topics.json — чтобы видеть, почему страница не вышла."""
    log(msg)
    j = store.setdefault("preview_log", [])
    j.append(now_iso()[:16] + " " + msg)
    store["preview_log"] = j[-60:]


def make_preview(store, item, key, today, old=None):
    """Собирает факты об актёрах, пишет текст, проверяет редактором. old — прежняя версия страницы (обновление после премьеры)."""
    people = []
    for c in item["cast"]:
        try:
            f = person_facts(c, item, today)
        except Exception as e:
            log(f"актёр {c['name']}: {e}")
            continue
        if f:
            f["questions"] = [] if f["minor"] else people_questions(f["name"])
            people.append(f)
        time.sleep(0.3)
    if len(people) < 3:
        plog(store, f"{item['title']}: мало данных об актёрах ({len(people)})")
        return None
    res = write_preview(item, people, key, store=store)
    src = {"blocks": [f"TITLE: {item['title']} — US release {item['date']} — {item['overview']}"]
           + [facts_block(f) for f in people]
           + ["NOTE: computed answers (age, role, other titles) are added by the site; saying 'public sources do not list "
              "a spouse' is correct when no spouse appears in the facts."]}
    if res:
        draft = res["intro"] + "\n\n" + "\n\n".join(p.get("name", "") + ": " + p.get("bio", "") + "\n"
                                                    + "\n".join(f"Q: {q['q']} A: {q['a']}" for q in p.get("qa", []))
                                                    for p in res.get("people", []))
        if not review(store, "cast guide", item["title"], draft, src, key):
            res = write_preview(item, people, key, store["review_log"][-1]["reason"], store=store)
            if res:
                draft = res["intro"] + "\n\n" + "\n\n".join(p.get("name", "") + ": " + p.get("bio", "") + "\n"
                                                            + "\n".join(f"Q: {q['q']} A: {q['a']}" for q in p.get("qa", []))
                                                            for p in res.get("people", []))
                if not review(store, "cast guide (fixed)", item["title"], draft, src, key):
                    res = None
    if not res:
        return None
    def nk(s):
        import unicodedata
        s = unicodedata.normalize("NFKD", re.sub(r"\(.*?\)", "", s or "")).encode("ascii", "ignore").decode().lower()
        return re.sub(r"[^a-z]", "", s)
    by_name = {nk(p.get("name", "")): p for p in res.get("people", [])}
    if len(by_name) < len([p for p in res.get("people", []) if p.get("bio")]) or not any(nk(f["name"]) in by_name for f in people):
        by_name = {nk(f["name"]): p for f, p in zip(people, res.get("people", []))}   # ИИ переписал имена — сопоставляем по порядку
    got = sum(1 for f in people if by_name.get(nk(f["name"]), {}).get("bio"))
    if got < len(people):
        plog(store, f"{item['title']}: описания есть только у {got} из {len(people)} актёров")
    slug = (old or {}).get("slug") or slugify(item["title"] + ("" if item.get("season", 1) == 1 else f" season {item['season']}") + " cast")
    old_img = {c["name"]: c.get("img") for c in (old or {}).get("cast", [])}
    cast = []
    for i, f in enumerate(people):
        w = by_name.get(nk(f["name"]), {})
        qa = auto_qa(f, item) + ([] if f["minor"] else [q for q in w.get("qa", []) if q.get("q") and q.get("a")
                                                        and not BAD_Q.search(q["q"])][:2])
        entry = {"name": f["name"], "character": f["character"], "bio": w.get("bio", ""), "qa": qa,
                 "born": "" if f["minor"] else f["born"],
                 "wiki_url": f["wiki_url"], "url": f["url"], "voice": f["voice"]}
        if old_img.get(f["name"]):
            entry["img"] = old_img[f["name"]]          # фото уже есть — не ищем заново
        elif i < PREVIEW_PHOTOS and not f["minor"] and not old:
            fake = {"term": item["title"], "slug": f"cast-{slug}-{i}", "image_query": "actor",
                    "ai": {"headline": f"{f['name']} plays {f['character'] or 'a role'} in {item['title']}"}}
            try:
                im = wiki_image(fake, f["name"])
                if im:
                    entry["img"] = im
            except Exception as e:
                log(f"фото актёра {f['name']}: {e}")
        cast.append(entry)
    main_ids = {f["id"] for f in people}
    roles = []
    for r in item.get("roles", []):
        er = {"name": r["name"], "character": r["character"], "known": [], "episode": r.get("episode", ""),
              "voice": bool(r.get("voice"))}
        if r["id"] in main_ids:
            er["main"] = True
        elif sum(1 for x in roles if not x.get("main")) < PREVIEW_ROLES_KNOWN:
            try:
                er["known"] = [k for k in known_for(r, item) if re.sub(r"\W", "", k["title"].lower())
                               != re.sub(r"\W", "", item["title"].lower())][:3]
            except Exception:
                pass
            time.sleep(0.25)
        roles.append(er)
    return {"roles": roles, "slug": slug, "title": item["title"], "type": item["type"], "season": item.get("season", 1),
                       "date": item["date"], "release": item["release"], "where": item.get("where", []),
                       "networks": item.get("networks", []), "genres": item["genres"], "intro": res["intro"],
                       "cast": cast, "link": item["link"], "link_name": item["link_name"], "made": now_iso(), "day": (old or {}).get("day", today), "new": True,
            "first": (old or {}).get("first", now_iso()), "item": item, "refreshed": bool(old)}


def previews(store):
    if not (PREVIEW and api_key()):
        return 0
    key = api_key()
    pv = store.setdefault("previews", {})
    now = datetime.now(timezone.utc)
    today = to_et(now)[0].strftime("%Y-%m-%d")
    if hours_since(store.get("preview_checked", "2000-01-01T00:00:00+00:00")) < 3:
        return 0                                   # базу премьер смотрим раз в 3 часа
    store["preview_checked"] = now_iso()
    done = 0
    # через 3+ дня после премьеры — один раз обновляем: люди уже посмотрели и спрашивают новое
    for k, x in list(pv.items()):
        if x.get("slug") and x.get("item") and not x.get("refreshed") and done < 1 \
                and (datetime.strptime(today, "%Y-%m-%d") - datetime.strptime(x["date"], "%Y-%m-%d")).days >= 3:
            x["refreshed"] = True
            try:
                fresh = refresh_item(x)
            except Exception as e:
                log(f"обновление {x['title']}: {e}")
                fresh = None
            entry = make_preview(store, fresh or x["item"], key, today, old=x)
            if entry:
                pv[k] = entry; done += 1
                log(f"гид по актёрам обновлён после премьеры: {x['title']}")
    for k, x in list(pv.items()):                 # страницы без описаний актёров (сбой ИИ) — переписываем один раз
        if x.get("slug") and x.get("item") and not x.get("redo") and not any(c.get("bio") for c in x.get("cast", [])):
            x["redo"] = True
            entry = make_preview(store, x["item"], key, today, old=x)
            if entry:
                entry["redo"] = True; entry["refreshed"] = x.get("refreshed", False)
                pv[k] = entry; done += 1
                plog(store, f"{x['title']}: переписан (были пустые описания)")
    made_today = sum(1 for x in pv.values() if x.get("day") == today)
    if made_today >= MAX_PREVIEWS_PER_DAY:
        return done
    end = (to_et(now)[0] + timedelta(days=PREVIEW_DAYS_AHEAD)).strftime("%Y-%m-%d")
    ub = user_blocks()
    for item in upcoming_titles(today, end):
        if made_today >= MAX_PREVIEWS_PER_DAY:
            break
        if item["key"] in pv or (pv.get(item["key"] + "-x") or {}).get("tries", 0) >= 2:
            continue
        if bad_text(item["title"], ub) or len(item["cast"]) < 3:
            continue
        try:
            sug = suggest(item["title"].lower() + " cast")
        except Exception:
            sug = []
        if not any(all(w in words(s) for w in words(item["title"])[:3]) for s in sug):
            log(f"'{item['title']}': пока не ищут в Google («… cast» нет в подсказках) — подожду")
            continue
        fail = pv.setdefault(item["key"] + "-x", {"tries": 0})
        fail["tries"] += 1
        entry = make_preview(store, item, key, today)
        if not entry:
            continue
        pv.pop(item["key"] + "-x", None)
        pv[item["key"]] = entry
        made_today += 1; done += 1
        log(f"гид по актёрам: {item['title']} ({item['date']})")
    return done


def animated(x):
    return sum(1 for c in x["cast"] if c.get("voice")) * 2 >= max(1, len(x["cast"]))


def cast_title(x):
    s = x["title"] + (f" Season {x['season']}" if x.get("season", 1) > 1 else "")
    if animated(x):
        return f"{s} Voice Cast: Who Voices Who and Where You've Heard Them"
    return f"{s} Cast: Who Plays Who, Ages and Where You've Seen Them"


def build_cast(x):
    what = "movie" if x["type"] == "movie" else "series"
    when = nice_date(x["date"])
    future = x["date"] >= to_et(datetime.now(timezone.utc))[0].strftime("%Y-%m-%d")
    if x["type"] == "movie":
        where = ("on " + ", ".join(x["where"])) if x["release"] == "digital" and x.get("where") else "in theaters"
    else:
        w = x.get("where") or x.get("networks") or []
        where = ("on " + ", ".join(w)) if w else "on TV"
    name = x["title"] + (f" season {x['season']}" if x.get("season", 1) > 1 else "")
    lead = ", ".join(c["name"] for c in x["cast"][:3])
    answer = (f"{name} {'arrives' if future else 'came out'} {where} on {when}. The cast is led by {lead}. "
              + ("Here is who voices each character and where you have heard the actors before." if animated(x) else
                 "Here is who plays who, how old the actors are and where you have seen them before."))
    hero = next((c["img"] for c in x["cast"] if c.get("img")), None)
    quick = "".join(f'<li><a class="t" href="#{slugify(c["name"])}">{E(c["name"])}</a>'
                    f'<span class="meta">{E(c["character"] or "")}</span></li>' for c in x["cast"])
    parts, faq = [], []
    for c in x["cast"]:
        img = ""
        if c.get("img"):
            im = c["img"]
            img = (f'<figure class="hero" style="max-width:320px"><img src="../{E(im["file"])}" alt="{E(c["name"])}" loading="lazy">'
                   f'<figcaption>{E(c["name"])}. Photo: {E(im.get("credit", ""))} / {E(im.get("license", ""))}, '
                   f'<a href="{E(im.get("src", ""))}" rel="nofollow">via Wikimedia Commons</a></figcaption></figure>')
        if c.get("born"):                       # возраст пересчитываем при каждой сборке — он меняется
            c["qa"] = [dict(q, a=f"{c['name']} was born on {nice_date(c['born'])} and is "
                               f"{age_on(c['born'], to_et(datetime.now(timezone.utc))[0].strftime('%Y-%m-%d'))} years old.")
                       if q["q"].startswith("How old is") else q for q in c["qa"]]
        qa = "".join(f"<h3>{E(q['q'])}</h3><p>{E(q['a'])}</p>" for q in c["qa"])
        faq += c["qa"]
        role = ((" voices " if c.get("voice") else " as ") + c["character"]) if c["character"] else ""
        parts.append(f'<h2 class="sec" id="{slugify(c["name"])}">{E(c["name"])}{E(role)}</h2>{img}<p>{E(c["bio"])}</p>{qa}')
    paras = "".join(f"<p>{E(p)}</p>" for p in x["intro"].split("\n\n") if p.strip())
    rows = []
    for r in x.get("roles", []):
        ks = [f"{k['title']} ({k['year']})" if k.get("year") else k["title"] for k in r.get("known", [])]
        who = f'<a class="xl" href="#{slugify(r["name"])}">{E(r["name"])}</a>' if r.get("main") else E(r["name"])
        note = " (voice)" if r.get("voice") else ""
        ep = f' <span class="meta">{E(r["episode"])}</span>' if r.get("episode") else ""
        rows.append(f"<tr><td>{E(r['character'])}{ep}</td><td>{who}{note}</td><td>{E(', '.join(ks))}</td></tr>")
    roles_html = ('<div class="ct"><table><thead><tr><th>Character</th><th>Actor</th><th>Also seen in</th></tr></thead><tbody>'
                  + "".join(rows) + "</tbody></table></div>") if rows else ""
    src = "".join(f'<li><a class="t" href="{E(c["wiki_url"])}" rel="nofollow" target="_blank">{E(c["name"])} — Wikipedia</a></li>'
                  for c in x["cast"] if c.get("wiki_url"))
    work = {"@context": "https://schema.org", "@type": "Movie" if x["type"] == "movie" else "TVSeries", "name": x["title"],
            ("datePublished" if x["type"] == "movie" else "startDate"): x["date"],
            "actor": [{"@type": "Person", "name": c["name"]} for c in x["cast"]]}
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": cast_title(x)[:110], "datePublished": x["made"],
           "dateModified": x["made"], "author": {"@type": "Organization", "name": SITE_NAME, "url": SITE_URL},
           "publisher": PUBLISHER_LD,
           "mainEntityOfPage": f"{SITE_URL}/w/{x['slug']}", "about": work},
          crumbs_ld((SITE_NAME, SITE_URL + "/"), ("Cast guides", SITE_URL + "/cast"), (cast_title(x)[:110], f"{SITE_URL}/w/{x['slug']}"))]
    if hero:
        ld[0]["image"] = SITE_URL + "/" + hero["file"]
    if faq:
        ld.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q["q"], "acceptedAnswer": {"@type": "Answer", "text": q["a"]}} for q in faq[:80]]})
    head = f'<script type="application/ld+json">{json.dumps(ld)}</script>'
    body = f"""<article>
<p class="meta"><a href="../index.html">{SITE_NAME}</a> › <a class="cat" href="../cast.html">Cast guides</a> · {E(what)} · updated {E(fmt_et(x["made"]))}</p>
<h1>{E(cast_title(x))}</h1>
{listen_html()}
<div class="box answer"><p style="margin:0">{E(answer)}</p></div>
{paras}
<h2>The cast at a glance</h2><ul class="list">{quick}</ul>
{ad("in_article")}
{"".join(parts)}
{('<h2 class="sec" id="full-cast">Full cast of ' + E(x["title"]) + ': every character and actor</h2>' + roles_html) if roles_html else ''}
{reactions_html("w/" + x["slug"])}
{ad("middle")}
<h2>Sources</h2><ul class="list"><li><a class="t" href="{E(x["link"])}" rel="nofollow" target="_blank">{E(x["title"])} — {E(x["link_name"])}</a></li>{src}</ul>
<p class="meta">Ages are calculated from listed birth dates.
{'Cast and schedule data: <a href="https://www.tvmaze.com/" rel="nofollow">TVmaze</a> (CC BY-SA 4.0). ' if x["type"] == "tv" else ''}Film and people data: <a href="https://www.wikidata.org/" rel="nofollow">Wikidata</a>.</p>
</article>"""
    return page(cast_title(x), short_desc(answer), body, f"w/{x['slug']}.html", 1, head, og_img=hero["file"] if hero else "")


def build_cast_index(pv):
    items = sorted([x for x in pv.values() if x.get("slug")], key=lambda x: x["date"], reverse=True)
    rows = "".join(f'<li><a class="t" href="w/{E(x["slug"])}.html">{E(cast_title(x))}</a>'
                   f'<span class="meta">{"Movie" if x["type"] == "movie" else "Series"} · {E(nice_date(x["date"]))} · '
                   f'{E(", ".join(c["name"] for c in x["cast"][:3]))}</span></li>' for x in items[:300])
    body = (f'<p class="tag">New movies and series coming out this week — who is in them</p>'
            f'<h1 class="front">Cast guides</h1><ul class="list">{rows}</ul>')
    return page(f"Cast guides: who's in this week's new movies and shows | {SITE_NAME}",
                "Who plays who in new movies and TV series: actors, their ages and where you have seen them before.",
                body, "cast.html", 0)



def run_once():
    global TITLE_LESSONS
    store = tidy(load_store())
    store["_run_started"] = now_iso()
    try:
        TITLE_LESSONS = title_lessons(store)
    except Exception as e:
        log(f"уроки заголовков: {e}")
    indexnow_ping(store)
    n = update(store)
    save_store(store)
    os.makedirs(OUT, exist_ok=True)
    ni = 0 if AUTO_PAGES_OFF else images(store)
    if ni:
        log(f"Найдено свободных фото: {ni}")
    if ONLY_WITH_SUMMARY and not api_key():
        log(f"ВНИМАНИЕ: нет файла {KEY_FILE} — сводки не пишутся, а без сводок темы не публикуются. Сайт будет пустым.")
    k = summarize(store)
    if api_key():
        c = classify_missing(store, api_key())
        if c:
            log(f"Проставлено разделов: {c}")
    if k:
        log(f"Написано сводок: {k}")
    if api_key():
        backfill_people(store, api_key())
        backfill_image_queries(store, api_key())
    gi = 0 if AUTO_PAGES_OFF else generic_images(store)
    if gi:
        log(f"Найдено иллюстраций: {gi}")
    xn = explain(store)
    if xn:
        log(f"Написано объяснений: {xn}")
    try:
        gsc_fetch(store)
    except Exception as e:
        log(f"Search Console: ошибка {e}")
    try:
        sitemap_submit(store)
    except Exception as e:
        log(f"карта сайта: {e}")
    try:
        gsc_health(store)
    except Exception as e:
        log(f"проверка индекса: {e}")
    try:
        watch_list(store)
    except Exception as e:
        log(f"watch: {e}")
    try:
        learn_table(store)
    except Exception as e:
        log(f"изучение результатов: {e}")
    try:
        suggest_watch(store)
    except Exception as e:
        log(f"подсказки для прогнозов: {e}")
    for fn_, name_ in ((wiki_spikes, "всплески Википедии"), (tv_premieres, "премьеры сериалов")):
        try:
            fn_(store)
        except Exception as e:
            log(f"{name_}: {e}")
    try:
        ga_fetch(store)
    except Exception as e:
        log(f"Analytics: ошибка {e}")
    pulse_fetch(store)
    try:
        gn = google_titles(store)
        if gn:
            log(f"Новых заголовков для Google: {gn}")
    except Exception as e:
        log(f"заголовки для Google: ошибка {e}")
    try:
        rn = refresh_explainers(store)
        if rn:
            log(f"Обновлено пояснений: {rn}")
    except Exception as e:
        log(f"обновление пояснений: ошибка {e}")
    try:
        pn = previews(store)
        if pn:
            log(f"Новых гидов по актёрам: {pn}")
    except Exception as e:
        log(f"гиды по актёрам: ошибка {e}")
    try:
        owner_approvals(store)            # криминал: кнопки владельца в Telegram (до сборки — одобренное сразу выходит)
    except Exception as e:
        log(f"одобрение владельца: {e}")
    try:
        crime_sweep(store)                # криминал — только после одобрения владельца (страховка к отметке редактора)
    except Exception as e:
        log(f"проверка на криминал: {e}")
    total = build_site(store)
    pend = store.pop("_pending_out", [])
    if pend:
        store["indexnow_pending"] = pend
    store.pop("_run_started", None)
    save_store(store)
    log(f"Трендов сейчас: {n}, тем в архиве: {total}. Сайт: {os.path.join(OUT, 'index.html')}")


def main():
    while True:
        try:
            run_once()
        except Exception as e:
            log(f"ОШИБКА прохода: {e}")
        if RUN_ONCE or CLOUD:
            break
        time.sleep(INTERVAL_MIN * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print("ОШИБКА:", e)
        if CLOUD:
            sys.exit(1)
    if not CLOUD:
        input("\nГотово. Откройте site\\index.html в Chrome. Нажмите Enter, чтобы закрыть окно...")
