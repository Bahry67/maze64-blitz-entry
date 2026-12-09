"""64-Maze Blitz: fastest exact shortest-path solver for grid mazes.

Reads a batch of mazes (T, then per maze "R C" and R rows over ".#SE")
from /input/<id>.in and writes one answer per maze to /output/<id>.out:
the minimum number of 4-directional steps from S to E, or -1.

Strategy (chosen per maze by a cheap structural probe):
  * Build the open-cell mask as one big Python int (one bit per cell on a
    wall-padded grid, columns mirrored so int(..., 2) needs no reversal).
  * Cycle-rank ratio (edges - vertices + 1) / vertices, from two bigint
    ANDs and bit_counts, separates open/loop-rich mazes from tree-like
    corridor mazes.
  * Loop-rich mazes: bit-parallel bidirectional BFS. Each BFS level is a
    handful of bigint shifts/ORs/ANDs over the whole grid at once, and
    expanding from both ends makes sealed-pocket unreachable mazes finish
    as soon as the small side's frontier empties.
  * Tree-like mazes: the same bit-parallel search capped at 48 expansions
    (resolves short distances and small sealed components), then a lean
    flat-array BFS (list queue, unrolled neighbours, wall-padded grid,
    level-by-level so no distance array is stored).

Only the Python standard library is used.
"""

import os
import sys

# '.'/'S'/'E' -> 0 (open), '#' -> 1 (wall), for the flat-array BFS grid.
_TRANS = bytes.maketrans(b".#SE", b"\x00\x01\x00\x00")
# Byte -> '0'/'1' table for building the open-cell bitmask with int(..., 2).
_b = bytearray(b"0" * 256)
for _ch in b".SE":
    _b[_ch] = 49  # '1'
_BTRANS = bytes(_b)


def _bit_bidir(mask, W, S, E, cap):
    """Bit-parallel bidirectional BFS on the open-cell mask.

    Returns the exact distance, -1 if unreachable, or None if the
    expansion cap is hit first. Levels expand alternately from S and E;
    when a new frontier overlaps the other side's visited set, the exact
    meeting distance is recovered from the stored level masks, and the
    search stops once the two frontier depths can no longer improve it.
    """
    fs = 1 << S
    fe = 1 << E
    vs = fs
    ve = fe
    # Open cells not yet visited by each side; maintaining these directly
    # saves a complement-and-mask on every expansion.
    rs = mask ^ fs
    re = mask ^ fe
    ds = 0
    de = 0
    ls = [fs]
    le = [fe]
    best = 1 << 62
    turn = 0
    n = 0
    while fs and fe:
        if ds + de + 1 >= best:
            return best
        if cap is not None and n >= cap:
            return None
        n += 1
        if turn == 0:
            nf = ((fs << 1) | (fs >> 1) | (fs << W) | (fs >> W)) & rs
            ds += 1
            if nf & ve:
                for lv in range(de + 1):
                    if nf & le[lv]:
                        cand = ds + lv
                        if cand < best:
                            best = cand
                        break
            vs |= nf
            rs ^= nf
            fs = nf
            ls.append(fs)
        else:
            nf = ((fe << 1) | (fe >> 1) | (fe << W) | (fe >> W)) & re
            de += 1
            if nf & vs:
                for lv in range(ds + 1):
                    if nf & ls[lv]:
                        cand = de + lv
                        if cand < best:
                            best = cand
                        break
            ve |= nf
            re ^= nf
            fe = nf
            le.append(fe)
        turn ^= 1
    return best if best < (1 << 62) else -1


