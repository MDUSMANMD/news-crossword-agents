"""Run the self-improvement loop.

    python run_loop.py                     # five rounds on the last five days of news
    python run_loop.py --dates 2026-12-26,2026-12-27,2026-12-28,2026-12-29,2026-12-30

Nothing is edited by hand between rounds: each round reads the play results and
updates state/creator_state.json before the next puzzle is built.
"""
import argparse
import datetime

from crossword import loop


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dates", help="comma separated news dates, one per round")
    parser.add_argument("--rounds", type=int, default=5, help="number of rounds")
    parser.add_argument("--state", default="state/creator_state.json")
    parser.add_argument("--log", default="improvement_log.json")
    parser.add_argument("--out", default="runs")
    args = parser.parse_args()
    if args.dates:
        days = [d.strip() for d in args.dates.split(",") if d.strip()]
    else:
        today = datetime.date.today()
        days = [(today - datetime.timedelta(days=i)).isoformat() for i in range(args.rounds, 0, -1)]
    loop.run(days, state_path=args.state, log_path=args.log, out_dir=args.out)


if __name__ == "__main__":
    main()
