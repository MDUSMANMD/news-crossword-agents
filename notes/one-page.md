# One page

## Key choices

**Two free sources, both keyed by date.** Google News search results restricted
to a single day give real headlines with publishers and dates. The Wikipedia
current-events page for the same day gives one clean sentence per story and the
news article it cites, which is fetched for its text where the publisher allows.
I needed a source that can be asked for *any* past day, because the loop has to
run on five different days and the final run on three days the creator has not
seen. Publisher RSS feeds only carry the last day or two, so they could not do
that job.

**No model.** Every decision is ordinary Python: word extraction, a board
filler that backtracks until the crossing letters agree, and a scoring function
for the player. Nothing needs a key, an account or a network call beyond the
news itself, and the same input always produces the same puzzle.

**The creator carries a belief about its reader.** A persona reads its own
section in full and only remembers a name from the other sections if it appeared
in several headlines. The creator uses that belief to choose which words to put
in the puzzle, and the loop is what corrects the belief. Without a belief it
would be choosing blind: whether a sports fan knows a name is not a property of
the name.

**The player is not given the answers, and not even the answers' topics.** It
gets the board, the clue, the word length and the letters already filled in. After
each guess it learns only right or wrong. Its knowledge comes from the day's news
it was allowed to read.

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

**Reporting the target as met.** The last two rounds in the log miss it. The
honest version is more useful than a log that only contains good days.

## What the creator learned

Round 1 it aimed at 2-3 solved: it preferred rare, article-only words and kept
little of the source sentence in the clue. The play results said the personas were
solving far fewer than it predicted, so it raised how often a name has to appear
in headlines before a skimming reader keeps it, aimed the next puzzle higher, and
kept more of the source sentence in each clue. By round 2 the same three personas
solved 6, 5 and 7 of 8.

What it learned is narrow and specific: **a name has to be repeated across the
day's headlines to be fair to a reader who only skims your section**, and a clue
has to keep most of its sentence or the reader cannot find the story at all. Both
are in the log as numbers, not as prose.

## Did it improve

Yes, then it hit a ceiling that is not about the loop. Rounds 1-3 went 2/2/3,
6/5/7, 5/6/5. Round 4 held at 4/6/4. Round 5 collapsed to 2/3/3, and that day's
news was half the size of the others (52 sports headlines against 100). When a
day's news does not contain enough names that appear in several headlines, the
creator cannot build a puzzle that lands in the band, and it says so in the log
rather than pretending. The fix is more news per day, not a cleverer update rule.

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
