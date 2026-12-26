"""Большой разбор посетителей (26.12, просьба владельца): подробные цифры Google Analytics одним файлом.

Только чтение: сайт и репозиторий не меняет. Запускает .github/workflows/audience.yml (кнопкой, по расписанию не ходит),
там есть ключ GSC_KEY. Результат — JSON {имя запроса: строки}; у каждой строки сначала измерения, потом метрики.
Запуск: python3 tools/stats/audience.py <файл результата> [последний полный день ГГГГ-ММ-ДД]
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
import trend_site as T  # noqa: E402

OUT = sys.argv[1]
END = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else T.to_et(datetime.now(timezone.utc))[0].date() - timedelta(days=1)
D14 = (END - timedelta(days=13)).isoformat(), END.isoformat()
D28 = (END - timedelta(days=27)).isoformat(), END.isoformat()
PREV14 = (END - timedelta(days=27)).isoformat(), (END - timedelta(days=14)).isoformat()
HUMAN = max("2026-12-24", D14[0]), END.isoformat()          # отметка human стоит на сайте с вечера 23.12

TOK = T.gsc_token(json.loads(os.environ["GSC_KEY"]), "https://www.googleapis.com/auth/analytics.readonly")
BASE = "https://analyticsdata.googleapis.com/"
RES = {"_made": T.now_iso(), "_end": END.isoformat(), "_d14": D14, "_d28": D28, "_human": HUMAN, "_errors": {}}


def post(path, body):
    req = urllib.request.Request(BASE + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90, context=T.CTX) as r:
        return json.loads(r.read().decode())


def flt(field, value, how="EXACT", no=False):
    f = {"filter": {"fieldName": field, "stringFilter": {"value": value, "matchType": how}}}
    return {"notExpression": f} if no else f


def ask(name, dims, mets, span=D14, where=(), limit=5000):
    body = {"dateRanges": [{"startDate": span[0], "endDate": span[1]}], "limit": limit,
            "dimensions": [{"name": d} for d in dims], "metrics": [{"name": x} for x in mets]}
    # Казахстан не считаем: это владелец и проверки сайта, а не читатели
    body["dimensionFilter"] = {"andGroup": {"expressions": [flt("country", "Kazakhstan", no=True), *where]}}
    try:
        j = post(f"v1beta/properties/{T.GA_PROPERTY}:runReport", body)
        RES[name] = [[d["value"] for d in x.get("dimensionValues", [])] + [float(v["value"]) for v in x.get("metricValues", [])]
                     for x in j.get("rows", [])]
        meta = j.get("metadata") or {}
        if meta.get("subjectToThresholding") or meta.get("dataLossFromOtherRow") or j.get("rowCount", 0) > limit:
            RES.setdefault("_notes", {})[name] = {"порог": meta.get("subjectToThresholding"), "other": meta.get("dataLossFromOtherRow"),
                                                  "строк всего": j.get("rowCount")}
    except urllib.error.HTTPError as e:
        RES["_errors"][name] = f"HTTP {e.code} {e.read().decode(errors='replace')[:400]}"
    except Exception as e:
        RES["_errors"][name] = f"{type(e).__name__} {str(e)[:200]}"


CH = "sessionDefaultChannelGroup"
M = ["sessions", "engagedSessions", "totalUsers", "userEngagementDuration", "screenPageViews"]
US = flt("country", "United States")
HUM = flt("eventName", "human")

# кто
ask("age_ch", ["userAgeBracket", CH], M, D28)
ask("gender_ch", ["userGender", CH], M, D28)
ask("age_gender", ["userAgeBracket", "userGender"], M, D28)
ask("age_device", ["userAgeBracket", "deviceCategory"], M, D28)
ask("age_country", ["userAgeBracket", "country"], M, D28)
ask("age_landing", ["userAgeBracket", "landingPage"], M, D28)
ask("interest", ["brandingInterest"], M, D28)
ask("interest_ch", ["brandingInterest", CH], M, D28)
ask("newret_ch", ["newVsReturning", CH], M)
ask("newret_day", ["date", "newVsReturning", CH], M, D28)
# где
ask("country_ch", ["country", CH], M)
ask("country_ch_prev", ["country", CH], M, PREV14)
ask("country_dev_ch", ["country", "deviceCategory", CH], M)
ask("region_us", ["region", CH], M, D14, [US])
ask("language_ch", ["language", CH], M)
# с чего
ask("device_ch", ["deviceCategory", CH], M)
ask("device_ch_prev", ["deviceCategory", CH], M, PREV14)
ask("os_ch", ["operatingSystem", CH], M)
ask("browser_ch", ["browser", "deviceCategory", CH], M)
ask("brand_ch", ["mobileDeviceBranding", CH], M)
# когда (часы — по Нью-Йорку)
ask("hour_ch", ["hour", CH], M)
ask("hour_country", ["hour", "country", CH], M, D14, limit=20000)
ask("dow_hour_ch", ["dayOfWeekName", "hour", CH], M, D28)
ask("dow_ch", ["dayOfWeekName", CH], M, D28)
ask("day_ch", ["date", CH], M, D28)
# откуда
ask("source", ["sessionSource", "sessionMedium", CH], M)
ask("source_prev", ["sessionSource", "sessionMedium", CH], M, PREV14)
ask("source_day", ["date", "sessionSource", CH], M, D28, limit=10000)
ask("source_landing", ["sessionSource", "landingPage", CH], M, D14, limit=10000)
ask("source_device", ["sessionSource", "deviceCategory", CH], M)
ask("source_country", ["sessionSource", "country", CH], M, D14, limit=10000)
# что читают
ask("landing_ch", ["landingPage", CH], M, D14, limit=10000)
ask("landing_ch28", ["landingPage", CH], M, D28, limit=10000)
ask("landing_day", ["date", "landingPage", CH], M, D28, limit=20000)
ask("landing_dev", ["landingPage", "deviceCategory", CH], M, D14, limit=10000)
ask("landing_country", ["landingPage", "country", CH], M, D14, limit=20000)
ask("page_ch", ["pagePath", CH], ["screenPageViews", "totalUsers", "userEngagementDuration", "scrolledUsers", "eventCount"], D14, limit=10000)
ask("page_dev", ["pagePath", "deviceCategory", CH], ["screenPageViews", "totalUsers", "userEngagementDuration", "scrolledUsers"], D14, limit=10000)
# где кликают: внутренние переходы (страница, с которой пришли -> страница), внешние ссылки, все события
ask("flow", ["pageReferrer", "pagePath", CH], ["screenPageViews", "totalUsers"], D14, [flt("pageReferrer", "trendrundown.com", "CONTAINS")], 20000)
ask("flow_dev", ["pageReferrer", "pagePath", "deviceCategory", CH], ["screenPageViews", "totalUsers"], D14, [flt("pageReferrer", "trendrundown.com", "CONTAINS")], 20000)
ask("ext_ref", ["pageReferrer", CH], ["sessions", "engagedSessions", "totalUsers"], D28, [flt("pageReferrer", "trendrundown.com", "CONTAINS", True)], 3000)
ask("out_click", ["linkUrl", "pagePath", CH], ["eventCount", "totalUsers"], D28, [flt("eventName", "click")], 5000)
ask("events_ch", ["eventName", CH], ["eventCount", "totalUsers"], D14)
ask("events_page", ["pagePath", "eventName", CH], ["eventCount", "totalUsers"], D14,
    [flt("eventName", "page_view", no=True), flt("eventName", "session_start", no=True), flt("eventName", "first_visit", no=True)], 20000)
# откуда именно приходят из соцсетей (метки в адресе) и кто заходит из Кореи
ask("social_query", ["sessionSource", "landingPagePlusQueryString"], ["sessions", "engagedSessions", "totalUsers"], D14, [flt(CH, "Organic Social")], 3000)
ask("korea", ["operatingSystem", "browser", CH], M, D14, [flt("country", "South Korea")])
ask("korea_query", ["landingPagePlusQueryString", CH], M, D14, [flt("country", "South Korea")], 3000)
ask("ai_dow", ["dayOfWeekName", "deviceCategory"], M, D14, [flt("sessionSource", "chatgpt.com")])
ask("ai_day_dev", ["date", "deviceCategory"], M, D28, [flt("sessionSource", "chatgpt.com")])
ask("ai_hour_us", ["hour", "deviceCategory"], M, D14, [flt("sessionSource", "chatgpt.com"), US])
ask("age_us", ["userAgeBracket", CH], M, D28, [US])
# живые по отметке human (прокрутка, касание, мышь) — чтобы проверить наш способ счёта
H = ["totalUsers", "sessions", "eventCount"]
ask("h_ch", ["date", CH], H, HUMAN, [HUM])
ask("h_ch_dev", ["deviceCategory", CH], H, HUMAN, [HUM])
ask("h_country", ["country", "deviceCategory", CH], H, HUMAN, [HUM])
ask("h_country_all", ["country", "deviceCategory", CH], M, HUMAN)
ask("h_hour", ["hour", CH], H, HUMAN, [HUM])
ask("h_landing", ["landingPage", CH], H, HUMAN, [HUM])
ask("h_age", ["userAgeBracket"], H, HUMAN, [HUM])
ask("h_browser", ["browser", "operatingSystem", CH], H, HUMAN, [HUM])
ask("h_browser_all", ["browser", "operatingSystem", CH], M, HUMAN)

# сколько страниц смотрят за визит (воронка: 1-я, 2-я, 3-я, 4-я страница) и возвращаются ли через неделю
try:
    step = {"filterExpression": {"funnelEventFilter": {"eventName": "page_view"}}}
    steps = [{"name": "1", **step}] + [{"name": str(i), "withinDurationFromPriorStep": "1800s", **step} for i in (2, 3, 4, 5)]
    j = post(f"v1alpha/properties/{T.GA_PROPERTY}:runFunnelReport", {
        "dateRanges": [{"startDate": D14[0], "endDate": D14[1]}], "funnel": {"steps": steps},
        "funnelBreakdown": {"breakdownDimension": {"name": CH}, "limit": 10}, "limit": 1000})
    RES["funnel"] = j.get("funnelTable")
except urllib.error.HTTPError as e:
    RES["_errors"]["funnel"] = f"HTTP {e.code} {e.read().decode(errors='replace')[:400]}"
except Exception as e:
    RES["_errors"]["funnel"] = str(e)[:200]
try:
    first = END - timedelta(days=27)
    cohorts = [{"name": f"w{i}", "dimension": "firstSessionDate",
                "dateRange": {"startDate": (first + timedelta(days=7 * i)).isoformat(), "endDate": (first + timedelta(days=7 * i + 6)).isoformat()}}
               for i in range(3)]
    j = post(f"v1beta/properties/{T.GA_PROPERTY}:runReport", {
        "dimensions": [{"name": "cohort"}, {"name": "cohortNthDay"}, {"name": "firstUserDefaultChannelGroup"}],
        "metrics": [{"name": "cohortActiveUsers"}, {"name": "cohortTotalUsers"}],
        "cohortSpec": {"cohorts": cohorts, "cohortsRange": {"granularity": "DAILY", "startOffset": 0, "endOffset": 7}}, "limit": 2000})
    RES["cohort"] = [[d["value"] for d in x["dimensionValues"]] + [float(v["value"]) for v in x["metricValues"]] for x in j.get("rows", [])]
except urllib.error.HTTPError as e:
    RES["_errors"]["cohort"] = f"HTTP {e.code} {e.read().decode(errors='replace')[:400]}"
except Exception as e:
    RES["_errors"]["cohort"] = str(e)[:200]

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(RES, f, ensure_ascii=False)
print("запросов:", len([k for k in RES if not k.startswith("_")]), "ошибок:", len(RES["_errors"]))
for k, v in RES["_errors"].items():
    print("ошибка", k, v[:200])
