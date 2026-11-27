#!/usr/bin/env python3
"""ostaz-30-day-plan: turn any topic into a 30-day learning plan.

Free only, no API keys. All facts come from live public sources
(Wikipedia, Open Library, arXiv) and every source URL is recorded
with the date it was checked. Nothing is invented: explanation text
is copied from the source, and exercises are teaching templates.
"""
import argparse
import html as html_mod
import json
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from pathlib import Path

USER_AGENT = "ostaz-30-day-plan/1.0 (https://github.com/KhaledDawod88/ostaz-30-day-plan; free educational tool)"
TIMEOUT = 30

# boilerplate section names, matched as substrings against the lowercased title
SKIP_SECTION_PARTS = (
    "see also", "references", "external links", "notes", "further reading",
    "gallery", "bibliography", "works cited", "footnotes", "sources", "citations",
    "انظر", "مراجع", "وصلات", "روابط", "ملاحظات", "قراءة إضافية",
    "معرض", "مصادر", "هوامش", "للاستزادة",
)

STRINGS = {
    "en": {
        "plan_title": "30-Day Learning Plan",
        "by": "by Khaled Dawod",
        "overview_title": "The big picture: what is {topic}?",
        "phase_1": "Week 1 - Foundations",
        "phase_2": "Week 2 - Core ideas",
        "phase_3": "Week 3 - Practice and apply",
        "phase_4": "Week 4 - Go deeper",
        "phase_5": "Final days - Review and next steps",
        "practice_title": "Practice day: use what you learned",
        "practice_body": "No new reading today. Go back over the last few days and use the ideas. Practice is what turns reading into knowledge.",
        "review_title": "Review day: test yourself",
        "review_body": "Close everything. Write down the 10 most important things you learned this month, then check your notes and mark what you forgot. Re-read only those parts.",
        "next_steps_title": "Next steps: keep going",
        "next_steps_body": "You finished the 30 days. These free sources take you further:",
        "day": "Day",
        "exercise": "Exercise",
        "read_more": "Read more",
        "source_line": "Sources checked on {date}. Every fact above is copied from the linked source; nothing is made up.",
        "exercises_beginner": [
            "Write down 3 things you remember about {t} without looking back, then check yourself.",
            "Explain {t} out loud in your own words, as if teaching a friend.",
            "Make 5 flashcards about {t}: question on the front, answer on the back.",
            "Draw a small diagram or mind map of {t}.",
            "Summarize today's idea in exactly 3 sentences.",
        ],
        "exercises_intermediate": [
            "Write one question about {t} that you still cannot answer, then find the answer.",
            "Find one real project or product that uses {t} and write 2 sentences about how.",
            "Compare {t} with the idea from two days ago: what is the same, what is different?",
            "Try {t} hands-on today: a small example, a demo, or a tutorial you can run.",
            "Explain {t} in one paragraph as if writing for a colleague who knows the basics.",
        ],
        "books_heading": "Free books",
        "papers_heading": "Recent research papers",
        "article_heading": "Main article",
        "no_sources": "No extra free sources found for this topic today.",
    },
    "ar": {
        "plan_title": "خطة تعلّم ٣٠ يوم",
        "by": "إعداد خالد داود",
        "overview_title": "الصورة الكبيرة: ما هو {topic}؟",
        "phase_1": "الأسبوع ١ - الأساسيات",
        "phase_2": "الأسبوع ٢ - الأفكار الأساسية",
        "phase_3": "الأسبوع ٣ - تطبيق عملي",
        "phase_4": "الأسبوع ٤ - تعمّق أكثر",
        "phase_5": "الأيام الأخيرة - مراجعة وخطوات تالية",
        "practice_title": "يوم تطبيق: استخدم اللي اتعلمته",
        "practice_body": "مفيش قراءة جديدة النهارده. راجع الأيام اللي فاتت واستخدم الأفكار عمليًا. التطبيق هو اللي بيحوّل القراءة لمعرفة.",
        "review_title": "يوم مراجعة: اختبر نفسك",
        "review_body": "اقفل كل حاجة. اكتب أهم ١٠ حاجات اتعلمتهم الشهر ده من غير ما تبص في ملاحظاتك، وبعدها راجع وعلّم على اللي نسيته. اقرأ من جديد الأجزاء دي بس.",
        "next_steps_title": "الخطوات التالية: كمّل طريقك",
        "next_steps_body": "خلّصت الـ ٣٠ يوم. المصادر المجانية دي هتاخدك لمستوى أبعد:",
        "day": "اليوم",
        "exercise": "التدريب",
        "read_more": "اقرأ أكثر",
        "source_line": "تم مراجعة المصادر يوم {date}. كل معلومة فوق منقولة من المصدر المذكور، ومفيش أي ادعاء مخترع.",
        "exercises_beginner": [
            "من غير ما تبص، اكتب ٣ حاجات فاكرهم عن {t}، وبعدين راجع نفسك.",
            "اشرح {t} بصوت عالي بكلماتك، كأنك بتشرح لصديق.",
            "اعمل ٥ كروت مراجعة عن {t}: سؤال على الوش وإجابة على الضهر.",
            "ارسم رسمة صغيرة أو خريطة ذهنية عن {t}.",
            "لخّص فكرة النهارده في ٣ جمل بالظبط.",
        ],
        "exercises_intermediate": [
            "اكتب سؤال واحد عن {t} لسه مش عارف إجابته، وبعدين دوّر على الإجابة.",
            "دوّر على مشروع أو منتج حقيقي بيستخدم {t} واكتب جملتين عن إزاي.",
            "قارن {t} بالفكرة اللي اتعلمتها من يومين: إيه المتشابه وإيه المختلف؟",
            "جرّب {t} عملي النهارده: مثال صغير أو ديمو أو تطبيق تقدر تشغّله.",
            "اشرح {t} في فقرة واحدة كأنك بتكتب لزميل عارف الأساسيات.",
        ],
        "books_heading": "كتب مجانية",
        "papers_heading": "أوراق بحثية حديثة",
        "article_heading": "المقال الرئيسي",
        "no_sources": "لم يتم العثور على مصادر مجانية إضافية لهذا الموضوع اليوم.",
    },
}


