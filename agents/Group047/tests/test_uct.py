"""Tests for the baseline UCT MCTS agent.

Run from the repository root:
    python -m unittest discover -s agents/Group047/tests -t .
"""

import random
import unittest

from src.Board import Board
from src.Colour import Colour
from src.Move import Move

from agents.Group047.mcts import BLUE, RED, Node, UCTSearch
from agents.Group047.RaveAgent import RaveAgent
from agents.Group047.rave import RaveSearch
from agents.Group047.UCTAgent import UCTAgent, to_cells
from agents.Group047.tests.test_baseline import assert_legal, board_from


class TestPlayout(unittest.TestCase):
    def test_full_board_has_one_winner(self):
        s = UCTSearch(5)
        for _ in range(200):
            cells = [0] * 25
            winner = s.playout(cells, RED)
            self.assertIn(winner, (RED, BLUE))

    def test_won_position_keeps_its_winner(self):
        s = UCTSearch(4)
        red_column = to_cells(board_from(["R000", "R000", "R000", "R000"]))
        blue_row = to_cells(board_from(["0000", "BBBB", "0000", "0000"]))
        for _ in range(50):
            self.assertEqual(s.playout(red_column[:], BLUE), RED)
            self.assertEqual(s.playout(blue_row[:], RED), BLUE)

    def test_statistics_are_consistent(self):
        s = UCTSearch(5)
        root = Node(-1, None, BLUE)
        s.search(root, [0] * 25, 0.05)
        self.assertEqual(root.N, sum(ch.N for ch in root.children.values()))
        for ch in root.children.values():
            self.assertEqual(ch.player, RED)
            self.assertLessEqual(ch.W, ch.N)


class TestUCTAgent(unittest.TestCase):
    agent_cls = UCTAgent

    def make(self, colour, seconds=0.05):
        a = self.agent_cls(colour)
        a.move_time = seconds
        return a

    def test_random_positions_legal(self):
        rng = random.Random(1)
        for colour in Colour:
            for _ in range(10):
                b = Board(11)
                cells = [(x, y) for x in range(11) for y in range(11)]
                rng.shuffle(cells)
                for k, (x, y) in enumerate(cells[: rng.randint(0, 115)]):
                    b.set_tile_colour(x, y, Colour.RED if k % 2 else Colour.BLUE)
                assert_legal(self, b, self.make(colour, 0.02).make_move(10, b, Move(*cells[0])))

    def test_single_empty_cell(self):
        b = Board(3)
        for x in range(3):
            for y in range(3):
                b.set_tile_colour(x, y, Colour.RED if (x + y) % 2 else Colour.BLUE)
        b.set_tile_colour(2, 2, None)
        self.assertEqual(self.make(Colour.BLUE).make_move(9, b, Move(0, 1)), Move(2, 2))

    def test_swap_and_play_on(self):
        b = Board(11)
        b.set_tile_colour(5, 5, Colour.RED)
        self.assertTrue(self.make(Colour.BLUE).make_move(2, b, Move(5, 5)).is_swap())

        a = self.make(Colour.RED)
        first = a.make_move(1, Board(11), None)
        b = Board(11)
        b.set_tile_colour(first.x, first.y, Colour.RED)
        a.colour = Colour.BLUE  # opponent swapped
        assert_legal(self, b, a.make_move(3, b, Move(-1, -1)))

    def test_tree_reuse_across_a_game(self):
        """Play a whole game against a random mover; every move must be
        legal and the reused tree must always match the real board."""
        rng = random.Random(2)
        b = Board(7)
        a = self.make(Colour.RED, 0.02)
        opp = None
        turn = 1
        while True:
            m = a.make_move(turn, b, opp)
            assert_legal(self, b, m)
            b.set_tile_colour(m.x, m.y, Colour.RED)
            if b.has_ended(Colour.RED):
                break
            if a.root is not None:
                self.assertEqual(a.root_cells, to_cells(b))
            turn += 1
            empties = [(t.x, t.y) for row in b.tiles for t in row if t.colour is None]
            opp = Move(*rng.choice(empties))
            b.set_tile_colour(opp.x, opp.y, Colour.BLUE)
            if b.has_ended(Colour.BLUE):
                break
            turn += 1

    def test_finds_winning_move(self):
        b = board_from(["0R000", "0R000", "00000", "0R000", "0R000"])
        b.set_tile_colour(0, 0, Colour.BLUE)
        b.set_tile_colour(4, 4, Colour.BLUE)
        self.assertEqual(self.make(Colour.RED, 0.3).make_move(9, b, Move(4, 4)), Move(2, 1))

    def test_blocks_opponent_win(self):
        b = board_from(["00000", "00000", "BB0BB", "00000", "R0000"])
        self.assertEqual(self.make(Colour.RED, 0.3).make_move(6, b, Move(2, 4)), Move(2, 2))

    def test_budget_respects_clock(self):
        a = self.agent_cls(Colour.RED)
        a.move_time = 10.0
        a.time_used = 280.0  # 5 s left before the 15 s safety margin
        self.assertLessEqual(a._budget(empties=50), 5 / 25 + 1e-9)


class TestRaveAgent(TestUCTAgent):
    agent_cls = RaveAgent


class TestRaveStatistics(unittest.TestCase):
    def test_counts_are_consistent(self):
        s = RaveSearch(5)
        root = s.new_root(BLUE)
        s.search(root, [0] * 25, 0.1)
        self.assertEqual(root.N, int(root.cN.sum()))
        # every playout gives Red (to move at root) about half the cells
        self.assertTrue((root.aN <= root.N).all())
        self.assertTrue((root.aW <= root.aN).all())
        self.assertAlmostEqual(root.aN.sum() / root.N, 13, delta=0.01)
        for move, ch in root.children.items():
            self.assertEqual(ch.N, int(root.cN[move]))

    def test_never_selects_occupied_cell(self):
        s = RaveSearch(3)
        cells = [1, 2, 0, 0, 1, 2, 0, 0, 0]
        root = s.new_root(RED)  # Blue to move
        s.search(root, cells, 0.05)
        for move in root.children:
            self.assertEqual(cells[move], 0)
        self.assertEqual(cells[s.best_move(root)], 0)


if __name__ == "__main__":
    unittest.main()
