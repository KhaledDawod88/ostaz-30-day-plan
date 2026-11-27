# ostaz-30-day-plan

A free tool that turns **any topic** into a 30-day learning plan: a simple explanation for each day, a daily exercise, and the best free sources to go deeper. "Ostaz" (أستاذ) is Egyptian Arabic for teacher, and that is what it acts like: day 1 gives you the big picture, the weeks build up from foundations to real practice, and the last days are review and next steps.

Made by **Khaled Dawod**. Free only: no API keys, no accounts, no paid services.

## What you get

Run it on one topic and it writes five files into `out/`:

- **plan.md** - the full 30-day plan as Markdown
- **plan.html** - the same plan as a clean printable page (right-to-left for Arabic topics)
- **plan.ics** - 30 calendar events (one study hour per day) you can import into Google Calendar or Outlook
- **plan.json** - the plan as data, if you want to build on it
- **SOURCES.md** - every source used, with its URL and the day it was checked

## Where the knowledge comes from

Nothing is invented. The tool fetches live, free public sources and **copies** the explanations from them:

- **Wikipedia** (English or Arabic, matched to your topic): the article summary becomes day 1, and the article's own section headings become your day-by-day syllabus with each section's opening text as the explanation
- **Open Library**: free books about the topic
- **arXiv**: recent research papers, for when you want to go deep

Every source URL is printed while it runs and saved with its check date. The exercises (flashcards, teach-a-friend, self-quiz...) are teaching templates, not facts.

## Usage

```bash
python src/tutor.py --topic "Machine learning"
python src/tutor.py --topic "الذكاء الاصطناعي"        # Arabic topic -> Arabic plan, RTL page
python src/tutor.py --topic "Photosynthesis" --lang ar --start-date 2026-12-01
python src/tutor.py --topic "SQL" --days 14 --level intermediate --out my-plan/
```

Options: `--lang auto|en|ar` (default auto), `--level beginner|intermediate`
(beginner, the default: a practice day every 3 days and recall exercises;
intermediate: faster pace with application and comparison exercises), `--days`
(default 30), `--start-date` (default tomorrow), `--out` (default `out/`),
`--save-json` / `--from-json` to save and reuse fetched source data offline.

## Requirements

Python 3.9 or newer. **Standard library only** - nothing to install.

## Sample

See `examples/` for a real generated plan (English and Arabic).

## How it is tested

`python tests/test_tutor.py` runs the plan builder offline against saved source data. The GitHub Actions workflow runs the test and then a live generation on every push, and can be started manually with any topic.

## License

MIT - see LICENSE.
