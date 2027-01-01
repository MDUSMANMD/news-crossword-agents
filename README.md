# News crossword engine

A creator agent that turns one day of news into a 9x9 crossword, a player agent
that plays it as three personas, a loop that lets the creator improve itself
from nothing but the play results, and a browser game that adapts to the person
playing it.

Python 3.9+, standard library only. No API keys, no database, no paid services,
no machine-learning model.

Play it in a browser: https://mdusmanmd.github.io/news-crossword-agents/

## Run it

```bash
python run_loop.py                 # five rounds, each on a different day's news
python run_final.py                # three puzzles on days the creator has not seen
python check_puzzle.py puzzles/final-*.json
python tools/make_levels.py        # rebuild the three puzzles the web page serves
python tools/make_levels.py --day 2026-12-31   # all three levels from one day's news
```

To reproduce the five rounds in this repo exactly, start from an empty state (the
committed `state/` is the creator *after* those rounds, so a plain run continues
from round 6):

```bash
rm -rf state runs improvement_log.json improvement_log.md
python run_loop.py --dates 2026-12-26,2026-12-27,2026-12-28,2026-12-29,2026-12-30
```

`run_loop.py` writes `state/creator_state.json` (what the creator believes after
each round), `improvement_log.json` and `improvement_log.md` (one entry per round)
and `runs/round-N.json` (each puzzle with how the personas played it).

`runs/` and `improvement_log.*` are written by `run_loop.py` and never edited by
hand: every number in them, including the scores beside each run file, comes out
of that command, and a clean checkout reproduces them byte for byte.

`run_final.py` refuses dates that appear in the loop's history, plays the three
puzzles with the same personas, writes `puzzles/final-1..3.json` and runs the
assignment's own `check_puzzle.py` over each one.

Both scripts fetch the news for the dates they are given and cache it under
`data/news/<date>.json`. Pass `--dates 2026-12-26,2026-12-27` to pin the days;
without it the loop takes the five days before today and the final run the three
days before today.

## Where the news comes from

`crossword/news.py`, three free sources, all keyed by date, all fetched over
plain HTTPS:

* **The papers' own feeds.** The Hindu, Hindustan Times and NDTV, one feed per
  section (sport, entertainment, national, international). This is the daily
  pull: run it today and you get today's paper. The feeds only carry the last
  day or so.
* **Google News search**, restricted to one day with the `after:`/`before:`
  operators. This is what reaches back to an exact past day, which the
  reproducible runs need.
* **The English Wikipedia current-events page** for the day, one sentence per
  story with the article it cites; the cited article is fetched for its text
  where the publisher allows it.

Everything is cached under `data/news/<date>.json`, and the pulls for every day
this repo has run are committed, so a clone repeats the runs offline, word for
word, without touching the network. Every answer in a puzzle carries the headline and
the URL it came from, and the page lists them under the grid.

## The daily job

`.github/workflows/daily.yml` pulls the previous day's news from the papers'
feeds, rebuilds the three level puzzles, checks every one with the assignment's
own `check_puzzle.py`, and commits the news pull and the puzzles only if
something changed. A day too thin to build three clean puzzles fails the job and
changes nothing, so the page keeps the last good puzzle.

The job was verified by manual dispatch on 31 December, which is the only run in
the Actions history. Its 06:00 IST schedule is turned off for the submission, so
that nothing can commit after the frozen commit; it can be run by hand from the
Actions tab, and turning the schedule back on is one line in the workflow file.

## How it works

**Creator** (`crossword/creator.py`). Builds the day's word pool, keeps the words
that read like names rather than ordinary vocabulary, and fits eight of them into
a board shape from `crossword/templates.py` so that crossing letters agree. Each
clue is the story sentence with the answer taken out and a blank left where it
was, so it reads as a fill-in-the-blank line rather than a truncated headline.

The creator also carries a belief about its readers: a persona reads its own
section in full, and remembers a name from the other sections only if it turned
up in several headlines. How many repeats that takes, how much of the source
sentence to keep in a clue, and how far above the target to aim are the three
things the loop adjusts.

**Player** (`crossword/player.py`). Three personas with the miss limits from the
brief (3, 4 and 6). A persona gets the board, the clue and the letters already
filled in; after each guess it only learns whether it was right. It solves the
way a reader does: find the story the clue is talking about, then take the word
in that story that the clue left out.

**Loop** (`crossword/loop.py`). One command runs every round. After the personas
play, the creator compares what each one solved with what it predicted, and with
the 5-6 target, then changes its settings before building the next puzzle. No
prompts, code or settings are edited by hand between rounds.

## Results

`improvement_log.md` holds the table. In short: the first version aimed too high
and scored 1, 3 and 4 of 8; the round after it scored 6, 4 and 5, and rounds 3-5
held at or just under the 5-6 target (6/6/5, 6/5/5, 5/6/4). The log prints the
settings behind every round, so the movement can be read rather than taken on
trust.

## The web page

`docs/` is a static page served by GitHub Pages. It plays one puzzle at a time.

