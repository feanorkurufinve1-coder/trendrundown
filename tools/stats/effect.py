"""Что дали последние изменения (27.12): одинаковые часы до и после выкладки, по Google Analytics.

Только чтение. Запускает .github/workflows/audience.yml с полем effect = час выкладки по Нью-Йорку (ГГГГММДДЧЧ); ключ GSC_KEY есть только там.
Запуск: python3 tools/stats/effect.py <файл результата> <час выкладки ГГГГММДДЧЧ> [последний час, который берём]
Окна: «после» — от часа выкладки до последнего полного часа; «до» — те же часы на 1, 2, 3 и 7 дней раньше.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
import trend_site as T  # noqa: E402

OUT, CUT = sys.argv[1], datetime.strptime(sys.argv[2], "%Y%m%d%H")
NOW_ET = T.to_et(datetime.now(timezone.utc))[0].replace(tzinfo=None)
LAST = datetime.strptime(sys.argv[3], "%Y%m%d%H") if len(sys.argv) > 3 and sys.argv[3] else NOW_ET.replace(minute=0, second=0, microsecond=0) - timedelta(hours=4)
TOK = T.gsc_token(json.loads(os.environ["GSC_KEY"]), "https://www.googleapis.com/auth/analytics.readonly")
RES = {"_made": T.now_iso(), "_cut": sys.argv[2], "_last": LAST.strftime("%Y%m%d%H"), "_errors": {}}


def flt(field, value, how="EXACT", no=False):
    f = {"filter": {"fieldName": field, "stringFilter": {"value": value, "matchType": how}}}
    return {"notExpression": f} if no else f


def inlist(field, values):
    return {"filter": {"fieldName": field, "inListFilter": {"values": values}}}


def ask(name, dims, mets, hours, where=(), limit=2000):
    days = sorted({h[:8] for h in hours})
    d = lambda s: f"{s[:4]}-{s[4:6]}-{s[6:]}"
    body = {"dateRanges": [{"startDate": d(days[0]), "endDate": d(days[-1])}], "limit": limit,
            "dimensions": [{"name": x} for x in dims], "metrics": [{"name": x} for x in mets],
            "dimensionFilter": {"andGroup": {"expressions": [flt("country", "Kazakhstan", no=True), inlist("dateHour", hours), *where]}}}
    req = urllib.request.Request(f"https://analyticsdata.googleapis.com/v1beta/properties/{T.GA_PROPERTY}:runReport",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90, context=T.CTX) as r:
            j = json.loads(r.read().decode())
        RES[name] = [[x["value"] for x in row.get("dimensionValues", [])] + [float(v["value"]) for v in row.get("metricValues", [])]
                     for row in j.get("rows", [])]
    except urllib.error.HTTPError as e:
        RES["_errors"][name] = "HTTP %s %s" % (e.code, e.read().decode(errors="replace")[:300])


n = int((LAST - CUT).total_seconds() // 3600) + 1
span = lambda back: [(CUT - timedelta(days=back) + timedelta(hours=i)).strftime("%Y%m%d%H") for i in range(n)]
BASE = ["sessions", "engagedSessions", "totalUsers", "userEngagementDuration", "screenPageViews"]
OURS = [flt("pageReferrer", "trendrundown.com", "CONTAINS")]
for back in (0, 1, 2, 3, 7):
    h, k = span(back), "after" if not back else f"before{back}"
    ask(k + "_ch", ["sessionDefaultChannelGroup"], BASE, h)
    ask(k + "_country", ["country", "sessionDefaultChannelGroup"], BASE, h)
    ask(k + "_human", [], ["totalUsers", "eventCount"], h, [flt("eventName", "human")])
    ask(k + "_second", [], ["totalUsers", "eventCount"], h, [flt("eventName", "page_view"), *OURS])
    ask(k + "_human_second", [], ["totalUsers", "eventCount"], h, [flt("eventName", "human"), *OURS])
    ask(k + "_events", ["eventName"], ["totalUsers", "eventCount"], h)
    ask(k + "_human_page", ["pagePath"], ["totalUsers", "eventCount"], h, [flt("eventName", "human")], 400)
    ask(k + "_human_second_from", ["pageReferrer"], ["totalUsers", "eventCount"], h, [flt("eventName", "human"), *OURS], 400)
allh = [(CUT - timedelta(days=8) + timedelta(hours=i)).strftime("%Y%m%d%H") for i in range(9 * 24)]
ask("hours_human", ["dateHour"], ["totalUsers", "eventCount"], allh, [flt("eventName", "human")], 400)
ask("hours_all", ["dateHour"], BASE, allh, (), 400)
ask("feat_page", ["pagePath", "eventName"], ["totalUsers", "eventCount"], span(0), [flt("eventName", "feat_", "BEGINS_WITH")], 600)
json.dump(RES, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(RES["_cut"], RES["_last"], n, "ч", {k: len(v) for k, v in RES.items() if isinstance(v, list)}, RES["_errors"])