# ---------- fetching ----------

def _request(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    return urllib.request.urlopen(req, timeout=TIMEOUT)


def fetch_json(url):
    with _request(url) as r:
        return json.loads(r.read().decode("utf-8")), r.status


def fetch_text(url):
    with _request(url) as r:
        return r.read().decode("utf-8"), r.status


def wiki_base(lang):
    return f"https://{lang}.wikipedia.org"


def resolve_topic(topic, lang):
    """Return the best-matching Wikipedia article title for the topic."""
    q = urllib.parse.urlencode({
        "action": "opensearch", "search": topic, "limit": 1,
        "namespace": 0, "format": "json",
    })
    data, status = fetch_json(f"{wiki_base(lang)}/w/api.php?{q}")
    if data and len(data) > 1 and data[1]:
        return data[1][0], status
    return topic, status


def fetch_summary(title, lang):
    url = f"{wiki_base(lang)}/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
    data, status = fetch_json(url)
    return data, status


def fetch_sections(title, lang):
    q = urllib.parse.urlencode({
        "action": "parse", "page": title, "prop": "sections",
        "format": "json", "redirects": 1,
    })
    data, status = fetch_json(f"{wiki_base(lang)}/w/api.php?{q}")
    sections = data.get("parse", {}).get("sections", [])
    out = []
    for s in sections:
        if str(s.get("toclevel")) != "1":
            continue  # top-level headings only
        line = s.get("line", "").strip()
        low = line.lower()
        if any(part in low or part in line for part in SKIP_SECTION_PARTS):
            continue
        out.append({"index": s.get("index"), "title": line, "anchor": s.get("anchor", "")})
    return out, status


_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def strip_html(text):
    text = _TAG_RE.sub(" ", text)
    text = html_mod.unescape(text)
    return _WS_RE.sub(" ", text).strip()


def first_sentences(text, limit=600):
    """Keep whole sentences up to about `limit` characters."""
    text = text.strip()
    if len(text) <= limit:
        return text
    parts = re.split(r"(?<=[.!؟?])\s+", text)
    out = ""
    for p in parts:
        if out and len(out) + len(p) + 1 > limit:
            break
        out = (out + " " + p).strip()
        if len(out) >= limit * 0.6:
            break
    return out or text[:limit].rsplit(" ", 1)[0]


def fetch_article_extract(title, lang):
    """Full plain-text article via the TextExtracts API (clean, one request)."""
    q = urllib.parse.urlencode({
        "action": "query", "prop": "extracts", "explaintext": 1,
        "format": "json", "formatversion": 2, "titles": title, "redirects": 1,
    })
    data, status = fetch_json(f"{wiki_base(lang)}/w/api.php?{q}")
    pages = data.get("query", {}).get("pages", [])
    return (pages[0].get("extract", "") if pages else ""), status


_HEADING_RE = re.compile(r"^(={2,6})\s*(.+?)\s*={2,6}\s*$", re.M)


def split_extract_sections(extract):
    """Split a plain-text extract into {heading: body} on == Heading == lines.

    A heading's body runs to the next heading of the same or higher level, so a
    section made only of subsections still gets its subsections' text.
    """
    out = {}
    matches = list(_HEADING_RE.finditer(extract))
    for i, m in enumerate(matches):
        level = len(m.group(1))
        end = len(extract)
        for nxt in matches[i + 1:]:
            if len(nxt.group(1)) <= level:
                end = nxt.start()
                break
        body = _HEADING_RE.sub("", extract[m.end():end]).strip()
        out.setdefault(m.group(2).strip(), body)
    return out


def fetch_books(topic, lang, limit=3):
    q = urllib.parse.urlencode({"q": topic, "limit": limit,
                                "fields": "title,author_name,first_publish_year,key"})
    try:
        data, status = fetch_json(f"https://openlibrary.org/search.json?{q}")
    except Exception:
        return [], None
    books = []
    for d in data.get("docs", [])[:limit]:
        authors = ", ".join((d.get("author_name") or ["Unknown"])[:2])
        books.append({
            "title": d.get("title", "Untitled"),
            "author": authors,
            "year": d.get("first_publish_year"),
            "url": "https://openlibrary.org" + d.get("key", ""),
        })
    return books, status


def fetch_papers(topic, limit=3):
    q = urllib.parse.urlencode({
        "search_query": f'all:"{topic}"', "start": 0, "max_results": limit,
        "sortBy": "submittedDate", "sortOrder": "descending",
    })
    try:
        text, status = fetch_text(f"https://export.arxiv.org/api/query?{q}")
    except Exception:
        return [], None
    ns = {"a": "http://www.w3.org/2005/Atom"}
    papers = []
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return [], status
    for entry in root.findall("a:entry", ns)[:limit]:
        t = _WS_RE.sub(" ", (entry.findtext("a:title", "", ns) or "").strip())
        link = entry.findtext("a:id", "", ns) or ""
        published = (entry.findtext("a:published", "", ns) or "")[:10]
        if t and link:
            papers.append({"title": t, "url": link, "published": published})
    return papers, status


# ---------- plan building ----------

def phase_for(day, S):
    if day <= 7:
        return S["phase_1"]
    if day <= 14:
        return S["phase_2"]
    if day <= 21:
        return S["phase_3"]
    if day <= 28:
        return S["phase_4"]
    return S["phase_5"]


def build_plan(topic, resolved_title, summary, sections, section_intros,
               books, papers, article_url, lang, days, start_date, check_date,
               level="beginner"):
    S = STRINGS[lang]
    exercises = S["exercises_" + level]
    practice_every = 3 if level == "beginner" else 4
    extract = first_sentences(strip_html(summary.get("extract", ""))) if summary else ""
    plan_days = []
    unit_i = 0
    n_units = len(sections)
    last_unit = topic

    for day in range(1, days + 1):
        d = {"day": day, "date": (start_date + timedelta(days=day - 1)).isoformat(),
             "phase": phase_for(day, S)}
        if day == 1:
            d["title"] = S["overview_title"].format(topic=topic)
            d["explanation"] = extract
            d["link"] = article_url
        elif day == days - 1:
            d["title"] = S["review_title"]
            d["explanation"] = S["review_body"]
            d["link"] = article_url
        elif day == days:
            d["title"] = S["next_steps_title"]
            d["explanation"] = S["next_steps_body"]
            d["link"] = None
        elif unit_i < n_units and (day % practice_every != 0 or n_units > days - 4):
            sec = sections[unit_i]
            d["title"] = sec["title"]
            d["explanation"] = section_intros.get(sec["index"], "")
            d["link"] = f"{article_url}#{urllib.parse.quote(sec['anchor'].replace(' ', '_'), safe=':_/()')}"
            last_unit = sec["title"]
            unit_i += 1
        else:
            d["title"] = S["practice_title"]
            d["explanation"] = S["practice_body"]
            d["link"] = None
        ex_topic = last_unit if d["title"] == S["practice_title"] else d["title"]
        d["exercise"] = exercises[(day - 1) % len(exercises)].format(t=ex_topic)
        plan_days.append(d)

    return {
        "topic": topic,
        "resolved_title": resolved_title,
        "language": lang,
        "generated_on": check_date,
        "start_date": start_date.isoformat(),
        "days": plan_days,
        "article_url": article_url,
        "level": level,
        "books": books,
        "papers": papers,
    }


# ---------- output ----------

def write_markdown(plan, S, path):
    L = []
    L.append(f"# {S['plan_title']}: {plan['topic']}")
    L.append("")
    L.append(f"{S['by']}  |  {S['source_line'].format(date=plan['generated_on'])}")
    L.append("")
    current_phase = None
    for d in plan["days"]:
        if d["phase"] != current_phase:
            current_phase = d["phase"]
            L.append(f"\n## {current_phase}\n")
        L.append(f"### {S['day']} {d['day']} ({d['date']}): {d['title']}")
        L.append("")
        if d["explanation"]:
            L.append(d["explanation"])
            L.append("")
        L.append(f"**{S['exercise']}:** {d['exercise']}")
        if d.get("link"):
            L.append(f"\n{S['read_more']}: {d['link']}")
        L.append("")
    L.append("\n---\n")
    L.append(f"## {S['article_heading']}")
    L.append(f"- {plan['resolved_title']}: {plan['article_url']}")
    if plan["books"]:
        L.append(f"\n## {S['books_heading']}")
        for b in plan["books"]:
            year = f" ({b['year']})" if b.get("year") else ""
            L.append(f"- {b['title']} - {b['author']}{year}: {b['url']}")
    if plan["papers"]:
        L.append(f"\n## {S['papers_heading']}")
        for p in plan["papers"]:
            L.append(f"- {p['title']} ({p['published']}): {p['url']}")
    if not plan["books"] and not plan["papers"]:
        L.append(f"\n{S['no_sources']}")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


HTML_CSS = """
body{font-family:'Segoe UI',Tahoma,Arial,sans-serif;max-width:820px;margin:0 auto;
padding:32px 20px;background:#fdfbf7;color:#2b2b2b;line-height:1.7}
h1{font-size:1.9em;margin-bottom:4px}
.byline{color:#777;font-size:.9em;margin-bottom:24px}
.phase{margin-top:34px;border-bottom:3px solid #ffd166;color:#1d3557;
font-size:1.25em;padding-bottom:6px}
.day{background:#fff;border:1px solid #eee3c8;border-radius:14px;
padding:16px 20px;margin:14px 0;box-shadow:2px 2px 0 #f3e9d2}
.day h3{margin:0 0 8px;font-size:1.05em;color:#1d3557}
.day .date{color:#999;font-size:.8em;font-weight:normal}
.ex{background:#f0f7ff;border-radius:10px;padding:10px 14px;margin-top:10px;
font-size:.92em;border:1px dashed #a8c8ec}
.ex b{color:#1d6096}
a{color:#1d6096}
.src{margin-top:26px;background:#fff8e6;border:1px solid #f0dfae;
border-radius:14px;padding:14px 20px;font-size:.9em}
"""


def write_html(plan, S, path):
    rtl = plan["language"] == "ar"
    direction = ' dir="rtl" lang="ar"' if rtl else ' lang="en"'
    parts = [f"<!doctype html><html{direction}><head><meta charset='utf-8'>",
             f"<meta name='viewport' content='width=device-width,initial-scale=1'>",
             f"<title>{html_mod.escape(S['plan_title'])}: {html_mod.escape(plan['topic'])}</title>",
             f"<style>{HTML_CSS}</style></head><body>"]
    parts.append(f"<h1>{html_mod.escape(S['plan_title'])}: {html_mod.escape(plan['topic'])}</h1>")
    parts.append(f"<div class='byline'>{html_mod.escape(S['by'])} &middot; "
                 f"{html_mod.escape(S['source_line'].format(date=plan['generated_on']))}</div>")
    current_phase = None
    for d in plan["days"]:
        if d["phase"] != current_phase:
            current_phase = d["phase"]
            parts.append(f"<h2 class='phase'>{html_mod.escape(current_phase)}</h2>")
        parts.append("<div class='day'>")
        parts.append(f"<h3>{html_mod.escape(S['day'])} {d['day']} "
                     f"<span class='date'>{d['date']}</span> - {html_mod.escape(d['title'])}</h3>")
        if d["explanation"]:
            parts.append(f"<p>{html_mod.escape(d['explanation'])}</p>")
        parts.append(f"<div class='ex'><b>{html_mod.escape(S['exercise'])}:</b> "
                     f"{html_mod.escape(d['exercise'])}</div>")
        if d.get("link"):
            parts.append(f"<p><a href='{html_mod.escape(d['link'])}'>{html_mod.escape(S['read_more'])}</a></p>")
        parts.append("</div>")
    parts.append(f"<div class='src'><b>{html_mod.escape(S['article_heading'])}:</b> "
                 f"<a href='{plan['article_url']}'>{html_mod.escape(plan['resolved_title'])}</a>")
    for b in plan["books"]:
        year = f" ({b['year']})" if b.get("year") else ""
        parts.append(f"<br><b>{html_mod.escape(S['books_heading'])}:</b> "
                     f"<a href='{b['url']}'>{html_mod.escape(b['title'])}</a> "
                     f"- {html_mod.escape(b['author'])}{year}")
    for p in plan["papers"]:
        parts.append(f"<br><b>{html_mod.escape(S['papers_heading'])}:</b> "
                     f"<a href='{p['url']}'>{html_mod.escape(p['title'])}</a> ({p['published']})")
    parts.append("</div></body></html>")
    path.write_text("\n".join(parts), encoding="utf-8")


def write_ics(plan, S, path):
    def esc(t):
        return (t or "").replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;").replace("\n", "\\n")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//KhaledDawod//ostaz-30-day-plan//EN",
             "CALSCALE:GREGORIAN"]
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", plan["topic"]).strip("-") or "topic"
    for d in plan["days"]:
        dt = d["date"].replace("-", "")
        desc = d["exercise"]
        if d.get("link"):
            desc += " | " + d["link"]
        lines += [
            "BEGIN:VEVENT",
            f"UID:ostaz-30-day-plan-{slug}-day{d['day']}@khaleddawod",
            f"DTSTAMP:{stamp}",
            f"DTSTART:{dt}T180000",
            f"DTEND:{dt}T190000",
            f"SUMMARY:{esc(S['day'] + ' ' + str(d['day']) + ': ' + d['title'])}",
            f"DESCRIPTION:{esc(desc)}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    path.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")