1. **Onboarding.** The player picks the sections they follow, then answers a
   five-clue test: five real clues from the day, four options each.
2. **Level.** The test score sets the level: 0-1 correct is beginner, 2-3 is mid,
   4-5 is expert. The three levels are three settings on the same creator
   (`DIFFICULTY` in `crossword/creator.py`): how much of the story a clue keeps,
   how strongly it prefers headline words, and how often a name has to appear
   before a skimming reader is expected to keep it. Each level has its own
   puzzle, built from a different day (`docs/puzzles/*.json`).
3. **Play.** Click a clue or a cell, type, arrows move, space switches direction,
   backspace deletes. Check letters, reveal a word, clear the grid. A progress
   bar fills as words come out right.
4. **Achievements.** First word, whole grid, no hints, no wrong letters, under
   three minutes, moved up a level. Each is a named rule in `docs/app.js`.
5. **Adaptive.** Finish with seven or more of eight and at most one hint and the
   page offers the next level up; finish with four or fewer and two or more
   hints and it offers the level below.
6. **Tracking.** Per puzzle the page records the time on each clue, the number of
   wrong letters typed, hints used, checks used, clues abandoned and completion,
   and keeps them in a profile that survives reloads.

## The player profile (usable by another game)

The profile is one plain JSON document in `localStorage` under
`news-crossword.profile.v1`, schema `news-crossword.player/1`. Any other page on
the same origin can read it without touching this code:

```js
const profile = window.NewsCrosswordProfile.get();   // the document
window.NewsCrosswordProfile.subscribe(fn);           // called on every change
window.NewsCrosswordProfile.exportJSON();            // pretty printed
```

It is also downloadable from the finished screen ("Download my profile"), so a
game on another origin can be handed the file.

```json
{
  "schema": "news-crossword.player/1",
  "player": {
    "id": "p-8fk2m1",
    "onboarded": true,
    "interests": ["sports", "current_affairs"],
    "level": "mid",
    "level_set_at": "2027-01-01T00:12:04.112Z",
    "created_at": "2027-01-01T00:11:20.004Z",
    "test": { "score": 3, "of": 5, "answers": [{ "clue": "...", "answer": "CHINA", "picked": "CHINA", "right": true }] }
  },
  "puzzles": [
    {
      "puzzle_id": "level-mid",
      "level": "mid",
      "news_date": "2026-12-29",
      "started_at": "2027-01-01T00:12:10.000Z",
      "finished_at": "2027-01-01T00:16:41.000Z",
      "duration_ms": 271000,
      "solved": 7,
      "total": 8,
      "completion": 0.875,
      "wrong_letters": 4,
      "hints_used": 1,
      "checks_used": 2,
      "clues_abandoned": 1,
      "time_per_clue_ms": { "1A": 24000, "2D": 51000 }
    }
  ],
  "achievements": [{ "id": "first-word", "label": "First word in the grid", "at": "2027-01-01T00:12:44.000Z" }],
  "totals": { "puzzles": 1, "solved": 7, "time_ms": 271000, "wrong_letters": 4, "hints_used": 1 },
  "updated_at": "2027-01-01T00:16:41.000Z"
}
```

Another game can use `player.level` to pick its own difficulty, `player.interests`
to choose content, `totals` to show progress, or `puzzles[].time_per_clue_ms` to
see which clues this person finds slow.

## Honest about what is and is not AI

There is no language model anywhere in this repository and no API key is needed.
Everything that looks like a decision is a rule, a score or a setting:

* The **level** is a lookup on the five-clue test score (0-1 beginner, 2-3 mid,
  4-5 expert). It is arithmetic, not a model.
* **Achievements** are conditions in `docs/app.js` (`hints === 0`,
  `duration < 180000`, and so on).
* The **adaptive step** is a threshold: seven or more of eight with at most one
  hint moves up, four or fewer with two or more hints moves down.
* The **creator's learning** is the loop in `crossword/loop.py`: it compares what
  each persona solved with what it predicted and nudges three settings. The
  settings and their movement are printed in `improvement_log.md` for every
  round.
* The **personas** are keyword matching over the day's news, not readers and not
  models. Their miss limits come from the brief.

What is genuinely agent-like is the shape: a creator that writes puzzles, a
player that tries them, and a loop that changes the creator from the results.

## Layout

```
check_puzzle.py, sample_puzzle.json   the assignment's own files
crossword/news.py                     the day's news (papers' feeds, Google News, Wikipedia), cached
crossword/text.py                     tokens, sentences, wiki markup
crossword/grid.py                     board shapes, filling, board checks
crossword/templates.py                board shapes (generated by tools/make_templates.py)
crossword/creator.py                  the creator agent and its three level settings
crossword/player.py                   the three personas
crossword/loop.py                     the improvement loop and its log
crossword/validate.py                 runs the assignment's checker
run_loop.py, run_final.py             the two commands
tools/make_levels.py                  builds docs/puzzles/*.json and docs/test.json
docs/                                 the page: onboarding, test, play, profile
notes/one-page.md                     the one page the assignment asks for
notes/explainer.md                    how to run it and explain it
```
