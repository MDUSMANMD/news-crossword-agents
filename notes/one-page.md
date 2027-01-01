## Key choices

**Free sources, all keyed by date.** The papers' own feeds (The Hindu, Hindustan
Times, NDTV) give the day's stories as the day happens: that is the pull the
daily job reads.
They only carry the last day or so, so a second source reaches back to an exact
past day: Google News search restricted to one day with the `after:`/`before:`
operators. The Wikipedia current-events page for the same day adds one clean
sentence per story and the article it cites, fetched for its text where the
publisher allows. Every answer in a puzzle carries the headline and URL it came
from, and the day's pull is cached under `data/news/<date>.json` so a run
repeats without the network.

**What a puzzle is, since the brief fixes it.** A 9x9 grid, exactly eight words,
all eight connected, every maximal run of letters listed as a word, and every
answer and every clue taken from that day's news. The creator builds only from
that day's pull, and the repo ships the assignment's own `check_puzzle.py`, which
is run over every puzzle before it is written out.

**A clue is a sentence from that day's story with the answer blanked out.** Not
a written clue: the source sentence, the answer removed and a blank left where it
was, then trimmed to a share of the sentence that the creator's own setting
decides, stopping at a comma or a joining word near that point. Headline Title
Case is flattened to sentence case: acronyms and the words the story capitalises
elsewhere keep their capitals, and a name that only ever appears in a headline
can come out lowercase. Every clue carries its blank. When the answer sits past
the point where the clue would be cut, the creator keeps the sentence whole
rather than drop the blank, so a few clues are longer than a tight cut would make
them. That is the honest description, and it is why clues sometimes read like a
line from a newspaper rather than a riddle.

**No model.** Every decision is ordinary Python: word extraction, a board filler
that backtracks until the crossing letters agree, and a scoring function for the
player. Nothing needs a key, an account or a network call beyond the news itself,
and given the same dates the same puzzle comes out.

**The creator carries a belief about its reader.** A persona reads its own
section in full and only remembers a name from the other sections if it appeared
in several headlines. The creator uses that belief to choose which words to put
in the puzzle, and the loop is what corrects the belief. Without a belief it
would be choosing blind: whether a sports fan knows a name is not a property of
the name.

**The player is not given the answers, and not even the answers' topics.** It
gets the board, the clue, the word length and the letters already filled in.
After each guess it learns only right or wrong. Its knowledge comes from the
day's news it was allowed to read. The three personas have the miss limits the
brief asks for: three misses for the sports reader, four for entertainment, six
for current affairs.

**A page a person can actually play.** `docs/` is a static page served by GitHub
Pages: pick your sections, answer a five-clue test that sets your level
(beginner, mid, expert), then play a puzzle built with that level's settings.
Achievements, a progress bar and an adaptive step up or down are rules written in
`docs/app.js`, not a model. The page records time per clue, wrong letters, hints,
checks, clues abandoned and completion into a profile kept in `localStorage`
(schema `news-crossword.player/1`), downloadable as JSON and readable by any
other game on the same origin.

## What I rejected

**A language model for clues.** It would have written better clues, and it would
have made the whole thing un-runnable without a key. The assignment says the
improvement has to come from play results, and a model in the loop hides where
the improvement came from.

**Resolving Google News article links.** The links redirect through a signed
Google page that refuses a plain HTTP client, and the workaround needs a browser.
I used the digest's own citations instead, which are direct publisher URLs.

**A player that can be tuned.** The player is fixed. Only the creator learns. If
both changed, a rising score would prove nothing.

**Reporting the target as met.** Two rounds overshoot and two fall short. The
honest version is more useful than a log that only contains good days.

## What the creator learned

The first puzzle solved 3, 3 and 4 of 8, and the personas solved 2.0 fewer words
than the creator had predicted. The log records what it changed on that
evidence: it raised how often a name has to appear in headlines before a skimming
reader is expected to keep it, from 2.0 to 2.25; it aimed the next puzzle half a
word higher; it moved its word choice toward words that were in headlines, the
headline weight going from 0.25 to 0.35; and it eased how much of the story a
clue keeps, from 0.55 to 0.62 for sport and entertainment and 0.585 for current
affairs.

Round 2 gave 7, 5 and 6. The sports reader overshot, so the creator tightened:
headline weight 0.35 to 0.33 and the sports clue keep 0.62 to 0.58. Round 3 the
sports reader overshot again, so it tightened once more, to 0.31 and 0.54. Round
4 landed inside the band on all three and it changed nothing. Round 5 the
current-affairs reader got 4, so it eased that section, clue keep 0.585 to 0.62,
and lifted the headline weight back to 0.33.

The number it moved most is the sports clue keep, up to 0.62 and then down to
0.54 as that reader kept overshooting. That is the whole mechanism: four numbers
nudged by how the three readers did, shown round by round in
`improvement_log.md`.

## Did it improve

Yes, with two overshoots and two misses still in it. Rounds went 3/3/4, 7/5/6,
7/6/5, 6/5/5, 6/6/4, and `improvement_log.md` is the artifact with the settings
before and after every round. Round 1 is under the band on all three. Rounds 2
and 3 overshoot on sport, 7 of 8, one over. Round 4 sits inside the band on all
three. Round 5 misses on current affairs at 4. Nine of the fifteen readings sit
at 5 or 6.

An earlier build of this stalled, and it is worth knowing why, because it is not
the build in this repo. In that one, with a single search per topic, the thinnest
day gave 52 sports headlines against 100 on the best day, and the creator could
not find enough names that repeat across headlines to build a fair puzzle: rounds
4 and 5 of that build fell to 2/3/3. Widening the search to ten queries per topic
took every day to about 100 headlines per topic. The ceiling was the news supply,
not the update rule, and the fix was more sources rather than an easier puzzle.

## Where my player is unlike a real person

**It has no memory of crossword conventions.** A person fills `_IGHT` with L or
R without thinking. My player only compares words, so a crossing letter helps it
far less than it helps a person.

**It never guesses from partial knowledge.** A person writes something half
remembered and often gets it. My player answers only when its confidence clears a
fixed bar, so it goes quiet where a person would scribble.

**It cannot use the clue's grammar.** "Who led South Africa's ODI squad" tells a
person the answer is a person. My player treats the words as a bag and needs the
clue's sentence to match a sentence it read.

**It reads the news once, perfectly.** No forgetting, no half-remembering, no
recognising a name without the story. Its knowledge is a switch: it either has
the word or it does not.

Those four gaps are why it needs 6-7 words it knows to solve 5-6, where a person
would solve 5-6 from 6 words they half know.

The three submitted puzzles are built from three days the creator never trained
on, and the day before submission is one of them.
