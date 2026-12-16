"""check.py's comparison: what counts as missing, extra and different, and that registry.json is ignored."""

import tempfile
import unittest
from pathlib import Path

import check


def write(root, files):
    for name, text in files.items():
        p = Path(root) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


class CompareTest(unittest.TestCase):
    def test_identical_trees_match_and_the_registry_is_ignored(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write(a, {"games/x/game.json": "{}", "registry.json": "old"})
            write(b, {"games/x/game.json": "{}", "registry.json": "new"})
            self.assertEqual(check.compare(Path(a), Path(b)), ([], [], []))

    def test_missing_extra_and_different_files_are_named(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            write(a, {"games/x/game.json": "{}", "games/x/bosses.json": "[1]", "games/old/game.json": "{}"})
            write(b, {"games/x/game.json": "{}", "games/x/bosses.json": "[2]", "games/new/game.json": "{}"})
            self.assertEqual(check.compare(Path(a), Path(b)),
                             (["games/old/game.json"], ["games/new/game.json"], ["games/x/bosses.json"]))


if __name__ == "__main__":
    unittest.main()
