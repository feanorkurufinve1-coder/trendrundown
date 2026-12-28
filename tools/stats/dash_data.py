"""Данные для панели «Статистика TrendRundown» (артефакт Claude, тип Data).

Читает то, что сайт уже собирает в репозитории, и пишет 6 файлов JSON вида {rows, meta}:
  daily.json    — по дням за 30 дней (дни по Нью-Йорку): ЖИВЫЕ ЛЮДИ без роботов — всего и по источникам (ChatGPT и ИИ,
                  поисковики, соцсети, ссылки, прямые-читавшие), сколько читали по источникам; клики и показы в Google
  pages7.json   — страницы за 7 дней: просмотры всего и из ИИ
  sources7.json — откуда пришли за 7 дней (источник / канал)
  index.json    — сколько адресов сайта в поиске Google и почему остальные нет
  radar.json    — темы дня (необязательно: берутся из файла, который передали третьим)
  pages.json    — наши страницы (адрес, заголовок, дата выхода)
Запуск: python3 tools/stats/dash_data.py <папка репозитория> <папка для файлов> [файл с темами дня]
Ничего не отправляет в сеть и не меняет репозиторий.
"""
import glob
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

REPO, OUT = sys.argv[1], sys.argv[2]
CODE = open(os.path.abspath(__file__), encoding="utf-8").read()
os.makedirs(OUT, exist_ok=True)


def load(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return json.load(f)


def write(name, rows, inputs):
    meta = [{"label": "dash_data.py", "value": CODE, "type": "code", "lang": "python"},
            {"label": "Input", "value": inputs},
            {"label": "Made", "value": datetime.now(timezone.utc).replace(microsecond=0).isoformat()}]
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "meta": meta}, f, ensure_ascii=False)


topics = load("data/topics.json")
ga = topics.get("ga") or {}


def et_date(iso):
    """Дата по Нью-Йорку (часовой пояс ресурса Google Analytics) для времени UTC в формате ISO."""
    t = datetime.fromisoformat(iso)
    y = t.year
    def sunday(month, n):
        d = datetime(y, month, 1, tzinfo=timezone.utc)
        return d + timedelta(days=(6 - d.weekday()) % 7, weeks=n - 1)
    dst = sunday(3, 2).replace(hour=7) <= t < sunday(11, 1).replace(hour=6)
    return (t + timedelta(hours=-4 if dst else -5)).date()


# --- по дням: GA (сеансы по каналам) + Search Console (клики, показы).
# Дни — по Нью-Йорку, как их считает Google Analytics. День, который ещё шёл, когда GA сняли данные, неполный — не берём
# (04.12: раньше границу брали по UTC, и вчерашний день США не попадал в утреннее обновление).
fetched_day = et_date(ga["fetched"]) if ga.get("fetched") else date.today()
# 12.12 (решение владельца: «роботов вообще не считаю»): считаем только ЖИВЫХ ЛЮДЕЙ. Люди (totalUsers) по каналам —
# ChatGPT и ИИ, поисковики, соцсети, ссылки с сайтов; «прямые заходы» почти целиком роботы, поэтому из них берём только
# тех, кто читал (сеансы дольше 10 секунд). «Читали» — сеансы дольше 10 секунд (или 2+ страницы) по каналам.
# 15.12: «Unassigned» (источник неизвестен) считаем как прямые — только читавших: 14.12 туда пришло ~490 заходов,
# читали из них 13%, и без этого правила панель показывала 793 «живых».
CH = {"AI Assistant": "ai", "Organic Social": "social", "Organic Search": "search", "Direct": "direct", "Unassigned": "direct"}
ZERO = {"live": 0, "ai": 0, "search": 0, "social": 0, "links": 0, "direct_read": 0,
        "read": 0, "read_ai": 0, "read_search": 0, "read_social": 0, "read_links": 0}
days = {}
for r in ga.get("by_day_channel") or []:
    d = "%s-%s-%s" % (r[0][:4], r[0][4:6], r[0][6:8])
    if d >= fetched_day.isoformat():
        continue
    row = days.setdefault(d, {"date": d, **ZERO})
    ch = CH.get(r[1], "links")
    eng, users = int(r[3]), int(r[4])
    if ch == "direct":                                   # роботы не считаются: только читавшие
        row["direct_read"] += eng
        row["live"] += eng
    else:
        row[ch] += users
        row["read_" + ch] += eng
        row["live"] += users
    row["read"] += eng
