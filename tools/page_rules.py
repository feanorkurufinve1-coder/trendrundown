#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Проверка страницы по правилам владельца (27.12.2026, решение владельца: «сделай»).

Зачем: страницы трендов пишут задания Claude сами, без человека. Эта проверка смотрит то, что может проверить программа:
запретные слова, заголовок-вопрос, источники, картинка, обязательные части. Правду фактов она не проверяет — для этого
задание «Тренды и обзоры» каждый вечер перечитывает новые страницы.

1) Перед отправкой:   python3 tools/page_rules.py manual/<slug>.json [ещё файлы]
   «ок» — можно отправлять; иначе список, что исправить (код выхода 1).
2) При сборке сайта: trend_site.py → manual_pages(). НОВАЯ страница с ошибкой на сайт не выходит, пока её не исправят;
   страницы, которые уже опубликованы, сайт никогда не прячет — только записывает замечание. Всё это — data/guard.json.
"""
import json, os, re, sys

# Запреты владельца (абсолютные). Слова, которые сами по себе безобидны (demon, devil, hell, heaven, easter egg), сюда не входят.
TABOO = [
    ("религия", r"religio\w*|church\w*|pray(?:s|ed|er|ers|ing)?|bibles?|biblical|jesus|christ|christians|christianity|gods?|allah|"
                r"quran|koran|muslims?|islam\w*|catholic\w*|jewish|judaism|hindu\w*|buddh\w*|popes?|priests?|gospel|mosques?|"
                r"synagogues?|ramadan|hanukkah|satan\w*|worship\w*|sermons?"),
    ("сексуальное и пошлое", r"sex|sexes|sexual\w*|sexy|sexting|porn\w*|nudes?|nudity|naked|onlyfans|nsfw|boobs?|erotic\w*|fetish\w*|"
                             r"hook-?ups?|twerk\w*|lingerie|thirst traps?|horny"),
    ("наркотики и вейпы", r"cocaine|heroin|meth|marijuana|cannabis|weed|drugs?|vapes?|vaping|psychedelic\w*"),
    ("самоповреждение", r"suicid\w*|self-harm\w*|kill (?:myself|yourself|himself|herself|themselves)|anorexi\w*|bulimi\w*|eating disorders?"),
    ("личная жизнь людей", r"gay|lesbian\w*|bisexual\w*|transgender|trans (?:wom[ae]n|m[ae]n|people|person|rights|games?|indie|developers?)|"
                           r"racis[mt]\w*|racial\w*|weight loss|overweight|obes\w*"),
    ("грубые слова", r"fuck\w*|shit\w*|bitch\w*|nigg\w*|fag(?:got)?s?|asshole\w*|cunts?|whores?|sluts?"),
]
TABOO = [(name, re.compile(r"(?i)(?<![\w'’])(?:%s)(?![\w])" % rx)) for name, rx in TABOO]
# разрешённые исключения: в памятке для родителей эти слова — предупреждение, а не тема
ALLOW = {"what-does-my-kid-mean-slang-guide": {"sexual", "drug"}}
QUESTION = re.compile(r"(?i)^(what|why|who|whose|how|is|are|was|were|will|when|where|which|do|does|did|can|could|should|has|have)\b")
SECTIONS = ("memes", "tiktok", "ai", "review")


def page_text(x):
    """Всё, что видит читатель: (часть страницы, текст)."""
    body = x.get("body") or ""
    yield "заголовок", x.get("title") or ""
    yield "ответ", x.get("answer") or ""
    yield "текст", body if isinstance(body, str) else "\n".join(map(str, body))
    yield "почему сейчас", x.get("in_the_news") or ""
    for f in x.get("faq") or []:
        yield "вопросы", "%s %s" % (f.get("q", ""), f.get("a", ""))
    for e in x.get("examples") or []:
        yield "примеры", str(e)
    for q in x.get("quick") or []:
        yield "справка", " ".join(map(str, q)) if isinstance(q, (list, tuple)) else str(q)
    for l in x.get("links") or []:
        yield "источники", " ".join(str(z) for z in list(l)[:2])
    yield "картинка", x.get("image_prompt") or ""


def taboo_words(x):
    """Запретные слова на странице: [(запрет, слово, часть страницы)] без повторов."""
    out = []
    for part, text in page_text(x):
        for name, rx in TABOO:
            for m in rx.finditer(text):
                hit = (name, m.group(0).lower(), part)
                if hit not in out and hit[1] not in ALLOW.get(x.get("slug"), ()):
                    out.append(hit)
    return out


def page_errors(x):
    """Что мешает опубликовать НОВУЮ страницу. Пустой список — всё в порядке."""
    err = ["запрет «%s»: слово «%s» (%s)" % h for h in taboo_words(x)]
    title, plain = (x.get("title") or "").strip(), lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower().replace("’", "'")).strip()
    starts = QUESTION.match(title) or (plain(x.get("query")) and plain(title).startswith(plain(x["query"])))
    month_list = str(x.get("slug") or "").startswith("new-slang-")            # словарь месяца: «New slang December 2026: …»
    if not (starts and ("?" in title or month_list)):
        err.append("заголовок должен начинаться с вопроса и содержать «?»: %r" % title[:70])
    if re.search(r"(?i)\bexplained\b", title):
        err.append("в заголовке слово «explained»")
    if len(title) > 90:
        err.append("заголовок слишком длинный: %d знаков (нужно до ~70)" % len(title))
    if not x.get("trend"):
        err.append("нет поля \"trend\": true (сайт только про интернет-тренды)")
    if x.get("sec") and x["sec"] not in SECTIONS:
        err.append("поле sec: %r, а можно только %s" % (x["sec"], ", ".join(SECTIONS)))
    words = len((x.get("answer") or "").split())
    if not 8 <= words <= 110:
        err.append("ответ: %d слов (нужен короткий прямой ответ, 1–3 предложения)" % words)
    if not (x.get("body") or ""):
        err.append("нет текста (body)")
    if len(x.get("faq") or []) < 2:
        err.append("вопросов (faq) меньше двух")
    links = [l for l in x.get("links") or [] if isinstance(l, (list, tuple)) and len(l) >= 3 and re.match(r"https?://", str(l[2]))]
    if not links:
        err.append("нет ни одного источника со ссылкой (links)")
    if not any(x.get(k) for k in ("image_prompt", "image_wiki", "image_file", "image_local")):
        err.append("нет картинки (image_prompt, image_wiki, image_file или image_local)")
    return err


def main(files):
    bad = 0
    for f in files:
        try:
            x = json.load(open(f, encoding="utf-8"))
        except Exception as e:
            print("%s: не читается как JSON: %s" % (f, e))
            bad += 1
            continue
        x.setdefault("slug", os.path.basename(f)[:-5])
        err = page_errors(x)
        bad += bool(err)
        print("%s: %s" % (os.path.basename(f), "ок" if not err else "ИСПРАВИТЬ"))
        for e in err:
            print("  - " + e)
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))
