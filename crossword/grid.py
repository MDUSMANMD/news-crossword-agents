"""Board shapes, filling a board with words, and board checks.

A shape is nine rows of nine characters where '.' is a letter cell. Every shape
in templates.py holds exactly eight crossing words and nothing else, so once a
word is put in each slot the board is a valid eight-word crossword.

The run finder below works the same way check_puzzle.py does, so word numbering
always matches the checker.
"""
import random

from .templates import TEMPLATES

SIZE = 9
DIRS = {"across": (0, 1), "down": (1, 0)}


class GridError(Exception):
    pass


def analyse(grid):
    """Return {word_id: (direction, row, col, answer)} using 1-based positions."""
    def at(r, c):
        if 0 <= r < SIZE and 0 <= c < SIZE:
            return grid[r][c]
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
                    runs[f"{n}{d[0].upper()}"] = (d, r + 1, c + 1, w)
    return runs


def connected(grid):
    cells = {(r, c) for r in range(SIZE) for c in range(SIZE) if grid[r][c] != "#"}
    if not cells:
        return False
    seen, todo = set(), [next(iter(cells))]
    while todo:
        r, c = todo.pop()
        if (r, c) in seen or (r, c) not in cells:
            continue
        seen.add((r, c))
        todo += [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
    return seen == cells


def slots_for(pattern):
    """Turn a shape into slot dicts, numbered the way the checker numbers them."""
    grid = list(pattern)
    runs = analyse(grid)
    slots = []
    for word_id, (direction, row, col, _) in runs.items():
        dr, dc = DIRS[direction]
        n = 0
        while 0 <= row - 1 + dr * n < SIZE and 0 <= col - 1 + dc * n < SIZE:
            if grid[row - 1 + dr * n][col - 1 + dc * n] == "#":
                break
            n += 1
        cells = [(row - 1 + dr * i, col - 1 + dc * i) for i in range(n)]
        slots.append({"id": word_id, "direction": direction, "row": row, "col": col,
                      "length": n, "cells": cells})
    return slots


def shapes_by_lengths():
    out = {}
    for pattern, lengths in TEMPLATES:
        out.setdefault(tuple(lengths), []).append(pattern)
    return out


def fill(slots, pools, prefer, rng, node_limit=30000):
    """Put a word in every slot so crossing letters agree.

    pools maps a length to a list of words. prefer(slot, word) returns a score;
    the highest scoring words are tried first.
    """
    assign = {}
    used = set()
    cell_letter = {}
    nodes = [0]

    def feasible(slot):
        out = []
        for word in pools.get(slot["length"], []):
            if word in used:
                continue
            ok = True
            for i, (r, c) in enumerate(slot["cells"]):
                if cell_letter.get((r, c), word[i]) != word[i]:
                    ok = False
                    break
            if ok:
                out.append(word)
        return out

    def rec():
        nodes[0] += 1
        if nodes[0] > node_limit:
            raise GridError("fill search budget used up")
        best = None
        for slot in slots:
            if slot["id"] in assign:
                continue
            opts = feasible(slot)
            if not opts:
                return False
            if best is None or len(opts) < len(best[1]):
                best = (slot, opts)
        if best is None:
            return True
        slot, opts = best
        opts.sort(key=lambda w: -prefer(slot, w))
        head = opts[:60]
        rng.shuffle(head)
        head.sort(key=lambda w: -prefer(slot, w))
        for word in head:
            assign[slot["id"]] = word
            used.add(word)
            previous = {}
            for i, (r, c) in enumerate(slot["cells"]):
                previous[(r, c)] = cell_letter.get((r, c))
                cell_letter[(r, c)] = word[i]
            if rec():
                return True
            del assign[slot["id"]]
            used.discard(word)
            for (r, c), old in previous.items():
                if old is None:
                    cell_letter.pop((r, c), None)
                else:
                    cell_letter[(r, c)] = old
        return False

    if not rec():
        return None
    for slot in slots:
        word = assign[slot["id"]]
        for i, (r, c) in enumerate(slot["cells"]):
            if cell_letter[(r, c)] != word[i]:
                raise GridError("crossing letters disagree")
    return assign


def render(pattern, assign, slots):
    board = [["#"] * SIZE for _ in range(SIZE)]
    for slot in slots:
        word = assign[slot["id"]]
        for i, (r, c) in enumerate(slot["cells"]):
            board[r][c] = word[i]
    return ["".join(row) for row in board]
