"""Пробная озвучка отрывка страницы женскими голосами (Kokoro). Запускается вручную на GitHub."""
import json, os, re, subprocess, sys
x = json.load(open(f"manual/{sys.argv[1]}.json"))
paras = [p for p in x["body"].split("\n\n") if "http" not in p]
text = re.sub(r"\s+", " ", x["title"] + " " + x["answer"] + " " + paras[0])
os.makedirs("voice_out", exist_ok=True)
open("voice_out/text.txt", "w").write(text)
import numpy as np, soundfile as sf
from kokoro import KPipeline
pipe = KPipeline(lang_code="a")
for v in ["af_heart", "af_bella", "af_sarah", "af_aoede", "af_kore"]:
    audio = np.concatenate([a for _, _, a in pipe(text, voice=v, speed=0.95)])
    sf.write(f"voice_out/{v}.wav", audio, 24000)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"voice_out/{v}.wav", "-ac", "1", "-b:a", "64k", f"voice_out/{v}.mp3"], check=True)
    os.remove(f"voice_out/{v}.wav")
print(os.listdir("voice_out"))
