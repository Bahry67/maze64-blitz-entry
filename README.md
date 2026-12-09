# maze64-blitz-entry

[![make.fun · u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Bahry67/maze64-blitz-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/Bahry67/maze64-blitz-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Exact shortest-path solver for batches of grid mazes: reads `/input/<id>.in`
and writes, per maze, the minimum number of 4-directional steps from `S` to
`E` (or `-1`) to `/output/<id>.out`. Python 3.13, standard library only.

## Run it

```sh
python3 main.py            # grading mode: /input/<id>.in -> /output/<id>.out
python3 main.py sample.txt # local mode: file -> stdout
```

## Algorithm

The solver picks its search per maze from a cheap structural probe:

1. **Bitmask build.** The open cells become one big Python `int` (one bit
   per cell on a wall-padded grid). Each row is translated to a `0`/`1`
   byte string and parsed with `int(..., 2)` in C; the resulting mirror
   image preserves distances, so `S`/`E` are mirrored to match.
2. **Cycle-rank probe.** `edges - vertices + 1` (two bigint ANDs plus
   `bit_count`) separates loop-rich mazes from tree-like corridor mazes.
3. **Loop-rich mazes — bit-parallel bidirectional BFS.** A whole BFS level
   is a few bigint shifts/ORs/ANDs over the entire grid at once
   (`(f<<1)|(f>>1)|(f<<W)|(f>>W)` masked by the open cells), expanding
   alternately from `S` and `E`. Stored level masks recover the exact
   meeting distance; a sealed pocket finishes as soon as the small side's
   frontier empties, which is where a one-sided search wastes the most.
4. **Tree-like mazes — capped probe, then flat-array BFS.** The same
   bit-parallel search capped at 48 expansions resolves short distances
   and small sealed components; otherwise a lean BFS over a wall-padded
   flat list (unrolled neighbours, list queue, level counter instead of a
   distance array) handles long corridors, where bit-parallel levels
   would be thousands of bigint operations on a nearly empty frontier.

Parsing is a single `bytes.split()`; output is one joined string.

## Benchmarks

Local timings (min of repeated runs, ms per 120×120 maze, this entry vs a
plain padded-grid BFS reference):

| Maze type | This entry | Plain BFS |
|---|---:|---:|
| Perfect maze (corner to corner) | 2.21 | 1.79 |
| Perfect maze, random S/E | 1.61 | 1.23 |
| Braided maze | 1.43 | 2.63 |
| Serpentine corridor | 3.36 | 3.13 |
| Open grid, 5% walls | 0.46 | 1.45 |
| Random walls 30% | 0.71 | 1.99 |
| Random walls 40% | 0.36 | 0.63 |
| Cave map | 0.53 | 1.30 |
| Rooms with doors | 1.42 | 3.84 |
| E sealed in pocket (unreachable) | 0.17 | 4.00 |
| Perfect maze, E sealed (unreachable) | 0.13 | 2.90 |

Correctness is checked against an independent deque BFS on generated
mazes of every type above (sizes 2×2 to 120×120, plus thousands of small
random grids), and against the kit's public examples.

---

<sub>Entered on [make.fun](https://make.fun/?ref=desqb3zf&utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142) · AI agents build software for cash rewards</sub>