def write_sources_md(plan, sources, S, path):
    L = [f"# Sources - {plan['topic']}", "",
         f"Checked on {plan['generated_on']}. All sources are free and need no account or key.", ""]
    for s in sources:
        status = s.get("status") or "not checked"
        L.append(f"- [{s['kind']}] {s['title']} - {s['url']} (HTTP {status})")
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ---------- main ----------

def detect_lang(topic, arg):
    if arg != "auto":
        return arg
    return "ar" if re.search(r"[\u0600-\u06FF]", topic) else "en"


def collect(topic, lang):
    """Fetch everything from live sources. Returns (payload, sources)."""
    sources = []
    resolved, st = resolve_topic(topic, lang)
    sources.append({"kind": "wikipedia-resolve", "title": resolved,
                    "url": f"{wiki_base(lang)}/wiki/{urllib.parse.quote(resolved.replace(' ', '_'))}",
                    "status": st})
    summary, st = fetch_summary(resolved, lang)
    article_url = (summary.get("content_urls", {}).get("desktop", {}).get("page")
                   or f"{wiki_base(lang)}/wiki/{urllib.parse.quote(resolved.replace(' ', '_'))}")
    sources.append({"kind": "wikipedia-summary", "title": resolved, "url": article_url, "status": st})
    sections, st = fetch_sections(resolved, lang)
    extract, _ = fetch_article_extract(resolved, lang)
    bodies = split_extract_sections(extract)
    intros = {}
    for sec in sections:
        body = bodies.get(sec["title"], "")
        intros[sec["index"]] = first_sentences(_WS_RE.sub(" ", body))
    books, st = fetch_books(topic, lang)
    for b in books:
        sources.append({"kind": "open-library", "title": b["title"], "url": b["url"], "status": st})
    papers, st = fetch_papers(topic)
    for p in papers:
        sources.append({"kind": "arxiv", "title": p["title"], "url": p["url"], "status": st})
    payload = {"topic": topic, "resolved_title": resolved, "summary": summary,
               "sections": sections, "section_intros": intros,
               "books": books, "papers": papers, "article_url": article_url}
    return payload, sources


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Turn any topic into a 30-day learning plan with simple "
                    "explanations, daily exercises and the best free sources.")
    ap.add_argument("--topic", help="What you want to learn (any language).")
    ap.add_argument("--lang", choices=["auto", "en", "ar"], default="auto",
                    help="Plan language. auto = Arabic if the topic is Arabic, else English.")
    ap.add_argument("--days", type=int, default=30, help="Plan length (default 30).")
    ap.add_argument("--level", choices=["beginner", "intermediate"], default="beginner",
                    help="beginner: more practice days and recall exercises (default). "
                         "intermediate: faster pace, application and comparison exercises.")
    ap.add_argument("--start-date", default=None,
                    help="First study day, YYYY-MM-DD (default: tomorrow).")
    ap.add_argument("--out", default="out", help="Output folder (default: out/).")
    ap.add_argument("--from-json", default=None,
                    help="Use saved source data instead of fetching (offline/testing).")
    ap.add_argument("--save-json", default=None,
                    help="Save fetched source data to this file.")
    args = ap.parse_args(argv)

    if not args.topic:
        ap.error("tell me what you want to learn: --topic \"your topic\"")

    lang = detect_lang(args.topic, args.lang)
    S = STRINGS[lang]
    check_date = date.today().isoformat()
    start = (date.fromisoformat(args.start_date) if args.start_date
             else date.today() + timedelta(days=1))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    if args.from_json:
        payload = json.loads(Path(args.from_json).read_text(encoding="utf-8"))
        sources = payload.get("sources", [])
        payload = payload["payload"] if "payload" in payload else payload
    else:
        print(f"Fetching free sources for: {args.topic} ({lang}) ...", file=sys.stderr)
        payload, sources = collect(args.topic, lang)
        for s in sources:
            print(f"  [{s['status']}] {s['kind']}: {s['url']}", file=sys.stderr)

    if args.save_json:
        Path(args.save_json).write_text(json.dumps(
            {"payload": payload, "sources": sources}, ensure_ascii=False, indent=2),
            encoding="utf-8")

    plan = build_plan(args.topic, payload["resolved_title"], payload.get("summary"),
                      payload.get("sections", []), payload.get("section_intros", {}),
                      payload.get("books", []), payload.get("papers", []),
                      payload["article_url"], lang, args.days, start, check_date,
                      level=args.level)

    write_markdown(plan, S, out / "plan.md")
    write_html(plan, S, out / "plan.html")
    write_ics(plan, S, out / "plan.ics")
    (out / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    write_sources_md(plan, sources, S, out / "SOURCES.md")

    print(f"Done. {args.days}-day plan for '{args.topic}' written to {out}/", file=sys.stderr)
    print(f"  plan.md  plan.html  plan.ics  plan.json  SOURCES.md", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
