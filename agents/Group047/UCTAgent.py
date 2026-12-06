"""Baseline MCTS agent (plain UCT, random playouts, tree reuse).

Time per move is `move_time` seconds, reduced when the 5-minute game clock
runs low. For experiments it can be overridden with the environment
variable GROUP047_MOVE_TIME (marked games do not set it).
"""

import os
import random
import sys
import traceback
from time import perf_counter

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group047.hex_utils import opening_move, should_swap
from agents.Group047.mcts import BLUE, EMPTY, RED, UCTSearch, other

GAME_CLOCK_S = 300.0
SAFETY_S = 15.0  # never plan to use the last 15 s of the clock


def to_cells(board: Board) -> list[int]:
    return [
        EMPTY if t.colour is None else (RED if t.colour == Colour.RED else BLUE)
        for row in board.tiles for t in row
    ]


class UCTAgent(AgentBase):
    move_time = 1.0
    search_args: dict = {"c": 0.9}
    search_class = UCTSearch  # subclasses swap in another search (e.g. RAVE)

    def __init__(self, colour: Colour):
        super().__init__(colour)
        self.move_time = float(os.environ.get("GROUP047_MOVE_TIME", self.move_time))
        self.time_used = 0.0
        self.search = None
        # tree kept from our previous move: root is the position after our move
        self.root = None
        self.root_cells: list[int] | None = None
        self.last_iterations = 0

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        start = perf_counter()
        try:
            return self._make_move(turn, board, opp_move)
        except Exception:
            traceback.print_exc(file=sys.stderr)
            empties = [(t.x, t.y) for row in board.tiles for t in row if t.colour is None]
            return Move(*random.choice(empties))
        finally:
            self.time_used += perf_counter() - start

    def _make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        n = board.size
        if turn == 1:
            return opening_move(n)
        if turn == 2 and should_swap(opp_move, n):
            self.root = None
            return Move(-1, -1)

        if self.search is None or self.search.n != n:
            self.search = self.search_class(n, **self.search_args)

        cells = to_cells(board)
        me = RED if self.colour == Colour.RED else BLUE
        empties = cells.count(EMPTY)
        if empties == 1:
            x, y = divmod(cells.index(EMPTY), n)
            return Move(x, y)

        root = self._reuse_tree(cells, opp_move, n, me)
        self.last_iterations = self.search.search(root, cells, self._budget(empties))

        best = self.search.best_move(root)
        self.root = root.children[best]
        self.root.parent = None
        self.root_cells = cells[:]
        self.root_cells[best] = me
        return Move(*divmod(best, n))

    def _reuse_tree(self, cells: list[int], opp_move: Move | None, n: int, me: int):
        """Continue from the subtree of the opponent's reply if the board is
        exactly what we expect; otherwise start a new tree."""
        if (self.root is not None and opp_move is not None and not opp_move.is_swap()
                and self.root.player == me):
            i = opp_move.x * n + opp_move.y
            expected = self.root_cells[:]
            if expected[i] == EMPTY:
                expected[i] = other(me)
                if expected == cells and i in self.root.children:
                    node = self.root.children[i]
                    node.parent = None
                    return node
        return self.search.new_root(other(me))

    def _budget(self, empties: int) -> float:
        """Seconds for this move: move_time, but never so much that the
        remaining clock cannot cover our remaining moves."""
        remaining = GAME_CLOCK_S - SAFETY_S - self.time_used
        our_moves_left = max(empties // 2, 1)
        return max(0.01, min(self.move_time, remaining / our_moves_left))
