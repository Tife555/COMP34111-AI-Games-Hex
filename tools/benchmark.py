"""Play many seeded games between two agents and record the results.

Games run in-process (like Hex.py --debug), so agents are not paused and
there is no process isolation; use check_submission.py in Docker for the
marked-game conditions. The 5-minute clock is still enforced.

Usage (from the repository root):
    python tools/benchmark.py -a "agents.Group047.DijkstraAgent DijkstraAgent" \
        -o "agents.DefaultAgents.NaiveAgent NaiveAgent" -n 50

Half the games have the agent as player 1 (Red), half as player 2 (Blue).
Writes a per-game CSV and appends a summary row to benchmarks/RESULTS.md.
"""

import argparse
import csv
import datetime as dt
import importlib
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.Colour import Colour  # noqa: E402
from src.Game import Game  # noqa: E402
from src.Player import Player  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "benchmarks")


def load(spec: str, colour: Colour, seed: int):
    path, cls = spec.split(" ")
    random.seed(seed)
    return getattr(importlib.import_module(path), cls)(colour)


def play(agent_spec, opp_spec, agent_first: bool, seed: int, board_size: int) -> dict:
    specs = [(agent_spec, "agent"), (opp_spec, "opponent")]
    if not agent_first:
        specs.reverse()
    players = [
        Player(name=name, agent=load(spec, colour, seed + k))
        for k, ((spec, name), colour) in enumerate(zip(specs, (Colour.RED, Colour.BLUE)))
    ]
    game = Game(players[0], players[1], board_size=board_size, silent=True)
    r = game.run()
    me = "player1" if agent_first else "player2"
    swapped = game.has_swapped
    return {
        "seed": seed,
        "agent_as": "P1" if agent_first else "P2",
        "swapped": swapped,
        "winner": r["winner"],
        "win_method": r["win_method"],
        "agent_won": r["winner"] == "agent",
        "agent_move_time_s": r[f"{me}_move_time"],
        "agent_turns": r[f"{me}_turns"],
        "total_turns": r["total_turns"],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-a", "--agent", required=True)
    p.add_argument("-o", "--opponent", default="agents.DefaultAgents.NaiveAgent NaiveAgent")
    p.add_argument("-n", "--games", type=int, default=20, help="total games (split between colours)")
    p.add_argument("-s", "--seed", type=int, default=0)
    p.add_argument("-b", "--board_size", type=int, default=11)
    p.add_argument("--no-record", action="store_true", help="do not write files")
    args = p.parse_args()

    rows = []
    for g in range(args.games):
        row = play(args.agent, args.opponent, g % 2 == 0, args.seed + 2 * g, args.board_size)
        rows.append(row)
        print(f"game {g + 1:3d}/{args.games}: agent {row['agent_as']} "
              f"{'WIN ' if row['agent_won'] else 'LOSS'} {row['win_method']}"
              f"{' (swap)' if row['swapped'] else ''}", file=sys.stderr)

    def rate(sub):
        return f"{sum(r['agent_won'] for r in sub)}/{len(sub)}" if sub else "-"

    p1 = [r for r in rows if r["agent_as"] == "P1"]
    p2 = [r for r in rows if r["agent_as"] == "P2"]
    sw = [r for r in rows if r["swapped"]]
    turns = sum(r["agent_turns"] for r in rows)
    ms_per_move = 1000 * sum(r["agent_move_time_s"] for r in rows) / max(turns, 1)
    methods = Counter(r["win_method"] for r in rows)

    summary = (f"| {dt.date.today()} | `{args.agent.split()[1]}` | `{args.opponent.split()[1]}` "
               f"| {args.board_size} | {rate(rows)} | {rate(p1)} | {rate(p2)} | {rate(sw)} "
               f"| {ms_per_move:.1f} | {dict(methods)} | {args.seed} |")
    print(summary)

    if args.no_record:
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{args.agent.split()[1]}_vs_{args.opponent.split()[1]}_{stamp}.csv"
    with open(os.path.join(OUT_DIR, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    md = os.path.join(OUT_DIR, "RESULTS.md")
    if not os.path.exists(md):
        with open(md, "w") as f:
            f.write("# Benchmark results\n\nProduced by `tools/benchmark.py` (in-process, "
                    "not paused; see the script docstring). Win columns are agent wins / games. "
                    "\"Swapped\" counts games in which either side used the pie rule.\n\n"
                    "| Date | Agent | Opponent | Board | Wins | As P1 | As P2 | Swapped games "
                    "| ms/move | End states | Seed |\n"
                    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
    with open(md, "a") as f:
        f.write(summary + "\n")


if __name__ == "__main__":
    main()
