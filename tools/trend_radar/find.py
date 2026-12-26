#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Когда радар впервые увидел тренд. Читает память облачного радара (ветка radar, копия раз в сутки) и последний radar.json.
Запуск из папки сайта:  python3 tools/trend_radar/find.py "jenny dance"      (можно несколько слов — ищет строки, где есть все)
Печатает: на каких сайтах-трекерах было это название и когда появилось, какие запросы Google и когда, песни, заголовки изданий, сигналы будильника.
Ничего не меняет и никуда не отправляет.
"""
import gzip, json, re, subprocess, sys
from datetime import datetime, timezone


def git(*a, raw=False):
    r = subprocess.run(["git", *a], capture_output=True)
    return r.stdout if raw else r.stdout.decode("utf-8", "replace")


def main():
    words = [w.lower() for w in " ".join(sys.argv[1:]).split() if w]
    if not words:
        print(__doc__)
        return
    subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", "radar"], check=True)
    hit = lambda s: all(w in str(s).lower() for w in words)
    mt = lambda m: datetime.fromtimestamp(m * 60, timezone.utc).strftime("%Y-%m-%d %H:%M")
    try:
        st = json.loads(gzip.decompress(git("show", "FETCH_HEAD:state.json.gz", raw=True)))
    except Exception as e:
        st = {}
        print("Памяти радара в ветке нет (%s)" % str(e)[:60])
    born = str(st.get("born", ""))[:16].replace("T", " ")
    print("Память радара с %s UTC (то, что появилось раньше, отмечено «было до радара»)" % born)
    for src, box in st.get("trk", {}).items():
        for r in box.values():
            if hit(r.get("n", "")):
                print("  сайт %-14s %s | впервые %s%s | последний раз %s | %s %s" % (
                    src, r["n"], str(r["f"])[:16].replace("T", " "), " (было до радара)" if r.get("b") else "", str(r["l"])[:16].replace("T", " "),
                    r.get("s", ""), r.get("u", "")))
    ph = [(q, r) for q, r in st.get("phrases", {}).items() if hit(q)]
    ph.sort(key=lambda z: z[1][6] if len(z[1]) > 6 else 0)
    for q, r in ph[:40]:
        new = len(r) >= 10 and r[8] >= 3 and r[9] >= 20
        print("  Google: «%s» | впервые %s%s | видели %s раз" % (q, mt(r[6]) if len(r) > 6 else r[0], "" if new else " (возможно, было и раньше)", r[5] if len(r) > 5 else "?"))
    for r in st.get("songs", {}).values():
        if hit("%s %s" % (r.get("t", ""), r.get("a", ""))):
            print("  песня: %s — %s | список %s | впервые %s | место %s" % (r["t"], r["a"], r["w"], str(r["f"])[:10], (r.get("p") or ["?"])[-1]))
    for u, n in st.get("news", {}).items():
        if hit(n.get("t", "")):
            print("  издание: %s — %s | %s | %s" % (n["s"], n["t"][:110], str(n["f"])[:16].replace("T", " "), u))
    try:
        for a in json.loads(git("show", "FETCH_HEAD:alarms.json")):
            for t in a["topics"]:
                if hit(t["subject"]):
                    print("  БУДИЛЬНИК %s: %s, сила %s" % (a["t"][:16].replace("T", " "), t["subject"], t["points"]))
    except Exception:
        pass
    try:
        d = json.loads(git("show", "FETCH_HEAD:radar.json"))
        for k in ("strong", "gaps", "covered_rising"):
            for i, x in enumerate(d.get(k) or []):
                if hit(x.get("subject") or x.get("name")):
                    print("  сейчас в %s, место %d: %s, сила %s" % (k, i + 1, x.get("subject") or x.get("name"), x.get("points")))
        print("(radar.json от %s UTC)" % d.get("made", "")[:16].replace("T", " "))
    except Exception:
        pass


if __name__ == "__main__":
    main()
