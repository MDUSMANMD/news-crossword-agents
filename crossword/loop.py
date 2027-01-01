"""The self-improvement loop.

One command runs every round: the creator writes a puzzle from the day's news,
the three personas play it, the creator reads the results and updates itself,
and the next round starts from the updated creator. The improvement log is
written here, by the code, one entry per round.
"""
import json
import os
import random

from . import creator as creator_mod
from . import news, player, validate, view


def _log_entry(round_no, day, puzzle, plays, notes, before, after):
    return {
        "round": round_no,
        "news_date": day,
        "puzzle_id": puzzle["puzzle_id"],
        "words": [{"id": w["id"], "answer": w["answer"], "topic": w["topic"]} for w in puzzle["words"]],
        "plays": [{"persona": p["persona"], "words_solved": p["words_solved"],
                   "gave_up": p["gave_up"], "attempts": len(p["attempts"])} for p in plays],
        "expected": puzzle.get("expected", {}),
        "what_changed": notes,
        "settings_before": before,
        "settings_after": after,
    }


def play_round(day, creator, puzzle_id, corpus_dir="data/news"):
    corpus = news.load_day(day, cache_dir=corpus_dir)
    before = json.loads(json.dumps({k: creator.state[k] for k in ("headline_weight", "clue_keep", "topic_quota")}))
    puzzle = creator.make_puzzle(day, corpus, puzzle_id)
    answers = {w["id"]: w["answer"] for w in puzzle["words"]}
    board = view.puzzle_view(puzzle)
    plays = []
    for persona in player.PERSONAS:
        agent = player.Player(corpus, persona)
        plays.append(agent.play(board, lambda wid, guess: guess == answers[wid]))
    puzzle["plays"] = plays
    problems = validate.check_puzzle(puzzle)
    if problems:
        raise RuntimeError(f"{puzzle_id} failed the checker: {problems}")
    notes = creator.observe(puzzle, plays, corpus)
    creator.state["round"] += 1
    if day not in creator.state["seen_dates"]:
        creator.state["seen_dates"].append(day)
    after = json.loads(json.dumps({k: creator.state[k] for k in ("headline_weight", "clue_keep", "topic_quota")}))
    entry = _log_entry(creator.state["round"], day, puzzle, plays, notes, before, after)
    creator.state.setdefault("history", []).append(entry)
    creator.save()
    return puzzle, entry


def write_log(entries, path="improvement_log.json"):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(entries, fh, indent=1)
    lines = ["# Improvement log", "",
             "Written by `run_loop.py` after every round. One row per round shows what each",
             "persona solved; the notes say what the creator changed and why.", "",
             "| Round | News date | Sports fan | Entertainment fan | Current affairs fan | Headline weight | Clue keep (sport / entertainment / current affairs) |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for entry in entries:
        solved = {p["persona"]: p["words_solved"] for p in entry["plays"]}
        keep = entry["settings_after"]["clue_keep"]
        lines.append("| {round} | {date} | {s} | {e} | {c} | {hw} | {ks} / {ke} / {kc} |".format(
            round=entry["round"], date=entry["news_date"],
            s=solved.get("sports_fan", 0), e=solved.get("entertainment_fan", 0),
            c=solved.get("current_affairs_fan", 0),
            hw=entry["settings_after"]["headline_weight"],
            ks=keep.get("sports"), ke=keep.get("entertainment"), kc=keep.get("current_affairs")))
    lines.append("")
    for entry in entries:
        lines.append(f"## Round {entry['round']} ({entry['news_date']}, {entry['puzzle_id']})")
        for note in entry["what_changed"]:
            lines.append(f"- {note}")
        lines.append("")
    with open(path.replace(".json", ".md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def run(days, state_path="state/creator_state.json", corpus_dir="data/news",
        log_path="improvement_log.json", out_dir="runs", seed=None):
    creator = creator_mod.Creator(state_path)
    entries = []
    os.makedirs(out_dir, exist_ok=True)
    for day in days:
        round_no = creator.state["round"] + 1
        puzzle, entry = play_round(day, creator, f"round-{round_no}", corpus_dir)
        entries.append(entry)
        with open(os.path.join(out_dir, f"round-{round_no}.json"), "w", encoding="utf-8") as fh:
            json.dump(puzzle, fh, indent=1)
        print(f"round {round_no} {day}: " + ", ".join(
            f"{p['persona']}={p['words_solved']}" for p in puzzle["plays"]))
    write_log(entries, log_path)
    return entries
