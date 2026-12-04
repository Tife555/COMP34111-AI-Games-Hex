"""Shared board helpers for Group047 agents.

Boards are converted to a flat list of cells (index = x * n + y) holding
RED, BLUE or EMPTY, which is far faster to search than the engine's Tile
objects. Red connects row 0 to row n-1; Blue connects column 0 to column n-1.
"""

from collections import deque

from src.Board import Board
from src.Colour import Colour
from src.Move import Move

EMPTY = None
INF = 10**6

# neighbour offsets, matching src/Tile.py
_DX = (-1, -1, 0, 1, 1, 0)
_DY = (0, 1, 1, 0, -1, -1)

_neighbour_cache: dict[int, list[tuple[int, ...]]] = {}


def neighbours(n: int) -> list[tuple[int, ...]]:
    """Neighbour indices of every cell on an n x n board (cached)."""
    if n not in _neighbour_cache:
        table = []
        for x in range(n):
            for y in range(n):
                table.append(tuple(
                    (x + dx) * n + (y + dy)
                    for dx, dy in zip(_DX, _DY)
                    if 0 <= x + dx < n and 0 <= y + dy < n
                ))
        _neighbour_cache[n] = table
    return _neighbour_cache[n]


def flatten(board: Board) -> list:
    """The board as a flat list of Colour / None, index = x * n + y."""
    return [tile.colour for row in board.tiles for tile in row]


def empty_cells(cells: list) -> list[int]:
    return [i for i, c in enumerate(cells) if c is EMPTY]


def _edges(colour: Colour, n: int) -> tuple[list[int], set[int]]:
    """Source cells and target cells for a colour."""
    if colour == Colour.RED:
        return list(range(n)), set(range((n - 1) * n, n * n))
    return list(range(0, n * n, n)), set(range(n - 1, n * n, n))


def shortest_path_length(cells: list, colour: Colour, n: int) -> int:
    """Number of empty cells `colour` still has to fill to connect its two
    edges (0 = already connected, INF = impossible).

    0-1 BFS (Dijkstra with weights 0/1): own stones cost 0, empty cells
    cost 1, opponent stones are walls.
    """
    nbrs = neighbours(n)
    sources, targets = _edges(colour, n)
    dist = [INF] * (n * n)
    dq = deque()

    for s in sources:
        c = cells[s]
        if c is EMPTY:
            w = 1
        elif c == colour:
            w = 0
        else:
            continue
        if w < dist[s]:
            dist[s] = w
            if w == 0:
                dq.appendleft(s)
            else:
                dq.append(s)

    while dq:
        u = dq.popleft()
        du = dist[u]
        if u in targets:
            # 0-1 BFS pops in non-decreasing distance order
            return du
        for v in nbrs[u]:
            c = cells[v]
            if c is EMPTY:
                nd = du + 1
                if nd < dist[v]:
                    dist[v] = nd
                    dq.append(v)
            elif c == colour:
                if du < dist[v]:
                    dist[v] = du
                    dq.appendleft(v)
    return INF


def centrality(i: int, n: int) -> float:
    """Higher for cells nearer the centre (used for tie-breaking)."""
    x, y = divmod(i, n)
    c = (n - 1) / 2
    return -(abs(x - c) + abs(y - c))


def should_swap(opp_move: Move | None, n: int) -> bool:
    """Pie rule policy: swap if Red's first stone is in the strong central
    region (at least 2 cells away from every edge)."""
    if opp_move is None or opp_move.is_swap():
        return False
    return 2 <= opp_move.x <= n - 3 and 2 <= opp_move.y <= n - 3


def opening_move(n: int) -> Move:
    """First move as Red: deliberately not central, so a sensible opponent
    is less inclined to swap, but still close enough to Red's top edge to
    be useful. Outside the region should_swap() would swap."""
    if n < 7:
        return Move(0, 0)
    return Move(1, n // 2 - 3)
