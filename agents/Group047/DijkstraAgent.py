"""Milestone 2 baseline: one-ply shortest-path (Dijkstra) heuristic.

For every empty cell, imagine playing there and measure
    score = opponent's shortest path - our shortest path
where a shortest path is the number of empty cells a side still needs to
connect its edges (see hex_utils.shortest_path_length). The highest score
wins; ties go to the cell that shortens our path most, then to the more
central cell, then at random.

This finds immediate wins (our distance becomes 0) and blocks the
opponent's shortest route, but it does not look ahead and does not
understand bridges/virtual connections. It is a benchmark, not a
competitive agent.
"""

import random
import sys
import traceback

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group047.hex_utils import (
    INF,
    centrality,
    empty_cells,
    flatten,
    opening_move,
    shortest_path_length,
    should_swap,
)


class DijkstraAgent(AgentBase):
    def __init__(self, colour: Colour):
        super().__init__(colour)

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        n = board.size
        if turn == 1:
            return opening_move(n)
        if turn == 2 and should_swap(opp_move, n):
            return Move(-1, -1)

        cells = flatten(board)
        empties = empty_cells(cells)
        try:
            best = self._best_cell(cells, empties, n)
        except Exception:
            # never lose to a crash: fall back to any legal move
            traceback.print_exc(file=sys.stderr)
            best = random.choice(empties)
        x, y = divmod(best, n)
        return Move(x, y)

    def _best_cell(self, cells: list, empties: list[int], n: int) -> int:
        me = self.colour
        opp = me.opposite()
        best_key, best_cell = None, empties[0]

        for i in empties:
            cells[i] = me
            my_d = shortest_path_length(cells, me, n)
            if my_d == 0:
                cells[i] = None
                return i  # winning move
            opp_d = shortest_path_length(cells, opp, n)
            cells[i] = None

            key = (min(opp_d, INF) - my_d, -my_d, centrality(i, n), random.random())
            if best_key is None or key > best_key:
                best_key, best_cell = key, i
        return best_cell
