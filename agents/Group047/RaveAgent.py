"""MCTS + RAVE agent. Same move handling, clock and tree reuse as
UCTAgent; only the search differs (see rave.py)."""

from agents.Group047.rave import RaveSearch
from agents.Group047.UCTAgent import UCTAgent


class RaveAgent(UCTAgent):
    search_class = RaveSearch
    search_args = {"c": 0.2, "b2": 0.04}
