"""Baseline UCT Monte Carlo Tree Search for Hex (engine-independent core).

Cells are a flat list of ints, index = x * n + y: EMPTY = 0, RED = 1,
BLUE = 2. Red connects row 0 to row n-1; Blue connects column 0 to n-1.

Playouts fill every empty cell at random (alternating colours, starting
with the side to move) and then check the winner once: a full Hex board
always has exactly one winner, so Blue wins iff Red is not connected.
Adding stones never undoes a connection, so a node whose position is
already won simply returns that winner from every playout; no separate
terminal test is needed.

Node statistics are from the point of view of the player who made the
move leading to that node (`node.player`).
"""

import math
from random import randrange
from time import perf_counter

import numpy as np

from agents.Group047.hex_utils import neighbours

EMPTY, RED, BLUE = 0, 1, 2


def other(p: int) -> int:
    return 3 - p


class Node:
    __slots__ = ("move", "parent", "player", "children", "untried", "N", "W")

    def __init__(self, move: int, parent: "Node | None", player: int):
        self.move = move          # cell index played to reach this node (-1 at a fresh root)
        self.parent = parent
        self.player = player      # who played `move`
        self.children: dict[int, Node] = {}
        self.untried: list[int] | None = None  # filled lazily on first visit
        self.N = 0
        self.W = 0.0


class UCTSearch:
    def __init__(self, n: int, c: float = 0.9):
        self.n = n
        self.c = c
        self.nbrs = neighbours(n)
        self.bottom = (n - 1) * n

    # --- playout -----------------------------------------------------------

    def red_connected(self, cells: list[int]) -> bool:
        """DFS from Red stones in row 0 to row n-1 through Red stones."""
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

    def playout(self, cells: list[int], to_move: int) -> int:
        """Fill the board at random and return the winner.

        Vectorised with NumPy: a random permutation of the empty cells
        (argsort of random keys, ~3x faster than random.shuffle) is split
        alternately between the side to move and its opponent.
        """
        arr = np.array(cells, dtype=np.int8)
        empties = np.flatnonzero(arr == EMPTY)
        perm = empties[np.argsort(np.random.random(empties.size))]
        arr[perm[0::2]] = to_move
        arr[perm[1::2]] = other(to_move)
        return RED if self.red_connected(arr.tolist()) else BLUE

    # --- tree --------------------------------------------------------------

    def iterate(self, root: Node, root_cells: list[int]) -> None:
        """One selection / expansion / playout / backpropagation cycle."""
        cells = root_cells[:]
        node = root
        log, sqrt, c = math.log, math.sqrt, self.c

        while True:
            if node.untried is None:
                node.untried = [i for i, v in enumerate(cells) if v == EMPTY]
            untried = node.untried
            if untried:
                # expansion: random untried move (swap with last, then pop)
                j = randrange(len(untried))
                untried[j], untried[-1] = untried[-1], untried[j]
                move = untried.pop()
                player = other(node.player)
                cells[move] = player
                child = Node(move, node, player)
                node.children[move] = child
                node = child
                break
            if not node.children:
                break  # board full
            # selection
            k = c * sqrt(log(node.N))
            best, best_v = None, -1.0
            for ch in node.children.values():
                v = ch.W / ch.N + k / sqrt(ch.N)
                if v > best_v:
                    best, best_v = ch, v
            node = best
            cells[node.move] = node.player

        winner = self.playout(cells, other(node.player))

        while node is not None:
            node.N += 1
            if node.player == winner:
                node.W += 1
            node = node.parent

    def search(self, root: Node, root_cells: list[int], seconds: float) -> int:
        """Run iterations for `seconds` and return the number done."""
        deadline = perf_counter() + seconds
        done = 0
        while True:
            # check the clock every 32 iterations
            for _ in range(32):
                self.iterate(root, root_cells)
            done += 32
            if perf_counter() >= deadline:
                return done

    @staticmethod
    def new_root(player: int) -> Node:
        return Node(-1, None, player)

    @staticmethod
    def best_move(root: Node) -> int:
        return max(root.children.values(), key=lambda ch: (ch.N, ch.W)).move
