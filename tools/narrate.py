"""Озвучка страниц женскими голосами (Kokoro, бесплатная открытая модель). У страницы всегда один и тот же голос из пяти.
Берёт очередь data/narrate_queue.json (её пишет trend_site.py), делает mp3 в site/audio/, записывает data/audio.json.
Новости старше 14 дней — озвучку удаляем (место в хранилище)."""
import hashlib, json, os, re, subprocess, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(HERE, "data", "narrate_queue.json")
INDEX = os.path.join(HERE, "data", "audio.json")
OUT = os.path.join(HERE, "site")
VOICES, SPEED = ["af_heart", "af_bella", "af_sarah", "af_aoede", "af_kore"], 0.95

def voice_for(key):
    return VOICES[int(hashlib.sha1(key.encode()).hexdigest(), 16) % len(VOICES)]

MAX_ITEMS = int(os.environ.get("NARRATE_MAX", "8"))
BUDGET = int(os.environ.get("NARRATE_SECONDS", "600"))

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def age_days(iso):
    try:
        return (datetime.now(timezone.utc) - datetime.fromisoformat(iso)).total_seconds() / 86400
    except Exception:
        return 0

index = json.load(open(INDEX)) if os.path.exists(INDEX) else {}
queue = json.load(open(QUEUE)) if os.path.exists(QUEUE) else []

# уборка: старые новости
for key in [k for k, v in index.items() if k.startswith("t/") and age_days(v.get("made", "")) > 14]:
    try:
        os.remove(os.path.join(OUT, index[key]["file"]))
    except OSError:
        pass
    index.pop(key)

# сначала новые статьи (моложе 2 дней), потом самые читаемые (просмотры за 7 дней)
try:
    views = {}
    for r in json.load(open(os.path.join(HERE, "data", "topics.json")))["ga"]["pages_7d"]:
        views[r[0].strip("/")] = views.get(r[0].strip("/"), 0) + r[2]
    queue.sort(key=lambda q: (age_days(q.get("when") or "2020-01-01T00:00:00+00:00") > 2, -views.get(q["key"], 0)))
    print("первые в очереди:", [q["key"] for q in queue[:5]])
except Exception as e:
    print("просмотры не прочитаны:", e)
todo = [q for q in queue if (index.get(q["key"]) or {}).get("hash") != q["hash"]][:MAX_ITEMS]
if todo:
    import imageio_ffmpeg, numpy as np, soundfile as sf
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="a")
    start = time.time()
    for q in todo:
        if time.time() - start > BUDGET:
            break
        text, voice = q["text"].strip(), voice_for(q["key"])
        try:
            audio = np.concatenate([a for _, _, a in pipe(text, voice=voice, speed=SPEED)])
        except Exception as e:
            print("не озвучено", q["key"], e); continue
        rel = f"audio/{q['key']}.mp3"
        dst = os.path.join(OUT, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        wav = dst[:-4] + ".wav"
        sf.write(wav, audio, 24000)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", wav, "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "24000", "-ac", "1", "-b:a", "40k", dst], check=True)
        os.remove(wav)
        index[q["key"]] = {"file": rel, "hash": q["hash"], "made": now(), "voice": voice, "sec": round(len(audio) / 24000)}
        print("озвучено", q["key"], voice, index[q["key"]]["sec"], "с", flush=True)
json.dump(index, open(INDEX, "w"), ensure_ascii=False, indent=0)
print("в очереди было", len(queue), "взято в работу", len(todo))
