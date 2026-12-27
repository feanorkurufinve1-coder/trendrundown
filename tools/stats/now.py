"""Кто на сайте прямо сейчас (27.12): последние 30 минут по Google Analytics — сколько людей, какие страницы, страны, устройства.

Только чтение. Запускает .github/workflows/audience.yml с галочкой now; ключ GSC_KEY есть только там.
Запуск: python3 tools/stats/now.py <файл результата>
"""
import json
import os
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
import trend_site as T  # noqa: E402

TOK = T.gsc_token(json.loads(os.environ["GSC_KEY"]), "https://www.googleapis.com/auth/analytics.readonly")
RES = {"_made": T.now_iso(), "_errors": {}}
NOT_KZ = {"notExpression": {"filter": {"fieldName": "country", "stringFilter": {"value": "Kazakhstan"}}}}      # владелец и проверки сайта


def ask(name, dims, where=(), limit=60, metric="activeUsers"):
    body = {"dimensions": [{"name": d} for d in dims], "metrics": [{"name": metric}], "limit": limit,
            "dimensionFilter": {"andGroup": {"expressions": [NOT_KZ, *where]}}}
    req = urllib.request.Request("https://analyticsdata.googleapis.com/v1beta/properties/%s:runRealtimeReport" % T.GA_PROPERTY,
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + TOK, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60, context=T.CTX) as r:
            j = json.loads(r.read().decode())
        RES[name] = [[d["value"] for d in x.get("dimensionValues", [])] + [int(x["metricValues"][0]["value"])] for x in j.get("rows", [])]
    except urllib.error.HTTPError as e:
        RES["_errors"][name] = "HTTP %s %s" % (e.code, e.read().decode(errors="replace")[:300])


def event(name):
    return {"filter": {"fieldName": "eventName", "stringFilter": {"value": name}}}


ask("all", [])
ask("pages", ["unifiedScreenName"])
ask("countries", ["country"], limit=25)
ask("devices", ["deviceCategory"])
# событие human сайт шлёт, когда человек двигает мышь, листает или касается экрана: так отличаем живых от роботов
ask("events", ["eventName"], metric="eventCount")
ask("human_countries", ["country"], [event("human")], limit=25, metric="eventCount")
ask("human_devices", ["deviceCategory"], [event("human")], metric="eventCount")
# real_people (27.12) — то же, но один раз на человека за 30 минут: это число живых людей, а не страниц
ask("real_countries", ["country"], [event("real_people")], limit=25, metric="eventCount")
ask("real_devices", ["deviceCategory"], [event("real_people")], metric="eventCount")
ask("start_devices", ["deviceCategory"], [event("session_start")], metric="eventCount")
ask("start_countries", ["country"], [event("session_start")], limit=25, metric="eventCount")
ask("minutes", ["minutesAgo"], limit=30)
json.dump(RES, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in RES.items() if isinstance(v, list)}, RES["_errors"])
