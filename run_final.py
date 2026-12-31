"""Run the trained creator on days it has never seen.

    python run_final.py                                  # the three days before today
    python run_final.py --dates 2026-12-31,2027-01-01,2027-01-02

It refuses dates that were used in the improvement loop, so the three puzzles
really are unseen news. Each puzzle is played by the three personas and written
to puzzles/final-N.json, then checked with the assignment's own checker.
"""
import argparse
import datetime
import json
import os
import random

from crossword import creator as creator_mod
from crossword import news, player, validate, view


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dates", help="comma separated news dates, one per puzzle")
    parser.add_argument("--state", default="state/creator_state.json")
    parser.add_argument("--out", default="puzzles")
    parser.add_argument("--corpus", default="data/news")
    args = parser.parse_args()
    if args.dates:
        days = [d.strip() for d in args.dates.split(",") if d.strip()]
    else:
        today = datetime.date.today()
        days = [(today - datetime.timedelta(days=i)).isoformat() for i in (3, 2, 1)]
    creator = creator_mod.Creator(args.state)
    seen = set(creator.state.get("seen_dates", []))
    overlap = [d for d in days if d in seen]
    if overlap:
        raise SystemExit(f"these days were already used in the loop: {overlap}")
    os.makedirs(args.out, exist_ok=True)
    for index, day in enumerate(days, start=1):
        corpus = news.load_day(day, cache_dir=args.corpus)
        puzzle = creator.make_puzzle(day, corpus, f"final-{index}", random.Random(f"final-{day}"))
        answers = {w["id"]: w["answer"] for w in puzzle["words"]}
        board = view.puzzle_view(puzzle)
        puzzle["plays"] = [player.Player(corpus, persona).play(
            board, lambda wid, guess: guess == answers[wid]) for persona in player.PERSONAS]
        problems = validate.check_puzzle(puzzle)
        path = os.path.join(args.out, f"final-{index}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(puzzle, fh, indent=1)
        solved = ", ".join(f"{p['persona']}={p['words_solved']}" for p in puzzle["plays"])
        print(f"final-{index} {day}: {solved} | checker: {'PASS' if not problems else problems}")


if __name__ == "__main__":
    main()
