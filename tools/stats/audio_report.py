"""Кто слушает озвучку статей. Запуск: python3 tools/stats/audio_report.py (из папки репозитория).
Считает людей, а не нажатия (Google Analytics, 30 дней). Один человек в разные дни или на разных страницах
попадает в несколько строк, поэтому итог берётся отдельно (audio_total), а не суммой строк."""
import json
from collections import defaultdict

ga = json.load(open("data/topics.json", encoding="utf-8")).get("ga") or {}
try:
    voices = json.load(open("data/audio.json", encoding="utf-8"))
except OSError:
    voices = {}
COLS = [("audio_seen", "видели плеер"), ("audio_play", "нажали"), ("audio_30s", "слушали 30+ сек"),
        ("audio_half", "до середины"), ("audio_complete", "до конца")]


def table(name, rows, limit=15, last=False):
    d = defaultdict(lambda: defaultdict(int))
    for key, ev, n in rows:
        d[key][ev] += int(n)
    d = {k: v for k, v in d.items() if any(v.get(c) for c, _ in COLS)}
    keys = sorted(d)[-limit:] if last else sorted(d, key=lambda k: (-d[k]["audio_play"], -d[k]["audio_seen"]))[:limit]
    print(f"\n{name}: " + " / ".join(t for _, t in COLS))
    for k in keys:
        print(" ", k, "—", " / ".join(str(d[k][c]) for c, _ in COLS))
    if not keys:
        print("  пока нет данных")


print("Analytics получена:", ga.get("fetched"))
tot = {r[0]: int(r[1]) for r in ga.get("audio_total") or []}
print("ИТОГО людей:", ", ".join(f"{t} {tot.get(c, 0)}" for c, t in COLS), "| голос телефона включили", tot.get("audio_phone_voice", 0))
if tot.get("audio_seen"):
    print(f"Из видевших плеер нажали {100 * tot.get('audio_play', 0) / tot['audio_seen']:.1f}%")
table("По дням", ga.get("audio_day") or [], 14, last=True)
table("Устройства", ga.get("audio_device") or [])
table("Откуда пришли", ga.get("audio_channel") or [])
table("Страны", ga.get("audio_country") or [], 10)
table("Страницы", ga.get("audio_page") or [])
table("Голоса", [[(voices.get(r[0].strip("/")) or {}).get("voice", "—"), r[1], r[2]] for r in ga.get("audio_page") or []])
