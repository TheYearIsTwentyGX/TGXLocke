"""The Gen 2 reader's version handling, on synthetic asm (no decomp cache needed).

    python3 -I -m unittest discover -s tools/data/tests -t tools/data
"""

import tempfile
import unittest
from pathlib import Path

from tgxdata.gen2 import Gen2Decomp, map_events, weights_to_percent

PARTY = """\
	db 5, RATTATA
IF DEF(_GOLD)
	db 6, MANKEY
ELIF DEF(_SILVER)
	db 6, VULPIX
ENDC
	if NUM_THINGS > 1 ; a build-time check, kept for both versions
	db 7, PIDGEY
	endc
"""

# pokegold picks some things at run time: checkver is true in Silver.
SCRIPT = """\
LugiaScript:
	checkver
	iftrue .Silver
	loadwildmon LUGIA, 70
	startbattle
	end

.Silver:
	loadwildmon LUGIA, 40
	startbattle
	end

OtherScript:
	loadwildmon SNORLAX, 50
	end
"""


class Gen2Test(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "maps").mkdir()
        (root / "party.asm").write_text(PARTY)
        (root / "maps" / "Chamber.asm").write_text(SCRIPT)
        self.root = root

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_time_version_blocks(self):
        gold = [ln for ln in Gen2Decomp(self.root, "gold").lines("party.asm")]
        silver = [ln for ln in Gen2Decomp(self.root, "silver").lines("party.asm")]
        crystal = [ln for ln in Gen2Decomp(self.root, "crystal").lines("party.asm")]
        self.assertIn("db 6, MANKEY", gold)
        self.assertNotIn("db 6, VULPIX", gold)
        self.assertIn("db 6, VULPIX", silver)
        self.assertNotIn("db 6, MANKEY", crystal + silver)
        for lines in (gold, silver, crystal):
            self.assertIn("db 7, PIDGEY", lines)

    def test_run_time_checkver(self):
        def statics(game):
            events, _ = map_events(Gen2Decomp(self.root, game), "Chamber")
            return [tuple(e["args"]) for e in events if e["kind"] == "loadwildmon"]

        self.assertEqual([("LUGIA", "70"), ("SNORLAX", "50")], statics("gold"))
        self.assertEqual([("LUGIA", "40"), ("SNORLAX", "50")], statics("silver"))

    def test_weights_to_percent(self):
        # A Good Rod table: thresholds 35%, 70%, 90%+1, 100% out of 256.
        self.assertEqual([35, 35, 20, 10], weights_to_percent([90, 89, 52, 25]))
        self.assertEqual(100, sum(weights_to_percent([1, 1, 1])))


if __name__ == "__main__":
    unittest.main()
