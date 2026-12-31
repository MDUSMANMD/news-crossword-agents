"""Find 9x9 board shapes that hold exactly eight crossing words.

Letters do not matter here, only the shape: a slot is a run of cells. Eight
slots are placed one at a time, every slot after the first has to cross one
already on the board, and nothing may touch side by side, so each slot ends up
as one whole word. The shapes are written out for crossword/grid.py to use.
"""
import random

SIZE = 9
DIRS = {"across": (0, 1), "down": (1, 0)}
LENGTHS = [3, 4, 5, 6, 7, 8, 9]


def cells_of(direction, r, c, n):
    dr, dc = DIRS[direction]
    return [(r + dr * i, c + dc * i) for i in range(n)]


def legal(occ, direction, r, c, n):
    dr, dc = DIRS[direction]
    end = (r + dr * (n - 1), c + dc * (n - 1))
    if not (0 <= r < SIZE and 0 <= c < SIZE and 0 <= end[0] < SIZE and 0 <= end[1] < SIZE):
        return None
    for rr, cc in ((r - dr, c - dc), (r + dr * n, c + dc * n)):
        if 0 <= rr < SIZE and 0 <= cc < SIZE and (rr, cc) in occ:
            return None
    crossings = 0
    for rr, cc in cells_of(direction, r, c, n):
        if (rr, cc) in occ:
            crossings += 1
        else:
            for ar, ac in ((rr - dc, cc - dr), (rr + dc, cc + dr)):
                if 0 <= ar < SIZE and 0 <= ac < SIZE and (ar, ac) in occ:
                    return None
    if crossings == n:
        return None
    return crossings


def all_placements(occ, n, need_cross):
    out = []
    for direction in ("across", "down"):
        for r in range(SIZE):
            for c in range(SIZE):
                k = legal(occ, direction, r, c, n)
                if k is not None and k >= need_cross:
                    out.append((direction, r, c, k))
    return out


def try_shape(rng, lengths):
    occ = {}
    slots = []
    order = list(lengths)
    rng.shuffle(order)
    order.sort(reverse=True)

    def rec(i):
        if i == len(order):
            return True
        n = order[i]
        opts = all_placements(occ, n, 0 if not slots else 1)
        if not opts:
            return False
        rng.shuffle(opts)
        opts.sort(key=lambda p: -p[3])
        for direction, r, c, _ in opts[:12]:
            cs = cells_of(direction, r, c, n)
            added = [x for x in cs if x not in occ]
            for x in cs:
                occ[x] = 1
            slots.append((direction, r, c, n))
            if rec(i + 1):
                return True
            slots.pop()
            for x in added:
                del occ[x]
        return False

    if not rec(0):
        return None
    return slots


def to_pattern(slots):
    board = [["#"] * SIZE for _ in range(SIZE)]
    for direction, r, c, n in slots:
        for rr, cc in cells_of(direction, r, c, n):
            board[rr][cc] = "."
    return tuple("".join(row) for row in board)


def analyse(pattern):
    def at(r, c):
        if 0 <= r < SIZE and 0 <= c < SIZE:
            return pattern[r][c]
        return "#"

    runs, n = {}, 0
    for r in range(SIZE):
        for c in range(SIZE):
            if at(r, c) == "#":
                continue
            starts = []
            for d, dr, dc in (("across", 0, 1), ("down", 1, 0)):
                if at(r - dr, c - dc) == "#" and at(r + dr, c + dc) != "#":
                    w, y, x = "", r, c
                    while at(y, x) != "#":
                        w += at(y, x)
                        y += dr
                        x += dc
                    starts.append((d, w))
            if starts:
                n += 1
                for d, w in starts:
                    runs[f"{n}{d[0].upper()}"] = (d, r + 1, c + 1, len(w))
    return runs


def connected(pattern):
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if pattern[r][c] != "#"}
    seen, todo = set(), [next(iter(cells))]
    while todo:
        r, c = todo.pop()
        if (r, c) in seen or (r, c) not in cells:
            continue
        seen.add((r, c))
        todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return seen == cells


def main():
    rng = random.Random(20261231)
    found = {}
    mixes = []
    fixed = [
        [3, 4, 4, 5, 5, 5, 6, 6],
        [3, 3, 4, 4, 5, 5, 6, 7],
        [4, 4, 5, 5, 5, 6, 6, 7],
        [3, 4, 5, 5, 6, 6, 7, 7],
        [3, 3, 3, 4, 4, 5, 5, 6],
        [4, 5, 5, 5, 6, 6, 3, 3],
        [5, 5, 5, 6, 6, 7, 3, 4],
        [4, 4, 4, 5, 5, 6, 6, 3],
        [3, 5, 5, 6, 6, 7, 4, 4],
        [6, 6, 5, 5, 4, 4, 3, 3],
    ]
    mixes.extend(fixed)
    for _ in range(60):
        mix = sorted(rng.choice([3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 7, 7]) for _ in range(8))
        mixes.append(mix)
    for lengths in mixes:
        if sum(lengths) > 46 or lengths.count(7) > 2:
            continue
        got = 0
        for _ in range(3000):
            slots = try_shape(rng, lengths)
            if not slots:
                continue
            pat = to_pattern(slots)
            runs = analyse(pat)
            if len(runs) != 8 or sorted(v[3] for v in runs.values()) != sorted(lengths):
                continue
            if not connected(pat):
                continue
            if pat in found:
                continue
            found[pat] = sorted(lengths)
            got += 1
            if got >= 6:
                break
    print("templates", len(found))
    with open("tools/templates_out.py", "w") as f:
        f.write("TEMPLATES = [\n")
        for pat, lengths in sorted(found.items(), key=lambda kv: (tuple(kv[1]), kv[0])):
            f.write("    (" + repr(pat) + ", " + repr(lengths) + "),\n")
        f.write("]\n")
    for pat, lengths in list(found.items())[:2]:
        print(lengths)
        print("\n".join(pat))
        print()


if __name__ == "__main__":
    main()
