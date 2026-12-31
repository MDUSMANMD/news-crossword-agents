# How to run it, and how to talk about it

Written for the 30-minute call. Everything here matches the code in this repo.

## Run it (2 minutes)

```bash
python run_loop.py        # 5 rounds, ~1 min, needs internet for the news
python run_final.py       # the 3 puzzles you send
python check_puzzle.py puzzles/final-*.json    # the employer's checker, all PASS
```

The first command prints one line per round:

```
round 1 2026-12-26: sports_fan=2, entertainment_fan=2, current_affairs_fan=3
```

That is the whole demo. Open `improvement_log.md` next to it.

## What to say, in order

**1. What the thing does.** One day of news in, one 9x9 crossword out: eight
words that cross each other, each clued from the story it came from. Then three
simulated readers play it, and the maker of the puzzle reads their scores and
changes how it makes the next one.

**2. Where the news comes from.** Two free sources, both asked for a specific
date: Google News results for that day, and that day's Wikipedia current-events
page, which also links the news article behind each line. Every clue in every
puzzle carries the article it came from, and the file format records it.

**3. How a puzzle gets built.** The code pulls the day's names out of those
headlines and articles, keeps the ones that behave like names (always capitalised,
never a piece of a longer name), and then fits eight of them into a board shape so
the crossing letters agree. The board shapes are pre-computed and checked against
the same rules `check_puzzle.py` uses, so a finished puzzle cannot fail the
checker. The clue is the source sentence with the answer taken out and a category
word in front.

**4. How a persona plays.** Each one gets the board, the clue and the letters
already filled in. It finds the story the clue is talking about, then takes the
word in that story that the clue left out. It never sees an answer, and after
each guess it only learns right or wrong. The three differ in two ways: which
section they read in full (sports, entertainment, current affairs), and how many
misses in a row they tolerate (3, 4, 6).

**5. How it improves.** The creator predicts how many words each persona will
know. After the round it compares the prediction with the score, and moves three
numbers: how often a name must appear in headlines before a skimming reader keeps
it, how much of the source sentence to keep in the clue, and how far above the
target to aim. That is the whole update rule, and every move is printed in the log.

**6. What the numbers say.** Round 1: 1, 3, 4 of 8. Round 2: 6, 4, 5. Round 3:
6, 6, 5. Round 4: 6, 5, 5. Round 5: 5, 6, 4. Read that honestly: the first
version was too hard, one round of play results fixed most of it, and the last
three rounds sit at or just under the 5-6 target. When one round earlier had
fallen to 2/3/3 the cause was that day's news being half the size, and the fix
was more sources per day, not an easier puzzle.

## Questions you should expect, and the short answers

**"Is the improvement real or is it luck?"** The settings change in the log and
the next round's scores follow the change. Round 1 is the same code as round 2
with three numbers different.

**"Why is the player not an LLM?"** Because then I could not tell whether the
puzzle got better or the player did. The player is frozen; only the creator moves.

**"What would you do with more time?"** More news per day, which is what already
fixed the worst round: one search per topic gave the thinnest day 52 sports
headlines and the puzzle could not be made fair, so I widened it to ten searches
per topic and every day came back to about 100. Next would be more free sources
still, and a second digest for sport and entertainment, which only have article
text on days when the current-events page covers them.

**"Where is your player unlike a real person?"** It has no crossword conventions,
it never guesses from half-knowledge, it cannot use the clue's grammar, and it
either knows a name or does not. That is why it needs 6-7 known words to solve
5-6, where a person would manage from fewer.

**"Why these three numbers?"** They are the only things the play results can
speak to: how famous a name is, how much the clue gives away, and how hard the
creator should aim. Anything else I would have been tuning by hand, which the
brief rules out.

## If they ask you to change something live

- More rounds: `python run_loop.py --rounds 8` (takes the last 8 days).
- Different days: `python run_loop.py --dates 2027-01-01,2027-01-02,...`
- Start from scratch: delete `state/creator_state.json` and run the loop again.
- One puzzle by hand: `python -c "from crossword import creator, news; ..."` — or
  just read `runs/round-N.json`, which holds every puzzle with its plays.
