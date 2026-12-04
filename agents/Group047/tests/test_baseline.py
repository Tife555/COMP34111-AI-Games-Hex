"""Tests for the Group047 baseline agents.

Run from the repository root:
    python3 -m unittest discover -s agents/Group047/tests -t .
"""

import random
import unittest

from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group047.DijkstraAgent import DijkstraAgent
from agents.Group047.LegalMoveAgent import LegalMoveAgent
from agents.Group047.hex_utils import INF, flatten, shortest_path_length, should_swap

AGENTS = (LegalMoveAgent, DijkstraAgent)


def board_from(rows: list[str]) -> Board:
    n = len(rows)
    return Board.from_string("\n".join(" ".join(r) for r in rows), board_size=n)


def assert_legal(tc: unittest.TestCase, board: Board, move: Move):
    tc.assertIsInstance(move, Move)
    tc.assertFalse(move.is_swap())
    tc.assertTrue(0 <= move.x < board.size and 0 <= move.y < board.size, move)
    tc.assertIsNone(board.tiles[move.x][move.y].colour, f"occupied: {move}")


class TestShortestPath(unittest.TestCase):
    def test_empty_board(self):
        b = Board(5)
        self.assertEqual(shortest_path_length(flatten(b), Colour.RED, 5), 5)
        self.assertEqual(shortest_path_length(flatten(b), Colour.BLUE, 5), 5)

    def test_connected_and_blocked(self):
        b = board_from(["R000", "R000", "R000", "R000"])
        self.assertEqual(shortest_path_length(flatten(b), Colour.RED, 4), 0)
        # a full Red column blocks Blue completely
        self.assertEqual(shortest_path_length(flatten(b), Colour.BLUE, 4), INF)

    def test_own_stones_are_free_opponent_stones_are_walls(self):
        b = board_from(["0R0", "0B0", "000"])
        # Red: (0,1) free, (1,1) blocked -> via (1,0) then (2,0): 2 empties
        self.assertEqual(shortest_path_length(flatten(b), Colour.RED, 3), 2)


class TestAgentsLegal(unittest.TestCase):
    def test_random_positions_always_legal(self):
        rng = random.Random(0)
        for Agent in AGENTS:
            for colour in Colour:
                for _ in range(30):
                    b = Board(11)
                    cells = [(x, y) for x in range(11) for y in range(11)]
                    rng.shuffle(cells)
                    for k, (x, y) in enumerate(cells[: rng.randint(0, 110)]):
                        b.set_tile_colour(x, y, Colour.RED if k % 2 else Colour.BLUE)
                    agent = Agent(colour)
                    assert_legal(self, b, agent.make_move(10, b, Move(*cells[0])))

    def test_single_empty_cell(self):
        for Agent in AGENTS:
            b = Board(5)
            for x in range(5):
                for y in range(5):
                    b.set_tile_colour(x, y, Colour.RED if (x + y) % 2 else Colour.BLUE)
            b.set_tile_colour(3, 1, None)
            self.assertEqual(Agent(Colour.RED).make_move(25, b, Move(0, 0)), Move(3, 1))

    def test_small_boards(self):
        for Agent in AGENTS:
            for n in (1, 2, 3, 5):
                b = Board(n)
                assert_legal(self, b, Agent(Colour.RED).make_move(1, b, None))


class TestSwap(unittest.TestCase):
    def test_policy(self):
        self.assertTrue(should_swap(Move(5, 5), 11))
        self.assertFalse(should_swap(Move(0, 5), 11))
        self.assertFalse(should_swap(Move(5, 10), 11))
        self.assertFalse(should_swap(None, 11))

    def test_swaps_only_on_turn_2(self):
        for Agent in AGENTS:
            b = Board(11)
            b.set_tile_colour(5, 5, Colour.RED)
            self.assertTrue(Agent(Colour.BLUE).make_move(2, b, Move(5, 5)).is_swap())
            # same position later in the game must not swap
            assert_legal(self, b, Agent(Colour.BLUE).make_move(4, b, Move(5, 5)))

    def test_plays_after_being_swapped(self):
        # we opened as Red, opponent swapped: engine makes us Blue for turn 3
        for Agent in AGENTS:
            agent = Agent(Colour.RED)
            b = Board(11)
            first = agent.make_move(1, b, None)
            b.set_tile_colour(first.x, first.y, Colour.RED)
            agent.colour = Colour.BLUE
            assert_legal(self, b, agent.make_move(3, b, Move(-1, -1)))

    def test_opening_not_swapped_by_own_policy(self):
        for Agent in AGENTS:
            self.assertFalse(should_swap(Agent(Colour.RED).make_move(1, Board(11), None), 11))


class TestDijkstraTactics(unittest.TestCase):
    def test_takes_winning_move(self):
        rows = ["0R000", "0R000", "00000", "0R000", "0R000"]
        b = board_from(rows)
        b.set_tile_colour(0, 0, Colour.BLUE)
        self.assertEqual(DijkstraAgent(Colour.RED).make_move(9, b, Move(0, 0)), Move(2, 1))

    def test_blocks_opponent_winning_move(self):
        # Blue needs only (2,2) to connect the left and right edges
        rows = ["00000", "00000", "BB0BB", "00000", "R0000"]
        b = board_from(rows)
        self.assertEqual(DijkstraAgent(Colour.RED).make_move(6, b, Move(2, 4)), Move(2, 2))

    def test_blue_takes_winning_move(self):
        rows = ["00000", "00000", "BB0BB", "R0000", "R0000"]
        b = board_from(rows)
        self.assertEqual(DijkstraAgent(Colour.BLUE).make_move(7, b, Move(3, 0)), Move(2, 2))


if __name__ == "__main__":
    unittest.main()
