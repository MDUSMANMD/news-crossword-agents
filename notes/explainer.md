# How to run it, and how to talk about it

Written for the 30-minute call. Everything here matches the code in this repo.

## Run it (2 minutes)

```bash
rm -rf state runs improvement_log.json improvement_log.md   # start from nothing
python run_loop.py --dates 2026-12-26,2026-12-27,2026-12-28,2026-12-29,2026-12-30
python run_final.py --dates 2026-12-31,2027-01-01,2027-01-02   # the 3 puzzles you send
python check_puzzle.py puzzles/final-*.json    # the employer's checker, all PASS
python tools/make_levels.py                    # the three puzzles the web page serves
```

The days' news is already cached in the repo, so this runs offline in about a
second and reproduces the committed log exactly. The first command prints one
line per round:

```
round 1 2026-12-26: sports_fan=3, entertainment_fan=3, current_affairs_fan=4
round 2 2026-12-27: sports_fan=7, entertainment_fan=5, current_affairs_fan=6
...
```

That is the whole demo. Open `improvement_log.md` next to it.

The page is at https://mdusmanmd.github.io/news-crossword-agents/ and needs no
server: it is static files in `docs/`.

## What to say, in order

**1. What the thing does.** One day of news in, one 9x9 crossword out: eight
words that cross each other, each clued from the story it came from. Then three
simulated readers play it, and the maker of the puzzle reads their scores and
changes how it makes the next one. On the web page a real person plays the same
kind of puzzle, and the page keeps a profile of how they play.

**2. Where the news comes from.** Three free sources, all asked for a specific
date. The papers' own feeds (The Hindu, Hindustan Times, NDTV) give the day's
stories as the day happens. Google News search with `after:`/`before:` reaches
back to an exact past day, which is what makes a re-run reproducible. The day's
Wikipedia current-events page adds one sentence per story with the article it
cites, and that article's text is fetched where the publisher allows it.

Say the honest part too: the paper feeds only carry the last day or so, which is
why the other two sources exist, and why a run for an old date leans on the
cached pull in `data/news/<date>.json`.

**3. How a puzzle gets built.** The code pulls the day's names out of those
headlines and articles, keeps the ones that behave like names (always
capitalised, never a piece of a longer name), and fits eight of them into a board
shape so the crossing letters agree. The board shapes are pre-computed and
checked against the same rules `check_puzzle.py` uses, so a finished puzzle
cannot fail the checker. The clue is the source sentence with the answer taken
out and a blank left where it was: "Tennis: Jakub Mensik joins Jessica Pegula in
swapping ___ for Asics on the tennis court".

**4. The loop, which is the actual point.** After each puzzle the three personas
play it. Each one reads its own section in full and skims the rest, so they
remember different things. The creator compares what each solved with what it
predicted, and with the 5-6 target from the brief, then moves four settings: how
strongly it prefers words that were in headlines, how much of the story a clue
keeps, how often a name must appear before a skimming reader keeps it, and how
many words it aims for. No prompts and no code are touched between rounds. The
log prints the settings before and after every round, so you can read the
movement instead of taking it on trust. The three readers have the miss limits
the brief asks for: three misses for the sports reader, four for entertainment,
six for current affairs.

**5. What improved and what did not.** The first round was 3/3/4 of 8, under the
target of five or six on all three. The second was 7/5/6: the sports reader
overshot by one, and the other two landed in the band. The third was 7/6/5, the
sports reader over again; the fourth sat inside the band on all three at 6/5/5;
the fifth was 6/6/4, one short on current affairs. So the honest line is that it
improved sharply and then held, with two overshoots and two misses, and the log
says what it changed after each. The reason round one was bad is in the log too:
the creator had no idea how much of a story a skimming reader keeps, so it aimed
too high. Say what the log shows it moved: how much of the story a clue keeps
(sport 0.55 up to 0.62, then down to 0.54 as that reader kept overshooting), the
headline weight (0.25 to 0.35, down to 0.31, back to 0.33), how often a name must
repeat (2.0 to 2.25), and how many words it aims for (half a word higher).

**6. The web page.** Four things, all of them rules written in `docs/app.js`:

* Onboarding: pick the sections you follow, then five real clues with four
  options each. The score sets the level (0-1 beginner, 2-3 mid, 4-5 expert).
* Three levels: three settings on the same creator, each with its own puzzle
  from a different day.
* Achievements and the adaptive step: seven or more of eight with at most one
  hint offers the next level up; four or fewer with two or more hints offers the
  level below.
* Tracking: time per clue, wrong letters, hints, checks, clues abandoned and
  completion, saved in a profile that survives a reload and can be downloaded.

**7. The profile is reusable.** It is one JSON document in `localStorage` under
`news-crossword.profile.v1`, schema `news-crossword.player/1`, readable by any
other page on the same origin through `window.NewsCrosswordProfile.get()`, and
downloadable as a file for a game on another origin. The README has the full
schema. The point: the same player record can drive another game's difficulty.

**8. What is not AI, said out loud.** There is no language model in this repo and
no API key. The level is a lookup on the test score. The achievements are
conditions like `hints === 0`. The adaptive step is a threshold. The creator's
learning is three numbers nudged by a comparison in `crossword/loop.py`. The
personas are keyword matching, not readers. What is agent-like is the shape:
a creator that writes puzzles, players that try them, and a loop that changes
the creator from the results. Say it before they ask.

## Questions they will probably ask

**"Is the clue generation a model?"** No. The clue is the source sentence with
the answer removed and a blank in its place, trimmed to a share of the sentence,
with the headline's Title Case flattened to sentence case and a section word in
front when the story itself uses one of the words on the fixed per-section list.
Where the story uses none, the label is left off rather than guessed.

**"Why are the answers mostly names?"** Because the creator prefers words that
are capitalised nearly every time they appear; names are what a reader carries
away from a day of news. The filter is in `_pool_index`, and it falls back to no
filter on a thin day.

**"Is the same puzzle generated twice?"** Same day and same round, yes: the
random seed is `f"{day}-{round}"`, so a run repeats exactly. Remove one headline
from the day's file and seven of the eight answers change, which shows the words
come from the news, not from a list.

**"What happens if a day is thin?"** The creator widens its word filter and can
still fill a board; if a day has nothing usable, `run_final.py` fails loudly
rather than shipping a bad puzzle.

## If something breaks on the call

* `python run_loop.py` needs internet for the news on the first run of a day;
  after that `data/news/<date>.json` is used.
* The page is static; if the live URL is slow, open `docs/index.html` locally
  with `python -m http.server` from the repo root and go to `/docs/`.
