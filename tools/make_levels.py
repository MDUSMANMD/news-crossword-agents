"""Build the three level puzzles the web page serves.

    python tools/make_levels.py

Same creator as the loop, three settings from crossword/creator.py DIFFICULTY.
Each level takes a different day of news, so the page never serves the same
words twice. Also writes docs/test.json: the five clues the onboarding test
uses, with four options each.
"""
import argparse
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from crossword import creator as creator_mod, news, player, text, view

DAYS = {"beginner": "2026-12-29", "mid": "2026-12-30", "expert": "2026-12-31"}


def build_test(corpus, puzzle, rng):
    """Five clues from the day, each with four options, to set the level."""
    pool = creator_mod.build_pool(corpus)
    by_length = {}
    for word in pool:
        by_length.setdefault(len(word), []).append(word)
    questions = []
    for word in puzzle["words"][:5]:
        answer = word["answer"]
        decoys = [w for w in by_length.get(len(answer), []) if w != answer]
        rng.shuffle(decoys)
        options = [answer] + decoys[:3]
        rng.shuffle(options)
        questions.append({
            "clue": word["clue"],
            "answer": answer,
            "options": options,
            "topic": word["topic"],
            "source": word["source"]["title"],
        })
    return questions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day", help="use this one day's news for all three levels")
    args = parser.parse_args()
    days = dict(DAYS)
    if args.day:
        days = {level: args.day for level in DAYS}
    out_dir = os.path.join(ROOT, "docs", "puzzles")
    os.makedirs(out_dir, exist_ok=True)
    rng = random.Random("levels-v1")
    test = None
    summary = []
    for level, day in days.items():
        corpus = news.load_day(day, cache_dir=os.path.join(ROOT, "data", "news"))
        maker = creator_mod.Creator(difficulty=level)
        puzzle = maker.make_puzzle(day, corpus, f"level-{level}")
        puzzle["level"] = level
        puzzle["difficulty"] = dict(creator_mod.DIFFICULTY[level])
        puzzle["generated_by"] = "tools/make_levels.py" + (" --day" if args.day else "")
        answers = {w["id"]: w["answer"] for w in puzzle["words"]}
        board = view.puzzle_view(puzzle)
        puzzle["plays"] = [player.Player(corpus, persona).play(
            board, lambda wid, guess: answers[wid] == guess) for persona in player.PERSONAS]
        with open(os.path.join(out_dir, f"{level}.json"), "w", encoding="utf-8") as fh:
            json.dump(puzzle, fh, indent=1, sort_keys=True)
        if test is None:
            test = build_test(corpus, puzzle, rng)
        summary.append((level, day, [w["answer"] for w in puzzle["words"]]))
    with open(os.path.join(ROOT, "docs", "test.json"), "w", encoding="utf-8") as fh:
        json.dump({"questions": test}, fh, indent=1, sort_keys=True)
    for level, day, words in summary:
        print(level, day, " ".join(words))
    print("test questions:", len(test))


if __name__ == "__main__":
    main()
