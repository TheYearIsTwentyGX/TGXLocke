"""The Python overlay over the app's synthetic hack fixture: the same facts HackMechanicsTest checks.

    python3 -I -m unittest discover -s tools/data/tests -t tools/data
"""

import unittest
from pathlib import Path

from tgxdata.overlay import OverlayError, Resolver, apply_patch, merge_patch

REPO = Path(__file__).resolve().parents[3]
FIXTURES = REPO / "app" / "src" / "test" / "resources" / "fixtures"
DATA = REPO / "data"


class OverlayTest(unittest.TestCase):
    def setUp(self):
        self.r = Resolver(FIXTURES, DATA)

    def test_merge_patch(self):
        self.assertEqual({"a": {"x": 1, "y": 3}, "l": [9]}, merge_patch({"a": {"x": 1, "y": 2}, "l": [1], "g": 1}, {"a": {"y": 3}, "l": [9], "g": None}))

    def test_chain_and_mechanics(self):
        hard = self.r.resolve("tiny_hack_hard")
        self.assertEqual(["leafgreen", "tiny_hack", "tiny_hack_hard"], [i for i, _ in hard.layers])
        self.assertEqual("per_move", hard.game["mechanics"]["category_split"])
        self.assertEqual("firered_leafgreen", hard.game["version_group"])
        self.assertEqual("Pokémon Tiny Hack (Hard)", hard.game["name"])
        self.assertEqual(["bulbasaur", "charmander", "squirtle"], hard.game["starters"])

    def test_patched_files(self):
        hack = self.r.resolve("tiny_hack")
        species = {s["id"]: s for s in self.r.file(hack, "species")["species"]}
        self.assertEqual(["fairy"], species["clefairy"]["types"])
        self.assertEqual(80, species["bulbasaur"]["base_stats"]["spa"])
        self.assertEqual(45, species["bulbasaur"]["base_stats"]["hp"])
        self.assertIn("tinymon", species)
        chart = self.r.file(hack, "types")["chart"]
        self.assertEqual(2.0, chart["fairy"]["dragon"])
        self.assertEqual(1.0, chart["ghost"]["steel"])
        bosses = {b["id"]: b for b in self.r.file(self.r.resolve("tiny_hack_hard"), "bosses")["bosses"]}
        self.assertEqual(18, bosses["brock"]["enforced_level_cap"])

    def test_cycles_and_bad_keys(self):
        with self.assertRaises(OverlayError):
            apply_patch({"moves": []}, {"upsert": {"a": {"id": "b"}}}, "moves")
        self.assertEqual({"moves": [{"id": "a"}]}, apply_patch(None, {"upsert": {"a": {}}}, "moves"))

    def test_validator_accepts_the_fixture_hacks(self):
        import validate
        validate.errors.clear()
        for game in ("tiny_hack", "tiny_hack_hard"):
            D = validate.validate_game(game, self.r)
            self.assertEqual(387, len(D["species"]))
        self.assertEqual([], validate.errors)


if __name__ == "__main__":
    unittest.main()
