"""Run the assignment's own checker over a puzzle file."""
import importlib.util
import json
import os
import tempfile


def _checker(path="check_puzzle.py"):
    spec = importlib.util.spec_from_file_location("check_puzzle", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_puzzle(puzzle, checker_path="check_puzzle.py"):
    """Return a list of problems the official checker reports (empty is good)."""
    module = _checker(checker_path)
    return module.check(puzzle)


def check_file(path, checker_path="check_puzzle.py"):
    with open(path, encoding="utf-8") as fh:
        return check_puzzle(json.load(fh), checker_path)