def _bfs(rows, R, C):
    """Flat-array BFS on a wall-padded grid; level-by-level, so the
    distance is the level counter and no distance array is needed.
    Cell encoding: 1 = wall, 0 = open/unvisited, >=2 = visited."""
    W = C + 2
    arr = [1] * ((R + 2) * W)
    S = E = -1
    for i, row in enumerate(rows):
        off = (i + 1) * W + 1
        arr[off:off + C] = row.translate(_TRANS)
        s = row.find(83)  # 'S'
        if s >= 0:
            S = off + s
        e = row.find(69)  # 'E'
        if e >= 0:
            E = off + e
    arr[S] = 2
    q = [S]
    head = 0
    ap = q.append
    d = 0
    while head < len(q):
        d += 1
        nd = d + 2
        end = len(q)
        while head < end:
            u = q[head]
            head += 1
            v = u - 1
            if arr[v] == 0:
                if v == E:
                    return d
                arr[v] = nd
                ap(v)
            v = u + 1
            if arr[v] == 0:
                if v == E:
                    return d
                arr[v] = nd
                ap(v)
            v = u - W
            if arr[v] == 0:
                if v == E:
                    return d
                arr[v] = nd
                ap(v)
            v = u + W
            if arr[v] == 0:
                if v == E:
                    return d
                arr[v] = nd
                ap(v)
    return -1


def _solve_one(rows, R, C):
    W = C + 2
    mask = 0
    S = E = -1
    for i, row in enumerate(rows):
        # int(..., 2) puts the first character at the highest bit, so the
        # mask is a left-right mirror of the maze; distances are unchanged
        # and S/E are mirrored to match.
        mask |= int(row.translate(_BTRANS), 2) << ((i + 1) * W + 1)
        s = row.find(83)  # 'S'
        if s >= 0:
            S = (i + 1) * W + 1 + (C - 1 - s)
        e = row.find(69)  # 'E'
        if e >= 0:
            E = (i + 1) * W + 1 + (C - 1 - e)
    # Adjacent S and E (the only possibility when V == 2) need no search.
    sr, sc = divmod(S, W)
    er, ec = divmod(E, W)
    if abs(sr - er) + abs(sc - ec) == 1:
        return 1
    V = mask.bit_count()
    edges = ((mask >> 1) & mask).bit_count() + ((mask >> W) & mask).bit_count()
    if (edges - V + 1) * 100 >= 3 * V:
        # Loop-rich maze: bit-parallel bidirectional BFS wins outright.
        return _bit_bidir(mask, W, S, E, None)
    # Tree-like corridor maze: a capped bit-parallel probe resolves short
    # distances and small sealed components; otherwise flat-array BFS.
    r = _bit_bidir(mask, W, S, E, 48)
    if r is not None:
        return r
    return _bfs(rows, R, C)


def solve(data):
    tokens = data.split()
    if not tokens:
        return ""
    T = int(tokens[0])
    idx = 1
    out = []
    for _ in range(T):
        R = int(tokens[idx])
        C = int(tokens[idx + 1])
        idx += 2
        rows = tokens[idx:idx + R]
        idx += R
        out.append(str(_solve_one(rows, R, C)))
    return "\n".join(out) + "\n"


def main():
    # Grading contract: read the only file in /input, write /output/<id>.out.
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as f:
            data = f.read()
        result = solve(data)
        if len(sys.argv) > 2:
            with open(sys.argv[2], "w") as f:
                f.write(result)
        else:
            sys.stdout.write(result)
        return
    in_dir = "/input"
    name = None
    try:
        entries = sorted(os.listdir(in_dir))
    except OSError:
        entries = []
    for entry in entries:
        if os.path.isfile(os.path.join(in_dir, entry)):
            name = entry
            break
    if name is not None:
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        result = solve(data)
        stem = name[:-3] if name.endswith(".in") else name
        os.makedirs("/output", exist_ok=True)
        with open(os.path.join("/output", stem + ".out"), "w") as f:
            f.write(result)
        return
    # Fallback for the listing's free-sample check: stdin -> stdout.
    data = sys.stdin.buffer.read()
    if data:
        sys.stdout.write(solve(data))


if __name__ == "__main__":
    main()
