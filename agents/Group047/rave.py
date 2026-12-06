"""MCTS with RAVE (Rapid Action Value Estimation / AMAF) for Hex.

Same cell encoding as mcts.py (EMPTY = 0, RED = 1, BLUE = 2, index
x * n + y), but cells are NumPy int8 arrays.

AMAF ("all moves as first"): after a playout the board is full, so the
moves player p made after reaching node X are exactly the cells that p
owns on the final board and that were empty at X. Every node on the path
therefore gets its AMAF statistics updated for all those cells at once,
not just for the one move that was actually tried.

Each node stores, for the player to move at that node, per-cell arrays:
    cN, cW  visits / wins of the child reached by playing that cell
    aN, aW  AMAF visits / wins of that cell
and selects   argmax (1 - beta) * Q + beta * Q_amaf + c * sqrt(ln N / (n + 1))
with the Gelly & Silver (2011) minimum-MSE schedule
    beta = aN / (aN + n + b2 * aN * n).
"""

import math
from time import perf_counter

import numpy as np

from agents.Group047.hex_utils import neighbours
from agents.Group047.mcts import BLUE, EMPTY, RED, other

_F = np.float32


class RaveNode:
    __slots__ = ("move", "parent", "player", "children", "N",
                 "legal", "cN", "cW", "aN", "aW")

    def __init__(self, move: int, parent: "RaveNode | None", player: int):
        self.move = move
        self.parent = parent
        self.player = player   # who played `move`; the side to move here is other(player)
        self.children: dict[int, RaveNode] = {}
        self.N = 0
        self.legal = None      # per-cell arrays, created on first visit (see init)

    def init(self, cells: np.ndarray) -> None:
        nn = cells.size
        self.legal = cells == EMPTY
        self.cN = np.zeros(nn, _F)
        self.cW = np.zeros(nn, _F)
        self.aN = np.zeros(nn, _F)
        self.aW = np.zeros(nn, _F)


class RaveSearch:
    def __init__(self, n: int, c: float = 0.2, b2: float = 0.04):
        self.n = n
        self.c = c            # UCT exploration
        self.b2 = b2          # RAVE bias (4 b^2 in Gelly & Silver)
        self.nbrs = neighbours(n)
        self.bottom = (n - 1) * n

    # --- playout -----------------------------------------------------------

    def red_connected(self, cells: list[int]) -> bool:
        n, nbrs, bottom = self.n, self.nbrs, self.bottom
        stack = [i for i in range(n) if cells[i] == RED]
        seen = bytearray(n * n)
        for i in stack:
            seen[i] = 1
        while stack:
            u = stack.pop()
            if u >= bottom:
                return True
            for v in nbrs[u]:
                if not seen[v] and cells[v] == RED:
                    seen[v] = 1
                    stack.append(v)
        return False

    def playout(self, cells: np.ndarray, to_move: int) -> int:
        """Fill `cells` at random in place; return the winner."""
        empties = np.flatnonzero(cells == EMPTY)
        perm = empties[np.argsort(np.random.random(empties.size))]
        cells[perm[0::2]] = to_move
        cells[perm[1::2]] = other(to_move)
        return RED if self.red_connected(cells.tolist()) else BLUE

    # --- tree --------------------------------------------------------------

    def select(self, node: RaveNode) -> int:
        """Best legal cell at `node`, or -1 if the board is full."""
        if not node.legal.any():
            return -1
        n, a = node.cN, node.aN
        q = node.cW / (n + 1e-9)
        qa = (node.aW + 0.5) / (a + 1.0)   # unseen cells start at 0.5
        beta = a / (a + n + self.b2 * a * n + 1e-9)
        value = q + beta * (qa - q) + (self.c * math.sqrt(math.log(node.N + 1))) / np.sqrt(n + 1.0)
        value[~node.legal] = -np.inf
        return int(value.argmax())

    def iterate(self, root: RaveNode, root_cells: np.ndarray) -> None:
        cells = root_cells.copy()
        path = [root]
        node = root
        while True:
            if node.legal is None:
                node.init(cells)
            move = self.select(node)
            if move < 0:
                break
            player = other(node.player)
            cells[move] = player
            child = node.children.get(move)
            if child is None:
                child = RaveNode(move, node, player)
                node.children[move] = child
                path.append(child)
                break  # expansion: playout from the new leaf
            path.append(child)
            node = child

        winner = self.playout(cells, other(path[-1].player))

        # backpropagation
        for i, nd in enumerate(path):
            nd.N += 1
            if i:
                parent = path[i - 1]
                parent.cN[nd.move] += 1
                if nd.player == winner:
                    parent.cW[nd.move] += 1
            if nd.legal is not None:
                to_move = other(nd.player)
                mask = nd.legal & (cells == to_move)
                nd.aN += mask
                if winner == to_move:
                    nd.aW += mask

    def search(self, root: RaveNode, root_cells, seconds: float) -> int:
        cells = np.asarray(root_cells, dtype=np.int8)
        if root.legal is None:
            root.init(cells)
        deadline = perf_counter() + seconds
        done = 0
        while True:
            for _ in range(16):
                self.iterate(root, cells)
            done += 16
            if perf_counter() >= deadline:
                return done

    @staticmethod
    def best_move(root: RaveNode) -> int:
        n = np.where(root.legal, root.cN, -1)
        return int(n.argmax())

    @staticmethod
    def new_root(player: int) -> RaveNode:
        return RaveNode(-1, None, player)
