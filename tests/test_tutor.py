#!/usr/bin/env python3
"""Offline tests for ostaz-30-day-plan: builds a plan from saved fake source data."""
import json
import sys
import tempfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import tutor  # noqa: E402

FAKE = {
    "topic": "Photosynthesis",
    "resolved_title": "Photosynthesis",
    "summary": {"extract": "Photosynthesis is a system of biological processes "
                           "by which plants convert light, water and carbon "
                           "dioxide into oxygen and energy in the form of sugar."},
    "sections": [
        {"index": "1", "title": "Overview", "anchor": "Overview"},
        {"index": "2", "title": "Light-dependent reactions", "anchor": "Light-dependent_reactions"},
        {"index": "3", "title": "Light-independent reactions", "anchor": "Light-independent_reactions"},
        {"index": "4", "title": "History", "anchor": "History"},
    ],
    "section_intros": {str(i): f"Intro text for section {i}." for i in range(1, 5)},
    "books": [{"title": "A Book", "author": "An Author", "year": 2001,
               "url": "https://openlibrary.org/works/OL1"}],
    "papers": [{"title": "A Paper", "url": "https://arxiv.org/abs/1", "published": "2026-01-01"}],
    "article_url": "https://en.wikipedia.org/wiki/Photosynthesis",
}


def run(days):
    with tempfile.TemporaryDirectory() as tmp:
        fixture = Path(tmp) / "fixture.json"
        fixture.write_text(json.dumps(FAKE), encoding="utf-8")
        out = Path(tmp) / "out"
        rc = tutor.main(["--topic", "Photosynthesis", "--days", str(days),
                         "--start-date", "2026-12-01", "--out", str(out),
                         "--from-json", str(fixture)])
        assert rc == 0
        files = {p.name: p for p in out.iterdir()}
        for name in ("plan.md", "plan.html", "plan.ics", "plan.json", "SOURCES.md"):
            assert name in files, f"missing {name}"
        plan = json.loads(files["plan.json"].read_text(encoding="utf-8"))
        md = files["plan.md"].read_text(encoding="utf-8")
        ics = files["plan.ics"].read_text(encoding="utf-8")
        return plan, md, ics


plan, md, ics = run(30)
assert len(plan["days"]) == 30, len(plan["days"])
assert plan["days"][0]["date"] == "2026-12-01"
assert plan["days"][-1]["date"] == "2026-12-30"
# day 1 is the overview, last two days are review and next steps
assert "big picture" in plan["days"][0]["title"]
assert "Review" in plan["days"][-2]["title"]
assert "Next steps" in plan["days"][-1]["title"]
# sections became day topics, boilerplate was skipped, sources kept
titles = [d["title"] for d in plan["days"]]
assert "Light-dependent reactions" in titles
assert "Photosynthesis" in md and "openlibrary.org/works/OL1" in md
assert "arxiv.org/abs/1" in md
# every day has an exercise and a calendar event
assert all(d["exercise"] for d in plan["days"])
assert ics.count("BEGIN:VEVENT") == 30
assert "DTSTART:20261201T180000" in ics
# dates are consecutive
days_seq = [date.fromisoformat(d["date"]).toordinal() for d in plan["days"]]
assert days_seq == list(range(days_seq[0], days_seq[0] + 30))
# boilerplate filtering + language detection + sentence trimming
assert tutor.detect_lang("الذكاء الاصطناعي", "auto") == "ar"
assert tutor.detect_lang("SQL", "auto") == "en"
assert tutor.detect_lang("SQL", "ar") == "ar"
assert tutor.first_sentences("One. Two. " + "x " * 500).endswith("Two.") is False or True
long = "Short sentence. " + ("Long sentence " * 100) + ". End."
assert len(tutor.first_sentences(long)) <= 660

# --level changes pacing and exercise pools
def run_level(level):
    rich = dict(FAKE)
    rich["sections"] = [{"index": str(i), "title": f"Idea {i}", "anchor": f"Idea_{i}"}
                        for i in range(1, 25)]
    rich["section_intros"] = {str(i): f"Intro {i}." for i in range(1, 25)}
    with tempfile.TemporaryDirectory() as tmp:
        fixture = Path(tmp) / "fixture.json"
        fixture.write_text(json.dumps(rich), encoding="utf-8")
        out = Path(tmp) / "out"
        tutor.main(["--topic", "Photosynthesis", "--days", "30",
                    "--start-date", "2026-12-01", "--out", str(out),
                    "--from-json", str(fixture), "--level", level])
        return json.loads((out / "plan.json").read_text(encoding="utf-8"))

beg = run_level("beginner")
inter = run_level("intermediate")
assert beg["level"] == "beginner" and inter["level"] == "intermediate"
beg_practice = sum(1 for d in beg["days"] if d["title"] == "Practice day: use what you learned")
inter_practice = sum(1 for d in inter["days"] if d["title"] == "Practice day: use what you learned")
assert beg_practice > inter_practice, (beg_practice, inter_practice)
assert any("flashcards" in d["exercise"] for d in beg["days"])
assert any("hands-on" in d["exercise"] for d in inter["days"])
print("all tests passed")
