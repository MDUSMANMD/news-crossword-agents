"""What a player is allowed to see.

Only the board, the clues and where each word sits. Lengths are read off the
board itself, so nothing about the answers travels with the view.
"""
SIZE = 9
DIRS = {"across": (0, 1), "down": (1, 0)}


def cells_of(grid, row, col, direction):
    dr, dc = DIRS[direction]
    cells = []
    r, c = row - 1, col - 1
    while 0 <= r < SIZE and 0 <= c < SIZE and grid[r][c] != "#":
        cells.append((r, c))
        r += dr
        c += dc
    return cells


def puzzle_view(puzzle):
    slots = []
    for word in puzzle["words"]:
        cells = cells_of(puzzle["grid"], word["row"], word["col"], word["direction"])
        slots.append({"id": word["id"], "direction": word["direction"],
                      "length": len(cells), "clue": word["clue"], "cells": cells})
    return {"grid": puzzle["grid"], "slots": slots}