gsc = topics.get("gsc_days") or {}
end = fetched_day - timedelta(days=1)
daily = []
for i in range(29, -1, -1):
    d = (end - timedelta(days=i)).isoformat()
    row = days.get(d, {"date": d, **ZERO})
    t = (gsc.get(d) or {}).get("total")
    row["gsc_clicks"] = int(t[0]) if t else None        # Search Console отстаёт на 2–3 дня: нет данных — пусто, не ноль
    row["gsc_impr"] = int(t[1]) if t else None
    daily.append(row)
write("daily.json", daily, "data/topics.json: ga.by_day_channel (живые люди и читавшие по каналам, без роботов из прямых заходов; дни Нью-Йорка), "
      "gsc_days (клики, показы); получено из GA: " + str(ga.get("fetched")))

# --- наши страницы
pages = []
for f in sorted(glob.glob(os.path.join(REPO, "manual", "*.json"))):
    try:
        x = json.load(open(f, encoding="utf-8"))
    except Exception:
        continue
    pages.append({"slug": os.path.basename(f)[:-5], "title": x.get("title", ""),
                  "first": (x.get("first") or x.get("made") or "")[:10],
                  "type": "news" if x.get("news") else "trend" if x.get("trend") else "explainer"})
pages.sort(key=lambda p: p["first"], reverse=True)
write("pages.json", pages, "manual/*.json")
titles = {"/x/" + p["slug"]: p["title"] for p in pages}
titles["/"] = "Главная страница"
titles["/trends"] = "Раздел Internet trends"

# --- страницы за 7 дней (только те, что есть на сайте сейчас)
agg = {}
for r in ga.get("pages_7d") or []:
    path = r[0].split("?")[0].rstrip("/") or "/"
    if path not in titles:
        continue
    a = agg.setdefault(path, {"page": path, "title": titles[path], "views": 0, "ai_views": 0})
    a["views"] += int(r[2])
    if r[1] == "AI Assistant":
        a["ai_views"] += int(r[2])
write("pages7.json", sorted(agg.values(), key=lambda a: -a["views"]), "data/topics.json: ga.pages_7d (просмотры за 7 дней)")

# --- источники за 7 дней
src = [{"source": r[0], "medium": r[1], "sessions": int(r[2]), "engaged": int(r[3])} for r in ga.get("sources_7d") or []]
write("sources7.json", src, "data/topics.json: ga.sources_7d")

# --- индекс Google (проверка адресов в Search Console)
NAMES = {"Submitted and indexed": "В поиске", "Indexed, not submitted in sitemap": "В поиске",
         "Crawled - currently not indexed": "Google смотрел, не взял",
         "Discovered - currently not indexed": "Google знает адрес, не смотрел",
         "URL is unknown to Google": "Google ещё не видел"}
health = load("data/health.json")
idx = {}
for k, v in (health.get("summary") or {}).items():
    name = NAMES.get(k, k)
    idx[name] = idx.get(name, 0) + int(v)
order = ["В поиске", "Google смотрел, не взял", "Google знает адрес, не смотрел", "Google ещё не видел"]
write("index.json", [{"state": s, "pages": idx.pop(s, 0)} for s in order] + [{"state": k, "pages": v} for k, v in idx.items()],
      "data/health.json: summary (проверка адресов в Search Console)")

# --- темы дня: файл лежит не в этом репозитории; не передали — таблица пустая
radar = json.load(open(sys.argv[3], encoding="utf-8")) if len(sys.argv) > 3 else {}
made = radar.get("made", "")
rows = []
for s in (radar.get("stories") or [])[:20]:
    rows.append({"subject": s.get("subject") or s.get("key"), "potential": s.get("potential"), "n": s.get("n"),
                 "growth": s.get("growth"), "covered": bool(s.get("covered")), "first_seen": (s.get("first_seen") or "")[:10],
                 "radar_made": made, "version": radar.get("version")})
write("radar.json", rows, "темы дня")
print("ok:", OUT, "days", len(daily), "pages", len(pages), "pages7", len(agg), "sources", len(src), "radar", len(rows))
