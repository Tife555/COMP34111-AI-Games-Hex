# Benchmark results

Produced by `tools/benchmark.py` (in-process, not paused; see the script docstring). Win columns are agent wins / games. "Swapped" counts games in which either side used the pie rule.

| Date | Agent | Opponent | Board | Wins | As P1 | As P2 | Swapped games | ms/move | End states | Seed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-02 | `LegalMoveAgent` | `NaiveAgent` | 11 | 48/100 | 21/50 | 27/50 | 21/44 | 0.1 | {'WIN': 100} | 0 |
| 2026-12-02 | `DijkstraAgent` | `NaiveAgent` | 11 | 100/100 | 50/50 | 50/50 | 44/44 | 26.7 | {'WIN': 100} | 0 |
| 2026-12-02 | `DijkstraAgent` | `LegalMoveAgent` | 11 | 50/50 | 25/25 | 25/25 | - | 24.7 | {'WIN': 50} | 0 |
| 2026-12-02 | `DijkstraAgent` | `ValidAgent` | 11 | 20/20 | 10/10 | 10/10 | 10/10 | 28.7 | {'WIN': 20} | 0 |
| 2026-12-02 | `DijkstraAgent` | `DijkstraAgent` | 11 | 10/20 | 10/10 | 0/10 | - | 32.6 | {'WIN': 20} | 0 |
