"""Milestone 1 baseline: always plays a legal move.

Plays the centre if it is free, otherwise a random empty cell. Uses the
shared pie-rule policy on turn 2 so swap handling is exercised.
"""

from random import choice

from src.AgentBase import AgentBase
from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group047.hex_utils import empty_cells, flatten, opening_move, should_swap


class LegalMoveAgent(AgentBase):
    def __init__(self, colour: Colour):
        super().__init__(colour)

    def make_move(self, turn: int, board: Board, opp_move: Move | None) -> Move:
        n = board.size
        if turn == 1:
            return opening_move(n)
        if turn == 2 and should_swap(opp_move, n):
            return Move(-1, -1)

        cells = flatten(board)
        centre = (n // 2) * n + n // 2
        if cells[centre] is None:
            return Move(n // 2, n // 2)
        x, y = divmod(choice(empty_cells(cells)), n)
        return Move(x, y)
